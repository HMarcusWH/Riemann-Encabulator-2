"""Blinded educational key-recovery benchmark orchestration.

The scored protocol is intentionally split into four phases:

1. generate public challenges and salted answer commitments;
2. pre-admit each public challenge by exhaustive recovery in a fresh process;
3. run each solver in a fresh process that receives only the public challenge,
   then freeze the exact output bytes and their SHA-256 digest;
4. only after *all* outputs exist, reveal answers and score exact/equivalent keys.

The admission process and generators deliberately share the educational cipher
primitives in key_recovery.ciphers; process separation prevents accidental
secret transfer but is not an independent reimplementation or an OS sandbox.

Modern known-answer tests are invoked separately and never contribute to a
key-recovery score.  All supported challenge families are deliberately weak,
bounded, synthetic teaching systems.  This module has no network operations.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import csv
import hashlib
import importlib
import inspect
import io
import json
from math import factorial, isqrt
import os
from pathlib import Path
import platform
import random
import secrets
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from typing import Any, Callable, Iterable, Mapping, MutableMapping, Sequence


FORMAT = "riemann-encabulator-key-recovery/1"
RESULT_FORMAT = "riemann-encabulator-key-recovery-result/1"
LEDGER_FORMAT = "riemann-encabulator-key-recovery-ledger/1"
COMMITMENT_DOMAIN = b"riemann-encabulator-key-recovery-answer-v1\x00"
ALLOWED_FAMILIES = ("hill", "vigenere", "substitution", "sdes", "toy_rsa", "toy_spn")
ALLOWED_CONTROLS = ("structured", "random")
ALLOWED_SOLVERS = ("exhaustive", "conventional", "encabulator")
DEFAULT_DIFFICULTIES = ("easy", "medium", "hard")
DEFAULT_TIMEOUT_SECONDS = 180


class ProtocolError(RuntimeError):
    """The experiment or one of its artifacts violates the protocol."""


def canonical(value: Any) -> bytes:
    """Return the unique ASCII JSON representation used by every digest."""
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError) as error:
        raise ProtocolError(f"non-canonical JSON value: {error}") from error


def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(value: Any) -> str:
    return digest_bytes(canonical(value))


def read_json(path: Path) -> Any:
    with path.open("rb") as stream:
        raw = stream.read()
    try:
        value = json.loads(raw)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ProtocolError(f"invalid JSON in {path}: {error}") from error
    if canonical(value) != raw.rstrip(b"\r\n"):
        raise ProtocolError(f"non-canonical JSON in {path}")
    return value


def write_new_json(path: Path, value: Any) -> bytes:
    """Create, never replace, one canonical JSON artifact."""
    raw = canonical(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
        stream.write(b"\n")
    return raw


def _json_equal(left: Any, right: Any) -> bool:
    return canonical(left) == canonical(right)


def _secret_payload(answer: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in answer.items() if key != "commitment_salt_hex"}


def answer_commitment(answer: Mapping[str, Any]) -> str:
    try:
        salt = bytes.fromhex(str(answer["commitment_salt_hex"]))
    except (KeyError, ValueError) as error:
        raise ProtocolError("answer lacks a hexadecimal commitment salt") from error
    if len(salt) != 32:
        raise ProtocolError("answer commitment salt must be 32 bytes")
    return digest_bytes(COMMITMENT_DOMAIN + salt + canonical(_secret_payload(answer)))


def _derive_seed(study_seed: str, *parts: object) -> str:
    material = canonical([study_seed, *parts])
    return hashlib.sha256(b"key-recovery-generator-v1\x00" + material).hexdigest()


def _derive_salt(study_seed: str, challenge_id: str) -> bytes:
    # The study seed is withheld from solver workers and disclosed with answers.
    return hashlib.sha256(
        b"key-recovery-commitment-salt-v1\x00" + canonical([study_seed, challenge_id])
    ).digest()


@dataclass
class OperationMeter:
    """Portable logical-operation counter shared by educational solvers."""

    total: int = 0
    categories: Counter[str] = field(default_factory=Counter)

    def tick(self, count: int = 1, category: str = "mathematical") -> None:
        if type(count) is not int or count < 0:
            raise ProtocolError("operation increments must be non-negative integers")
        if type(category) is not str or not category:
            raise ProtocolError("operation category must be a non-empty string")
        self.total += count
        self.categories[category] += count

    def snapshot(self) -> dict[str, Any]:
        return {"operations": self.total, "operation_categories": dict(sorted(self.categories.items()))}


@dataclass
class AuditLedger:
    entries: list[dict[str, Any]] = field(default_factory=list)

    def add(self, phase: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        previous = self.entries[-1]["event_sha256"] if self.entries else "0" * 64
        body = {
            "format": LEDGER_FORMAT,
            "sequence": len(self.entries),
            "phase": phase,
            "previous_event_sha256": previous,
            "payload": dict(payload),
        }
        entry = {**body, "event_sha256": digest(body)}
        self.entries.append(entry)
        return entry

    def verify(self) -> None:
        previous = "0" * 64
        for sequence, entry in enumerate(self.entries):
            if entry.get("sequence") != sequence or entry.get("previous_event_sha256") != previous:
                raise ProtocolError(f"broken ledger chain at event {sequence}")
            body = {key: value for key, value in entry.items() if key != "event_sha256"}
            if entry.get("event_sha256") != digest(body):
                raise ProtocolError(f"altered ledger event {sequence}")
            previous = entry["event_sha256"]


def verify_ledger(entries: Sequence[Mapping[str, Any]]) -> None:
    AuditLedger([dict(entry) for entry in entries]).verify()


def _function(module: Any, names: Sequence[str]) -> Callable[..., Any]:
    for name in names:
        value = getattr(module, name, None)
        if callable(value):
            return value
    raise ProtocolError(f"{module.__name__} exposes none of {', '.join(names)}")


def _call_flexible(function: Callable[..., Any], positional: Sequence[Any], named: Mapping[str, Any]) -> Any:
    """Call a repository adapter without hiding a genuine TypeError from its body."""
    signature = inspect.signature(function)
    parameters = signature.parameters
    accepts_kwargs = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in parameters.values())
    selected = {key: value for key, value in named.items() if accepts_kwargs or key in parameters}
    # Do not pass a parameter twice when the compatibility map contains an
    # alias that is already occupied positionally.
    positional_parameters = [
        parameter.name
        for parameter in parameters.values()
        if parameter.kind in (inspect.Parameter.POSITIONAL_ONLY,
                              inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]
    for name in positional_parameters[:len(positional)]:
        selected.pop(name, None)
    try:
        signature.bind(*positional, **selected)
    except TypeError:
        # Some small educational helpers use keyword-only challenge/public names.
        if positional:
            aliases = ("challenge", "public", "problem", "case")
            for alias in aliases:
                if alias in parameters and alias not in selected:
                    trial = {**selected, alias: positional[0]}
                    try:
                        signature.bind(**trial)
                    except TypeError:
                        continue
                    return function(**trial)
        raise
    return function(*positional, **selected)


def _load_ciphers() -> Any:
    return importlib.import_module("key_recovery.ciphers")


def _load_solver_module(solver: str) -> Any:
    if solver == "encabulator":
        return importlib.import_module("key_recovery.encabulator")
    return _load_ciphers()


def _generate_case(request: Mapping[str, Any]) -> dict[str, Any]:
    module = _load_ciphers()
    function = _function(module, ("generate_challenge", "generate_case", "make_challenge"))
    named = {
        "family": request["family"],
        "difficulty": request["difficulty"],
        "control": request["control"],
        "seed": request["generator_seed"],
    }
    generated = _call_flexible(function, (), named)
    if isinstance(generated, tuple) and len(generated) == 2:
        public, secret = generated
    elif isinstance(generated, Mapping) and "public" in generated and "secret" in generated:
        public, secret = generated["public"], generated["secret"]
    else:
        raise ProtocolError("challenge generator must return (public, secret) or an envelope")
    if not isinstance(public, Mapping) or not isinstance(secret, Mapping):
        raise ProtocolError("challenge public and secret values must be objects")
    return {"public": dict(public), "secret": dict(secret)}


def _admit_case(request: Mapping[str, Any]) -> dict[str, Any]:
    """Enumerate the declared keyspace in a fresh process before admission."""

    challenge = request.get("challenge")
    if not isinstance(challenge, Mapping):
        raise ProtocolError("admission challenge must be an object")
    module = _load_ciphers()
    function = _function(module, ("recover_exhaustive", "solve_exhaustive"))
    result = _call_flexible(
        function,
        (challenge,),
        {"challenge": challenge, "public": challenge},
    )
    if not isinstance(result, Mapping):
        raise ProtocolError("admission enumerator returned a non-object")
    certificate = result.get("certificate")
    equivalent_count = (
        certificate.get("equivalent_candidates")
        if isinstance(certificate, Mapping)
        else None
    )
    metrics = result.get("metrics")
    candidate_trials = (
        metrics.get("candidate_trials") if isinstance(metrics, Mapping) else None
    )
    return {
        "status": result.get("status"),
        "candidate": result.get("candidate"),
        "equivalent_candidates": equivalent_count,
        "candidate_trials": candidate_trials,
    }


def _solver_function(module: Any, solver: str) -> Callable[..., Any]:
    if solver == "encabulator":
        names = ("solve_encabulator", "recover_encabulator", "solve", "recover")
    else:
        names = (
            f"solve_{solver}",
            f"recover_{solver}",
            f"{solver}_recover",
            f"{solver}_solve",
        )
    return _function(module, names)


def _normalise_solution(raw: Any, solver: str, meter: OperationMeter) -> dict[str, Any]:
    if isinstance(raw, Mapping):
        result = dict(raw)
    elif raw is None:
        result = {"status": "open", "candidate": None}
    else:
        result = {"status": "candidate", "candidate": raw}
    if "key" in result and "candidate" not in result:
        result["candidate"] = result.pop("key")
    if "candidate_key" in result and "candidate" not in result:
        result["candidate"] = result.pop("candidate_key")
    result.setdefault("candidate", None)
    result.setdefault("status", "candidate" if result["candidate"] is not None else "open")
    result.setdefault("solver", solver)
    metrics = dict(result.get("metrics") or {})
    meter_data = meter.snapshot()
    # Normalise the adapter's historical name at the process boundary so every
    # artifact and workflow gate reads one canonical candidate count.
    candidate_trials = metrics.get("candidate_trials")
    if candidate_trials is None:
        candidate_trials = metrics.get("candidate_tests")
    if candidate_trials is not None:
        if type(candidate_trials) is not int or candidate_trials < 0:
            raise ProtocolError("solver returned an invalid candidate count")
        metrics["candidate_trials"] = candidate_trials
    # An explicit solver count wins only when it is a valid, non-negative integer.
    operations = metrics.get("operations", metrics.get("total_operations", meter_data["operations"]))
    if type(operations) is not int or operations < 0:
        raise ProtocolError("solver returned an invalid operation count")
    metrics["operations"] = operations
    categories = metrics.get("operation_categories", meter_data["operation_categories"])
    if not isinstance(categories, Mapping):
        raise ProtocolError("operation categories must be an object")
    metrics["operation_categories"] = dict(categories)
    result["metrics"] = metrics
    canonical(result)
    return result


def _solve_case(request: Mapping[str, Any]) -> dict[str, Any]:
    solver = str(request["solver"])
    challenge = request["challenge"]
    if solver not in ALLOWED_SOLVERS:
        raise ProtocolError(f"unsupported solver {solver}")
    if not isinstance(challenge, Mapping):
        raise ProtocolError("solver challenge must be an object")
    module = _load_solver_module(solver)
    function = _solver_function(module, solver)
    meter = OperationMeter()
    tracemalloc.start()
    wall_start, cpu_start = time.perf_counter_ns(), time.process_time_ns()
    preprocess_ns = 0
    prepared = challenge
    prepare = getattr(module, f"prepare_{solver}", None)
    if solver == "encabulator" and prepare is None:
        prepare = getattr(module, "prepare", None)
    if callable(prepare):
        before = time.perf_counter_ns()
        prepared = _call_flexible(
            prepare,
            (challenge,),
            {"meter": meter, "operation_meter": meter},
        )
        preprocess_ns = time.perf_counter_ns() - before
    solve_start = time.perf_counter_ns()
    raw = _call_flexible(
        function,
        (prepared,),
        {
            "challenge": challenge,
            "public": challenge,
            "meter": meter,
            "operation_meter": meter,
        },
    )
    solve_ns = time.perf_counter_ns() - solve_start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    result = _normalise_solution(raw, solver, meter)
    metrics = result["metrics"]
    metrics.update(
        wall_ns=time.perf_counter_ns() - wall_start,
        cpu_ns=time.process_time_ns() - cpu_start,
        preprocess_wall_ns=preprocess_ns,
        solve_wall_ns=solve_ns,
        peak_tracemalloc_bytes=peak,
    )
    return result


def _sanitised_environment(package_root: Path) -> dict[str, str]:
    allowed = (
        "PATH",
        "PATHEXT",
        "SYSTEMROOT",
        "WINDIR",
        "COMSPEC",
        "TEMP",
        "TMP",
        "TMPDIR",
        "LANG",
        "LC_ALL",
    )
    env = {key: os.environ[key] for key in allowed if key in os.environ}
    env.update(
        PYTHONPATH=str(package_root),
        PYTHONHASHSEED="0",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONIOENCODING="utf-8",
    )
    return env


def _invoke_worker(action: str, request: Mapping[str, Any], timeout: int) -> dict[str, Any]:
    package_root = Path(__file__).resolve().parents[1]
    # The explicit bootstrap also works with the Windows embeddable runtime,
    # whose ``._pth`` file intentionally ignores PYTHONPATH and the CWD.
    bootstrap = (
        "import runpy,sys;"
        "sys.path.insert(0,sys.argv.pop(1));"
        "runpy.run_module('key_recovery',run_name='__main__')"
    )
    with tempfile.TemporaryDirectory(prefix="encabulator-key-recovery-worker-") as temp:
        process = subprocess.run(
            [sys.executable, "-B", "-c", bootstrap, str(package_root), f"_worker_{action}"],
            input=canonical(request),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=temp,
            env=_sanitised_environment(package_root),
            timeout=timeout,
        )
    if process.returncode != 0:
        message = process.stderr.decode("utf-8", "replace").strip()
        raise ProtocolError(f"{action} worker exited {process.returncode}: {message}")
    try:
        result = json.loads(process.stdout)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ProtocolError(f"{action} worker returned invalid JSON") from error
    if canonical(result) != process.stdout.rstrip(b"\r\n"):
        raise ProtocolError(f"{action} worker returned non-canonical JSON")
    return result


def _worker_main(action: str) -> int:
    try:
        request = json.loads(sys.stdin.buffer.read())
        if not isinstance(request, Mapping):
            raise ProtocolError("worker request must be an object")
        if action == "generate":
            result = _generate_case(request)
        elif action == "admit":
            result = _admit_case(request)
        elif action == "solve":
            result = _solve_case(request)
        else:
            raise ProtocolError(f"unsupported worker action {action}")
    except Exception as error:  # boundary: convert worker exceptions into typed failure
        sys.stderr.write(f"{type(error).__name__}: {error}\n")
        return 2
    sys.stdout.buffer.write(canonical(result))
    sys.stdout.buffer.write(b"\n")
    return 0


def _challenge_id(family: str, difficulty: str, control: str, repetition: int) -> str:
    return f"{family}-{difficulty}-{control}-{repetition:03d}"


def _validate_generated(
    request: Mapping[str, Any], generated: Mapping[str, Any], study_seed: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    public = dict(generated.get("public") or {})
    secret = dict(generated.get("secret") or {})
    challenge_id = str(request["challenge_id"])
    for reserved in ("secret_key", "key", "answer", "equivalent_keys"):
        if reserved in public:
            raise ProtocolError(f"public challenge leaks reserved answer field {reserved}")
    metadata_names = {"ambiguous", "equivalent_keys", "equivalence_rule"}
    metadata = {name: secret[name] for name in metadata_names if name in secret}
    if "secret_key" in secret:
        key = secret["secret_key"]
    elif "answer" in secret:
        key = secret["answer"]
    else:
        # The cipher suite represents candidates as objects.  Preserve that
        # exact shape: {key: ...} for five families and {p,q,d} for toy RSA.
        key = {name: value for name, value in secret.items() if name not in metadata_names}
    secret = metadata
    if key is None or (isinstance(key, Mapping) and not key):
        raise ProtocolError("generator did not return a secret key")
    secret["secret_key"] = key
    equivalents = secret.get("equivalent_keys", [])
    if not isinstance(equivalents, list):
        raise ProtocolError("equivalent_keys must be an explicit list")
    secret["equivalent_keys"] = equivalents
    secret.setdefault("ambiguous", bool(equivalents))
    public.update(
        format=FORMAT,
        challenge_id=challenge_id,
        family=request["family"],
        difficulty=request["difficulty"],
        control=request["control"],
    )
    if "keyspace_size" not in public:
        family = public["family"]
        if family == "hill":
            module = _load_ciphers()
            public["keyspace_size"] = sum(
                1 for _ in module.iter_hill_keys(public["coefficient_values"])
            )
        elif family == "vigenere":
            public["keyspace_size"] = public["alphabet_size"] ** public["key_length"]
        elif family == "substitution":
            public["keyspace_size"] = factorial(len(public["alphabet"]))
        elif family in ("sdes", "toy_spn"):
            public["keyspace_size"] = 1 << public["key_bits"]
        elif family == "toy_rsa":
            public["keyspace_size"] = max(
                0, min(isqrt(public["n"]), public["factor_bound"]) - 1
            )
    # Bind the answer to the public content before adding its commitment.
    public_without_commitment = dict(public)
    public_sha = digest(public_without_commitment)
    answer = {
        **secret,
        "format": FORMAT,
        "challenge_id": challenge_id,
        "public_sha256": public_sha,
        "generator_seed": request["generator_seed"],
        "commitment_salt_hex": _derive_salt(study_seed, challenge_id).hex(),
    }
    public["answer_commitment_sha256"] = answer_commitment(answer)
    answer["committed_public_sha256"] = digest(public)
    # committed_public_sha256 is deliberately outside the commitment payload;
    # remove/recompute the commitment after adding it to keep the rule simple.
    answer_without = dict(answer)
    answer_without.pop("committed_public_sha256")
    public["answer_commitment_sha256"] = answer_commitment(answer_without)
    answer = answer_without
    canonical(public)
    canonical(answer)
    return public, answer


def _validate_admission(
    public: Mapping[str, Any],
    answer: Mapping[str, Any],
    admission: Mapping[str, Any],
) -> dict[str, Any]:
    """Require separate-process exhaustive admission before solver scoring."""

    if not isinstance(admission, Mapping):
        raise ProtocolError("admission worker returned a non-object")
    expected = [answer["secret_key"], *answer.get("equivalent_keys", [])]
    distinct_expected = {canonical(candidate) for candidate in expected}
    if len(distinct_expected) == 1:
        if (
            admission.get("status") != "recovered"
            or not _json_equal(admission.get("candidate"), answer["secret_key"])
            or admission.get("equivalent_candidates") != 1
        ):
            raise ProtocolError("exhaustive admission did not prove a unique planted key")
        disposition = "admitted_unique"
    else:
        if (
            admission.get("status") != "ambiguous"
            or admission.get("candidate") is not None
            or admission.get("equivalent_candidates") != len(distinct_expected)
        ):
            raise ProtocolError(
                "exhaustive admission did not prove the declared equivalence class"
            )
        disposition = "admitted_equivalent"
    trials = admission.get("candidate_trials")
    if type(trials) is not int or trials < 1:
        raise ProtocolError("admission did not account for its bounded search")
    return {
        "status": disposition,
        "candidate_trials": trials,
        "equivalent_candidates": len(distinct_expected),
    }


def _verify_answer(public: Mapping[str, Any], answer: Mapping[str, Any]) -> None:
    if public.get("challenge_id") != answer.get("challenge_id"):
        raise ProtocolError("answer challenge identifier mismatch")
    base = {key: value for key, value in public.items() if key != "answer_commitment_sha256"}
    if answer.get("public_sha256") != digest(base):
        raise ProtocolError("answer is bound to a different public challenge")
    if public.get("answer_commitment_sha256") != answer_commitment(answer):
        raise ProtocolError("answer commitment mismatch")


def _freeze_name(challenge_id: str, solver: str) -> str:
    return f"{challenge_id}--{solver}.json"


def freeze_solution(directory: Path, public: Mapping[str, Any], solver: str, solution: Any) -> dict[str, Any]:
    normalised = dict(solution) if isinstance(solution, Mapping) else {"candidate": solution}
    normalised.setdefault("format", RESULT_FORMAT)
    normalised.setdefault("challenge_id", public["challenge_id"])
    normalised.setdefault("solver", solver)
    if normalised["challenge_id"] != public["challenge_id"] or normalised["solver"] != solver:
        raise ProtocolError("solver output identifies a different run")
    path = directory / "frozen" / _freeze_name(str(public["challenge_id"]), solver)
    raw = write_new_json(path, normalised)
    return {
        "path": path,
        "output": normalised,
        "freeze_sha256": digest_bytes(raw),
        "output_bytes": len(raw),
    }


def _certificate_verification(
    public: Mapping[str, Any], solver: str, output: Mapping[str, Any]
) -> tuple[bool | None, int, int, int, str | None, int]:
    """Replay one certificate and meter verifier wall, CPU, memory and operations."""

    if "certificate" not in output or output["certificate"] is None:
        return None, 0, 0, 0, None, 0
    module = _load_solver_module(solver)
    names = (f"verify_{solver}_certificate", "verify_certificate")
    try:
        function = _function(module, names)
    except ProtocolError as error:
        return False, 0, 0, 0, str(error), 0

    meter = OperationMeter()
    wall_start, cpu_start = time.perf_counter_ns(), time.process_time_ns()
    tracemalloc.start()
    valid = False
    error_text: str | None = None
    checked_operations = 0
    try:
        checked = _call_flexible(
            function,
            (public, output.get("candidate"), output["certificate"]),
            {
                "challenge": public,
                "public": public,
                "candidate": output.get("candidate"),
                "key": output.get("candidate"),
                "certificate": output["certificate"],
                "meter": meter,
                "operation_meter": meter,
                "solver": solver,
            },
        )
        valid = bool(checked.get("valid")) if isinstance(checked, Mapping) else bool(checked)
        checked_operations = (
            checked.get("operations", meter.total)
            if isinstance(checked, Mapping)
            else meter.total
        )
        if type(checked_operations) is not int or checked_operations < 0:
            checked_operations = meter.total
        if not valid:
            error_text = "certificate rejected"
    except Exception as error:
        valid = False
        error_text = f"{type(error).__name__}: {error}"
        checked_operations = meter.total
    finally:
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    return (
        valid,
        time.perf_counter_ns() - wall_start,
        time.process_time_ns() - cpu_start,
        peak,
        error_text,
        checked_operations,
    )

def _candidate_observes_public(public: Mapping[str, Any], candidate: Any) -> bool | None:
    if candidate is None:
        return False
    module = _load_ciphers()
    try:
        function = _function(module, ("verify_key", "verify_candidate", "candidate_matches"))
    except ProtocolError:
        return None
    try:
        checked = _call_flexible(
            function,
            (public, candidate),
            {"challenge": public, "public": public, "candidate": candidate, "key": candidate},
        )
        return bool(checked.get("valid")) if isinstance(checked, Mapping) else bool(checked)
    except Exception:
        return False


def score_frozen(
    public: Mapping[str, Any], answer: Mapping[str, Any], solver: str, frozen: Mapping[str, Any]
) -> dict[str, Any]:
    _verify_answer(public, answer)
    output = dict(frozen["output"])
    candidate = output.get("candidate")
    equivalents = answer.get("equivalent_keys", [])
    ambiguous = bool(answer.get("ambiguous", False))
    explicit_equivalence = isinstance(equivalents, list) and bool(equivalents)
    valid_challenge = not ambiguous or explicit_equivalence
    exact = candidate is not None and _json_equal(candidate, answer["secret_key"])
    equivalent = candidate is not None and any(_json_equal(candidate, item) for item in equivalents)
    observes = _candidate_observes_public(public, candidate)
    recovery = valid_challenge and (exact or equivalent) and observes is not False
    if not valid_challenge:
        classification = "invalid_ambiguous_challenge"
    elif exact and observes is not False:
        classification = "exact"
    elif equivalent and observes is not False:
        classification = "equivalent"
    elif candidate is None:
        classification = "open"
    else:
        classification = "incorrect"
    (
        certificate_valid,
        certificate_verify_ns,
        certificate_verify_cpu_ns,
        certificate_verify_peak_bytes,
        certificate_error,
        certificate_verify_operations,
    ) = _certificate_verification(public, solver, output)
    metrics = dict(output.get("metrics") or {})
    incomplete = output.get("status") in {"error", "timeout", "resource_limit"}

    constructor_operations = metrics.get("operations")
    if type(constructor_operations) is not int or constructor_operations < 0:
        constructor_operations = None if incomplete else 0
    metrics["operations"] = constructor_operations
    metrics.setdefault("preprocess_operations", None if incomplete else 0)
    # Total worker wall includes certificate construction.  Keep the separate
    # phase null unless the solver actually instrumented it.
    metrics.setdefault("certificate_generation_ns", None)
    metrics["certificate_generation_included_in_solver_wall"] = True
    metrics["certificate_verify_operations"] = certificate_verify_operations
    metrics["full_operations"] = (
        None
        if constructor_operations is None
        else constructor_operations + certificate_verify_operations
    )

    solver_wall_ns = metrics.get("wall_ns")
    if type(solver_wall_ns) is not int or solver_wall_ns < 0:
        solver_wall_ns = None if incomplete else 0
    metrics["wall_ns"] = solver_wall_ns
    metrics["full_wall_ns"] = (
        None if solver_wall_ns is None else solver_wall_ns + certificate_verify_ns
    )

    solver_cpu_ns = metrics.get("cpu_ns")
    if type(solver_cpu_ns) is not int or solver_cpu_ns < 0:
        solver_cpu_ns = None
    metrics["cpu_ns"] = solver_cpu_ns
    metrics["certificate_verify_cpu_ns"] = certificate_verify_cpu_ns
    metrics["full_cpu_ns"] = (
        None if solver_cpu_ns is None else solver_cpu_ns + certificate_verify_cpu_ns
    )

    solver_peak_bytes = metrics.get("peak_tracemalloc_bytes")
    if type(solver_peak_bytes) is not int or solver_peak_bytes < 0:
        solver_peak_bytes = None
    metrics["peak_tracemalloc_bytes"] = solver_peak_bytes
    metrics["certificate_verify_peak_tracemalloc_bytes"] = certificate_verify_peak_bytes
    metrics["full_peak_tracemalloc_bytes"] = (
        None
        if solver_peak_bytes is None
        else max(solver_peak_bytes, certificate_verify_peak_bytes)
    )
    return {
        "format": RESULT_FORMAT,
        "challenge_id": public["challenge_id"],
        "family": public["family"],
        "difficulty": public["difficulty"],
        "control": public["control"],
        "solver": solver,
        "status": output.get("status", "candidate" if candidate is not None else "open"),
        "method": output.get("method"),
        "encabulator_math_used": output.get("encabulator_math_used"),
        "classification": classification,
        "exact_success": exact and observes is not False,
        "equivalent_success": equivalent and observes is not False,
        "recovery_success": recovery,
        "valid_challenge": valid_challenge,
        "ambiguous": ambiguous,
        "candidate_observes_public": observes,
        "candidate": candidate,
        "keyspace_size": public.get("keyspace_size"),
        "certificate_present": output.get("certificate") is not None,
        "certificate_valid": certificate_valid,
        "certificate_error": certificate_error,
        "certificate_verify_ns": certificate_verify_ns,
        "certificate_verify_cpu_ns": certificate_verify_cpu_ns,
        "certificate_verify_peak_tracemalloc_bytes": certificate_verify_peak_bytes,
        "freeze_sha256": frozen["freeze_sha256"],
        "output_bytes": frozen["output_bytes"],
        "public_sha256": digest(public),
        "answer_commitment_sha256": public["answer_commitment_sha256"],
        "metrics": metrics,
        "solver_error": output.get("error"),
    }


def _solver_failure(
    public: Mapping[str, Any],
    solver: str,
    error: Exception,
    *,
    elapsed_wall_ns: int | None = None,
) -> dict[str, Any]:
    observed_wall = (
        elapsed_wall_ns
        if type(elapsed_wall_ns) is int and elapsed_wall_ns >= 0
        else None
    )
    return {
        "format": RESULT_FORMAT,
        "challenge_id": public["challenge_id"],
        "solver": solver,
        "status": "timeout" if isinstance(error, subprocess.TimeoutExpired) else "error",
        "candidate": None,
        "certificate": None,
        "error": f"{type(error).__name__}: {error}",
        "metrics": {
            # A failed worker may have performed work before it stopped.  Zero
            # would be a fabricated measurement; preserve unavailable values.
            "operations": None,
            "operation_categories": None,
            "wall_ns": observed_wall,
            "cpu_ns": None,
            "preprocess_wall_ns": None,
            "solve_wall_ns": None,
            "peak_tracemalloc_bytes": None,
        },
    }


def _flatten_result(result: Mapping[str, Any]) -> dict[str, Any]:
    metrics = dict(result.get("metrics") or {})
    return {
        "challenge_id": result["challenge_id"],
        "family": result["family"],
        "difficulty": result["difficulty"],
        "control": result["control"],
        "solver": result["solver"],
        "status": result["status"],
        "method": result.get("method") or "",
        "encabulator_math_used": "" if result.get("encabulator_math_used") is None else int(bool(result["encabulator_math_used"])),
        "classification": result["classification"],
        "exact_success": int(bool(result["exact_success"])),
        "exact_recovery": int(bool(result["exact_success"])),
        "equivalent_success": int(bool(result["equivalent_success"])),
        "recovery_success": int(bool(result["recovery_success"])),
        "valid_challenge": int(bool(result["valid_challenge"])),
        "ambiguous": int(bool(result["ambiguous"])),
        "candidate_observes_public": "" if result["candidate_observes_public"] is None else int(bool(result["candidate_observes_public"])),
        "keyspace_size": "" if result["keyspace_size"] is None else result["keyspace_size"],
        "operations": metrics.get("full_operations", metrics.get("operations", "")),
        "solver_operations": metrics.get("operations", ""),
        "certificate_verify_operations": metrics.get("certificate_verify_operations", ""),
        "candidate_trials": metrics.get(
            "candidate_trials", metrics.get("candidate_tests", "")
        ),
        "wall_ns": metrics.get("full_wall_ns", metrics.get("wall_ns", "")),
        "solver_wall_ns": metrics.get("wall_ns", ""),
        "preprocess_wall_ns": metrics.get("preprocess_wall_ns", ""),
        "solve_wall_ns": metrics.get("solve_wall_ns", ""),
        "certificate_generation_ns": metrics.get("certificate_generation_ns", ""),
        "certificate_verify_ns": result["certificate_verify_ns"],
        "certificate_verify_cpu_ns": result.get("certificate_verify_cpu_ns", ""),
        "certificate_verify_peak_tracemalloc_bytes": result.get(
            "certificate_verify_peak_tracemalloc_bytes", ""
        ),
        "cpu_ns": metrics.get("full_cpu_ns", metrics.get("cpu_ns", "")),
        "solver_cpu_ns": metrics.get("cpu_ns", ""),
        "peak_tracemalloc_bytes": metrics.get(
            "full_peak_tracemalloc_bytes", metrics.get("peak_tracemalloc_bytes", "")
        ),
        "solver_peak_tracemalloc_bytes": metrics.get("peak_tracemalloc_bytes", ""),
        "peak_memory_bytes": metrics.get(
            "full_peak_tracemalloc_bytes", metrics.get("peak_tracemalloc_bytes", "")
        ),
        "certificate_present": int(bool(result["certificate_present"])),
        "certificate_valid": "" if result["certificate_valid"] is None else int(bool(result["certificate_valid"])),
        "certificate_correct": "" if result["certificate_valid"] is None else int(bool(result["certificate_valid"])),
        "output_bytes": result["output_bytes"],
        "freeze_sha256": result["freeze_sha256"],
        "public_sha256": result["public_sha256"],
        "answer_commitment_sha256": result["answer_commitment_sha256"],
        "candidate_json": canonical(result["candidate"]).decode("ascii"),
        "operation_categories_json": canonical(metrics.get("operation_categories", {})).decode("ascii"),
        "solver_error": result.get("solver_error") or "",
        "certificate_error": result.get("certificate_error") or "",
    }


def _results_csv_bytes(results: Sequence[Mapping[str, Any]]) -> bytes:
    """Render the canonical CSV projection shared by writing and replay."""

    rows = [_flatten_result(result) for result in results]
    fields = list(rows[0]) if rows else list(_flatten_result({
        "challenge_id": "", "family": "", "difficulty": "", "control": "", "solver": "",
        "status": "", "classification": "", "exact_success": False,
        "equivalent_success": False, "recovery_success": False, "valid_challenge": False,
        "ambiguous": False, "candidate_observes_public": None, "keyspace_size": None,
        "metrics": {}, "certificate_verify_ns": 0, "certificate_present": False,
        "certificate_valid": None, "output_bytes": 0, "freeze_sha256": "",
        "public_sha256": "", "answer_commitment_sha256": "", "candidate": None,
    }))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def _write_results_csv(path: Path, results: Sequence[Mapping[str, Any]]) -> None:
    raw = _results_csv_bytes(results)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)


def _median(values: Iterable[int | float]) -> float | None:
    cleaned = [value for value in values if isinstance(value, (int, float)) and not isinstance(value, bool)]
    return statistics.median(cleaned) if cleaned else None


def _percentile(values: Sequence[float], probability: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = probability * (len(ordered) - 1)
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def _bootstrap_median_interval(
    values: Sequence[float], iterations: int = 4000
) -> tuple[float | None, float | None]:
    """Deterministic percentile bootstrap for a predeclared paired ratio."""
    if not values:
        return None, None
    seed = int.from_bytes(hashlib.sha256(canonical(list(values))).digest()[:8], "big")
    generator = random.Random(seed)
    estimates = []
    for _ in range(iterations):
        sample = [values[generator.randrange(len(values))] for _ in values]
        estimates.append(float(statistics.median(sample)))
    return _percentile(estimates, 0.025), _percentile(estimates, 0.975)


def _paired_cost_ratios(results: Sequence[Mapping[str, Any]]) -> list[tuple[str, float]]:
    """Pair full wall cost against the fastest successful baseline per case."""
    by_challenge: MutableMapping[str, dict[str, Mapping[str, Any]]] = defaultdict(dict)
    for row in results:
        if row.get("valid_challenge"):
            by_challenge[str(row["challenge_id"])][str(row["solver"])] = row
    ratios = []
    for challenge_id, rows in sorted(by_challenge.items()):
        encabulator = rows.get("encabulator")
        baselines = [rows[name] for name in ("conventional", "exhaustive") if name in rows]
        if encabulator is None or not baselines or not encabulator.get("recovery_success"):
            continue
        encab_cost = (encabulator.get("metrics") or {}).get("full_wall_ns")
        baseline_costs = [
            (row.get("metrics") or {}).get("full_wall_ns") for row in baselines
            if row.get("recovery_success")
        ]
        baseline_costs = [value for value in baseline_costs if type(value) is int and value > 0]
        if type(encab_cost) is int and encab_cost >= 0 and baseline_costs:
            ratios.append((challenge_id, encab_cost / min(baseline_costs)))
    return ratios


def summarise(results: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    groups: MutableMapping[tuple[str, str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for row in results:
        groups[(str(row["family"]), str(row["difficulty"]), str(row["solver"]))].append(row)
    cells = []
    for (family, difficulty, solver), rows in sorted(groups.items()):
        valid = [row for row in rows if row["valid_challenge"]]
        metrics = [dict(row.get("metrics") or {}) for row in valid]
        cells.append({
            "family": family,
            "difficulty": difficulty,
            "solver": solver,
            "runs": len(rows),
            "valid_runs": len(valid),
            "exact_successes": sum(bool(row["exact_success"]) for row in valid),
            "equivalent_successes": sum(bool(row["equivalent_success"]) for row in valid),
            "recovery_successes": sum(bool(row["recovery_success"]) for row in valid),
            "exact_success_rate": (sum(bool(row["exact_success"]) for row in valid) / len(valid)) if valid else None,
            "recovery_success_rate": (sum(bool(row["recovery_success"]) for row in valid) / len(valid)) if valid else None,
            "median_wall_ns": _median(item.get("full_wall_ns", item.get("wall_ns")) for item in metrics),
            "median_cpu_ns": _median(
                item.get("full_cpu_ns", item.get("cpu_ns")) for item in metrics
            ),
            # Logical operation types are summarized within one solver only;
            # they are never added across heterogeneous solvers.
            "median_operations": _median(item.get("full_operations", item.get("operations")) for item in metrics),
            "median_peak_tracemalloc_bytes": _median(
                item.get(
                    "full_peak_tracemalloc_bytes",
                    item.get("peak_tracemalloc_bytes"),
                )
                for item in metrics
            ),
            "certificates_present": sum(bool(row["certificate_present"]) for row in valid),
            "certificates_valid": sum(row["certificate_valid"] is True for row in valid),
        })
    valid = [row for row in results if row["valid_challenge"]]
    ratios = _paired_cost_ratios(results)

    def repetition(challenge_id: str) -> int | None:
        try:
            return int(challenge_id.rsplit("-", 1)[1])
        except (ValueError, IndexError):
            return None

    # Reserve the final declared/observed repetition from the unfiltered valid
    # result set.  Choosing it from successful cost pairs can silently relabel
    # an earlier repetition when the real holdout has no successful pair.
    observed_repetitions = [
        value
        for row in valid
        if (value := repetition(str(row["challenge_id"]))) is not None
    ]
    last_repetition = max(observed_repetitions) if observed_repetitions else 0
    primary = [ratio for challenge_id, ratio in ratios
               if last_repetition == 0 or repetition(challenge_id) != last_repetition]
    held_out = [ratio for challenge_id, ratio in ratios
                if last_repetition > 0 and repetition(challenge_id) == last_repetition]
    if not primary:
        primary = [ratio for _challenge_id, ratio in ratios]
    low, high = _bootstrap_median_interval(primary)
    primary_median = _median(primary)
    held_out_median = _median(held_out)

    by_challenge: MutableMapping[str, dict[str, Mapping[str, Any]]] = defaultdict(dict)
    for row in valid:
        by_challenge[str(row["challenge_id"])][str(row["solver"])] = row
    comparison_coverage = bool(by_challenge) and all(
        "encabulator" in rows
        and any(name in rows for name in ("conventional", "exhaustive"))
        for rows in by_challenge.values()
    )
    correctness_not_worse: bool | None
    if not comparison_coverage:
        correctness_not_worse = None
    else:
        correctness_not_worse = all(
            bool(rows["encabulator"]["exact_success"])
            or not any(bool(rows.get(name, {}).get("exact_success", False))
                       for name in ("conventional", "exhaustive"))
            for rows in by_challenge.values()
        )
    encab_rows = [row for row in valid if row["solver"] == "encabulator"]
    certificates_valid: bool | None = (
        None
        if not encab_rows
        else all(
            row["certificate_present"] and row["certificate_valid"] is True
            for row in encab_rows
        )
    )
    full_cost_included = bool(valid) and all(
        type((row.get("metrics") or {}).get("full_wall_ns")) is int
        and type((row.get("metrics") or {}).get("full_cpu_ns")) is int
        and type(
            (row.get("metrics") or {}).get("full_peak_tracemalloc_bytes")
        ) is int
        and type((row.get("metrics") or {}).get("full_operations")) is int
        and type((row.get("metrics") or {}).get("preprocess_wall_ns")) is int
        and type((row.get("metrics") or {}).get("solve_wall_ns")) is int
        and type((row.get("metrics") or {}).get("certificate_generation_ns")) is int
        and (row.get("metrics") or {}).get(
            "certificate_generation_included_in_solver_wall"
        ) is True
        and type((row.get("metrics") or {}).get("certificate_verify_operations")) is int
        for row in valid
    )
    enough_primary = len(primary) >= 6
    cost_interval_below_one = bool(enough_primary and high is not None and high < 1.0)
    cost_interval_above_one = bool(enough_primary and low is not None and low > 1.0)
    # A held-out repetition in this process is not an independent clean rerun.
    held_out_same_direction = bool(
        held_out and primary_median is not None and held_out_median is not None
        and ((primary_median < 1 and held_out_median < 1)
             or (primary_median > 1 and held_out_median > 1)
             or (primary_median == 1 and held_out_median == 1))
    )
    independent_same_direction = False
    criteria = {
        "correctness_not_worse": correctness_not_worse,
        "certificates_valid": certificates_valid,
        "cost_interval_below_one": cost_interval_below_one,
        "full_cost_included": full_cost_included,
        "independent_rerun_same_direction": independent_same_direction,
        # This study does not infer a mathematical attribution merely from a
        # solver name.  A separately executed architecture ablation is required.
        "ablation_supports_mathematics": False,
        "leakage_excluded": False,
    }
    negative_results = []
    if not cost_interval_below_one:
        negative_results.append(
            "The paired full-wall-cost interval did not establish an Encabulator advantage."
        )
    if cost_interval_above_one:
        negative_results.append(
            "The Encabulator's paired full wall cost was reliably higher than the fastest successful baseline."
        )
    if certificates_valid is False:
        negative_results.append("Not every Encabulator certificate passed independent replay.")
    if not comparison_coverage:
        negative_results.append(
            "The Encabulator-to-baseline comparison is incomplete, so comparative recovery evidence is missing."
        )
    if any(row.get("encabulator_math_used") is False for row in encab_rows):
        negative_results.append(
            "At least one nonlinear family used explicitly labelled bounded enumeration, not Encabulator mathematics."
        )
    return {
        "format": FORMAT,
        "scope": "bounded deliberately weakened educational key recovery only",
        "modern_kats_are_key_recovery": False,
        "runs": len(results),
        "valid_runs": len(valid),
        "invalid_ambiguous_runs": len(results) - len(valid),
        "exact_successes": sum(bool(row["exact_success"]) for row in valid),
        "recovery_successes": sum(bool(row["recovery_success"]) for row in valid),
        "groups": cells,
        "paired_cost": {
            "metric": "worker wall time plus independent certificate-verification wall time",
            "ratio": "encabulator / fastest successful conventional-or-exhaustive baseline",
            "pairs": len(ratios),
            "primary_pairs": len(primary),
            "held_out_repetition_pairs": len(held_out),
            "primary_median_ratio": primary_median,
            "primary_bootstrap_95pct": [low, high],
            "held_out_repetition_median_ratio": held_out_median,
            "held_out_repetition_same_direction": held_out_same_direction,
            "cost_interval_above_one": cost_interval_above_one,
            "encabulator_cost_reliably_higher": cost_interval_above_one,
        },
        "decision": {"criteria": criteria},
        "negative_results": negative_results,
        "limitations": [
            "All systems and keyspaces are deliberately weakened educational constructions.",
            "Python wall times and tracemalloc peaks are host- and implementation-dependent.",
            "Logical-operation counts compare instrumented algorithms and are not aggregated across unlike solvers.",
            "A compatibility known-answer pass is never counted as hidden-key recovery.",
            "No mathematical attribution is accepted without a separately executed architecture ablation.",
            "The final repetition is a held-out split, not an independent clean rerun.",
            "Solver workers use sanitised environments and fresh directories, but no OS-level network or filesystem sandbox was enforced.",
            "Certificate construction is included in total solver wall time; its separate phase time is null unless instrumented.",
        ],
    }


def _write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        for row in rows:
            stream.write(canonical(row))
            stream.write(b"\n")


def _run_kats(directory: Path) -> dict[str, Any]:
    """Run and require all seven computation-only compatibility vectors."""

    try:
        module = importlib.import_module("key_recovery.kats")
        function = _function(
            module,
            ("compatibility_report", "run_known_answer_tests", "run_all", "run_kats"),
        )
        result = function()
    except (ImportError, ProtocolError) as error:
        raise ProtocolError(f"KAT suite could not run: {error}") from error
    if isinstance(result, list):
        rows = []
        for item in result:
            if isinstance(item, Mapping):
                rows.append(dict(item))
            elif callable(getattr(item, "as_dict", None)):
                rows.append(item.as_dict())
            else:
                raise ProtocolError("KAT result is not JSON serializable")
        result = {
            "format": "modern-cryptographic-known-answer-tests/1",
            "passed": sum(bool(item.get("passed")) for item in rows),
            "total": len(rows),
            "results": rows,
        }
    if not isinstance(result, Mapping):
        raise ProtocolError("KAT runner must return an object or list")
    payload = dict(result)
    rows = payload.get("results")
    if not isinstance(rows, list):
        raise ProtocolError("KAT report lacks result rows")
    expected = {
        "AES-128", "AES-256", "ChaCha20", "Poly1305",
        "RSA-2048", "SHA-256", "SHA3-256",
    }
    observed = {
        str(item.get("algorithm") or item.get("primitive") or item.get("name"))
        for item in rows
        if isinstance(item, Mapping)
    }
    if (
        payload.get("passed") != 7
        or payload.get("total") != 7
        or len(rows) != 7
        or any(not isinstance(item, Mapping) for item in rows)
        or observed != expected
        or any(not bool(item.get("passed")) for item in rows)
    ):
        raise ProtocolError("modern compatibility suite did not pass all seven vectors")
    payload["key_recovery_claim"] = False
    write_new_json(directory / "kat_results.json", payload)
    return payload


def _maybe_dashboard(directory: Path) -> None:
    try:
        module = importlib.import_module("key_recovery.dashboard")
        function = _function(module, ("generate_dashboard",))
        kats = directory / "kat_results.json"
        if not kats.is_file():
            raise ProtocolError("dashboard requires KAT results")
        function(
            directory / "summary.json",
            directory / "results.csv",
            kats,
            directory / "dashboard.html",
        )
    except (ImportError, ProtocolError, TypeError, ValueError) as error:
        raise ProtocolError(f"dashboard generation failed: {error}") from error
    output = directory / "dashboard.html"
    if not output.is_file() or output.stat().st_size == 0:
        raise ProtocolError("dashboard generation produced no artifact")


def _maybe_report(directory: Path) -> None:
    try:
        module = importlib.import_module("key_recovery.report")
        function = _function(module, ("generate_report",))
        kats = directory / "kat_results.json"
        if not kats.is_file():
            raise ProtocolError("report requires KAT results")
        function(
            directory / "summary.json",
            directory / "results.csv",
            kats,
            directory / "research-report.md",
        )
    except (ImportError, ProtocolError, TypeError, ValueError) as error:
        raise ProtocolError(f"report generation failed: {error}") from error
    output = directory / "research-report.md"
    if not output.is_file() or output.stat().st_size == 0:
        raise ProtocolError("report generation produced no artifact")

def run_study(
    directory: Path,
    *,
    study_seed: str | None = None,
    repetitions: int = 3,
    families: Sequence[str] = ALLOWED_FAMILIES,
    difficulties: Sequence[str] = DEFAULT_DIFFICULTIES,
    controls: Sequence[str] = ALLOWED_CONTROLS,
    solvers: Sequence[str] = ALLOWED_SOLVERS,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    run_kats: bool = True,
    invoke_worker: Callable[[str, Mapping[str, Any], int], dict[str, Any]] = _invoke_worker,
) -> dict[str, Any]:
    """Run the full generate -> freeze-all -> reveal-all protocol."""

    generated_study_seed = study_seed is None
    if generated_study_seed:
        # Created inside the parent process: it is absent from repository-visible
        # workflow inputs, argv and the sanitised solver-worker environments.
        study_seed = secrets.token_hex(32)
    elif type(study_seed) is not str or not study_seed:
        raise ProtocolError("study_seed must be a non-empty string or None")
    if directory.exists():
        if any(directory.iterdir()):
            raise ProtocolError(f"output directory is not empty: {directory}")
    else:
        directory.mkdir(parents=True)
    if type(repetitions) is not int or repetitions < 1:
        raise ProtocolError("repetitions must be a positive integer")
    for family in families:
        if family not in ALLOWED_FAMILIES:
            raise ProtocolError(f"family outside educational scope: {family}")
    for control in controls:
        if control not in ALLOWED_CONTROLS:
            raise ProtocolError(f"unsupported control: {control}")
    for solver in solvers:
        if solver not in ALLOWED_SOLVERS:
            raise ProtocolError(f"unsupported solver: {solver}")

    ledger = AuditLedger()
    public_cases: list[dict[str, Any]] = []
    answers: list[dict[str, Any]] = []
    admissions: list[dict[str, Any]] = []
    # Phase 1: the generator is a different process from every solver process.
    for family in families:
        for difficulty in difficulties:
            for control in controls:
                for repetition in range(repetitions):
                    challenge_id = _challenge_id(family, difficulty, control, repetition)
                    generator_seed = _derive_seed(study_seed, family, difficulty, control, repetition)
                    request = {
                        "challenge_id": challenge_id,
                        "family": family,
                        "difficulty": difficulty,
                        "control": control,
                        "generator_seed": generator_seed,
                    }
                    generated = invoke_worker("generate", request, timeout)
                    public, answer = _validate_generated(request, generated, study_seed)
                    admission_started = time.perf_counter_ns()
                    admission = invoke_worker(
                        "admit", {"challenge": public}, timeout
                    )
                    checked_admission = _validate_admission(
                        public, answer, admission
                    )
                    checked_admission["wall_ns"] = (
                        time.perf_counter_ns() - admission_started
                    )
                    public_cases.append(public)
                    answers.append(answer)
                    admissions.append(checked_admission)
                    ledger.add("challenge_admitted", {
                        "challenge_id": challenge_id,
                        "status": checked_admission["status"],
                        "candidate_trials": checked_admission["candidate_trials"],
                        "equivalent_candidates": checked_admission[
                            "equivalent_candidates"
                        ],
                    })
                    ledger.add("challenge_committed", {
                        "challenge_id": challenge_id,
                        "public_sha256": digest(public),
                        "answer_commitment_sha256": public["answer_commitment_sha256"],
                    })
    _write_jsonl(directory / "challenges.jsonl", public_cases)

    # Phase 2: no answer is written to disk or passed to a worker in this loop.
    frozen: dict[tuple[str, str], dict[str, Any]] = {}
    for public in public_cases:
        for solver in solvers:
            worker_started = time.perf_counter_ns()
            try:
                solution = invoke_worker("solve", {"solver": solver, "challenge": public}, timeout)
            except (ProtocolError, subprocess.SubprocessError) as error:
                solution = _solver_failure(
                    public,
                    solver,
                    error,
                    elapsed_wall_ns=time.perf_counter_ns() - worker_started,
                )
            item = freeze_solution(directory, public, solver, solution)
            frozen[(str(public["challenge_id"]), solver)] = item
            ledger.add("solver_output_frozen", {
                "challenge_id": public["challenge_id"],
                "solver": solver,
                "freeze_sha256": item["freeze_sha256"],
                "output_bytes": item["output_bytes"],
            })
    ledger.add("freeze_barrier", {"frozen_outputs": len(frozen), "answers_revealed": 0})

    # Phase 3 begins only after the explicit all-output barrier.
    _write_jsonl(directory / "answers.revealed.jsonl", answers)
    for public, answer in zip(public_cases, answers, strict=True):
        _verify_answer(public, answer)
        ledger.add("answer_revealed", {
            "challenge_id": public["challenge_id"],
            "answer_sha256": digest(answer),
            "commitment_verified": True,
        })
    results = []
    for public, answer in zip(public_cases, answers, strict=True):
        for solver in solvers:
            item = frozen[(str(public["challenge_id"]), solver)]
            result = score_frozen(public, answer, solver, item)
            results.append(result)
            ledger.add("result_scored", {
                "challenge_id": public["challenge_id"],
                "solver": solver,
                "freeze_sha256": item["freeze_sha256"],
                "classification": result["classification"],
            })
    ledger.verify()

    _write_jsonl(directory / "results.jsonl", results)
    _write_results_csv(directory / "results.csv", results)
    summary = summarise(results)
    challenges_sha = digest_bytes((directory / "challenges.jsonl").read_bytes())
    answers_sha = digest_bytes((directory / "answers.revealed.jsonl").read_bytes())
    results_sha = digest_bytes((directory / "results.jsonl").read_bytes())
    frozen_digest = digest([
        {
            "challenge_id": challenge_id,
            "solver": solver,
            "freeze_sha256": item["freeze_sha256"],
        }
        for (challenge_id, solver), item in sorted(frozen.items())
    ])
    source_path = Path(__file__).with_name("encabulator.py")
    source_sha = (
        digest_bytes(source_path.read_bytes())
        if source_path.is_file()
        else "not-recorded"
    )
    revision = os.environ.get("GITHUB_SHA") or source_sha
    summary.update({
        "run_id": digest([challenges_sha, frozen_digest, results_sha])[:24],
        "repetitions": repetitions,
        "challenge_count": len(public_cases),
        "frozen_output_count": len(frozen),
        "admission_count": len(admissions),
        "admission_candidate_trials": sum(
            item["candidate_trials"] for item in admissions
        ),
        "admission_wall_ns": sum(item["wall_ns"] for item in admissions),
        "host_runtime": f"{platform.platform()} / Python {platform.python_version()}",
        "encabulator_revision": revision,
        "encabulator_tree": source_sha,
        "public_sha256": challenges_sha,
        "answer_reveal_sha256": answers_sha,
        "answer_commitment": digest([
            public["answer_commitment_sha256"] for public in public_cases
        ]),
        "output_sha256": frozen_digest,
        "raw_sha256": results_sha,
        "study_seed_origin": (
            "cryptographically-random-parent-process"
            if generated_study_seed
            else "caller-supplied-reproducibility-seed"
        ),
        "controls": {
            "fresh_parent_private_seed": generated_study_seed,
            "fresh_solver_process": True,
            "sanitised_solver_environment": True,
            "separate_process_exhaustive_admission": True,
            "independent_admission_implementation": False,
            "shared_cipher_primitives": True,
            "os_network_filesystem_isolation": False,
            "executed_leakage_sentinel": False,
        },
        "reproducibility": [
            f"{repetitions} independently generated challenge repetitions",
            "The private seed and answer salts are disclosed only in post-freeze artifacts.",
            "The replay command recomputes answer commitments, scores and certificates.",
        ],
    })
    write_new_json(directory / "summary.json", summary)
    _write_jsonl(directory / "ledger.jsonl", ledger.entries)
    if run_kats:
        _run_kats(directory)
        _maybe_report(directory)
        _maybe_dashboard(directory)
    manifest = {
        "format": FORMAT,
        "study_seed_revealed_after_freeze": study_seed,
        "study_seed_origin": summary["study_seed_origin"],
        "repetitions": repetitions,
        "admission_count": len(admissions),
        "families": list(families),
        "difficulties": list(difficulties),
        "controls": list(controls),
        "solvers": list(solvers),
        "challenge_count": len(public_cases),
        "solver_output_count": len(frozen),
        "python": sys.version,
        "platform": platform.platform(),
        "files": {},
    }
    for name in ("challenges.jsonl", "answers.revealed.jsonl", "results.jsonl", "results.csv", "summary.json", "ledger.jsonl"):
        manifest["files"][name] = digest_bytes((directory / name).read_bytes())
    for name in ("kat_results.json", "research-report.md", "dashboard.html"):
        if (directory / name).is_file():
            manifest["files"][name] = digest_bytes((directory / name).read_bytes())
    write_new_json(directory / "manifest.json", manifest)
    return {"summary": summary, "manifest": manifest, "results": results}


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("rb") as stream:
        for line_number, raw in enumerate(stream, 1):
            if not raw.strip():
                continue
            try:
                value = json.loads(raw)
            except (UnicodeError, json.JSONDecodeError) as error:
                raise ProtocolError(f"invalid {path.name} line {line_number}") from error
            if canonical(value) != raw.rstrip(b"\r\n") or not isinstance(value, Mapping):
                raise ProtocolError(f"non-canonical {path.name} line {line_number}")
            rows.append(dict(value))
    return rows


def _stable_score_for_replay(result: Mapping[str, Any]) -> dict[str, Any]:
    """Remove only freshly remeasured verifier resources from a scored row."""

    stable = json.loads(canonical(result))
    for name in (
        "certificate_verify_ns",
        "certificate_verify_cpu_ns",
        "certificate_verify_peak_tracemalloc_bytes",
    ):
        stable.pop(name, None)
    metrics = dict(stable.get("metrics") or {})
    for name in (
        "certificate_verify_cpu_ns",
        "certificate_verify_peak_tracemalloc_bytes",
        "full_wall_ns",
        "full_cpu_ns",
        "full_peak_tracemalloc_bytes",
    ):
        metrics.pop(name, None)
    stable["metrics"] = metrics
    return stable


def _recorded_nonnegative_int(value: Any, label: str) -> int:
    if type(value) is not int or value < 0:
        raise ProtocolError(f"recorded {label} must be a non-negative integer")
    return value


def _validate_recorded_full_cost(result: Mapping[str, Any]) -> None:
    """Check historical end-to-end totals before verifier timings are ignored.

    Certificate verification is remeasured during replay, so its durations
    cannot be compared byte-for-byte to the original run.  The historical row
    must nevertheless be internally self-consistent with the verifier
    measurements it records.
    """

    metrics_value = result.get("metrics")
    if not isinstance(metrics_value, Mapping):
        raise ProtocolError("recorded result lacks a metrics object")
    metrics = dict(metrics_value)

    verify_wall = _recorded_nonnegative_int(
        result.get("certificate_verify_ns"), "certificate_verify_ns"
    )
    verify_cpu = _recorded_nonnegative_int(
        result.get("certificate_verify_cpu_ns"), "certificate_verify_cpu_ns"
    )
    verify_peak = _recorded_nonnegative_int(
        result.get("certificate_verify_peak_tracemalloc_bytes"),
        "certificate_verify_peak_tracemalloc_bytes",
    )
    verify_operations = _recorded_nonnegative_int(
        metrics.get("certificate_verify_operations"),
        "metrics.certificate_verify_operations",
    )

    if metrics.get("certificate_verify_cpu_ns") != verify_cpu:
        raise ProtocolError("recorded certificate verifier CPU fields disagree")
    if metrics.get("certificate_verify_peak_tracemalloc_bytes") != verify_peak:
        raise ProtocolError("recorded certificate verifier memory fields disagree")

    if result.get("certificate_present") is False and any(
        (verify_wall, verify_cpu, verify_peak, verify_operations)
    ):
        raise ProtocolError(
            "recorded certificate verifier cost is non-zero without a certificate"
        )

    constructor_operations = metrics.get("operations")
    if constructor_operations is not None:
        constructor_operations = _recorded_nonnegative_int(
            constructor_operations, "metrics.operations"
        )
    expected_full_operations = (
        None
        if constructor_operations is None
        else constructor_operations + verify_operations
    )
    if metrics.get("full_operations") != expected_full_operations:
        raise ProtocolError("recorded metrics.full_operations arithmetic is inconsistent")

    solver_wall = metrics.get("wall_ns")
    if solver_wall is not None:
        solver_wall = _recorded_nonnegative_int(solver_wall, "metrics.wall_ns")
    expected_full_wall = (
        None if solver_wall is None else solver_wall + verify_wall
    )
    if metrics.get("full_wall_ns") != expected_full_wall:
        raise ProtocolError("recorded metrics.full_wall_ns arithmetic is inconsistent")

    solver_cpu = metrics.get("cpu_ns")
    if solver_cpu is not None:
        solver_cpu = _recorded_nonnegative_int(solver_cpu, "metrics.cpu_ns")
    expected_full_cpu = None if solver_cpu is None else solver_cpu + verify_cpu
    if metrics.get("full_cpu_ns") != expected_full_cpu:
        raise ProtocolError("recorded metrics.full_cpu_ns arithmetic is inconsistent")

    solver_peak = metrics.get("peak_tracemalloc_bytes")
    if solver_peak is not None:
        solver_peak = _recorded_nonnegative_int(
            solver_peak, "metrics.peak_tracemalloc_bytes"
        )
    expected_full_peak = (
        None if solver_peak is None else max(solver_peak, verify_peak)
    )
    if metrics.get("full_peak_tracemalloc_bytes") != expected_full_peak:
        raise ProtocolError(
            "recorded metrics.full_peak_tracemalloc_bytes arithmetic is inconsistent"
        )


def _validate_recorded_summary(
    directory: Path,
    manifest: Mapping[str, Any],
    publics: Sequence[Mapping[str, Any]],
    recorded_results: Sequence[Mapping[str, Any]],
    freeze_by_pair: Mapping[tuple[str, str], Mapping[str, Any]],
    admission_entries: Sequence[tuple[int, Mapping[str, Any]]],
) -> dict[str, Any]:
    """Recompute evidence-derived conclusions and bind protocol-control claims."""

    recorded = read_json(directory / "summary.json")
    if not isinstance(recorded, Mapping):
        raise ProtocolError("summary.json must contain an object")

    recomputed = summarise(recorded_results)
    for key, expected in recomputed.items():
        if key not in recorded or not _json_equal(recorded[key], expected):
            raise ProtocolError(f"summary evidence mismatch for {key}")

    origin = manifest.get("study_seed_origin")
    if origin not in {
        "cryptographically-random-parent-process",
        "caller-supplied-reproducibility-seed",
    }:
        raise ProtocolError("manifest has an invalid study seed origin")
    expected_controls = {
        "fresh_parent_private_seed": (
            origin == "cryptographically-random-parent-process"
        ),
        "fresh_solver_process": True,
        "sanitised_solver_environment": True,
        "separate_process_exhaustive_admission": True,
        "independent_admission_implementation": False,
        "shared_cipher_primitives": True,
        "os_network_filesystem_isolation": False,
        "executed_leakage_sentinel": False,
    }
    if not _json_equal(recorded.get("controls"), expected_controls):
        raise ProtocolError("summary control claims exceed the implemented protocol")

    repetitions = manifest.get("repetitions")
    if type(repetitions) is not int or repetitions < 1:
        raise ProtocolError("manifest has an invalid repetition count")

    challenges_sha = digest_bytes((directory / "challenges.jsonl").read_bytes())
    answers_sha = digest_bytes((directory / "answers.revealed.jsonl").read_bytes())
    results_sha = digest_bytes((directory / "results.jsonl").read_bytes())
    frozen_digest = digest([
        {
            "challenge_id": challenge_id,
            "solver": solver,
            "freeze_sha256": freeze_by_pair[(challenge_id, solver)]["freeze_sha256"],
        }
        for challenge_id, solver in sorted(freeze_by_pair)
    ])
    expected_provenance = {
        "run_id": digest([challenges_sha, frozen_digest, results_sha])[:24],
        "repetitions": repetitions,
        "challenge_count": len(publics),
        "frozen_output_count": len(freeze_by_pair),
        "admission_count": len(admission_entries),
        "admission_candidate_trials": sum(
            payload["candidate_trials"] for _index, payload in admission_entries
        ),
        "public_sha256": challenges_sha,
        "answer_reveal_sha256": answers_sha,
        "answer_commitment": digest([
            public["answer_commitment_sha256"] for public in publics
        ]),
        "output_sha256": frozen_digest,
        "raw_sha256": results_sha,
        "study_seed_origin": origin,
        "reproducibility": [
            f"{repetitions} independently generated challenge repetitions",
            "The private seed and answer salts are disclosed only in post-freeze artifacts.",
            "The replay command recomputes answer commitments, scores and certificates.",
        ],
    }
    for key, expected in expected_provenance.items():
        if key not in recorded or not _json_equal(recorded[key], expected):
            raise ProtocolError(f"summary provenance mismatch for {key}")

    if manifest.get("challenge_count") != len(publics):
        raise ProtocolError("manifest challenge count disagrees with the packet")
    return dict(recorded)


def replay_study(directory: Path) -> dict[str, Any]:
    """Replay hashes, ordering, scores and certificates without solving anew."""

    manifest = read_json(directory / "manifest.json")
    for name, expected in manifest.get("files", {}).items():
        path = directory / name
        if digest_bytes(path.read_bytes()) != expected:
            raise ProtocolError(f"manifest digest mismatch for {name}")

    ledger = _read_jsonl(directory / "ledger.jsonl")
    verify_ledger(ledger)
    publics = _read_jsonl(directory / "challenges.jsonl")
    answers = _read_jsonl(directory / "answers.revealed.jsonl")
    recorded_results = _read_jsonl(directory / "results.jsonl")

    public_ids = [str(item.get("challenge_id")) for item in publics]
    answer_ids = [str(item.get("challenge_id")) for item in answers]
    if len(public_ids) != len(set(public_ids)):
        raise ProtocolError("duplicate public challenge identifier")
    if len(answer_ids) != len(set(answer_ids)):
        raise ProtocolError("duplicate answer challenge identifier")
    if set(answer_ids) != set(public_ids):
        raise ProtocolError("challenge/answer identifier mismatch")
    answer_by_id = {
        str(item["challenge_id"]): item for item in answers
    }
    public_by_id = {
        str(item["challenge_id"]): item for item in publics
    }
    for public in publics:
        _verify_answer(public, answer_by_id[str(public["challenge_id"])])

    barriers = [
        (index, entry)
        for index, entry in enumerate(ledger)
        if entry["phase"] == "freeze_barrier"
    ]
    if len(barriers) != 1:
        raise ProtocolError("missing or duplicated freeze barrier")
    barrier_index, barrier = barriers[0]

    admission_entries = [
        (index, entry["payload"])
        for index, entry in enumerate(ledger)
        if entry["phase"] == "challenge_admitted"
    ]
    commitment_entries = [
        (index, entry["payload"])
        for index, entry in enumerate(ledger)
        if entry["phase"] == "challenge_committed"
    ]
    admitted_ids = [
        str(payload.get("challenge_id"))
        for _index, payload in admission_entries
    ]
    committed_ids = [
        str(payload.get("challenge_id"))
        for _index, payload in commitment_entries
    ]
    if (
        len(admitted_ids) != len(set(admitted_ids))
        or set(admitted_ids) != set(public_ids)
        or len(committed_ids) != len(set(committed_ids))
        or set(committed_ids) != set(public_ids)
        or manifest.get("admission_count") != len(public_ids)
    ):
        raise ProtocolError(
            "admission and commitment events do not cover the declared challenges"
        )
    admission_index = {
        str(payload["challenge_id"]): index
        for index, payload in admission_entries
    }
    commitment_index = {
        str(payload["challenge_id"]): index
        for index, payload in commitment_entries
    }
    for _index, payload in admission_entries:
        if (
            payload.get("status") not in {
                "admitted_unique", "admitted_equivalent"
            }
            or type(payload.get("candidate_trials")) is not int
            or payload["candidate_trials"] < 1
            or type(payload.get("equivalent_candidates")) is not int
            or payload["equivalent_candidates"] < 1
        ):
            raise ProtocolError("invalid exhaustive-admission ledger event")
    if any(
        admission_index[challenge_id] >= commitment_index[challenge_id]
        or commitment_index[challenge_id] >= barrier_index
        for challenge_id in public_ids
    ):
        raise ProtocolError("challenge admission/commitment ordering is invalid")

    freeze_entries = [
        (index, entry["payload"])
        for index, entry in enumerate(ledger)
        if entry["phase"] == "solver_output_frozen"
    ]
    if any(index >= barrier_index for index, _payload in freeze_entries):
        raise ProtocolError("solver output was frozen after the freeze barrier")

    declared_solvers = manifest.get("solvers")
    if (
        not isinstance(declared_solvers, list)
        or not declared_solvers
        or any(type(solver) is not str or not solver for solver in declared_solvers)
        or len(set(declared_solvers)) != len(declared_solvers)
    ):
        raise ProtocolError("manifest has an invalid solver declaration")
    expected_pairs = {
        (challenge_id, solver)
        for challenge_id in public_ids
        for solver in declared_solvers
    }
    observed_pairs = [
        (str(payload.get("challenge_id")), str(payload.get("solver")))
        for _index, payload in freeze_entries
    ]
    if len(observed_pairs) != len(set(observed_pairs)):
        raise ProtocolError("duplicate solver freeze event")
    if set(observed_pairs) != expected_pairs:
        raise ProtocolError("freeze events do not cover the declared challenge/solver set")

    barrier_payload = barrier["payload"]
    if (
        barrier_payload.get("frozen_outputs") != len(expected_pairs)
        or barrier_payload.get("answers_revealed") != 0
        or manifest.get("solver_output_count") != len(expected_pairs)
    ):
        raise ProtocolError("inconsistent freeze barrier")

    reveal_entries = [
        (index, entry["payload"])
        for index, entry in enumerate(ledger)
        if entry["phase"] == "answer_revealed"
    ]
    if any(index <= barrier_index for index, _payload in reveal_entries):
        raise ProtocolError("answer was revealed before the freeze barrier")
    revealed_ids = [
        str(payload.get("challenge_id")) for _index, payload in reveal_entries
    ]
    if (
        len(revealed_ids) != len(set(revealed_ids))
        or set(revealed_ids) != set(public_ids)
    ):
        raise ProtocolError("answer reveals do not cover the declared challenges")
    last_reveal_index = max(index for index, _payload in reveal_entries)

    score_entries = [
        (index, entry["payload"])
        for index, entry in enumerate(ledger)
        if entry["phase"] == "result_scored"
    ]
    if any(index <= last_reveal_index for index, _payload in score_entries):
        raise ProtocolError("a result was scored before every answer was revealed")
    score_pairs = [
        (str(payload.get("challenge_id")), str(payload.get("solver")))
        for _index, payload in score_entries
    ]
    if len(score_pairs) != len(set(score_pairs)) or set(score_pairs) != expected_pairs:
        raise ProtocolError("score events do not cover the declared challenge/solver set")
    score_event_by_pair = {
        (str(payload["challenge_id"]), str(payload["solver"])): payload
        for _index, payload in score_entries
    }

    result_pairs = [
        (str(row.get("challenge_id")), str(row.get("solver")))
        for row in recorded_results
    ]
    if len(result_pairs) != len(set(result_pairs)) or set(result_pairs) != expected_pairs:
        raise ProtocolError("recorded results do not cover the declared challenge/solver set")
    recorded_by_pair = {
        (str(row["challenge_id"]), str(row["solver"])): row
        for row in recorded_results
    }

    actual_frozen_names = {
        path.name for path in (directory / "frozen").iterdir() if path.is_file()
    }
    expected_frozen_names = {
        _freeze_name(challenge_id, solver)
        for challenge_id, solver in expected_pairs
    }
    if actual_frozen_names != expected_frozen_names:
        raise ProtocolError("frozen files do not match the declared challenge/solver set")

    freeze_by_pair = {
        (str(payload["challenge_id"]), str(payload["solver"])): payload
        for _index, payload in freeze_entries
    }
    certificates_replayed = 0
    for challenge_id, solver in sorted(expected_pairs):
        event = freeze_by_pair[(challenge_id, solver)]
        path = directory / "frozen" / _freeze_name(challenge_id, solver)
        raw = path.read_bytes()
        canonical_raw = raw.rstrip(b"\r\n")
        if digest_bytes(canonical_raw) != event["freeze_sha256"]:
            raise ProtocolError(f"frozen output mismatch for {path.name}")
        output = read_json(path)
        frozen = {
            "path": path,
            "output": output,
            "freeze_sha256": event["freeze_sha256"],
            "output_bytes": len(canonical_raw),
        }
        replayed = score_frozen(
            public_by_id[challenge_id],
            answer_by_id[challenge_id],
            solver,
            frozen,
        )
        if replayed["certificate_present"]:
            certificates_replayed += 1
            if replayed["certificate_valid"] is not True:
                raise ProtocolError(
                    f"certificate replay failed for {challenge_id}/{solver}"
                )
        recorded = recorded_by_pair[(challenge_id, solver)]
        _validate_recorded_full_cost(recorded)
        if canonical(_stable_score_for_replay(replayed)) != canonical(
            _stable_score_for_replay(recorded)
        ):
            raise ProtocolError(
                f"replayed score differs for {challenge_id}/{solver}"
            )
        score_event = score_event_by_pair[(challenge_id, solver)]
        if (
            score_event.get("freeze_sha256") != event["freeze_sha256"]
            or score_event.get("classification") != recorded.get("classification")
        ):
            raise ProtocolError(
                f"score ledger differs for {challenge_id}/{solver}"
            )

    expected_csv = _results_csv_bytes(recorded_results)
    actual_csv = (directory / "results.csv").read_bytes()
    if actual_csv != expected_csv:
        raise ProtocolError(
            "results.csv is not the exact projection of validated results.jsonl"
        )

    validated_summary = _validate_recorded_summary(
        directory,
        manifest,
        publics,
        recorded_results,
        freeze_by_pair,
        admission_entries,
    )
    return {
        "status": "verified",
        "challenges": len(publics),
        "frozen_outputs": len(expected_pairs),
        "certificates_replayed": certificates_replayed,
        "ledger_events": len(ledger),
        "summary": validated_summary,
    }

def _csv_list(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split(",") if part.strip())


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    run = subparsers.add_parser("run", help="generate, freeze, reveal and score a study")
    run.add_argument("--out", type=Path, required=True)
    run.add_argument(
        "--seed",
        default=None,
        help=(
            "optional post-reveal reproducibility seed; omit for a fresh "
            "private CSPRNG seed generated inside the parent process"
        ),
    )
    run.add_argument("--repetitions", type=int, default=3)
    run.add_argument("--families", type=_csv_list, default=ALLOWED_FAMILIES)
    run.add_argument("--difficulties", type=_csv_list, default=DEFAULT_DIFFICULTIES)
    run.add_argument("--controls", type=_csv_list, default=ALLOWED_CONTROLS)
    run.add_argument("--solvers", type=_csv_list, default=ALLOWED_SOLVERS)
    run.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    run.add_argument("--skip-kats", action="store_true")
    replay = subparsers.add_parser("replay", help="verify a completed study without solving")
    replay.add_argument("directory", type=Path)
    subparsers.add_parser("_worker_generate", help=argparse.SUPPRESS)
    subparsers.add_parser("_worker_admit", help=argparse.SUPPRESS)
    subparsers.add_parser("_worker_solve", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.action == "_worker_generate":
        return _worker_main("generate")
    if args.action == "_worker_admit":
        return _worker_main("admit")
    if args.action == "_worker_solve":
        return _worker_main("solve")
    try:
        if args.action == "replay":
            report = replay_study(args.directory)
        else:
            report = run_study(
                args.out,
                study_seed=args.seed,
                repetitions=args.repetitions,
                families=args.families,
                difficulties=args.difficulties,
                controls=args.controls,
                solvers=args.solvers,
                timeout=args.timeout,
                run_kats=not args.skip_kats,
            )
            report = report["summary"]
    except (ProtocolError, OSError, subprocess.SubprocessError) as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
