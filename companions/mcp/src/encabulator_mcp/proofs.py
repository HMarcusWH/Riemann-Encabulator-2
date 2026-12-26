"""Portable proof planning and independent replay against caller-owned goals."""

from functools import lru_cache
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any, Literal

from .failures import Code, ToolFailure
from .registry import ROOT, tool


Document = dict[str, Any]
Family = Literal[
    "affine-quadratic", "signed-gram", "positive-definite", "spectral-core-shift",
    "spectral-complement-budget", "linear-program", "linear-inconsistency",
    "sum-of-squares", "singular-schur", "stopping-cover", "strict-high-path",
]
Policy = Literal["default", "filter", "bounds", "linear"]
NativePolicy = Literal["default", "filter", "bounds", "linear", "complement", "conditional"]
_MAX_BYTES = 1_048_576


@lru_cache(maxsize=2)
def _load(name: str, relative: str):
    """Import only fixed, packaged sources, including the SDK's relative imports."""
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    if not spec or not spec.loader:
        raise ToolFailure(Code.UNAVAILABLE, "Proof implementation missing from installation")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(name, None)
        raise
    return module


def _wire(value: Document) -> bytes:
    """Canonicalize MCP objects, preserving the proof-v1 numeric restrictions."""
    def validate(obj, depth):
        if depth > 64:
            raise ToolFailure(Code.LIMIT, "Proof nesting exceeds the limit")
        if type(obj) is dict:
            for key, child in obj.items():
                if type(key) is not str:
                    raise ToolFailure(Code.INVALID, "Only string keys are supported")
                validate(child, depth + 1)
        elif type(obj) is list:
            for child in obj:
                validate(child, depth + 1)
        elif type(obj) is str or obj is None:
            return
        elif type(obj) is not int or not 0 <= obj <= 2**32 - 1:
            raise ToolFailure(Code.INVALID, "Supply exact rational strings and bounded integer indices")

    if type(value) is not dict:
        raise ToolFailure(Code.INVALID, "Provide a JSON object")
    validate(value, 0)
    data = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    if len(data) > _MAX_BYTES:
        raise ToolFailure(Code.LIMIT, "Proof-v1 document exceeds 1 MiB")
    return data


@tool
def verify_proof(proof: Document, goal: Document, policy: Policy = "default") -> Document:
    """Replay closed proof-v1 objects with Python exact arithmetic against an independent goal.
    Use policy filter for a positive-real optimum or bounds for an interval. Policy linear
    (version 2) admits only the linear rules, with up to 1,024 variables. JSON objects
    are canonically encoded before hashing. A rejected proof leaves the goal undecided.
    """
    if policy not in ("default", "filter", "bounds", "linear"):
        raise ToolFailure(Code.INVALID, "Unknown proof policy")
    raw, target = _wire(proof), _wire(goal)
    only = {"filter": "positiveRealFilterOptimum", "bounds": "positiveRealFilterBoundsV1"}
    if policy in only and goal.get("type") != only[policy]:
        return {"status": "rejected", "backend": "python", "reason": "Goal outside selected policy"}
    checker = _load("_encabulator_closed", "verification/check_proof_v1.py")
    try:
        linear = None if policy != "linear" else {
            "format": checker.LINEAR_POLICY, "allowedAssumptions": [],
            "allowedRules": list(checker.LINEAR_RULES), "limits": dict(checker.LINEAR_LIMITS)}
        result = checker.replay(proof, goal, allow_filter=policy == "filter",
                                allow_bounds=policy == "bounds", linear_policy=linear)
    except checker.ReplayError as exc:
        return {"status": "rejected", "backend": "python", "reason": str(exc)}
    return {"status": "established", "backend": "python", "statement": result,
            "proofSha256": sha256(raw).hexdigest(), "goalSha256": sha256(target).hexdigest(),
            "policy": policy, "assumptionsUsed": []}


def _node(*args: str, data: bytes = b"") -> bytes:
    # Ignore the working directory, relative PATH components and script wrappers.
    name = "node.exe" if os.name == "nt" else "node"
    executable = next((p for part in os.get_exec_path()
                       if Path(part).is_absolute() and (p := Path(part) / name).is_file()
                       and os.access(p, os.X_OK)), None)
    if executable is None:
        raise ToolFailure(Code.UNAVAILABLE, "Install Node.js 22+ on the server PATH for proof planning")
    # No NODE_OPTIONS, NODE_PATH, inherited credentials or user-selected commands.
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
    try:
        with tempfile.TemporaryFile() as output:
            completed = subprocess.run(
                [str(executable), *args], input=data, env=env, stdout=output,
                stderr=subprocess.DEVNULL, timeout=8, check=False,
            )
            output.seek(0)
            raw = output.read(4 * _MAX_BYTES + 1)
    except subprocess.TimeoutExpired as exc:
        raise ToolFailure(Code.TIMEOUT, "Node proof request timed out") from exc
    except OSError as exc:
        raise ToolFailure(Code.UNAVAILABLE, "Node proof runtime could not start") from exc
    if completed.returncode or len(raw) > 4 * _MAX_BYTES:
        raise ValueError("Node proof runtime failed or exceeded its output limit")
    return raw


_NODE_FAILURES = {"invalid_input": (Code.INVALID, "INVALID_INPUT"),
                  "unsupported": (Code.INVALID, "UNSUPPORTED"),
                  "internal_fault": (Code.FAILED, "INTERNAL_FAULT")}


def _machine(command: str, **fields) -> Document:
    version = _node("--version").strip().split(b".")[0]
    if not version.startswith(b"v") or not version[1:].isdigit() or int(version[1:]) < 22:
        raise ToolFailure(Code.UNAVAILABLE, "Node.js 22+ required for proof planning")
    request = {"id": "mcp", "command": command}
    for key, value in fields.items():
        if key in ("proof", "goal"):
            request[key] = _wire(value).decode()
        else:
            if key != "family":
                _wire(value)
            request[key] = value
    data = (json.dumps(request, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    runtime = ROOT / "companions/proof-runtime/cli.mjs"
    raw = _node("--jitless", "--max-old-space-size=96", str(runtime), "machine", data=data)
    answer = json.loads(raw)
    if type(answer) is not dict or answer.pop("id", None) != "mcp":
        raise ValueError("Unexpected proof runtime response")
    status = answer.get("status")
    if status in _NODE_FAILURES:
        # Keep the runtime's own category, code and phase instead of one generic exception.
        code, label = _NODE_FAILURES[status]
        detail = f"{answer.get('code', label)} in {answer.get('phase', 'request')}: "
        raise ToolFailure(code, detail + str(answer.get("message", "Invalid proof request")), stage=answer.get("phase"))
    for key in ("goal", "proof"):
        if key in answer:
            answer[key] = json.loads(answer[key])
        if key + "Sha256" in answer:
            digest = sha256(_wire(answer.get(key, fields.get(key)))).hexdigest()
            if digest != answer[key + "Sha256"]:
                raise ValueError("Inconsistent proof runtime digest")
    return {"backend": "node", **answer}


@tool
def build_goal(expression: Document) -> Document:
    """Compile a typed predicate and arguments to an independent proof-v1 goal.
    Use exact rational strings. Returns the goal object, its digest and readable formula.
    """
    return _machine("build-goal", expression=expression)


@tool
def show_goal(goal: Document) -> Document:
    """Validate a typed goal and show its formula and digest without asserting it."""
    return _machine("show-goal", goal=goal)


@tool
def plan_proof(family: Family, problem: Document, goal: Document) -> Document:
    """Plan a proof and admit it against a separately retained goal.
    Use rational strings. Only status established supplies a proof for independent replay.
    Search failure or open obligations give no conclusion about truth.
    """
    return _machine("plan", family=family, input=problem, goal=goal)


@tool
def admit_proof(proof: Document, goal: Document) -> Document:
    """Admit a closed proof-v1 against the caller's independent typed goal."""
    return _machine("admit", proof=proof, goal=goal)


@tool
def verify_native(proof: Document, goal: Document, policy: NativePolicy = "default",
                  allowed_assumptions: list[Document] | None = None) -> Document:
    """Replay via the operator-configured native Rust binary and return its SDK-checked receipt.
    Policy complement opts into only the finite spectral-complement-budget certificate
    and its two input rules. It proves the stated matrix bound for the supplied data.
    Policy linear is version 2: only the linear rules, with up to 1,024 variables.
    For conditional proofs pass a sequent as goal and independently authorize each assumption.
    A conditional receipt establishes an implication under its listed assumptions only.
    """
    binary = Path(os.environ.get("ENCABULATOR_VERIFIER", ""))
    if not binary.is_absolute() or not binary.is_file() or not os.access(binary, os.X_OK):
        raise ToolFailure(Code.UNAVAILABLE, "Set ENCABULATOR_VERIFIER to an absolute trusted Rust verifier executable")
    if policy not in ("default", "filter", "bounds", "linear", "complement", "conditional"):
        raise ToolFailure(Code.INVALID, "Unknown native proof policy")
    if allowed_assumptions is not None and policy != "conditional":
        raise ToolFailure(Code.INVALID, "Only the conditional policy accepts assumptions")
    raw, target = _wire(proof), _wire(goal)
    sdk = _load("_encabulator_sdk", "companions/python-sdk/src/encabulator_proof/__init__.py")
    verifier = sdk.ProofVerifier(binary, timeout_seconds=4)
    try:
        if policy == "conditional":
            settings = json.loads(verifier.conditional_policy())
            settings["allowedAssumptions"] = allowed_assumptions or []
            result = verifier.verify_conditional(raw, sequent=target, policy=sdk.canonical_bytes(settings))
        elif policy == "complement":
            settings = json.loads(verifier.policy())
            if settings.get("allowedAssumptions") != [] or not isinstance(settings.get("limits"), dict):
                raise ValueError("Unexpected base policy for complement replay")
            settings["allowedRules"] = ["rationalScalar", "rationalSymmetricMatrix",
                                        "wholeComplementBudgetShift"]
            result = verifier.verify(raw, goal=target, policy=sdk.canonical_bytes(settings))
        else:
            fetch = {"default": verifier.policy, "filter": verifier.filter_policy,
                     "bounds": verifier.bounds_policy, "linear": verifier.linear_policy}
            result = verifier.verify(raw, goal=target, policy=fetch[policy]())
    except sdk.VerifierError as exc:
        raise ValueError("Native verifier failed to provide a valid, bound response") from exc
    output = {"status": result.status.value, "backend": "rust", "policy": policy}
    if result.receipt is None:
        return {**output, "phase": result.phase, "message": result.message}
    return {**output, "receipt": json.loads(result.receipt.canonical_bytes),
            "receiptSha256": result.receipt.receipt_sha256}


_GOAL = {"type": "positiveDefinite", "matrix": [["1"]]}
_PROOF = {
    "format": "riemann-encabulator/proof-v1", "conclusion": "positive", "statement": _GOAL,
    "steps": [
        {"id": "matrix", "premises": [], "rule": "rationalSymmetricMatrix", "witness": [["1"]]},
        {"id": "positive", "premises": ["matrix"], "rule": "positiveByLdl",
         "witness": {"diagonal": ["1"], "lower": [["1"]]}},
    ],
}
EXAMPLES = {
    "build_goal": {"expression": {"predicate": "positiveDefinite", "arguments": {
        "matrix": {"type": "matrix", "rows": 1, "columns": 1, "entries": [["1"]]}}}},
    "show_goal": {"goal": _GOAL},
    "plan_proof": {"family": "positive-definite", "problem": {"matrix": [["1"]]}, "goal": _GOAL},
    **{key: {"proof": _PROOF, "goal": _GOAL} for key in ("admit_proof", "verify_proof", "verify_native")},
}
OPTIONAL = {key: "Node.js 22+" for key in ("build_goal", "show_goal", "plan_proof", "admit_proof")}
OPTIONAL["verify_native"] = "ENCABULATOR_VERIFIER"
