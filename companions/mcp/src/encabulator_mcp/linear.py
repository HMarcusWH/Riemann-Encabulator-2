"""Stateless certified linear algebra over Q, F_p and Z on sparse inputs.

Every tool returns a short summary first: the result, the SHA-256 digests of
the inputs and of the certificate, and the replay by an independent checker.
Pass detail=true for the certificate itself when it fits the reply budget.
Larger inputs and certificates belong to the encabulator-linear command-line
tool, which reads and writes the same JSON forms.
"""

from typing import Annotated, Any, Literal

from pydantic import ConfigDict, Field, StrictBool, StrictInt, StrictStr, with_config
from typing_extensions import NotRequired, TypedDict

from .bridge import native
from .registry import tool

# Elimination budgets are counted in native work units; the bridge waits a
# little longer than the budget needs so a refusal arrives as RESOURCE_LIMIT.
SECONDS = 80

_SAFE = (1 << 53) - 1
Index = Annotated[StrictInt, Field(ge=0, le=1 << 20)]
Value = Annotated[StrictInt, Field(ge=-_SAFE, le=_SAFE)] | Annotated[
    StrictStr, Field(max_length=2050, pattern=r"^(0|-?[1-9][0-9]*)(/[1-9][0-9]*)?$")
]
Entry = Annotated[list[Index | Value], Field(min_length=3, max_length=3)]
Pair = Annotated[list[Index | Value], Field(min_length=2, max_length=2)]
Modulus = Annotated[StrictInt, Field(ge=2, lt=1 << 63)]
Delta = Annotated[StrictStr, Field(max_length=64, pattern=r"^[1-9][0-9]*/[1-9][0-9]*$")]


@with_config(ConfigDict(extra="forbid", strict=True))
class SparseMatrix(TypedDict):
    """encabulator/sparse-matrix-v1: sorted unique nonzero [row, column, value] triples."""
    rows: Index
    columns: Index
    entries: Annotated[list[Entry], Field(max_length=40000)]
    format: NotRequired[Literal["encabulator/sparse-matrix-v1"]]


@with_config(ConfigDict(extra="forbid", strict=True))
class SparseVector(TypedDict):
    length: Index
    entries: Annotated[list[Pair], Field(max_length=40000)]


Vector = Annotated[list[Value], Field(max_length=40000)] | SparseVector
Columns = Annotated[list[Index], Field(max_length=1 << 16)]
Basis = Annotated[list[Annotated[list[Value], Field(min_length=1, max_length=256)]],
                  Field(min_length=1, max_length=256)]


def _call(op, args):
    result = native("linear", op, {k: v for k, v in args.items() if v is not None}, timeout=SECONDS)
    if result.get("checked") is not True:
        raise ValueError("The native checker did not confirm the certificate")
    result["verified"] = True
    return result


@tool
def linear_rank(matrix: SparseMatrix, modulus: Modulus | None = None, detail: StrictBool = False) -> dict:
    """Certified rank of a sparse rational matrix over Q, or over F_p for a prime modulus below 2^63.
    Over Q a nonzero minor modulo a prime proves rank >= r, and below full rank an exact
    kernel basis with an identity block proves rank <= r. Over F_p the kernel is replayed mod p.
    Returns the rank, kernel dimension and SHA-256 digests. detail=true adds the certificate.
    """
    return _call("rank", locals())


@tool
def linear_kernel(matrix: SparseMatrix, modulus: Modulus | None = None, detail: StrictBool = False) -> dict:
    """Certified kernel basis of a sparse rational matrix over Q, or over F_p for a prime modulus.
    Each basis vector has an identity block on the free columns and is checked exactly with AZ = 0.
    Returns the rank, kernel dimension and digests. detail=true adds the basis as sparse vectors.
    """
    return _call("kernel", locals())


@tool
def linear_solve(matrix: SparseMatrix, rhs: Vector, detail: StrictBool = False) -> dict:
    """Solve A x = b exactly over Q, or certify inconsistency with y such that y A = 0 and y b != 0.
    Supply rhs densely or as {"length": n, "entries": [[index, value], ...]}.
    Both outcomes are replayed exactly against the original system.
    """
    return _call("solve", locals())


@tool
def linear_gap(J: SparseMatrix, S: SparseMatrix, old_columns: Columns | None = None,
               detail: StrictBool = False) -> dict:
    """Certify gap = dim ker J - rank S when J S = 0, with representatives and dual functionals.
    With old_columns, also split the gap into the part inherited from the kernel of J
    restricted to those columns and the new part. Both parts are exact and sum to the gap.
    """
    return _call("gap", locals())


@tool
def linear_smith(matrix: SparseMatrix, detail: StrictBool = False) -> dict:
    """Smith normal form of an integer matrix with big integers: unimodular U and V with
    their inverses and U A V = D, each invariant dividing the next. Returns the rank,
    the invariant factor counts and the torsion. Rational entries are refused.
    """
    return _call("smith", locals())


@tool
def linear_lll(basis: Basis, delta: Delta | None = None, detail: StrictBool = False) -> dict:
    """LLL-reduce linearly independent integer rows with exact rationals, delta in (1/4, 1), default 3/4.
    The certificate is a unimodular transform U with B' = U B, size reduction |mu| <= 1/2 and
    the Lovasz condition, all checked exactly.
    """
    return _call("lll", locals())


@tool
def linear_check(certificate: dict[str, Any], matrix: SparseMatrix | None = None,
                 J: SparseMatrix | None = None, S: SparseMatrix | None = None,
                 rhs: Vector | None = None, old_columns: Columns | None = None,
                 basis: Basis | None = None) -> dict:
    """Replay an encabulator/linear-certificate-v1 document against the inputs it names.
    Supply matrix (rank, kernel, solve, smith), J and S (gap), rhs (solve) or basis (lll).
    Input digests in the certificate must match the supplied inputs.
    """
    return _call("check", locals())


EXAMPLES = {
    "linear_rank": {"matrix": {"rows": 2, "columns": 3, "entries": [[0, 0, 1], [0, 2, "1/2"], [1, 0, 2], [1, 2, 1]]}},
    "linear_kernel": {"matrix": {"rows": 1, "columns": 3, "entries": [[0, 0, 1], [0, 1, 1], [0, 2, 1]]},
                      "detail": True},
    "linear_solve": {"matrix": {"rows": 2, "columns": 2, "entries": [[0, 0, 1], [0, 1, 1], [1, 0, 1], [1, 1, 1]]},
                     "rhs": [1, 2]},
    "linear_gap": {"J": {"rows": 1, "columns": 4, "entries": [[0, 0, 1], [0, 1, 1]]},
                   "S": {"rows": 4, "columns": 1, "entries": [[0, 0, 1], [1, 0, -1]]},
                   "old_columns": [0, 1, 2]},
    "linear_smith": {"matrix": {"rows": 3, "columns": 3, "entries": [
        [0, 0, 2], [0, 1, 4], [0, 2, 4], [1, 0, -6], [1, 1, 6], [1, 2, 12],
        [2, 0, 10], [2, 1, -4], [2, 2, -16]]}},
    "linear_lll": {"basis": [[1, 1, 1], [-1, 0, 2], [3, 5, 6]]},
    "linear_check": {
        "certificate": {
            "format": "encabulator/linear-certificate-v1", "kind": "kernel",
            "matrix_sha256": "80a75468205a256aa92a2837be1c87fdaf11c49345833e28c1d38c70796f6592",
            "certificate": {"rank": 1, "prime": 2147483647, "minor": {"rows": [0], "columns": [0]},
                            "kernel": {"free_columns": [1], "vectors": [[[0, "-1"], [1, "1"]]]}}},
        "matrix": {"rows": 1, "columns": 2, "entries": [[0, 0, 1], [0, 1, 1]]}},
}
OPTIONAL = {name: "native" for name in EXAMPLES}
