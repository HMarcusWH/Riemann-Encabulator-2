"""Run the standalone verifier and check bindings in its returned receipt."""

import hashlib
import json
import os
import re
import struct
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from contextlib import suppress
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from threading import Lock

from ._wire import MAX_WIRE_BYTES, canonical_bytes, decode_canonical_object


_RECEIPT_FORMAT = "riemann-encabulator/verification-receipt-v1"
_POLICY_FORMAT = "riemann-encabulator/rust-proof-policy-v1"
_LINEAR_POLICY_FORMAT = "riemann-encabulator/rust-proof-policy-v2"
_CONDITIONAL_POLICY = "riemann-encabulator/conditional-policy-v1"
_CONDITIONAL_PROOF = "riemann-encabulator/conditional-proof-v1"
_CONDITIONAL_GOAL = "riemann-encabulator/conditional-goal-v1"
_CONDITIONAL_RECEIPT = "riemann-encabulator/conditional-receipt-v1"
_RECEIPT_KEYS = {
    "format", "status", "statement", "usedAssumptions", "work",
    "proofSha256", "goalSha256", "policySha256", "registrySha256", "verifierSourceSha256",
}
_HEX_DIGEST = re.compile(r"[0-9a-f]{64}")
_MAX_TIMEOUT_SECONDS = 2_147_483  # Whole seconds within a signed 32-bit millisecond limit.
_MAX_BATCH_ITEMS = 100


def _documents(proof, goal, policy):
    documents = (proof, goal, policy)
    for data in documents:
        if type(data) is not bytes:
            raise TypeError("proof, goal and policy must be bytes")
        if len(data) > MAX_WIRE_BYTES:
            raise ValueError("input exceeds the verifier's hard wire ceiling")
    return documents


def _decode_response(code, data):
    try:
        return code, data, decode_canonical_object(data)
    except (ValueError, TypeError, RecursionError) as exc:
        raise VerifierProtocolError(f"verifier exit {code} did not return a canonical response") from exc


class VerificationStatus(str, Enum):
    """Structured outcomes emitted by the standalone verifier."""

    ESTABLISHED = "established"
    CONDITIONAL = "conditional"
    INVALID_INPUT = "invalid_input"
    REJECTED = "rejected"
    UNSUPPORTED = "unsupported"
    RESOURCE_LIMIT = "resource_limit"
    INPUT_ERROR = "input_error"


_REPLAY_ERRORS = frozenset({
    VerificationStatus.INVALID_INPUT,
    VerificationStatus.REJECTED,
    VerificationStatus.UNSUPPORTED,
    VerificationStatus.RESOURCE_LIMIT,
})


class VerifierError(RuntimeError):
    """The verifier could not supply a usable result."""


class VerifierInvocationError(VerifierError):
    """The executable or a local input/output resource could not be opened."""


class VerifierTimeout(VerifierError):
    """The verifier exceeded the configured time limit and was stopped."""


class VerifierProtocolError(VerifierError):
    """The subprocess response or one of its exact receipt bindings failed."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_digest(value: object) -> bool:
    return isinstance(value, str) and _HEX_DIGEST.fullmatch(value) is not None


@dataclass(frozen=True, slots=True)
class _Receipt:
    """Canonical native output and the independently checked input identities."""

    canonical_bytes: bytes
    statement_bytes: bytes
    proof_sha256: str
    goal_sha256: str
    policy_sha256: str
    registry_sha256: str
    verifier_source_sha256: str
    work: int

    @property
    def receipt_sha256(self) -> str:
        return _sha256(self.canonical_bytes)

    @property
    def statement(self) -> dict:
        return json.loads(self.statement_bytes)


@dataclass(frozen=True, slots=True)
class VerificationReceipt(_Receipt):
    """An established closed proof with its original bytes and checked bindings."""


@dataclass(frozen=True, slots=True)
class ConditionalVerificationReceipt(_Receipt):
    """A sequent receipt. Its status and antecedents qualify the statement."""

    status: VerificationStatus
    sequent_bytes: bytes
    used_antecedent_indices: tuple[int, ...]

    @property
    def used_assumptions(self) -> tuple[dict, ...]:
        antecedents = json.loads(self.sequent_bytes)["antecedents"]
        return tuple(antecedents[i] for i in self.used_antecedent_indices)


@dataclass(frozen=True, slots=True)
class VerificationResult:
    """One typed verifier outcome, with a receipt only on establishment."""

    status: VerificationStatus
    receipt: VerificationReceipt | None = None
    phase: str | None = None
    message: str | None = None


@dataclass(frozen=True, slots=True)
class ConditionalVerificationResult:
    """The result of sequent replay, including the assumptions actually used."""

    status: VerificationStatus
    receipt: ConditionalVerificationReceipt | None = None
    phase: str | None = None
    message: str | None = None


class ProofVerifier:
    """A client for one trusted local verifier executable."""

    def __init__(
        self,
        executable: str | os.PathLike[str] = "encabulator-proof-verifier",
        *,
        timeout_seconds: int = 30,
        expected_registry_sha256: str | None = None,
        expected_verifier_source_sha256: str | None = None,
    ):
        self._executable = os.fspath(executable)
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= _MAX_TIMEOUT_SECONDS:
            raise ValueError("timeout_seconds must be a positive integer within the process limit")
        self._timeout_seconds = timeout_seconds
        for expected in (expected_registry_sha256, expected_verifier_source_sha256):
            if expected is not None and not _is_digest(expected):
                raise ValueError("expected a lowercase SHA-256 identity")
        self._registry_pin = expected_registry_sha256
        self._source_pin = expected_verifier_source_sha256

    def policy(self) -> bytes:
        """Retrieve canonical default policy bytes for explicit caller use."""
        return self._policy("policy", _POLICY_FORMAT)

    def linear_policy(self) -> bytes:
        """Retrieve the version 2 policy: only the linear rules, with up to 1,024 variables."""
        data = self._policy("linear-policy", _LINEAR_POLICY_FORMAT)
        settings = decode_canonical_object(data)
        if (settings.get("allowedAssumptions") != []
                or settings.get("allowedRules") != ["linearInconsistency", "linearProgramCertificate",
                                                    "linearProgramProblem", "rationalLinearSystem"]
                or type(settings.get("limits")) is not dict):
            raise VerifierProtocolError("unexpected linear policy")
        return data

    def sparse_policy(self) -> bytes:
        """Retrieve the opt-in rule allowlist for sparse replay."""
        data = self._policy("sparse-policy", "encabulator/sparse-linear-policy-v1")
        if decode_canonical_object(data).get("allowedTypes") != [
            "linearProgramInfeasible", "linearProgramOptimal", "linearProgramUnbounded", "linearSystemInconsistent"
        ]:
            raise VerifierProtocolError("unexpected sparse policy")
        return data

    def verify_sparse(self, proof: bytes, *, goal: bytes, policy: bytes) -> VerificationResult:
        """Replay a sparse v1 packet, binding the independently supplied sparse goal."""
        code, raw, value = self._replay("verify-sparse", proof, goal, policy)
        if code != 0:
            return self._check_failure(code, value)
        keys = (_RECEIPT_KEYS - {"statement", "usedAssumptions"}) | {"problemSha256"}
        if (value.keys() != keys or value["format"] != "encabulator/sparse-linear-receipt-v1"
                or value["status"] != VerificationStatus.ESTABLISHED):
            raise VerifierProtocolError("unexpected sparse receipt")
        try:
            target = decode_canonical_object(goal)
            doc = decode_canonical_object(proof)
            settings = decode_canonical_object(policy)
            statement = target["statement"]
            problem = statement["system" if statement["type"] == "linearSystemInconsistent" else "problem"]
            if (target["format"] != "encabulator/sparse-linear-goal-v1"
                    or doc["format"] != "encabulator/sparse-linear-proof-v1"
                    or settings["format"] != "encabulator/sparse-linear-policy-v1"
                    or statement["type"] not in settings["allowedTypes"]
                    or canonical_bytes(statement) != canonical_bytes(doc["statement"])
                    or _sha256(canonical_bytes(problem)) != value["problemSha256"]):
                raise ValueError("sparse inputs disagree")
        except (ValueError, KeyError, TypeError, RecursionError) as exc:
            raise VerifierProtocolError("inconsistent sparse bindings") from exc
        # The compact receipt hashes the submitted goal rather than repeating its matrix.
        fields = self._receipt_fields(raw, dict(value, statement=statement), proof, goal, policy)
        receipt = VerificationReceipt(statement_bytes=canonical_bytes(statement), **fields)
        return VerificationResult(VerificationStatus.ESTABLISHED, receipt=receipt)

    def filter_policy(self) -> bytes:
        """Opt into only the two standalone positive-real filter rules."""
        settings = decode_canonical_object(self.policy())
        if settings.get("allowedAssumptions") != [] or type(settings.get("limits")) is not dict:
            raise VerifierProtocolError("unexpected base policy for filter replay")
        settings["allowedRules"] = ["positiveRealFilterOptimum", "positiveRealFilterProblem"]
        return canonical_bytes(settings)

    def bounds_policy(self) -> bytes:
        """Retrieve the minimal policy for positive-real interval certificates."""
        data = self._policy("bounds-policy", _POLICY_FORMAT)
        settings = decode_canonical_object(data)
        if (settings.get("allowedAssumptions") != []
                or settings.get("allowedRules") != ["positiveRealFilterBoundsV1", "positiveRealFilterProblem"]
                or type(settings.get("limits")) is not dict):
            raise VerifierProtocolError("unexpected bounds policy")
        return data

    def conditional_policy(self) -> bytes:
        """Retrieve the native sequent policy, which initially authorizes no assumptions."""
        return self._policy("conditional-policy", _CONDITIONAL_POLICY)

    def batch(self):
        """Use a context-managed native worker, with the same per-item verification methods."""
        return _BatchVerifier(
            self._executable, timeout_seconds=self._timeout_seconds,
            expected_registry_sha256=self._registry_pin,
            expected_verifier_source_sha256=self._source_pin,
        )

    def _policy(self, command, expected_format):
        code, raw, value = self._run(command)
        if code != 0 or value.get("format") != expected_format:
            raise VerifierProtocolError("unexpected verifier policy response")
        return raw

    def verify(self, proof: bytes, *, goal: bytes, policy: bytes) -> VerificationResult:
        """Replay the exact proof against separately supplied goal and policy bytes."""
        code, raw, value = self._replay("verify", proof, goal, policy)
        if code == 0:
            receipt = self._check_receipt(raw, value, proof, goal, policy)
            return VerificationResult(VerificationStatus.ESTABLISHED, receipt=receipt)
        return self._check_failure(code, value)

    def verify_conditional(self, proof: bytes, *, sequent: bytes, policy: bytes) -> ConditionalVerificationResult:
        """Replay a sequent with the caller's consequent, antecedents and assumption policy."""
        code, raw, value = self._replay("verify-conditional", proof, sequent, policy)
        if code == 0:
            receipt = self._conditional_receipt(raw, value, proof, sequent, policy)
            return ConditionalVerificationResult(receipt.status, receipt=receipt)
        failed = self._check_failure(code, value)
        return ConditionalVerificationResult(failed.status, phase=failed.phase, message=failed.message)

    def _replay(self, command, proof, goal, policy):
        documents = _documents(proof, goal, policy)

        try:
            with tempfile.TemporaryDirectory(prefix="encabulator-proof-") as directory:
                paths = [Path(directory) / f"{name}.json" for name in ("proof", "goal", "policy")]
                for path, data in zip(paths, documents, strict=True):
                    path.write_bytes(data)
                return self._run(command, *paths)
        except OSError as exc:
            raise VerifierInvocationError("could not stage verifier inputs") from exc

    def _run(self, *args: str | os.PathLike[str]) -> tuple[int, bytes, dict]:
        try:
            with tempfile.TemporaryFile() as output:
                completed = subprocess.run(
                    [self._executable, *(os.fspath(argument) for argument in args)],
                    stdin=subprocess.DEVNULL,
                    stdout=output,
                    stderr=subprocess.DEVNULL,
                    timeout=self._timeout_seconds,
                    check=False,
                )
                output.seek(0)
                data = output.read(MAX_WIRE_BYTES + 1)
        except subprocess.TimeoutExpired as exc:
            raise VerifierTimeout(
                f"proof verifier exceeded {self._timeout_seconds} seconds"
            ) from exc
        except OSError as exc:
            raise VerifierInvocationError("could not run the proof verifier") from exc
        return _decode_response(completed.returncode, data)

    def _check_receipt(self, raw, value, proof, goal, policy) -> VerificationReceipt:
        if (
            value.keys() != _RECEIPT_KEYS
            or value["format"] != _RECEIPT_FORMAT
            or value["status"] != VerificationStatus.ESTABLISHED
            or value["usedAssumptions"] != []
        ):
            raise VerifierProtocolError("unexpected established receipt structure")

        if canonical_bytes(value["statement"]) != goal:
            raise VerifierProtocolError("receipt statement does not match the submitted goal")
        # The exact statement has already been compared with these immutable bytes.
        return VerificationReceipt(statement_bytes=goal, **self._receipt_fields(raw, value, proof, goal, policy))

    def _conditional_receipt(self, raw, value, proof, goal, policy):
        if value.keys() != _RECEIPT_KEYS | {"usedAntecedentIndices"} or value["format"] != _CONDITIONAL_RECEIPT:
            raise VerifierProtocolError("unexpected conditional receipt structure")
        try:
            sequent = decode_canonical_object(goal)
            candidate = decode_canonical_object(proof)
            settings = decode_canonical_object(policy)
            if (sequent.get("format") != _CONDITIONAL_GOAL or candidate.get("format") != _CONDITIONAL_PROOF
                    or settings.get("format") != _CONDITIONAL_POLICY):
                raise ValueError("unexpected input format")
            antecedents = sequent["antecedents"]
            steps = candidate["steps"]
            allowed = settings["allowedAssumptions"]
            if any(type(items) is not list for items in (antecedents, steps, allowed)):
                raise ValueError("expected indexed antecedents, steps and authorized assumptions")
            authorized = {canonical_bytes(atom) for atom in allowed}
            if any(canonical_bytes(atom) not in authorized for atom in antecedents):
                raise ValueError("unauthorized antecedent")
            # Native success requires every top-level step to feed the final node.
            # Only an assume step introduces a dependency. Nested proofs are closed.
            references = [step["hypothesis"] for step in steps if step["rule"] == "assume"]
            if any(type(i) is not int or not 0 <= i < len(antecedents) for i in references):
                raise ValueError("invalid hypothesis index")
            indices = sorted(set(references))
            used = [antecedents[i] for i in indices]
            status = VerificationStatus.CONDITIONAL if used else VerificationStatus.ESTABLISHED
            if (value["status"] != status or value["usedAntecedentIndices"] != indices
                    or value["usedAssumptions"] != used or value["statement"] != sequent["consequent"]):
                raise ValueError("conditional receipt differs from the submitted sequent or its dependencies")
        except (ValueError, KeyError, TypeError, RecursionError) as exc:
            raise VerifierProtocolError("inconsistent native sequent bindings") from exc
        return ConditionalVerificationReceipt(
            **self._receipt_fields(raw, value, proof, goal, policy), status=status,
            statement_bytes=canonical_bytes(value["statement"]),
            sequent_bytes=goal, used_antecedent_indices=tuple(indices),
        )

    def _receipt_fields(self, raw, value, proof, goal, policy):
        if type(value["work"]) is not int or value["work"] < 0 or type(value["statement"]) is not dict:
            raise VerifierProtocolError("unexpected receipt statement or work count")
        proof_digest, goal_digest, policy_digest = map(_sha256, (proof, goal, policy))
        if (value["proofSha256"], value["goalSha256"], value["policySha256"]) != (
            proof_digest, goal_digest, policy_digest
        ):
            raise VerifierProtocolError("receipt digest does not match the submitted inputs")
        registry, source = value["registrySha256"], value["verifierSourceSha256"]
        if not _is_digest(registry) or not _is_digest(source):
            raise VerifierProtocolError("malformed registry or verifier identity")
        if self._registry_pin is not None and registry != self._registry_pin:
            raise VerifierProtocolError("receipt rule registry does not match the expected identity")
        if self._source_pin is not None and source != self._source_pin:
            raise VerifierProtocolError("receipt verifier source does not match the expected identity")
        return dict(
            canonical_bytes=raw,
            proof_sha256=proof_digest,
            goal_sha256=goal_digest,
            policy_sha256=policy_digest,
            registry_sha256=registry,
            verifier_source_sha256=source,
            work=value["work"],
        )

    @staticmethod
    def _check_failure(code, value) -> VerificationResult:
        if value.keys() != {"status", "phase", "message"}:
            raise VerifierProtocolError("unexpected verifier failure structure")
        phase, message = value["phase"], value["message"]
        if any(type(field) is not str for field in (value["status"], phase, message)):
            raise VerifierProtocolError("missing verifier failure phase or message")
        try:
            status = VerificationStatus(value["status"])
        except ValueError as exc:
            raise VerifierProtocolError("unrecognized verifier failure status") from exc
        replay_failure = code == 1 and status in _REPLAY_ERRORS
        command_failure = code == 2 and status is VerificationStatus.INPUT_ERROR and phase == "cli"
        if replay_failure or command_failure:
            return VerificationResult(status, phase=phase, message=message)
        raise VerifierProtocolError("verifier failure status disagrees with the exit code")


class _BatchVerifier(ProofVerifier):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._executor = None
        self._process = None
        self._items = 0
        self._lock = Lock()

    def __enter__(self):
        with self._lock:
            if self._executor is not None:
                raise VerifierInvocationError("verifier batch has already entered its context")
            self._executor = ThreadPoolExecutor(max_workers=1)
        return self

    def __exit__(self, *_):
        with self._lock:
            self._stop_worker()
            self._executor.shutdown()
            self._executor = None

    def _stop_worker(self):
        if self._process is not None:
            self._process.kill()
            self._process.wait()
            for stream in (self._process.stdin, self._process.stdout):
                with suppress(OSError):
                    stream.close()
            self._process = None
            self._items = 0

    @staticmethod
    def _exchange(process, command, documents):
        commands = {"verify": b"\x00", "verify-conditional": b"\x01", "verify-sparse": b"\x02"}
        process.stdin.write(commands[command])
        for data in documents:
            process.stdin.write(struct.pack(">I", len(data)))
            process.stdin.write(data)
        process.stdin.flush()
        header = process.stdout.read(5)
        if len(header) != 5:
            raise VerifierProtocolError("verifier batch did not return a complete response header")
        code, size = struct.unpack(">BI", header)
        if size > MAX_WIRE_BYTES or code not in {0, 1}:
            raise VerifierProtocolError("verifier batch returned an invalid response header")
        response = process.stdout.read(size)
        if len(response) != size:
            raise VerifierProtocolError("verifier batch returned an incomplete response")
        return _decode_response(code, response)

    def _replay(self, command, proof, goal, policy):
        documents = _documents(proof, goal, policy)
        with self._lock:
            if self._executor is None:
                raise VerifierInvocationError("verifier batch must be used inside its context")
            if self._items == _MAX_BATCH_ITEMS:
                self._stop_worker()
            try:
                if self._process is None:
                    self._process = subprocess.Popen(
                        [self._executable, "batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.DEVNULL,
                    )
                finished = self._executor.submit(self._exchange, self._process, command, documents)
                result = finished.result(timeout=self._timeout_seconds)
            except FutureTimeout as exc:
                self._stop_worker()
                raise VerifierTimeout(f"proof verifier exceeded {self._timeout_seconds} seconds") from exc
            except OSError as exc:
                self._stop_worker()
                raise VerifierInvocationError("could not run the batch verifier") from exc
            except VerifierProtocolError:
                self._stop_worker()
                raise
            self._items += 1
            return result
