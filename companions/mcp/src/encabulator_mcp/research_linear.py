"""Checked access to the compact minor certificate and the sparse proof pilot."""
from typing import Any

from pydantic import StrictBool

from . import limits, linear
from .failures import Code, ToolFailure
from .registry import ROOT, tool


@tool
def linear_exactness(M: linear.SparseMatrix, S: linear.SparseMatrix, detail: StrictBool = False) -> dict:
    """Check im S = ker M over Q by MS = 0 and two complementary minors.
    If the minor bounds do not meet, compute the exact gap using the same two maps.
    For linear_check retain M and S for exactness, or J=M and S for a gap certificate.
    """
    try:
        out = linear._call("exactness", dict(M=M, S=S, detail=detail))
        operands = {"M": M, "S": S}
    except ToolFailure as failure:
        # Only the specific, inconclusive lower-bound result permits this route.
        if failure.code != Code.CAPACITY or failure.stage != "minor_bounds":
            raise
        operands = {"J": M, "S": S}
        out = linear.linear_gap(**operands, detail=detail)
    out["exact"] = out["gap"] == 0
    out["replay_operands"] = list(operands)
    if "certificate" in out:
        request = dict(operands, certificate=out["certificate"])
        sizes, blocked = limits.replay_budget("linear_check", request)
        if blocked or limits.result_bytes(out) > limits.RESULT_LIMIT:
            del out["certificate"]
            out["certificate_omitted"] = (
                f"Replay needs {sizes['modern_bytes']} modern JSON-RPC bytes before extra metadata. "
                f"Use encabulator-linear {out['kind']} M.json S.json --out CERT.json"
            )
    return out


@tool
def verify_sparse_linear(proof: dict[str, Any], goal: dict[str, Any], policy: dict[str, Any]) -> dict:
    """Replay a sparse-linear-proof-v1 with a separate goal and explicit sparse policy.
    Return the independent Python receipt over canonical JSON. No native or Lean status is implied.
    """
    from .research_math import _engine
    sp = _engine().load_module("_mcp_sparse", ROOT / "verification/check_sparse_linear.py")
    try:
        return sp.verify(*(sp.canonical(doc) for doc in (proof, goal, policy)))
    except sp.dense.PolicyRefusal as error:
        raise ToolFailure(Code.LIMIT, str(error)) from None
    except (ValueError, KeyError, TypeError, IndexError, ArithmeticError) as error:
        raise ToolFailure(Code.REJECTED, str(error)) from None


_STATEMENT = {"type": "linearSystemInconsistent", "system": {
    "variables": 2, "matrix": {"rows": 2, "columns": 2, "entries": [[0, 0, "1"], [1, 0, "1"]]},
    "rhs": ["1", "2"]}}
EXAMPLES = {
    "linear_exactness": {"M": {"rows": 1, "columns": 2, "entries": [[0, 0, 1]]},
                         "S": {"rows": 2, "columns": 1, "entries": [[1, 0, 1]]}},
    "verify_sparse_linear": {
        "goal": {"format": "encabulator/sparse-linear-goal-v1", "statement": _STATEMENT},
        "proof": {"format": "encabulator/sparse-linear-proof-v1", "statement": _STATEMENT,
                  "witness": {"left": ["1", "-1"]}},
        "policy": {"format": "encabulator/sparse-linear-policy-v1", "allowedTypes": ["linearSystemInconsistent"]}},
}
OPTIONAL = {"linear_exactness": "native"}
