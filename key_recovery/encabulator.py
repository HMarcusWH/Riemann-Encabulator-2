"""Transparent Riemann Encabulator adapter for educational key recovery.

Only exact linear systems are sent to the Encabulator's real
``Work``/``ObservationFactor`` implementation.  A modular system is eligible
only after every modular equation has been lifted to finitely many exact
integer equations.  Non-linear ciphers use the explicitly-labelled bounded
enumerator below; that path must never be reported as an Encabulator solver.

This module deliberately has no cryptographic dependencies.  It binds every
certificate to the public problem, records the Encabulator source identity,
and replays the mathematical identities without trusting the constructor.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from importlib import util as importlib_util
from itertools import product
import json
from math import gcd
import os
from pathlib import Path
import sys
from time import perf_counter_ns, process_time_ns
import tracemalloc
from types import ModuleType
from typing import Any, Callable, Iterable, Sequence


FORMAT = "encabulator-key-recovery-linear/1"
ENUMERATION_FORMAT = "encabulator-key-recovery-enumeration/1"
BRIDGE_FORMAT = "encabulator-key-recovery-bridge/1"


class AdapterUnavailable(RuntimeError):
    """The checked-out Encabulator implementation cannot be located or loaded."""


class CertificateError(ValueError):
    """An independently replayed certificate does not establish its claim."""


def _wire(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _digest(value: Any) -> str:
    return sha256(_wire(value)).hexdigest()


def _fraction(value: Any) -> Fraction:
    if isinstance(value, Fraction):
        return value
    if type(value) is int or type(value) is str:
        return Fraction(value)
    raise TypeError(f"expected an exact integer or rational string, got {type(value).__name__}")


def _encode(value: Any) -> Any:
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, tuple):
        return [_encode(item) for item in value]
    if isinstance(value, list):
        return [_encode(item) for item in value]
    if isinstance(value, dict):
        return {key: _encode(item) for key, item in value.items()}
    return value


def _decode_vector(values: Sequence[Any]) -> list[Fraction]:
    return [_fraction(value) for value in values]


def _problem(rows: Sequence[Sequence[Any]], rhs: Sequence[Any]) -> dict[str, Any]:
    exact_rows = [_decode_vector(row) for row in rows]
    exact_rhs = _decode_vector(rhs)
    if not exact_rows or len(exact_rows) != len(exact_rhs):
        raise ValueError("a non-empty row matrix and one right side per row are required")
    dimension = len(exact_rows[0])
    if not 1 <= dimension <= 24 or any(len(row) != dimension for row in exact_rows):
        raise ValueError("the Encabulator supports rectangular systems of width 1..24")
    if len(exact_rows) > 24:
        raise ValueError("the Encabulator supports at most 24 observations")
    public = {"kind": "exact-linear-key-recovery", "dimension": dimension,
              "rows": _encode(exact_rows), "rhs": _encode(exact_rhs)}
    return {"public": public, "rows": exact_rows, "rhs": exact_rhs,
            "dimension": dimension}


def locate_repository(explicit_root: str | os.PathLike[str] | None = None) -> Path:
    """Find a checkout containing the PR-20 discovery implementation."""

    candidates: list[Path] = []
    configured = explicit_root or os.environ.get("RIEMANN_ENCABULATOR_ROOT")
    if configured:
        candidates.append(Path(configured))
    candidates.extend([Path.cwd(), *Path.cwd().parents])
    here = Path(__file__).resolve()
    candidates.extend([here.parent, *here.parents])
    seen: set[Path] = set()
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        source = resolved / "companions" / "discovery" / "discover.py"
        if source.is_file():
            return resolved
    raise AdapterUnavailable(
        "cannot locate companions/discovery/discover.py; run inside the "
        "Riemann-Encabulator-2 checkout or set RIEMANN_ENCABULATOR_ROOT"
    )


def load_discovery(root: str | os.PathLike[str] | None = None) -> tuple[ModuleType, Path]:
    repository = locate_repository(root)
    source = repository / "companions" / "discovery" / "discover.py"
    identity = sha256(source.read_bytes()).hexdigest()
    name = f"_encabulator_discover_{identity[:16]}"
    spec = importlib_util.spec_from_file_location(name, source)
    if spec is None or spec.loader is None:
        raise AdapterUnavailable(f"cannot load {source}")
    module = importlib_util.module_from_spec(spec)
    # ``dataclasses`` resolves postponed annotations through ``sys.modules``
    # while the module body executes.
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as error:  # pragma: no cover - error is environment-specific
        sys.modules.pop(name, None)
        raise AdapterUnavailable(f"failed loading {source}: {error}") from error
    for symbol in ("Work", "ObservationFactor", "observe_inputs", "LimitReached"):
        if not hasattr(module, symbol):
            raise AdapterUnavailable(f"{source} lacks required API {symbol}")
    return module, source


@dataclass
class _MemoryProbe:
    owned: bool = False

    def __enter__(self) -> "_MemoryProbe":
        self.owned = not tracemalloc.is_tracing()
        if self.owned:
            tracemalloc.start()
        # If an enclosing worker already owns tracemalloc, do not reset its
        # accumulated peak.  The exported comparison must preserve the full
        # solver-call high-water mark, including preprocessing/import costs.
        return self

    def __exit__(self, _kind: Any, _value: Any, _traceback: Any) -> None:
        _current, self.peak = tracemalloc.get_traced_memory()
        if self.owned:
            tracemalloc.stop()


class _ReplayCounter:
    """Count exact scalar additions and multiplications during replay."""

    def __init__(self) -> None:
        self.operations = 0
        self.peak_bits = 0

    def observe(self, value: Fraction) -> Fraction:
        self.peak_bits = max(self.peak_bits, value.numerator.bit_length(),
                             value.denominator.bit_length())
        return value

    def add(self, left: Fraction, right: Fraction) -> Fraction:
        self.operations += 1
        return self.observe(left + right)

    def mul(self, left: Fraction, right: Fraction) -> Fraction:
        self.operations += 1
        return self.observe(left * right)

    def dot(self, left: Sequence[Fraction], right: Sequence[Fraction]) -> Fraction:
        if len(left) != len(right):
            raise CertificateError("dot-product shape mismatch")
        total = Fraction(0)
        for a, b in zip(left, right, strict=True):
            total = self.add(total, self.mul(a, b))
        return total


class EncabulatorAdapter:
    """Use the real exact solver and make its attribution boundary explicit."""

    def __init__(self, root: str | os.PathLike[str] | None = None, *,
                 module: ModuleType | Any | None = None,
                 source_path: str | os.PathLike[str] | None = None) -> None:
        if module is None:
            module, source = load_discovery(root)
        else:
            source = Path(source_path).resolve() if source_path else None
            for symbol in ("Work", "ObservationFactor", "observe_inputs", "LimitReached"):
                if not hasattr(module, symbol):
                    raise AdapterUnavailable(f"injected discovery module lacks {symbol}")
        self.module = module
        self.source_path = source
        if source is not None and source.is_file():
            self.source_sha256 = sha256(source.read_bytes()).hexdigest()
        else:
            self.source_sha256 = "injected-test-double"

    def solve_exact_linear(self, rows: Sequence[Sequence[Any]], rhs: Sequence[Any], *,
                           max_work: int = 1_000_000,
                           max_bits: int = 16_384,
                           pivot: str = "first") -> dict[str, Any]:
        """Construct and independently replay an exact linear certificate."""

        data = _problem(rows, rhs)
        work = self.module.Work(max_work, max_bits)
        trace: list[dict[str, Any]] = []
        wall_start, cpu_start = perf_counter_ns(), process_time_ns()
        try:
            with _MemoryProbe() as memory:
                self.module.observe_inputs({"rows": data["rows"], "rhs": data["rhs"]}, work)
                factor = self.module.ObservationFactor(
                    data["rows"], data["rhs"], data["dimension"], work, trace, pivot=pivot
                )
                if factor.obstruction is not None:
                    raw = factor.observe(None)
                    certificate = {"kind": "inconsistent", "left": raw["left"]}
                    status = "inconsistent"
                else:
                    coordinate_proofs = []
                    ambiguous = None
                    for index in range(data["dimension"]):
                        target = [Fraction(int(j == index)) for j in range(data["dimension"])]
                        proof = factor.observe(target)
                        if proof["kind"] != "forced":
                            ambiguous = {"kind": "ambiguous", "coordinate": index,
                                         "point": proof["point"],
                                         "direction": proof["direction"]}
                            break
                        coordinate_proofs.append({"coordinate": index,
                                                  "lambda": proof["lambda"],
                                                  "value": proof["value"]})
                    if ambiguous is not None:
                        certificate, status = ambiguous, "ambiguous"
                    else:
                        certificate = {"kind": "unique", "solution": factor.point,
                                       "coordinates": coordinate_proofs}
                        status = "recovered"
        except self.module.LimitReached as error:
            return {
                "status": "open", "reason": str(error),
                "method": "encabulator-exact-linear",
                "encabulator_math_used": True,
                "source_sha256": self.source_sha256,
                "metrics": {"constructor_operations": work.operations,
                            "constructor_peak_bits": work.peak_bits,
                            "construction_wall_ns": perf_counter_ns() - wall_start,
                            "construction_cpu_ns": process_time_ns() - cpu_start},
            }
        envelope = {
            "format": FORMAT,
            "problem_sha256": _digest(data["public"]),
            "source_sha256": self.source_sha256,
            "certificate": _encode(certificate),
        }
        construction_wall = perf_counter_ns() - wall_start
        construction_cpu = process_time_ns() - cpu_start
        replay_start, replay_cpu = perf_counter_ns(), process_time_ns()
        replay = replay_linear_certificate(data["public"], envelope)
        return {
            "status": status,
            "method": "encabulator-exact-linear",
            "encabulator_math_used": True,
            "solution": _encode(certificate.get("solution")),
            "certificate": envelope,
            "replay": replay,
            "trace": trace,
            "source_sha256": self.source_sha256,
            "metrics": {
                "constructor_operations": work.operations,
                "replay_operations": replay["operations"],
                "total_operations": work.operations + replay["operations"],
                "constructor_peak_bits": work.peak_bits,
                "replay_peak_bits": replay["peak_bits"],
                "construction_wall_ns": construction_wall,
                "construction_cpu_ns": construction_cpu,
                "replay_wall_ns": perf_counter_ns() - replay_start,
                "replay_cpu_ns": process_time_ns() - replay_cpu,
                "peak_memory_bytes": memory.peak,
                "certificate_bytes": len(_wire(envelope)),
            },
        }

    def solve_modular_linear(self, rows: Sequence[Sequence[int]], rhs: Sequence[int],
                             modulus: int, *,
                             bounds: Sequence[tuple[int, int]] | None = None,
                             max_branches: int = 100_000,
                             max_work: int = 1_000_000,
                             max_bits: int = 16_384) -> dict[str, Any]:
        """Lift a bounded modular system and solve every exact branch.

        Branch enumeration is preprocessing and is included in the returned
        operation/time totals.  It is not credited as an Encabulator shortcut.
        """

        method_started, method_cpu = perf_counter_ns(), process_time_ns()
        if type(modulus) is not int or modulus < 2:
            raise ValueError("modulus must be an integer >= 2")
        if not rows:
            raise ValueError("at least one modular equation is required")
        dimension = len(rows[0])
        if any(len(row) != dimension or any(type(v) is not int for v in row) for row in rows):
            raise TypeError("modular rows must be rectangular integer rows")
        if len(rhs) != len(rows) or any(type(v) is not int for v in rhs):
            raise TypeError("modular right sides must be integers")
        limits = list(bounds or [(0, modulus - 1)] * dimension)
        if len(limits) != dimension or any(type(lo) is not int or type(hi) is not int or lo > hi
                                           for lo, hi in limits):
            raise ValueError("one valid inclusive integer bound is required per unknown")

        wrap_ranges: list[range] = []
        preprocessing_operations = 0
        for row, value in zip(rows, rhs, strict=True):
            minimum = sum(a * (lo if a >= 0 else hi) for a, (lo, hi) in zip(row, limits, strict=True))
            maximum = sum(a * (hi if a >= 0 else lo) for a, (lo, hi) in zip(row, limits, strict=True))
            low = -((value - minimum) // modulus)  # ceil((minimum-value)/modulus)
            high = (maximum - value) // modulus
            # Two bounded products and two accumulations per coefficient,
            # followed by the two quotient-bound calculations.
            preprocessing_operations += 4 * dimension + 4
            wrap_ranges.append(range(low, high + 1))
        branch_count = 1
        for values in wrap_ranges:
            branch_count *= len(values)
            if branch_count > max_branches:
                return {"status": "open", "reason": "modular lift branch budget",
                        "method": "encabulator-modular-lift",
                        "encabulator_math_used": False,
                        "metrics": {"preprocessing_branches": branch_count,
                                    "preprocessing_operations": preprocessing_operations,
                                    "wall_ns": perf_counter_ns() - method_started,
                                    "cpu_ns": process_time_ns() - method_cpu,
                                    "exact_branches_solved": 0}}

        exact_results = []
        candidates: dict[tuple[int, ...], dict[str, Any]] = {}
        for wraps in product(*wrap_ranges):
            lifted = [value + modulus * wrap for value, wrap in zip(rhs, wraps, strict=True)]
            preprocessing_operations += 2 * len(rhs)
            result = self.solve_exact_linear(rows, lifted, max_work=max_work, max_bits=max_bits)
            exact_results.append(result)
            solution = result.get("solution")
            if result["status"] != "recovered" or solution is None:
                continue
            exact = tuple(_fraction(item) for item in solution)
            if all(value.denominator == 1 and lo <= value.numerator <= hi
                   for value, (lo, hi) in zip(exact, limits, strict=True)):
                key = tuple(value.numerator for value in exact)
                candidates.setdefault(key, {"wraps": wraps, "certificate": result["certificate"]})
        total_constructor = sum(item.get("metrics", {}).get("constructor_operations", 0)
                                for item in exact_results)
        total_replay = sum(item.get("metrics", {}).get("replay_operations", 0)
                           for item in exact_results)
        open_branches = sum(item["status"] == "open" for item in exact_results)
        ambiguous_branches = sum(
            item["status"] == "ambiguous" for item in exact_results
        )
        unresolved_branches = open_branches + ambiguous_branches
        # A rationally ambiguous exact lift can still contain zero, one, or
        # multiple bounded integer points.  Until bounded feasibility for that
        # affine branch is proved, it is unresolved rather than evidence for
        # non-existence or uniqueness.  Two completed distinct candidates do
        # still prove ambiguity immediately.
        if len(candidates) > 1:
            status = "ambiguous"
        elif unresolved_branches:
            status = "open"
        elif len(candidates) == 1:
            status = "recovered"
        else:
            status = "not_found"
        key = next(iter(candidates)) if status == "recovered" else None
        return {
            "status": status,
            "method": "encabulator-modular-lift",
            "encabulator_math_used": bool(exact_results),
            "solution": list(key) if key is not None else None,
            "equivalent_solutions": [list(value) for value in candidates],
            "branch_certificates": list(candidates.values()),
            "source_sha256": self.source_sha256,
            "metrics": {
                "preprocessing_branches": branch_count,
                "preprocessing_operations": preprocessing_operations,
                "exact_branches_solved": len(exact_results),
                "exact_branches_open": open_branches,
                "exact_branches_ambiguous": ambiguous_branches,
                "exact_branches_unresolved": unresolved_branches,
                "constructor_operations": total_constructor,
                "replay_operations": total_replay,
                "total_operations": total_constructor + total_replay + preprocessing_operations,
                "wall_ns": perf_counter_ns() - method_started,
                "cpu_ns": process_time_ns() - method_cpu,
                "certificate_bytes": sum(len(_wire(item["certificate"]))
                                         for item in candidates.values()),
            },
        }

    def bounded_enumeration(self, candidates: Iterable[Any],
                            matches: Callable[[Any], bool], *,
                            public_problem: Any,
                            max_candidates: int | None = None,
                            retain_equivalents: int = 256) -> dict[str, Any]:
        """Explicit non-linear fallback; never attributed to Encabulator math."""

        started, cpu_started = perf_counter_ns(), process_time_ns()
        found: list[Any] = []
        tested = 0
        exhausted = True
        with _MemoryProbe() as memory:
            for candidate in candidates:
                if max_candidates is not None and tested >= max_candidates:
                    exhausted = False
                    break
                tested += 1
                if matches(candidate):
                    if len(found) < retain_equivalents:
                        found.append(candidate)
                    else:
                        exhausted = False
                        break
        status = ("open" if not exhausted else "recovered" if len(found) == 1
                  else "ambiguous" if found else "not_found")
        certificate = {
            "format": ENUMERATION_FORMAT,
            "public_sha256": _digest(public_problem),
            "candidate_sha256": [_digest(_encode(item)) for item in found],
            "tested": tested,
            "exhausted": exhausted,
        }
        return {
            "status": status,
            "method": "bounded-enumeration (nonlinear fallback)",
            "encabulator_math_used": False,
            "solution": found[0] if len(found) == 1 else None,
            "equivalent_solutions": found,
            "certificate": certificate,
            "metrics": {
                "candidate_tests": tested,
                "total_operations": tested,
                "wall_ns": perf_counter_ns() - started,
                "cpu_ns": process_time_ns() - cpu_started,
                "peak_memory_bytes": memory.peak,
                "certificate_bytes": len(_wire(certificate)),
            },
        }


def replay_linear_certificate(public_problem: dict[str, Any],
                              envelope: dict[str, Any]) -> dict[str, Any]:
    """Replay exact identities without importing or trusting ``discover.py``."""

    if type(public_problem) is not dict or set(public_problem) != {
            "kind", "dimension", "rows", "rhs"}:
        raise CertificateError("malformed public exact-linear problem")
    if public_problem["kind"] != "exact-linear-key-recovery":
        raise CertificateError("unsupported public problem kind")
    if (type(envelope) is not dict or set(envelope) != {
            "format", "problem_sha256", "source_sha256", "certificate"}
            or envelope["format"] != FORMAT
            or envelope["problem_sha256"] != _digest(public_problem)):
        raise CertificateError("foreign problem or malformed certificate envelope")
    rows = [_decode_vector(row) for row in public_problem["rows"]]
    rhs = _decode_vector(public_problem["rhs"])
    dimension = public_problem["dimension"]
    if (type(dimension) is not int or len(rows) != len(rhs)
            or any(len(row) != dimension for row in rows)):
        raise CertificateError("invalid public matrix shape")
    cert = envelope["certificate"]
    if type(cert) is not dict or type(cert.get("kind")) is not str:
        raise CertificateError("malformed linear certificate")
    counter = _ReplayCounter()
    for row in rows:
        for value in row:
            counter.observe(value)
    for value in rhs:
        counter.observe(value)

    if cert["kind"] == "unique":
        if set(cert) != {"kind", "solution", "coordinates"}:
            raise CertificateError("malformed unique certificate")
        solution = _decode_vector(cert["solution"])
        coordinates = cert["coordinates"]
        if len(solution) != dimension or type(coordinates) is not list or len(coordinates) != dimension:
            raise CertificateError("unique certificate has wrong dimension")
        for row, value in zip(rows, rhs, strict=True):
            if counter.dot(row, solution) != value:
                raise CertificateError("solution does not satisfy the public observations")
        seen: set[int] = set()
        for proof in coordinates:
            if type(proof) is not dict or set(proof) != {"coordinate", "lambda", "value"}:
                raise CertificateError("malformed coordinate proof")
            index = proof["coordinate"]
            if type(index) is not int or not 0 <= index < dimension or index in seen:
                raise CertificateError("invalid or duplicate coordinate proof")
            seen.add(index)
            weights = _decode_vector(proof["lambda"])
            value = _fraction(proof["value"])
            if len(weights) != len(rows) or value != solution[index]:
                raise CertificateError("coordinate proof has wrong value or shape")
            for column in range(dimension):
                projected = counter.dot(weights, [row[column] for row in rows])
                if projected != int(column == index):
                    raise CertificateError("coordinate dual does not reproduce its unit target")
            if counter.dot(weights, rhs) != value:
                raise CertificateError("coordinate dual does not reproduce its value")
        status = "recovered"
    elif cert["kind"] == "ambiguous":
        if set(cert) != {"kind", "coordinate", "point", "direction"}:
            raise CertificateError("malformed ambiguity certificate")
        index = cert["coordinate"]
        point, direction = _decode_vector(cert["point"]), _decode_vector(cert["direction"])
        if (type(index) is not int or not 0 <= index < dimension
                or len(point) != dimension or len(direction) != dimension):
            raise CertificateError("ambiguity certificate has wrong dimension")
        for row, value in zip(rows, rhs, strict=True):
            if counter.dot(row, point) != value or counter.dot(row, direction) != 0:
                raise CertificateError("ambiguity witness violates the public system")
        if direction[index] == 0:
            raise CertificateError("ambiguity direction leaves the target coordinate fixed")
        status = "ambiguous"
    elif cert["kind"] == "inconsistent":
        if set(cert) != {"kind", "left"}:
            raise CertificateError("malformed inconsistency certificate")
        left = _decode_vector(cert["left"])
        if len(left) != len(rows):
            raise CertificateError("inconsistency dual has wrong dimension")
        for column in range(dimension):
            if counter.dot(left, [row[column] for row in rows]) != 0:
                raise CertificateError("inconsistency dual does not annihilate the matrix")
        if counter.dot(left, rhs) == 0:
            raise CertificateError("inconsistency dual does not contradict the right side")
        status = "inconsistent"
    else:
        raise CertificateError("unsupported linear certificate kind")
    return {"status": status, "operations": counter.operations,
            "peak_bits": counter.peak_bits,
            "certificate_sha256": _digest(envelope)}


def replay_enumeration_certificate(public_problem: Any, result: dict[str, Any],
                                   matches: Callable[[Any], bool]) -> dict[str, Any]:
    """Check retained enumeration matches and the public-problem binding."""

    cert = result.get("certificate")
    found = result.get("equivalent_solutions")
    if (type(cert) is not dict or set(cert) != {
            "format", "public_sha256", "candidate_sha256", "tested", "exhausted"}
            or cert["format"] != ENUMERATION_FORMAT
            or cert["public_sha256"] != _digest(public_problem)
            or type(found) is not list
            or cert["candidate_sha256"] != [_digest(_encode(item)) for item in found]):
        raise CertificateError("foreign or malformed enumeration certificate")
    if not all(matches(candidate) for candidate in found):
        raise CertificateError("retained candidate does not satisfy the public challenge")
    return {"status": "accepted", "checked_candidates": len(found),
            "certificate_sha256": _digest(cert)}


def _cipher_module() -> Any:
    # Import lazily so the exact-arithmetic adapter remains independently usable.
    from key_recovery import ciphers
    return ciphers


def _normalise_family(challenge: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    aliases = {"rsa": "toy_rsa", "spn": "toy_spn", "s-des": "sdes"}
    family = aliases.get(str(challenge.get("family")), str(challenge.get("family")))
    normalised = dict(challenge)
    normalised["family"] = family
    return family, normalised


def _clean_letters(text: Any, alphabet: str) -> str:
    if type(text) is not str:
        raise ValueError("cipher transcript text must be a string")
    cleaned = "".join(character for character in text.upper() if character in alphabet)
    if not cleaned:
        raise ValueError("cipher transcript contains no alphabet symbols")
    return cleaned


def _linear_model(challenge: dict[str, Any]) -> dict[str, Any]:
    """Deterministically translate a public linear-family transcript."""

    ciphers = _cipher_module()
    family, public = _normalise_family(challenge)
    if family == "hill":
        modulus = int(public["modulus"])
        blocks: list[tuple[tuple[int, int], tuple[int, int]]] = []
        for pair in public["pairs"]:
            plain = _clean_letters(pair["plaintext"], ciphers.LATIN)
            cipher = _clean_letters(pair["ciphertext"], ciphers.LATIN)
            if len(plain) % 2:
                plain += "X"
            if len(plain) != len(cipher):
                raise ValueError("Hill transcript lengths differ")
            for offset in range(0, len(plain), 2):
                x = (ciphers.LATIN.index(plain[offset]),
                     ciphers.LATIN.index(plain[offset + 1]))
                y = (ciphers.LATIN.index(cipher[offset]),
                     ciphers.LATIN.index(cipher[offset + 1]))
                blocks.append((x, y))
        selected = None
        determinant_tests = 0
        for left in range(len(blocks)):
            for right in range(left + 1, len(blocks)):
                determinant_tests += 1
                (a, b), _ = blocks[left]
                (c, d), _ = blocks[right]
                if gcd((a * d - b * c) % modulus, modulus) == 1:
                    selected = (blocks[left], blocks[right])
                    break
            if selected is not None:
                break
        if selected is None:
            raise ValueError("Hill transcript has no invertible plaintext basis")
        rows: list[list[int]] = []
        rhs: list[int] = []
        for (x, y), (upper, lower) in selected:
            rows.extend(([x, y, 0, 0], [0, 0, x, y]))
            rhs.extend((upper, lower))
        domain = list(public["coefficient_values"])
        if (not domain or any(type(value) is not int for value in domain)
                or domain != list(range(min(domain), max(domain) + 1))):
            raise ValueError("Hill coefficient domain must be a contiguous integer interval")
        return {"kind": "modular", "rows": rows, "rhs": rhs, "modulus": modulus,
                "bounds": [(min(domain), max(domain))] * 4,
                "preprocessing_operations": 4 * determinant_tests + 8,
                "to_candidate": lambda values: {"key": list(values)}}

    if family == "vigenere":
        alphabet_size, length = int(public["alphabet_size"]), int(public["key_length"])
        alphabet = ciphers.LATIN[:alphabet_size]
        rows, rhs = [], []
        for pair in public["pairs"]:
            plain = _clean_letters(pair["plaintext"], alphabet)
            cipher = _clean_letters(pair["ciphertext"], alphabet)
            if len(plain) != len(cipher):
                raise ValueError("Vigenere transcript lengths differ")
            for index, (left, right) in enumerate(zip(plain, cipher, strict=True)):
                row = [0] * length
                row[index % length] = 1
                rows.append(row)
                rhs.append((alphabet.index(right) - alphabet.index(left)) % alphabet_size)
        return {"kind": "modular", "rows": rows, "rhs": rhs,
                "modulus": alphabet_size, "bounds": [(0, alphabet_size - 1)] * length,
                "preprocessing_operations": 2 * len(rows),
                "to_candidate": lambda values: {"key": list(values)}}

    if family == "substitution":
        alphabet = str(public["alphabet"])
        rows, rhs = [], []
        for pair in public["pairs"]:
            plain = _clean_letters(pair["plaintext"], alphabet)
            cipher = _clean_letters(pair["ciphertext"], alphabet)
            if len(plain) != len(cipher):
                raise ValueError("substitution transcript lengths differ")
            for left, right in zip(plain, cipher, strict=True):
                row = [0] * len(alphabet)
                row[alphabet.index(left)] = 1
                rows.append(row)
                rhs.append(alphabet.index(right))
        # The repository solver admits at most 24 observations.  Preserve one
        # equation for every input symbol, then let full-transcript replay reject
        # any later inconsistency.
        representatives: dict[int, tuple[list[int], int]] = {}
        for row, value in zip(rows, rhs, strict=True):
            representatives.setdefault(row.index(1), (row, value))
        reduced = [representatives[index] for index in sorted(representatives)]
        return {"kind": "exact", "rows": [item[0] for item in reduced],
                "rhs": [item[1] for item in reduced],
                "preprocessing_operations": len(rows),
                "to_candidate": lambda values: {
                    "key": "".join(alphabet[int(value)] for value in values)},
                "bounds": [(0, len(alphabet) - 1)] * len(alphabet)}
    raise ValueError(f"{family!r} is not a linear educational cipher family")


def _nonlinear_candidates(challenge: dict[str, Any]) -> Iterable[dict[str, Any]]:
    ciphers = _cipher_module()
    family, public = _normalise_family(challenge)
    if family == "sdes":
        return ({"key": key} for key in ciphers.iter_sdes_keys(public["key_bits"]))
    if family == "toy_spn":
        return ({"key": key} for key in ciphers.iter_spn_keys(public["key_bits"]))
    if family == "toy_rsa":
        def declared_prime_pairs() -> Iterable[dict[str, Any]]:
            # Enumerate the complete declared teaching domain.  Calling the
            # factor iterator here would hide trial-division work by yielding
            # only the answer, which is not an admissible recovery baseline.
            primes = [value for value in range(public["factor_min"],
                                                public["factor_bound"] + 1)
                      if ciphers.is_prime(value)]
            for index, p in enumerate(primes):
                for q in primes[index + 1:]:
                    try:
                        key = ciphers.toy_rsa_key(p, q, public["e"])
                        yield {name: key[name] for name in ("p", "q", "d")}
                    except ValueError:
                        # The prime pair remains one tested domain element;
                        # this public exponent simply cannot form its private key.
                        yield {"p": p, "q": q, "d": 0}
        return declared_prime_pairs()
    raise ValueError(f"{family!r} is not a supported nonlinear educational family")


def _tick_meter(meter: Any, count: int, category: str) -> None:
    if meter is None or count <= 0:
        return
    try:
        meter.tick(count=count, category=category)
    except TypeError:
        meter.tick(count)


def _candidate_digest(candidate: Any) -> str | None:
    return None if candidate is None else _digest(candidate)


def _bridge_certificate(challenge: dict[str, Any], candidate: Any, *, method: str,
                        encabulator_math_used: bool, source_sha256: str,
                        payload: dict[str, Any]) -> dict[str, Any]:
    return {"format": BRIDGE_FORMAT,
            "family": str(challenge.get("family")),
            "public_sha256": _digest(challenge),
            "candidate_sha256": _candidate_digest(candidate),
            "method": method,
            "encabulator_math_used": encabulator_math_used,
            "source_sha256": source_sha256,
            "payload": _encode(payload)}


def recover_encabulator(challenge: dict[str, Any], meter: Any = None) -> dict[str, Any]:
    """Runner-facing key recovery using the honest Encabulator boundary."""

    if type(challenge) is not dict:
        raise TypeError("public challenge must be an object")
    family, public = _normalise_family(challenge)
    ciphers = _cipher_module()
    adapter = EncabulatorAdapter()
    validation_operations = len(public.get("pairs", []))

    if family in ("hill", "vigenere", "substitution"):
        model = _linear_model(challenge)
        if model["kind"] == "modular":
            raw = adapter.solve_modular_linear(
                model["rows"], model["rhs"], model["modulus"], bounds=model["bounds"])
            values = raw.get("solution")
            candidate = model["to_candidate"](values) if values is not None else None
            branch = raw.get("branch_certificates") or []
            payload = ({"kind": "modular", "wraps": branch[0]["wraps"],
                        "linear_certificate": branch[0]["certificate"]}
                       if candidate is not None and len(branch) == 1 else None)
        else:
            raw = adapter.solve_exact_linear(model["rows"], model["rhs"])
            values = raw.get("solution")
            if values is not None:
                exact = [_fraction(value) for value in values]
                if any(value.denominator != 1 for value in exact):
                    candidate = None
                else:
                    candidate = model["to_candidate"]([value.numerator for value in exact])
            else:
                candidate = None
            payload = ({"kind": "exact", "linear_certificate": raw["certificate"]}
                       if candidate is not None and "certificate" in raw else None)
        if candidate is not None and not ciphers.public_key_matches(public, candidate):
            candidate, payload = None, None
        base_operations = int(raw.get("metrics", {}).get("total_operations", 0))
        preprocessing = int(model["preprocessing_operations"])
        operations = base_operations + preprocessing + validation_operations
        _tick_meter(meter, preprocessing, "encabulator_preprocessing")
        _tick_meter(meter, base_operations, "encabulator_exact_and_replay")
        _tick_meter(meter, validation_operations, "full_transcript_validation")
        certificate = (_bridge_certificate(
            challenge, candidate, method=raw["method"], encabulator_math_used=True,
            source_sha256=adapter.source_sha256, payload=payload)
            if payload is not None else None)
        return {"status": "recovered" if candidate is not None else raw["status"],
                "candidate": candidate, "certificate": certificate,
                "encabulator_math_used": True,
                "method": raw["method"],
                "metrics": {**raw.get("metrics", {}), "operations": operations,
                            "preprocessing_operations": preprocessing,
                            "validation_operations": validation_operations}}

    candidates = _nonlinear_candidates(challenge)
    raw = adapter.bounded_enumeration(
        candidates, lambda item: ciphers.public_key_matches(public, item),
        public_problem=challenge)
    candidate = raw.get("solution")
    trials = int(raw["metrics"]["candidate_tests"])
    transcript_operations = trials * len(public.get("pairs", []))
    operations = trials + transcript_operations
    _tick_meter(meter, trials, "bounded_candidate_enumeration")
    _tick_meter(meter, transcript_operations, "full_transcript_validation")
    payload = {"kind": "enumeration", "enumeration_certificate": raw["certificate"],
               "equivalent_solutions": raw["equivalent_solutions"]}
    certificate = _bridge_certificate(
        challenge, candidate, method=raw["method"], encabulator_math_used=False,
        source_sha256=adapter.source_sha256, payload=payload)
    return {"status": raw["status"], "candidate": candidate,
            "certificate": certificate, "encabulator_math_used": False,
            "method": raw["method"],
            "metrics": {**raw["metrics"], "operations": operations,
                        "transcript_operations": transcript_operations}}


def solve_encabulator(public: dict[str, Any], meter: Any = None, **_ignored: Any) -> dict[str, Any]:
    """Alias preferred by the blinded benchmark runner."""
    return recover_encabulator(public, meter=meter)


def verify_encabulator_certificate(public: dict[str, Any], candidate: Any,
                                   certificate: dict[str, Any], meter: Any = None,
                                   **_ignored: Any) -> dict[str, Any]:
    """Re-derive the public reduction and independently replay its evidence."""

    if (type(public) is not dict or type(certificate) is not dict
            or set(certificate) != {"format", "family", "public_sha256",
                                    "candidate_sha256", "method",
                                    "encabulator_math_used", "source_sha256", "payload"}
            or certificate["format"] != BRIDGE_FORMAT
            or certificate["family"] != str(public.get("family"))
            or certificate["public_sha256"] != _digest(public)
            or certificate["candidate_sha256"] != _candidate_digest(candidate)):
        raise CertificateError("foreign or malformed key-recovery certificate")
    family, normalised = _normalise_family(public)
    ciphers = _cipher_module()
    payload = certificate["payload"]
    if type(payload) is not dict or type(payload.get("kind")) is not str:
        raise CertificateError("malformed bridge payload")
    operations = 0

    if family in ("hill", "vigenere", "substitution"):
        if certificate["encabulator_math_used"] is not True:
            raise CertificateError("linear recovery falsely denies Encabulator use")
        model = _linear_model(public)
        expected_method = ("encabulator-modular-lift" if model["kind"] == "modular"
                           else "encabulator-exact-linear")
        if certificate["method"] != expected_method:
            raise CertificateError("linear certificate names the wrong recovery method")
        if payload["kind"] == "modular" and model["kind"] == "modular":
            if set(payload) != {"kind", "wraps", "linear_certificate"}:
                raise CertificateError("malformed modular certificate payload")
            wraps = payload["wraps"]
            if type(wraps) is not list or len(wraps) != len(model["rhs"]):
                raise CertificateError("modular lift has the wrong number of wraps")
            lifted = [value + model["modulus"] * wrap
                      for value, wrap in zip(model["rhs"], wraps, strict=True)]
            derived = _problem(model["rows"], lifted)["public"]
        elif payload["kind"] == "exact" and model["kind"] == "exact":
            if set(payload) != {"kind", "linear_certificate"}:
                raise CertificateError("malformed exact certificate payload")
            derived = _problem(model["rows"], model["rhs"])["public"]
        else:
            raise CertificateError("certificate reduction kind differs from the public family")
        if (payload["linear_certificate"].get("source_sha256")
                != certificate["source_sha256"]):
            raise CertificateError("wrapper and linear evidence name different constructor sources")
        replay = replay_linear_certificate(derived, payload["linear_certificate"])
        if replay["status"] != "recovered":
            raise CertificateError("linear certificate does not recover a unique key")
        solution = payload["linear_certificate"]["certificate"]["solution"]
        exact = [_fraction(value) for value in solution]
        if any(value.denominator != 1 for value in exact):
            raise CertificateError("recovered key coordinate is non-integral")
        reconstructed = model["to_candidate"]([value.numerator for value in exact])
        if _digest(reconstructed) != _candidate_digest(candidate):
            raise CertificateError("candidate differs from the certified linear solution")
        operations = replay["operations"] + int(model["preprocessing_operations"])
        _tick_meter(meter, replay["operations"], "certificate_linear_replay")
        _tick_meter(meter, int(model["preprocessing_operations"]),
                    "certificate_preprocessing_replay")
    else:
        if (certificate["encabulator_math_used"] is not False
                or certificate["method"] != "bounded-enumeration (nonlinear fallback)"
                or payload["kind"] != "enumeration"):
            raise CertificateError("nonlinear enumeration is misattributed to Encabulator math")
        if set(payload) != {"kind", "enumeration_certificate", "equivalent_solutions"}:
            raise CertificateError("malformed enumeration certificate payload")
        adapter = EncabulatorAdapter()
        rerun = adapter.bounded_enumeration(
            _nonlinear_candidates(public),
            lambda item: ciphers.public_key_matches(normalised, item),
            public_problem=public)
        if (_wire(rerun["certificate"]) != _wire(payload["enumeration_certificate"])
                or _wire(rerun["equivalent_solutions"]) != _wire(payload["equivalent_solutions"])):
            raise CertificateError("enumeration replay differs from the frozen certificate")
        replay_enumeration_certificate(
            public, {"certificate": payload["enumeration_certificate"],
                     "equivalent_solutions": payload["equivalent_solutions"]},
            lambda item: ciphers.public_key_matches(normalised, item))
        trials = int(rerun["metrics"]["candidate_tests"])
        operations = trials * (1 + len(normalised.get("pairs", [])))
        _tick_meter(meter, trials, "certificate_candidate_replay")
        _tick_meter(meter, trials * len(normalised.get("pairs", [])),
                    "certificate_transcript_replay")

    if candidate is None or not ciphers.public_key_matches(normalised, candidate):
        raise CertificateError("certified candidate fails the complete public transcript")
    operations += len(normalised.get("pairs", []))
    _tick_meter(meter, len(normalised.get("pairs", [])), "certificate_final_validation")
    return {"valid": True, "operations": operations,
            "encabulator_math_used": certificate["encabulator_math_used"]}


def verify_certificate(public: dict[str, Any], candidate: Any,
                       certificate: dict[str, Any], meter: Any = None,
                       **kwargs: Any) -> dict[str, Any]:
    """Compatibility alias for the benchmark harness."""
    return verify_encabulator_certificate(public, candidate, certificate,
                                          meter=meter, **kwargs)


__all__ = [
    "AdapterUnavailable", "CertificateError", "EncabulatorAdapter",
    "load_discovery", "locate_repository", "replay_enumeration_certificate",
    "replay_linear_certificate", "recover_encabulator", "solve_encabulator",
    "verify_certificate", "verify_encabulator_certificate",
]
