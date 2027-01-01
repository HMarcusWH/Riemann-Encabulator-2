"""Stateless certified linear algebra over Q, F_p and Z on sparse inputs.

Every tool returns a short summary first: the result, the SHA-256 digests of
the inputs and of the certificate, and the replay by an independent checker.
Pass detail=true for the certificate itself when it fits the reply budget.
Larger inputs and certificates belong to the encabulator-linear command-line
tool, which reads and writes the same JSON forms.
"""

from fractions import Fraction
from functools import lru_cache
import importlib.util
import json
import math
import sys
from typing import Annotated, Any, Literal

from pydantic import ConfigDict, Field, StrictBool, StrictInt, StrictStr, with_config
from typing_extensions import NotRequired, TypedDict

from . import limits
from .bridge import native
from .failures import Code, ToolFailure
from .registry import ROOT, tool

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
Weight = Annotated[StrictStr, Field(max_length=2050, pattern=r"^(-?[1-9][0-9]*)(/[1-9][0-9]*)?$")]


@with_config(ConfigDict(extra="forbid", strict=True))
class BlockPartition(TypedDict):
    """encabulator/block-partition-v1: block_of[i] in [0, count) and a nonzero weight per slot."""
    format: Literal["encabulator/block-partition-v1"]
    count: Index
    block_of: Annotated[list[Index], Field(max_length=40000)]
    weights: Annotated[list[Weight], Field(max_length=40000)]
Columns = Annotated[list[Index], Field(max_length=1 << 16)]
Basis = Annotated[list[Annotated[list[Value], Field(min_length=1, max_length=256)]],
                  Field(min_length=1, max_length=256)]


def _call(op, args):
    result = native("linear", op, {k: v for k, v in args.items() if v is not None}, timeout=SECONDS)
    if result.get("checked") is not True:
        raise ValueError("The native checker did not confirm the certificate")
    result["verified"] = True
    if "certificate" in result and op in _REPLAY_INPUTS:
        required, optional = _REPLAY_INPUTS[op]
        replay = {k: v for k, v in args.items() if k in required | optional and v is not None}
        replay["certificate"] = result["certificate"]
        sizes, blocked = limits.replay_budget("linear_check", replay)
        if blocked:
            del result["certificate"]
            if result.get("delivery") == "inline":
                result["delivery"] = "omitted"
            result["certificate_omitted"] = (
                f"Replay needs {sizes['modern_bytes']} modern JSON-RPC bytes before extra metadata. "
                f"Run encabulator-linear {op.replace('_', '-')} with the original operands and options "
                "and --out CERT.json for offline replay."
            )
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
def linear_reduce(S: SparseMatrix, T: SparseMatrix, detail: StrictBool = False) -> dict:
    """Which combinations of the target columns T follow from the relation columns S over Q.
    S and T share one ordered row space. Returns g = rank [S T] - rank S, the g target
    columns kept as representatives, the targets that reduce individually and the count
    that do not. The certificate gives coefficients X with T = S X + U C, coordinates C and
    dual rows Y with Y S = 0 and Y U = I, all checked exactly on every row of S and T.
    A combination a of targets reduces exactly when C a = 0, with relation coefficients X a.
    """
    return _call("reduce", locals())


@tool
def linear_affine_support(matrix: SparseMatrix, rhs: Vector, charged_columns: Columns | None = None,
                          detail: StrictBool = False,
                          through_cost: Annotated[StrictInt, Field(ge=0, le=5)] | None = None) -> dict:
    """Minimize nonzero coefficients of Ax = rhs over Q in selected original columns.
    Charges default to all columns. An empty list charges none. The exact route covers
    charged freedom of dimension <= 2 after eliminating free columns. Feasible only
    certifies an upper bound. An inconsistent result includes a checked obstruction.
    Set through_cost to continue a feasible result by exclusion through a charged cost
    of 0 to 5. The separate continuation binds its bounds and solution to all rows.
    With detail, pass continuation.evidence and the incumbent certificate to linear_check.
    """
    operands = {"matrix": matrix, "rhs": rhs}
    if charged_columns is not None:
        operands["charged_columns"] = charged_columns
    result = _call("affine_support", dict(operands, detail=detail or through_cost is not None))
    if through_cost is None:
        return result
    incumbent = result.get("certificate")
    if not detail:
        result.pop("certificate", None)
        result.pop("certificate_omitted", None)
        result["delivery"] = "summary"
    if result["status"] != "feasible":
        return dict(result, continuation={"status": "not_needed"})
    if incumbent is None:
        return dict(result, continuation={"status": "open", "reason": "incumbent requires offline export"})
    c = _checker()
    try:
        # If the existing point costs k, excluding costs 0..k-1 already proves it optimal.
        cutoff = min(through_cost, max(0, result["objective"] - 1))
        reduction = _affine_reduction(matrix, rhs, charged_columns)
        evidence, replay = bounded_affine_support(matrix, rhs, incumbent, cutoff, charged_columns, reduction)
    except (ToolFailure, c.Refused) as exc:
        if isinstance(exc, ToolFailure) and exc.code not in (Code.UNAVAILABLE, Code.LIMIT, Code.CAPACITY, Code.TIMEOUT):
            raise
        return dict(result, continuation={"status": "open", "reason": str(exc)})
    except c.Rejected as exc:
        raise ToolFailure(Code.REJECTED, f"Affine continuation failed replay: {exc}") from None
    evidence.pop("incumbent")
    followup = {"status": replay["status"], "replay": replay, "through_cost": through_cost,
                "evidence_sha256": c.sha256(evidence)}
    result["continuation"] = followup
    if detail:
        _, blocked = limits.replay_budget("linear_check", dict(operands, certificate=incumbent, continuation=evidence))
        if not blocked and limits.result_bytes(result) + len(c.canonical(evidence)) + 32 <= limits.RESULT_LIMIT:
            followup["evidence"] = evidence
        else:
            followup["evidence_omitted"] = "Replay offline with bounded_affine_support and check_affine_window"
    return result


def _affine_reduction(matrix, rhs, charged):
    """Reduce the charged columns followed by b against the uncharged columns once."""
    if charged is None or len(charged) == matrix["columns"]:
        return None
    c, m, (b,) = _read(matrix, (rhs, "rows"))
    free = sorted(set(range(m.columns)) - set(charged))
    a = m.select(charged)
    entries = [[i, j, c.text(v)] for i, j, v in a.entries] + [[i, len(charged), v] for i, v in c.sparse_text(b)]
    targets = {"rows": m.rows, "columns": len(charged) + 1, "entries": sorted(entries)}
    relations = json.loads(m.select(free).canonical())
    reduced = linear_reduce(relations, targets, detail=True)
    if "certificate" not in reduced:
        raise ToolFailure(Code.LIMIT, "Free-column reduction needs offline export")
    return reduced["certificate"]["certificate"]


@tool
def linear_block_quotient(J: SparseMatrix, S: SparseMatrix, blocks: BlockPartition,
                          representative: Vector | None = None, charged_columns: Columns | None = None,
                          detail: StrictBool = False) -> dict:
    """Block totals of cycles of J modulo the moves S over Q, and the sparsest slot representatives.
    blocks assigns each column of J (a slot) to a block with a nonzero weight. When J is its
    weight times one column per block, the moves keep block totals and span every difference
    inside a block, ker J / im S is ker W for the compressed boundary W = J E, so
    gap = blocks - rank W. A representative v (a cycle of J) fixes a class: its minimum
    support is the number of nonzero block totals, and with charged_columns (default every
    slot; [] charges none) the charged minimum counts active blocks with every slot charged.
    With gap 1 the same minimum holds for every nonzero class; with gap 0 there is none; above
    1 it stays open. Scope: original slots modulo the supplied moves. When a structural
    condition fails the reply is not_applicable with the first failed condition and a checked
    ordinary gap.
    """
    return _call("block_quotient", locals())


# Exact operands for each replay route. In particular S is a relation matrix
# for reduce, the second factor for gap or exactness, and never an alias for T.
_REPLAY_INPUTS = {
    "rank": ({"matrix"}, set()),
    "kernel": ({"matrix"}, set()),
    "solve": ({"matrix", "rhs"}, set()),
    "smith": ({"matrix"}, set()),
    "lll": ({"basis"}, set()),
    "gap": ({"J", "S"}, {"old_columns"}),
    "exactness": ({"M", "S"}, set()),
    "reduce": ({"S", "T"}, set()),
    "affine_support": ({"matrix", "rhs"}, {"charged_columns", "continuation"}),
    "block_quotient": ({"J", "S", "blocks"}, {"representative", "charged_columns"}),
    "support": ({"matrix", "target"}, set()),
    "exclusion": ({"matrix", "target"}, set()),
    "lp": ({"matrix", "objective", "rhs"}, set()),
}


@tool
def linear_check(certificate: dict[str, Any], matrix: SparseMatrix | None = None,
                 J: SparseMatrix | None = None, S: SparseMatrix | None = None,
                 rhs: Vector | None = None, old_columns: Columns | None = None,
                 basis: Basis | None = None, target: Vector | None = None,
                 objective: Vector | None = None, T: SparseMatrix | None = None,
                 blocks: BlockPartition | None = None, representative: Vector | None = None,
                 charged_columns: Columns | None = None, M: SparseMatrix | None = None,
                 continuation: dict[str, Any] | None = None) -> dict:
    """Replay a linear-certificate-v1 against its original operands. Python can replay without Rust.

    Supply matrix for rank, kernel and smith, matrix and rhs for solve or affine_support,
    J and S for gap, M and S for exactness, S and T for reduce, basis for lll, matrix
    and target for support or exclusion, matrix, rhs and objective for lp, J, S and blocks
    for block_quotient. Preserve old_columns, representative and charged_columns when used.
    For an affine continuation also pass its evidence. A native rejection is final.
    """
    given = {k: v for k, v in locals().items() if v is not None and k != "certificate"}
    kind = certificate.get("kind")
    if not isinstance(kind, str) or kind not in _REPLAY_INPUTS:
        raise ToolFailure(Code.INVALID, "unknown linear certificate kind")
    required, optional = _REPLAY_INPUTS[kind]
    if not required <= given.keys() <= required | optional:
        raise ToolFailure(Code.INVALID, f"{kind} requires {sorted(required)} and allows only {sorted(optional)} as extras")
    given.pop("continuation", None)
    if kind not in ("support", "exclusion", "lp"):
        try:
            result = _call("check", dict(given, certificate=certificate))
        except ToolFailure as failure:
            # A missing optional executable can use independent exact replay.
            # Never reclassify a resource refusal, a timeout or a rejection.
            if failure.code != Code.UNAVAILABLE:
                raise
        else:
            if continuation is None:
                return result
            return _with_affine_replay(result, certificate, given, continuation)
    c = _checker()
    if kind == "reduce":
        inputs = {"matrix": S, "second": T}
    elif kind in ("gap", "exactness", "block_quotient"):
        inputs = {k: v for k, v in given.items() if k not in ("M", "J", "S")}
        inputs.update(matrix=M if kind == "exactness" else J, second=S)
    else:
        inputs = given
    # The independent dense transform and kernel checks need bounded arrays.
    # Their native equivalents are separately metered.
    if kind in ("rank", "kernel", "smith", "gap", "block_quotient", "affine_support"):
        for key in ("matrix", "second"):
            doc = inputs.get(key)
            if doc and max(doc["rows"], doc["columns"]) > 2048:
                raise ToolFailure(Code.LIMIT, "Python dense replay exceeds 2,048 rows or columns. Use the native checker.")
    try:
        replay = c.check(certificate, **inputs)
    except c.Refused as error:
        raise ToolFailure(Code.LIMIT, f"not checked: {error}. Replay offline with verification/check_linear.py") from None
    except (KeyError, TypeError, ValueError, IndexError, AttributeError, ArithmeticError) as error:
        raise ToolFailure(Code.REJECTED, f"certificate rejected: {error}") from None
    result = {"kind": kind, "checked": True, "verified": True, "replay": replay,
              "certificate_sha256": c.sha256(certificate), "checker": "python"}
    if continuation is None:
        return result
    return _with_affine_replay(result, certificate, given, continuation)


def _with_affine_replay(result, certificate, operands, continuation):
    c = _checker()
    try:
        c.exact_keys(continuation, ("exclusion", "hit", "reduction"), "continuation")
        proof = dict(continuation, incumbent=certificate)
        replay = c.check_affine_window(operands["matrix"], operands["rhs"], operands.get("charged_columns"), proof)
    except c.Refused as error:
        raise ToolFailure(Code.LIMIT, f"affine continuation not checked: {error}") from None
    except (KeyError, TypeError, ValueError, IndexError, AttributeError, ArithmeticError) as error:
        raise ToolFailure(Code.REJECTED, f"affine continuation rejected: {error}") from None
    return dict(result, continuation={"replay": replay, "evidence_sha256": c.sha256(continuation)})


@lru_cache(maxsize=1)
def _checker():
    """The packaged independent checker (Fraction arithmetic, no native code)."""
    name = "_encabulator_linear_checker"
    spec = importlib.util.spec_from_file_location(name, ROOT / "verification/check_linear.py")
    if not spec or not spec.loader:
        raise ToolFailure(Code.UNAVAILABLE, "Linear checker missing from installation")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _matrix_doc(matrix):
    if matrix is None:
        raise ToolFailure(Code.INVALID, "Supply the matrix")
    entries = [[i, j, v if isinstance(v, str) else str(v)] for i, j, v in matrix["entries"]]
    return {"rows": matrix["rows"], "columns": matrix["columns"], "entries": entries}


def _read(matrix, *vectors):
    c = _checker()
    try:
        m = c.Matrix(_matrix_doc(matrix))
        lengths = {"columns": m.columns, "rows": m.rows}
        values = [c.vector(_vector_doc(v), lengths[k]) for v, k in vectors]
    except (c.Rejected, KeyError, TypeError) as error:
        raise ToolFailure(Code.INVALID, str(error)) from None
    return c, m, values


def _vector_doc(v):
    if isinstance(v, list):
        return [x if isinstance(x, str) else str(x) for x in v]
    return {"length": v["length"], "entries": [[i, x if isinstance(x, str) else str(x)] for i, x in v["entries"]]}


def _envelope(c, kind, digests, body, detail, replay=None):
    """The certificate and its delivery fields.

    With detail, the certificate is inline only when it fits the detail limit and the actual
    replay call, linear_check with the certificate and the caller's documents in `replay`,
    fits the worker request limit. Otherwise it is omitted with a delivery record and an
    offline route; its digest and size are exact because the bytes were built.
    """
    certificate = {"format": c.CERTIFICATE_FORMAT, "kind": kind, **digests, "certificate": body}
    size = len(c.canonical(certificate))
    out = {"certificate_sha256": c.sha256(certificate), "certificate_bytes": size}
    if not detail:
        return certificate, out
    sizes, blocked = limits.replay_budget("linear_check", {"certificate": certificate, **(replay or {})})
    call = sizes["worker_bytes"]
    if size > limits.DETAIL_LIMIT:
        out["delivery"] = limits.offline("detail_limit", size, limits.DETAIL_LIMIT)
    elif blocked:
        out["delivery"] = limits.offline(*blocked)
    else:
        out["certificate"] = certificate
        out["delivery"] = {"status": "inline", "bytes": size, "replay_call_bytes": call,
                           "limit": limits.REQUEST_LIMIT}
        return certificate, out
    out["certificate_omitted"] = (f"the replay would need {out['delivery']['bytes']} bytes, over the "
                                  f"{out['delivery']['reason'].replace('_', ' ')}; export it offline")
    return certificate, out


def _eliminate(rows, columns, track=False):
    """Gauss-Jordan on Fraction rows over the first `columns` columns.

    Returns (pivot columns, reduced rows, trackers, order): order[k] is the
    original row that became pivot row k; trackers express each reduced row in
    the original rows when track is true.
    """
    a = [list(r) for r in rows]
    t = [[Fraction(int(i == k)) for k in range(len(rows))] for i in range(len(rows))] if track else None
    order = list(range(len(rows)))
    pivots, r = [], 0
    for c in range(columns):
        p = next((i for i in range(r, len(a)) if a[i][c]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        order[r], order[p] = order[p], order[r]
        if track:
            t[r], t[p] = t[p], t[r]
        inv = 1 / a[r][c]
        a[r] = [x * inv for x in a[r]]
        if track:
            t[r] = [x * inv for x in t[r]]
        for i in range(len(a)):
            if i != r and a[i][c]:
                f = a[i][c]
                a[i] = [x - f * y for x, y in zip(a[i], a[r])]
                if track:
                    t[i] = [x - f * y for x, y in zip(t[i], t[r])]
        pivots.append(c)
        r += 1
    return pivots, a, t, order


def _span_or_gain(columns, subset, z):
    """y with y D_S = z_S over the rows the subset meets, or v on S with D_S v = 0 and z.v != 0."""
    rows = sorted(set().union(*(columns[j].keys() for j in subset)))
    position = {u: k for k, u in enumerate(rows)}
    system = []
    for j in subset:
        row = [Fraction(0)] * (len(rows) + 1)
        for u, value in columns[j].items():
            row[position[u]] = value
        row[-1] = z[j]
        system.append(row)
    pivots, reduced, track, _ = _eliminate(system, len(rows), track=True)
    for i in range(len(pivots), len(reduced)):
        if reduced[i][-1]:
            return None, {j: w for j, w in zip(subset, track[i]) if w}
    y = {}
    for i, c in enumerate(pivots):
        if reduced[i][-1]:
            y[rows[c]] = reduced[i][-1]
    return y, None


@tool
def linear_support(matrix: SparseMatrix, target: Vector, max_size: Annotated[StrictInt, Field(ge=1, le=6)] = 4,
                   detail: StrictBool = False) -> dict:
    """Minimum support of v with D v = 0 and z.v != 0 among columns of D, with an exhaustion certificate.
    Subsets grow in size. Each smaller subset with z nonzero on it carries a row met by only one of
    its columns, or y with y D_S = z_S, so no smaller support exists. The found subset carries v.
    The Fraction checker replays everything. detail=true adds the certificate when it and its
    replay call fit the transport limits; otherwise a delivery record names the offline export.
    """
    return _support_core(matrix, target, max_size, detail)[1]


def bounded_affine_support(matrix, rhs, incumbent, through_cost, charged_columns=None, reduction=None):
    """Offline U5 continuation. For free columns supply R1's body for B and [A b].

    Excluding homogenized hits through k+1 rules out charged costs through k.
    Keep the complete exclusion even when the displayed MCP result would be trimmed.
    """
    if type(through_cost) is not int or not 0 <= through_cost <= 5:
        raise ValueError("the charged cutoff must be 0 through 5")
    c = _checker()
    D, z, _, _ = c.affine_window(matrix, rhs, charged_columns, reduction)
    # Every eligible set contains the last (homogenizing) column. Keep the
    # original U5 records when the complete search fits their replay budget.
    live = len({j for _, j, _ in D["entries"] if j != len(z) - 1})
    large = sum(math.comb(live, k) for k in range(through_cost + 1)) > c.EXCLUSION_VISITS
    if large and c.affine_incidence_allowed(m := c.Matrix(D)):
        proof, hit = _affine_incidence(c, m, z, through_cost + 1)
    else:
        proof, out = _exclude_core(D, z, through_cost + 1, False)
        hit = out.get("weights")
    evidence = {"incumbent": incumbent, "reduction": reduction, "exclusion": proof, "hit": hit}
    return evidence, c.check_affine_window(matrix, rhs, charged_columns, evidence)


def _affine_incidence(c, m, z, through_size):
    """Search charged supports by forcing each row seen exactly once to recur.

    At fixed size, branch on the least frequent singleton row. Any completion
    with all coefficients nonzero must use an incident column. Removing each
    option from later siblings assigns a completion to its first such column
    without requiring a global ordering on the other columns. Once there are
    no singleton rows, all unused columns are candidates. Only completed
    levels enter the exclusion, independently regenerated at replay.
    """
    import time
    last = m.columns - 1
    columns = [{} for _ in range(m.columns)]
    masks = [0] * m.columns
    incident = [0] * m.rows
    available = 0
    for i, j, v in m.entries:
        columns[j][i] = v
        masks[j] |= 1 << i
        if j != last:
            incident[i] |= 1 << j
            available |= 1 << j
    width = max((x.bit_count() for x in masks[:-1]), default=0)
    visits = candidates = leaves = 0
    # Reserve time for independent replay inside the worker.
    deadline = time.monotonic() + EXCLUDE_SECONDS / 2

    class Interrupted(Exception):
        pass

    def search(path, seen, single, unused, left):
        nonlocal visits, candidates, leaves
        if single.bit_count() > left * width:
            return None
        visits += 1
        if visits > c.EXCLUSION_VISITS:
            raise Interrupted
        if left == 0:
            leaves += 1
            if leaves > c.AFFINE_LEAVES or time.monotonic() >= deadline:
                raise Interrupted
            return _span_or_gain(columns, path, z)[1]

        pool = unused
        rows = single
        while rows and pool:
            bit = rows & -rows
            rows ^= bit
            options = incident[bit.bit_length() - 1] & unused
            if left == 1:
                pool &= options
            elif options.bit_count() < pool.bit_count():
                pool = options
        while pool:
            candidates += 1
            if candidates > c.AFFINE_CANDIDATES or (candidates % 1024 == 0 and time.monotonic() >= deadline):
                raise Interrupted
            bit = pool & -pool
            pool ^= bit
            unused ^= bit
            j = bit.bit_length() - 1
            mask = masks[j]
            remaining = (single & ~mask) | (mask & ~seen)
            hit = search(path + (j,), seen | mask, remaining, unused, left - 1)
            if hit is not None:
                return hit
        return None

    levels, weights = [], None
    for size in range(1, through_size + 1):
        start, previous = visits, leaves
        try:
            hit = search((last,), masks[last], masks[last], available, size - 1)
        except Interrupted:
            break
        if hit is not None:
            weights = [[j, c.text(v)] for j, v in sorted(hit.items())]
            break
        levels.append({"size": size, "visits": visits - start, "leaves": leaves - previous})
    proof = {"format": c.CERTIFICATE_FORMAT, "kind": "affine_exclusion",
             "matrix_sha256": m.digest(), "target_sha256": c.sha256(c.sparse_text(z)),
             "certificate": {"format": c.AFFINE_EXCLUSION_FORMAT, "through_size": len(levels), "levels": levels}}
    return proof, weights


def _subsets(c, columns, owner, z, live, size):
    """The eligible subsets of one size in the canonical U1 order, each with its decision.

    Yields (subset, kind, data): ("single", row) for a row met exactly once, ("span", y)
    with y D_S = z_S, or ("gain", v) with D v = 0 and z.v != 0 on the subset. A pure
    enumerator: linear_support and linear_exclude record its output differently.
    """
    for subset in c.eligible_subsets(live, z, size):
        row = c.single_row(owner, subset)
        if row is not None:
            yield subset, "single", row
            continue
        y, v = _span_or_gain(columns, subset, z)
        yield (subset, "gain", v) if v is not None else (subset, "span", y)


def _support_setup(c, m, z):
    columns = [dict() for _ in range(m.columns)]
    for i, j, v in m.entries:
        columns[j][i] = v
    owner = c.supports(m)
    dead = [j for j in range(m.columns) if not owner[j] and z[j]]
    live = [j for j in range(m.columns) if owner[j]]
    return columns, owner, dead, live


def _support_core(matrix, target, max_size, detail):
    """The full certificate and the tool result, before any transport trimming."""
    c, m, (z,) = _read(matrix, (target, "columns"))
    columns, owner, dead, live = _support_setup(c, m, z)
    found, records, counts = None, [], []
    if dead:
        found = {dead[0]: Fraction(1)}
    size = visited = record_bytes = 0
    while found is None and size < max_size:
        size += 1
        level, tested = [], 0
        for _, kind, data in _subsets(c, columns, owner, z, live, size):
            if visited >= c.EXCLUSION_VISITS:
                raise ToolFailure(Code.LIMIT, f"Support work exhausted at size {size}. "
                                  "Use linear_exclude for the completed levels.")
            visited += 1
            tested += 1
            if kind == "gain":
                found = data
                break
            if size < max_size:  # no later witness can need the last level
                record = (["single", data] if kind == "single"
                          else ["span", [[u, c.text(q)] for u, q in sorted(data.items())]])
                record_bytes += len(c.canonical(record)) + 1
                if record_bytes > EXCLUDE_BYTES:
                    raise ToolFailure(Code.LIMIT, f"Support records exceed the byte budget at size {size}. "
                                      "Use linear_exclude for compact replay.")
                level.append(record)
        if found is None:
            records += level
            counts.append(tested)
    if found is None:
        raise ToolFailure(Code.LIMIT, f"No support up to size {max_size}; every smaller subset was excluded. "
                          "Raise max_size, or use linear_exclude for a reusable exclusion record")
    support = sorted(found)
    body = {"support": support, "weights": [[j, c.text(found[j])] for j in support],
            "exhaustion": records, "counts": counts}
    digests = {"matrix_sha256": m.digest(), "target_sha256": c.sha256(c.sparse_text(z))}
    certificate, out = _envelope(c, "support", digests, body, detail, {"matrix": matrix, "target": target})
    replay = c.check(certificate, matrix=_matrix_doc(matrix), target=_vector_doc(target))
    return certificate, {"support": support, "weights": body["weights"], "size": len(support), "counts": counts,
                         "replay": replay, "checked": True, "verified": True, **digests, **out}


# Producer budgets for linear_exclude. Work matches the default replay limit, so every
# completed record can be replayed by check_linear.py as shipped. Time stops well inside
# the 90 s worker deadline, so a stopped search still reports its last completed level.
EXCLUDE_SECONDS = 60.0
EXCLUDE_BYTES = 16 * 1024 * 1024


@tool
def linear_exclude(matrix: SparseMatrix, target: Vector, through_size: Annotated[StrictInt, Field(ge=1, le=6)],
                   detail: StrictBool = False) -> dict:
    """Exclude, level by level, every support of size <= through_size of v with D v = 0 and z.v != 0.
    status "excluded_through": no such support of size at most excluded_through; larger supports
    are not addressed. status "hit": a verified vector whose size is the minimum, with every smaller
    size excluded. status "open": the work, time or size budget stopped the search before a level
    finished; excluded_through is the last completed level. Each completed level is a compact
    encabulator/support-exclusion-v1 record: only subsets without a row met once carry a span
    exception, by ordinal. The Fraction checker replays it with linear_check.
    """
    return _exclude_core(matrix, target, through_size, detail)[1]


def _exclude_core(matrix, target, through_size, detail, seconds=None, work=None, size_limit=None):
    """The exclusion certificate and the tool result. The keyword budgets exist for tests."""
    import time
    seconds = EXCLUDE_SECONDS if seconds is None else seconds
    work = _checker().EXCLUSION_VISITS if work is None else work
    size_limit = EXCLUDE_BYTES if size_limit is None else size_limit
    c, m, (z,) = _read(matrix, (target, "columns"))
    columns, owner, dead, live = _support_setup(c, m, z)
    stop = time.monotonic() + seconds
    quiet = sum(1 for j in live if not z[j])
    levels, hit, stopped, visited, size = [], None, None, 0, 0
    if dead:
        hit = {dead[0]: Fraction(1)}
    while hit is None and stopped is None and len(levels) < through_size:
        k = len(levels) + 1
        count = c.eligible(len(live), quiet, k)
        if visited + count > work:
            stopped = {"reason": "work", "at_size": k, "eligible": count, "remaining": work - visited}
            break
        exceptions, ordinal = [], 0
        for subset, kind, data in _subsets(c, columns, owner, z, live, k):
            if kind == "gain":
                hit = data
                break
            if kind == "span":
                record = [ordinal, [[u, c.text(q)] for u, q in sorted(data.items())]]
                size += len(json.dumps(record, separators=(",", ":"))) + 1
                exceptions.append(record)
            ordinal += 1
            if size > size_limit:
                stopped = {"reason": "bytes", "at_size": k, "visited": ordinal, "limit": size_limit}
                break
            # Consecutive readings can coincide on coarse clocks. A deadline
            # reached exactly has already exhausted the time budget.
            if ordinal % 256 == 0 and time.monotonic() >= stop:
                stopped = {"reason": "time", "at_size": k, "visited": ordinal, "limit_seconds": seconds}
                break
        if hit is not None or stopped is not None:
            break
        visited += count
        levels.append({"size": k, "eligible": count, "span_exceptions": exceptions})
    body = {"format": c.EXCLUSION_FORMAT, "through_size": len(levels), "levels": levels}
    digests = {"matrix_sha256": m.digest(), "target_sha256": c.sha256(c.sparse_text(z))}
    certificate, out = _envelope(c, "exclusion", digests, body, detail, {"matrix": matrix, "target": target})
    replay = c.check(certificate, matrix=_matrix_doc(matrix), target=_vector_doc(target))
    result = {"excluded_through": len(levels), "through_size": through_size, "verified": True,
              "levels": [{"size": lv["size"], "eligible": lv["eligible"], "span_exceptions": len(lv["span_exceptions"])}
                         for lv in levels],
              "replay": replay, "checked": True, **digests, **out}
    if hit is not None:
        support = sorted(hit)
        weights = [0] * m.columns
        for j in support:
            weights[j] = hit[j]
        if any(m.apply(weights)) or not c.dot(z, weights):
            raise ToolFailure(Code.FAILED, "the support vector failed its exact check")
        result.update(status="hit", support=support, size=len(support),
                      weights=[[j, c.text(hit[j])] for j in support],
                      scope=f"minimum: a support of size {len(support)} exists and every smaller size is excluded")
    elif stopped is not None:
        result.update(status="open", stopped=stopped,
                      scope=f"interrupted: sizes through {len(levels)} are excluded; size {stopped['at_size']} "
                            "and above are not decided")
    else:
        result.update(status="excluded_through",
                      scope=f"no support of size at most {through_size}; larger supports are not addressed")
    return certificate, result


def _exact_basis(m, candidates):
    """Rows R and columns B (from candidates, greedily in order) with A[R, B] nonsingular."""
    where = {j: k for k, j in enumerate(candidates)}
    dense = [[Fraction(0)] * len(candidates) for _ in range(m.rows)]
    for i, j, v in m.entries:
        if j in where:
            dense[i][where[j]] = v
    pivots, _, _, order = _eliminate(dense, len(candidates))
    return order[:len(pivots)], [candidates[k] for k in pivots]


def _solve_square(rows_matrix, rhs):
    n = len(rows_matrix)
    pivots, reduced, _, _ = _eliminate([r + [b] for r, b in zip(rows_matrix, rhs)], n)
    if len(pivots) != n:
        return None
    return [reduced[i][-1] for i in range(n)]


def _certify_optimal(m, cost, b, proposal):
    """Exact primal and dual points from the proposer's basis, or None when they fail the checks.

    The basis takes the positive columns first, then columns by the proposer's reduced cost, so a
    degenerate optimum is completed by columns that keep the dual feasible.
    """
    n = m.columns
    x_float, reduced = list(proposal.x), list(proposal.lower.marginals)
    positive = sorted((j for j in range(n) if x_float[j] > 1e-9), key=lambda j: -x_float[j])
    chosen = set(positive)
    candidates = positive + sorted((j for j in range(n) if j not in chosen), key=lambda j: abs(reduced[j]))
    rows, basis = _exact_basis(m, candidates[: len(positive) + m.rows])
    if len(basis) != len(rows):
        return None
    cell = {(i, j): v for i, j, v in m.entries}
    square = [[cell.get((i, j), Fraction(0)) for j in basis] for i in rows]
    xb = _solve_square(square, [b[i] for i in rows])
    yr = _solve_square([list(col) for col in zip(*square)], [cost[j] for j in basis])
    if xb is None or yr is None or any(v < 0 for v in xb):
        return None
    x = [Fraction(0)] * n
    for j, v in zip(basis, xb):
        x[j] = v
    y = [Fraction(0)] * m.rows
    for i, v in zip(rows, yr):
        y[i] = v
    if m.apply(x) != b or any(r > q for r, q in zip(m.apply_left(y), cost)):
        return None
    return x, y


def _highs(m, cost, b):
    """A floating proposal from SciPy HiGHS, or None when the data do not convert to finite floats."""
    try:
        import numpy as np
        from scipy.optimize import linprog
        from scipy.sparse import csr_matrix
    except ImportError:
        raise ToolFailure(Code.UNAVAILABLE, "linear_program proposes with SciPy HiGHS ([full] extra)") from None
    try:
        values = [float(v) for _, _, v in m.entries]
        c_float, b_float = [float(v) for v in cost], [float(v) for v in b]
    except OverflowError:
        return None
    if not all(math.isfinite(v) for v in values + c_float + b_float):
        return None
    A = csr_matrix((values, ([i for i, _, _ in m.entries], [j for _, j, _ in m.entries])), shape=(m.rows, m.columns))
    result = linprog(np.array(c_float), A_eq=A, b_eq=np.array(b_float),
                     bounds=(0, None), method="highs",
                     options={"primal_feasibility_tolerance": 1e-10, "dual_feasibility_tolerance": 1e-10})
    return result


def _normalized(c, m, b):
    """Divide each row and its right side exactly by the largest absolute entry (1 for a zero row).

    Row scaling keeps the primal points and reduced costs, so a basis proposed for the scaled
    program is certified again on the original rationals.
    """
    first = [None] * m.rows
    for i, _, v in m.entries:
        first[i] = abs(v) if first[i] is None else max(first[i], abs(v))
    scale = [max(f or Fraction(0), abs(v)) or Fraction(1) for f, v in zip(first, b)]
    entries = [[i, j, c.text(v / scale[i])] for i, j, v in m.entries]
    return c.Matrix({"rows": m.rows, "columns": m.columns, "entries": sorted(entries)}), \
        [v / s for v, s in zip(b, scale)]


def _zero_cost_point(c, m, b):
    """An exact x >= 0 with A x = b from a zero-cost proposal, or None."""
    zero = [Fraction(0)] * m.columns
    for normalize in (False, True):
        mm, bb = _normalized(c, m, b) if normalize else (m, b)
        proposal = _highs(mm, zero, bb)
        if proposal is not None and proposal.status == 0:
            found = _certify_optimal(m, zero, b, proposal)
            if found is not None:
                return found[0]
    return None


def _unbounded(c, m, cost, b):
    """("unbounded", base, ray), ("infeasible", farkas) or None when no exact witness is found.

    The ray solves A d = 0, cost.d = -1, d >= 0: any strictly improving ray over Q scales to it.
    A zero right side with a zero column of negative cost is decided at once.
    """
    if not any(b):
        live = {j for _, j, _ in m.entries}
        for j, q in enumerate(cost):
            if q < 0 and j not in live:
                ray = [Fraction(0)] * m.columns
                ray[j] = Fraction(1)
                return "unbounded", [Fraction(0)] * m.columns, ray
    base = [Fraction(0)] * m.columns if not any(b) else _zero_cost_point(c, m, b)
    if base is None:
        y = _farkas(c, m, b)
        return ("infeasible", y) if y is not None else None
    entries = [[i, j, c.text(v)] for i, j, v in m.entries] + [[m.rows, j, c.text(q)] for j, q in enumerate(cost) if q]
    stacked = c.Matrix({"rows": m.rows + 1, "columns": m.columns, "entries": sorted(entries)})
    ray = _zero_cost_point(c, stacked, [Fraction(0)] * m.rows + [Fraction(-1)])
    if ray is None:
        return None
    return "unbounded", base, ray


def _proposal(c, m, cost, b):
    """Propose with HiGHS, retry once on exactly normalized rows, and certify on the original rationals.

    Returns (body, report). body is None when no exact certificate was found; the program's
    status then stays open, whatever the floating solver said.
    """
    report = []
    for label in ("original", "normalized"):
        mm, bb = (m, b) if label == "original" else _normalized(c, m, b)
        proposal = _highs(mm, cost, bb)
        status = None if proposal is None else int(proposal.status)
        report.append({"attempt": label, "proposer_status": status})
        if status == 0:
            found = _certify_optimal(m, cost, b, proposal)
            if found is not None:
                x, y = found
                return {"kind": "optimal", "primal": c.sparse_text(x), "dual": c.sparse_text(y),
                        "value": c.text(c.dot(cost, x))}, report
        elif status == 2:
            y = _farkas(c, m, b)
            if y is not None:
                return {"kind": "infeasible", "dual": c.sparse_text(y)}, report
        elif status == 3:
            found = _unbounded(c, m, cost, b)
            if found is not None and found[0] == "unbounded":
                return {"kind": "unbounded", "primal": c.sparse_text(found[1]), "ray": c.sparse_text(found[2])}, report
            if found is not None:
                return {"kind": "infeasible", "dual": c.sparse_text(found[1])}, report
        report[-1]["certified"] = False
    return None, report


def _rational_lp(c, m, cost, b):
    """Bounded two-phase simplex. The caller still replays the original LP certificate.

    Start with one artificial variable per equation. Their tableau columns
    track the row operations for the dual, including after dropping redundant
    rows. Bland's rule breaks both entering and leaving ties deterministically.
    """
    n, h = m.columns, m.rows
    if n > 24 or h > 16:
        raise ToolFailure(Code.LIMIT, "Exact simplex supports at most 16 rows and 24 columns")
    signs = [1 if v >= 0 else -1 for v in b]
    rows = [[signs[i] * q for q in row] + [Fraction(i == j) for j in range(h)] + [abs(b[i])]
            for i, row in enumerate(_dense(m))]
    basis = list(range(n, n+h))
    pivots = 0

    def pivot(i, j):
        nonlocal pivots
        if pivots >= 512:
            raise ToolFailure(Code.LIMIT, "Exact LP pivot budget exhausted")
        pivots += 1
        d = rows[i][j]
        rows[i] = [q / d for q in rows[i]]
        for r, row in enumerate(rows):
            if r != i and row[j]:
                rows[r] = [a - row[j] * t for a, t in zip(row, rows[i])]
        if any(max(q.numerator.bit_length(), q.denominator.bit_length()) > 8192 for row in rows for q in row):
            raise ToolFailure(Code.LIMIT, "Exact LP tableau growth limit exceeded")
        basis[i] = j

    def optimize(prices):
        while True:
            basic = [(prices[k], row) for k, row in zip(basis, rows) if prices[k]]
            j = next((j for j, q in enumerate(prices) if sum(p * row[j] for p, row in basic) > q), None)
            if j is None:
                # The multipliers use the original row signs, including in phase one.
                return None, [signs[i] * sum((p * row[n+i] for p, row in basic), Fraction(0))
                              for i in range(h)]
            leave = min(((row[-1] / row[j], k, i) for i, (k, row) in enumerate(zip(basis, rows))
                         if row[j] > 0), default=None)
            if leave is None:
                return j, None
            pivot(leave[2], j)

    entering, dual = optimize([0] * n + [1] * h)
    if entering is not None:
        raise ToolFailure(Code.FAILED, "Artificial LP unexpectedly has a negative ray")
    if any(row[-1] for k, row in zip(basis, rows) if k >= n):
        return {"kind": "infeasible", "dual": c.sparse_text([-v for v in dual])}

    # Pivot basic artificials out at zero, or discard a zero original equation.
    for i in reversed(range(len(rows))):
        if basis[i] >= n:
            j = next((j for j in range(n) if rows[i][j]), None)
            if j is None:
                rows.pop(i)
                basis.pop(i)
            else:
                pivot(i, j)
    entering, dual = optimize(cost)
    x = [Fraction(0)] * n
    for j, row in zip(basis, rows):
        x[j] = row[-1]
    if entering is None:
        return {"kind": "optimal", "primal": c.sparse_text(x), "dual": c.sparse_text(dual),
                "value": c.text(c.dot(cost, x))}
    ray = [Fraction(0)] * n
    ray[entering] = Fraction(1)
    for j, row in zip(basis, rows):
        ray[j] = -row[entering]
    return {"kind": "unbounded", "primal": c.sparse_text(x), "ray": c.sparse_text(ray)}


def _decide(c, m, cost, b):
    if not m.columns or not m.rows:
        # Empty shapes are legal in the sparse LP, but unsupported by HiGHS.
        if any(b):
            i = next(i for i, q in enumerate(b) if q)
            return {"kind": "infeasible", "dual": [[i, "-1" if b[i] > 0 else "1"]]}, []
        j = next((j for j, q in enumerate(cost) if q < 0), None)
        if j is not None:
            return {"kind": "unbounded", "primal": [], "ray": [[j, "1"]]}, []
        return {"kind": "optimal", "primal": [], "dual": [], "value": "0"}, []
    if not any(b) and all(q >= 0 for q in cost):
        # The zero point and zero dual meet, even above the simplex fallback cap.
        return {"kind": "optimal", "primal": [], "dual": [], "value": "0"}, [{"attempt": "zero_pair"}]
    # Small exact tableaux cost less than importing the optional numerical
    # proposer in a fresh worker. The original certificate checks still run.
    if m.rows <= 8 and m.columns <= 12:
        try:
            return _rational_lp(c, m, cost, b), [{"attempt": "rational_simplex"}]
        except ToolFailure as failure:
            if failure.code != Code.LIMIT:
                raise
            # Do not repeat an exhausted simplex search if HiGHS also misses.
            try:
                body, attempts = _proposal(c, m, cost, b)
            except ToolFailure as fallback:
                if fallback.code != Code.UNAVAILABLE:
                    raise
                raise failure from fallback
            if body is None:
                raise
            return body, [{"attempt": "rational_simplex", "limited": True}, *attempts]
    try:
        body, attempts = _proposal(c, m, cost, b)
    except ToolFailure as failure:
        if failure.code != Code.UNAVAILABLE or m.rows > 16 or m.columns > 24:
            raise
        body, attempts = None, [{"attempt": "highs", "available": False}]
    if body is None and m.rows <= 16 and m.columns <= 24:
        body = _rational_lp(c, m, cost, b)
        attempts.append({"attempt": "rational_simplex"})
    return body, attempts


def _program(m, cost, b):
    return {"objective": [c_text(v) for v in cost],
            "constraints": [[c_text(v) for v in row] for row in _dense(m)], "rhs": [c_text(v) for v in b]}


def c_text(q):
    return _checker().text(q)


def _dense(m):
    out = [[Fraction(0)] * m.columns for _ in range(m.rows)]
    for i, j, v in m.entries:
        out[i][j] = v
    return out


@tool
def linear_program(objective: Vector, constraints: SparseMatrix, rhs: Vector, detail: StrictBool = False,
                   sparse: StrictBool = False, sparse_goal: dict[str, Any] | None = None,
                   sparse_policy: dict[str, Any] | None = None) -> dict:
    """Exact standard-form LP: minimize c.x subject to A x = b, x >= 0, with up to 1,024 columns.
    An exact simplex runs first up to 8 rows and 12 columns. SciPy HiGHS only proposes.
    A rational simplex fallback handles up to 16 rows and 24
    columns without SciPy or after inconclusive proposals, subject to a 512-pivot cap. Exact
    rational solves on the original data give an optimum (A x = b, x >= 0, A^T y <= c,
    c.x = b.y), a Farkas y (A^T y >= 0, b.y < 0) or unboundedness (a feasible point and a ray
    d >= 0 with A d = 0, c.d < 0). Without such a certificate the status stays open. The
    certificate is then exported as a proof-v1 packet and replayed under the version 2 linear
    policy. Set sparse=true to prepare a separate sparse proof, detail=true to include it.
    For sparse admission also supply an independently retained sparse_goal and sparse_policy.
    Each admission has its own status and leaves the exact LP verdict unchanged.
    """
    if (sparse_goal is None) != (sparse_policy is None) or (not sparse and sparse_goal is not None):
        raise ToolFailure(Code.INVALID, "Sparse admission requires sparse=true, sparse_goal and sparse_policy")
    _, data, result = _program_core(objective, constraints, rhs, detail)
    if sparse:
        result["sparse_proof"] = _sparse_stage(*data, detail, sparse_goal, sparse_policy)
        if limits.result_bytes(result) > limits.RESULT_LIMIT:
            result = limits.fit_result(result, [(("proof", "document"), ("proof", "delivery")),
                                                (("proof", "goal"), ("proof", "delivery")),
                                                (("certificate",), ("delivery",)),
                                                (("sparse_proof", "document"), ("sparse_proof", "delivery"))])
    return result


@with_config(ConfigDict(extra="forbid", strict=True))
class LinearProgram(TypedDict):
    objective: Vector
    constraints: SparseMatrix
    rhs: Vector


@tool
def linear_program_batch(items: Annotated[list[LinearProgram], Field(min_length=1, max_length=8)],
                         detail: StrictBool = False) -> dict:
    """Solve 1–8 standard-form LPs in order. Each has its own exact check and proof admission.
    Rows accept objective, constraints and rhs. A failed operation stops the batch. Split large replies.
    """
    if not 1 <= len(items) <= 8:
        raise ToolFailure(Code.INVALID, "Expected 1 to 8 linear programs")
    out = {"results": []}
    for item in items:
        out["results"].append(linear_program(**item, detail=detail))
        if limits.result_bytes(out) > limits.RESULT_LIMIT:
            raise ToolFailure(Code.LIMIT, "Combined LP results exceed 512 KiB. Split the batch.")
    return out


def _sparse_document(m, cost, b, body):
    """Construct the opt-in proof directly from checked operands, never the dense grid."""
    program = {"objective": [c_text(v) for v in cost], "rhs": [c_text(v) for v in b],
               "constraints": {"rows": m.rows, "columns": m.columns,
                               "entries": [[i, j, c_text(v)] for i, j, v in m.entries]}}
    steps, statement = _proof(m, cost, b, body, program=program)
    return {"format": "encabulator/sparse-linear-proof-v1", "statement": statement,
            "witness": steps["steps"][1]["witness"]}


def _sparse_stage(m, cost, b, body, detail, goal, policy):
    from .research_linear import verify_sparse_linear
    oracle = _load_oracle()
    doc = _sparse_document(m, cost, b, body)
    wire = oracle.canonical(doc)
    out = {"status": "prepared", "established": False, "proofSha256": hashlib_sha256(wire), "bytes": len(wire)}
    if goal is None:
        # Size a minimal future request only. Never feed an inferred goal into admission.
        statement = doc["statement"]
        example = {"proof": doc, "goal": {"format": "encabulator/sparse-linear-goal-v1", "statement": statement},
                   "policy": {"format": "encabulator/sparse-linear-policy-v1", "allowedTypes": [statement["type"]]}}
        sizes, blocked = limits.replay_budget("verify_sparse_linear", example)
        out.update(minimum_replay_call_bytes=sizes["worker_bytes"], requires=["sparse_goal", "sparse_policy"])
    else:
        request = {"proof": doc, "goal": goal, "policy": policy}
        sizes, blocked = limits.replay_budget("verify_sparse_linear", request)
        out["replay_call_bytes"] = sizes["worker_bytes"]
        try:
            receipt = verify_sparse_linear(**request)
        except ToolFailure as error:
            out.update(status="rejected" if error.code == Code.REJECTED else "unavailable",
                       reason=str(error), code=error.code)
        else:
            if receipt.get("status") == "established" and receipt.get("proofSha256") == out["proofSha256"]:
                out.update(status="established", established=True, receipt=receipt)
            else:
                out.update(status="rejected", code=Code.REJECTED, reason="Unexpected sparse replay receipt")
    if not detail:
        out["delivery"] = {"status": "not_requested"}
    elif blocked or len(wire) > limits.DETAIL_LIMIT:
        route = limits.OFFLINE_ROUTE + " --sparse-goal GOAL.json --sparse-policy POLICY.json"
        out["delivery"] = (limits.offline(*blocked, route=route)
                           if blocked else
                           limits.offline("detail_limit", len(wire), limits.DETAIL_LIMIT, route))
    else:
        out["document"] = doc
        out["delivery"] = {"status": "inline", "bytes": len(wire)}
    return out


def _program_core(objective, constraints, rhs, detail, *, dense_export=True):
    """The full certificate, the exact data and body, and the tool result."""
    if constraints["columns"] > 1024 or constraints["rows"] > 1024:
        raise ToolFailure(Code.LIMIT, "At most 1,024 rows and columns")
    c, m, (cost, b) = _read(constraints, (objective, "columns"), (rhs, "rows"))
    body, attempts = _decide(c, m, cost, b)
    if body is None:
        raise ToolFailure(Code.REJECTED, "No exact certificate was found, so the program's status stays open "
                          f"(proposer attempts: {json.dumps(attempts)})")
    digests = {"matrix_sha256": m.digest(), "objective_sha256": c.sha256(c.sparse_text(cost)),
               "rhs_sha256": c.sha256(c.sparse_text(b))}
    certificate, out = _envelope(c, "lp", digests, body, detail,
                                 {"matrix": constraints, "rhs": rhs, "objective": objective})
    replay = c.check(certificate, matrix=_matrix_doc(constraints), rhs=_vector_doc(rhs),
                     objective=_vector_doc(objective))
    result = {"status": body["kind"], "replay": replay, "checked": True, "verified": True,
              "route": attempts[-1]["attempt"] if attempts else "empty_shape", **digests, **out}
    if body["kind"] == "optimal":
        result["value"] = body["value"]
    if dense_export:
        result["proof"] = _proof_stage(m, cost, b, body, detail)
    return certificate, (m, cost, b, body), limits.fit_result(result, [(("proof", "document"), ("proof", "delivery")),
                                      (("proof", "goal"), ("proof", "delivery")),
                                      (("certificate",), ("delivery",))])


def _dense_wire_sizes(m, cost, b, body):
    """Count both canonical matrix occurrences exactly without allocating the dense grid."""
    program = {"objective": [c_text(v) for v in cost], "constraints": [], "rhs": [c_text(v) for v in b]}
    skeleton, goal = _proof(m, cost, b, body, program=program)
    extra = sum(len(c_text(v)) - 1 for _, _, v in m.entries)

    def growth(depth):
        # Replace [] at the given depth with m.rows rows. Each row has n quoted
        # zeros, plus the extra characters of the stored nonzeros.
        if not m.rows:
            return 0
        row = 2 * (depth + 1) + 2
        if m.columns:
            row += 2 * (depth + 1) + m.columns * (2 * (depth + 2) + 5)
        return 2 * depth + m.rows * (2 + row) + extra

    def size(value):
        return len(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2).encode()) + 1

    return size(skeleton) + growth(3) + growth(4), size(goal) + growth(2)


def _proof_stage(m, cost, b, body, detail):
    """Export the proof-v1 packet and replay it under the v2 policy, reporting each stage separately."""
    import hashlib
    oracle = _load_oracle()
    estimate, goal_size = _dense_wire_sizes(m, cost, b, body)
    if max(estimate, goal_size) > oracle.MAX_BYTES:
        return {"policy": oracle.LINEAR_POLICY, "established": False, "bytes": estimate, "goalBytes": goal_size,
                "admission": {"status": "rejected", "reason": "proof-v1 wire ceiling exceeded"},
                "delivery": limits.offline("wire_limit", estimate + goal_size, oracle.MAX_BYTES)
                            if detail else {"status": "not_requested"},
                "export": {"status": "omitted", "reason": "dense_size_preflight", "estimated_bytes": estimate,
                           "limit": oracle.MAX_BYTES}}
    proof, statement = _proof(m, cost, b, body)
    wire = (json.dumps(proof, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    goal = (json.dumps(statement, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    out = {"policy": oracle.LINEAR_POLICY, "proofSha256": hashlib.sha256(wire).hexdigest(),
           "goalSha256": hashlib.sha256(goal).hexdigest(), "bytes": len(wire), "goalBytes": len(goal)}
    policy = {"format": oracle.LINEAR_POLICY, "allowedAssumptions": [], "allowedRules": list(oracle.LINEAR_RULES),
              "limits": dict(oracle.LINEAR_LIMITS)}
    try:
        oracle.replay(proof, statement, linear_policy=policy)
    except (oracle.ReplayError, OverflowError, MemoryError) as error:
        # The exact certificate above stands; only admission under the policy failed.
        out.update(established=False, admission={"status": "rejected", "reason": str(error)[:320]})
    else:
        out.update(established=True, admission={"status": "passed"})
    if not detail:
        out["delivery"] = {"status": "not_requested"}
    elif len(wire) + len(goal) <= limits.DETAIL_LIMIT:
        out["document"], out["goal"] = proof, statement
        out["delivery"] = {"status": "inline", "bytes": len(wire) + len(goal), "limit": limits.DETAIL_LIMIT}
    else:
        out["delivery"] = limits.offline("detail_limit", len(wire) + len(goal), limits.DETAIL_LIMIT)
    return out


@with_config(ConfigDict(extra="forbid", strict=True))
class LabelledRow(TypedDict):
    """One equation: a distinct id, sparse [column, value] coefficients and its right side."""
    id: Annotated[StrictStr, Field(pattern=r"^[A-Za-z0-9_.:-]{1,64}$")]
    coefficients: Annotated[list[Pair], Field(max_length=1024)]
    rhs: Value


@tool
def linear_conflict(rows: Annotated[list[LabelledRow], Field(min_length=1, max_length=128)],
                    columns: Annotated[StrictInt, Field(ge=1, le=1024)],
                    protected: Annotated[list[StrictStr], Field(max_length=128)] = [],
                    repair: Literal["none", "rhs_one"] = "rhs_one", smallest: StrictBool = False,
                    detail: StrictBool = False) -> dict:
    """Explain an inconsistent exact system A x = b in its original row labels, and locate one-edit repairs.

    Returns a checked point when the rows are consistent. Otherwise starts from a left witness
    (y A = 0, y b = -1), deletes rows only when the rest stays inconsistent, and proves the
    final set inclusion-minimal with a feasible point for each deletion. With repair = "rhs_one"
    every unprotected row is tried on the full system: excluded by a witness, or repaired with
    the value it forces, unique by a row-span witness or free by two points. smallest = true
    also proves the smallest cardinality by checking every smaller subset (at most 4,096).
    Exact rational equations only; LP inequalities are another domain. The source is never edited.
    """
    problem = {"format": "encabulator/linear-conflict-problem-v1", "columns": columns, "rows": rows,
               "protected": protected, "repair": repair}
    checker = _engine_module("_encabulator_conflict_check", "verification/check_linear_conflict.py")
    proposer = _engine_module("_encabulator_conflict", "companions/discovery/linear_conflict.py")
    try:
        checker.read_problem(problem)
    except checker.Rejected as error:
        raise ToolFailure(Code.INVALID, str(error)) from None
    try:
        evidence, report = proposer.propose(problem, smallest=smallest)
    except proposer.WorkLimit as error:
        raise ToolFailure(Code.LIMIT, str(error)) from None
    try:
        replay = checker.check(problem, evidence)
    except checker.Rejected as error:
        raise ToolFailure(Code.REJECTED, f"The proposed evidence did not replay: {error}") from None
    wire = checker.canonical(evidence)
    result = {"status": evidence["status"], "verified": True, "replay": replay, "work": report["work"],
              "problem_sha256": evidence["problem_sha256"], "evidence_sha256": hashlib_sha256(wire),
              "evidence_bytes": len(wire), "scope": evidence["scope"]}
    if "interrupted" in report:
        result["interrupted"] = report["interrupted"]
        result["minimality"] = "unproved"
    if "smallest" in report:
        result["smallest"] = report["smallest"]  # why no smallest-cardinality proof was returned
    if detail and len(wire) <= limits.DETAIL_LIMIT:
        result["evidence"] = evidence
    elif detail:
        result["evidence_omitted"] = "larger than 384 KiB; run companions/discovery/linear_conflict.py offline"
    return result


def hashlib_sha256(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


@lru_cache(maxsize=4)
def _engine_module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    if not spec or not spec.loader:
        raise ToolFailure(Code.UNAVAILABLE, f"{relative} is missing from this installation")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _farkas(c, m, b):
    """Phase one: minimize the artificial sum; its exact duals give the Farkas multiplier."""
    signs = [1 if v >= 0 else -1 for v in b]
    entries = [[i, j, c.text(signs[i] * v)] for i, j, v in m.entries]
    entries += [[i, m.columns + i, "1"] for i in range(m.rows)]
    phase = c.Matrix({"rows": m.rows, "columns": m.columns + m.rows, "entries": sorted(entries)})
    cost = [Fraction(0)] * m.columns + [Fraction(1)] * m.rows
    rhs = [abs(v) for v in b]
    proposal = _highs(phase, cost, rhs)
    if proposal is None or proposal.status != 0:
        return None
    found = _certify_optimal(phase, cost, rhs, proposal)
    if found is None:
        return None
    _, y = found
    farkas = [-s * v for s, v in zip(signs, y)]
    if any(v < 0 for v in m.apply_left(farkas)) or c.dot(b, farkas) >= 0:
        return None
    return farkas


def _proof(m, cost, b, body, *, program=None):
    if program is None:
        program = _program(m, cost, b)
    def full(vector, length):
        out = ["0"] * length
        for i, v in vector:
            out[i] = v
        return out
    if body["kind"] == "optimal":
        point = full(body["primal"], m.columns)
        witness = {"kind": "optimal", "primal": point, "dual": full(body["dual"], m.rows)}
        statement = {"type": "linearProgramOptimal", "problem": program, "point": point, "value": body["value"]}
    elif body["kind"] == "unbounded":
        point = full(body["primal"], m.columns)
        witness = {"kind": "unbounded", "primal": point, "ray": full(body["ray"], m.columns)}
        statement = {"type": "linearProgramUnbounded", "problem": program}
    elif body["kind"] == "infeasible":
        witness = {"kind": "infeasible", "dual": full(body["dual"], m.rows)}
        statement = {"type": "linearProgramInfeasible", "problem": program}
    else:
        raise ToolFailure(Code.FAILED, f"unknown LP certificate kind {body['kind']!r}")
    proof = {"format": "riemann-encabulator/proof-v1", "statement": statement, "conclusion": "certificate",
             "steps": [{"id": "problem", "rule": "linearProgramProblem", "premises": [], "witness": program},
                       {"id": "certificate", "rule": "linearProgramCertificate", "premises": ["problem"],
                        "witness": witness}]}
    return proof, statement


def _load_oracle():
    from .proofs import _load
    return _load("_encabulator_closed", "verification/check_proof_v1.py")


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
    "linear_reduce": {"S": {"rows": 2, "columns": 1, "entries": [[0, 0, 1], [1, 0, 1]]},
                      "T": {"rows": 2, "columns": 2, "entries": [[0, 0, 1], [0, 1, 2], [1, 1, 2]]}},
    "linear_affine_support": {"matrix": {"rows": 1, "columns": 3,
                                         "entries": [[0, 0, 1], [0, 1, 1], [0, 2, 1]]}, "rhs": [1], "detail": True},
    "linear_block_quotient": {
        "J": {"rows": 1, "columns": 4, "entries": [[0, 0, "1"], [0, 1, "1"], [0, 2, "-1"], [0, 3, "-1"]]},
        "S": {"rows": 4, "columns": 2, "entries": [[0, 0, "1"], [1, 0, "-1"], [2, 1, "1"], [3, 1, "-1"]]},
        "blocks": {"format": "encabulator/block-partition-v1", "count": 2, "block_of": [0, 0, 1, 1],
                   "weights": ["1", "1", "1", "1"]},
        "representative": [2, -1, 0, 1], "detail": True},
    "linear_support": {"matrix": {"rows": 2, "columns": 3, "entries": [[0, 0, 1], [0, 1, 1], [1, 1, 1], [1, 2, -1]]},
                       "target": [0, 1, 1]},
    "linear_exclude": {"matrix": {"rows": 1, "columns": 3, "entries": [[0, 0, 1], [0, 1, 1], [0, 2, 1]]},
                       "target": [1, 1, 1], "through_size": 2},
    "linear_program": {"objective": [1, 2, 0], "rhs": [1],
                       "constraints": {"rows": 1, "columns": 3, "entries": [[0, 0, 1], [0, 1, 1], [0, 2, -1]]}},
    "linear_check": {
        "certificate": {
            "format": "encabulator/linear-certificate-v1", "kind": "kernel",
            "matrix_sha256": "80a75468205a256aa92a2837be1c87fdaf11c49345833e28c1d38c70796f6592",
            "certificate": {"rank": 1, "prime": 2147483647, "minor": {"rows": [0], "columns": [0]},
                            "kernel": {"free_columns": [1], "vectors": [[[0, "-1"], [1, "1"]]]}}},
        "matrix": {"rows": 1, "columns": 2, "entries": [[0, 0, 1], [0, 1, 1]]}},
}
EXAMPLES["linear_conflict"] = {"rows": [{"id": "x", "coefficients": [[0, 1]], "rhs": 1},
                                         {"id": "y", "coefficients": [[1, 1]], "rhs": 2},
                                         {"id": "sum", "coefficients": [[0, 1], [1, 1]], "rhs": 4},
                                         {"id": "z", "coefficients": [[2, 1]], "rhs": 8}],
                                "columns": 3, "protected": ["x", "y"]}
EXAMPLES["linear_program_batch"] = {"items": [EXAMPLES["linear_program"],
    {"objective": [1], "rhs": [-1], "constraints": {"rows": 1, "columns": 1, "entries": [[0, 0, 1]]}}]}
OPTIONAL = {name: "native" for name in EXAMPLES}
OPTIONAL["linear_program_batch"] = "base"
OPTIONAL["linear_support"] = "base"
OPTIONAL["linear_exclude"] = "base"
OPTIONAL["linear_conflict"] = "base"
OPTIONAL["linear_check"] = "base"
OPTIONAL["linear_program"] = "base"
