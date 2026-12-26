"""Independent replay of the elliptic pencil fillings of Beilinson-Soule PRs 10 and 11 (issue #52, B6-B8).

Standard library only, and no import of the research code or of the RE2 proposer
companions/discovery/pencil_search.py. Every check is an explicit test, so the module
behaves identically under python -O and -OO. Run from the repository root:

    python3 -IB verification/check_pencils.py target
    python3 -IB verification/check_pencils.py chain CHAIN.json
    python3 -IB verification/check_pencils.py archive DIR
    python3 -IB verification/check_pencils.py projected DIR
    python3 -IB verification/check_pencils.py bundle DIR
    python3 -IB verification/check_pencils.py discovery DIR
    python3 -IB verification/check_pencils.py minimum EXPECTED.json [SUPPORT.json]
    python3 -IB verification/check_pencils.py scan SCAN.json EXPECTED.json [--limit N]

`target` rebuilds the corrected nine-sum cycle z: the 140 leading T terms selected from
the Laurent determinant, their 280 lower faces and the cone of those faces at 0, which
gives 184 F terms. `chain` checks dY = z coefficient by coefficient for a rational
five-chain [[family, data, marks, coefficient], ...]. `archive` also rebuilds the full
matrix and target of the direct solve from the chain, compares them with matrix.json
and target.json, and replays solve.json with verification/check_linear.py. `projected`
rebuilds the 38 pencil columns at radius 4, their block totals and the 128 x 38
projected matrix, and replays the projected solve in DIR. `bundle` checks a directory written by a fresh
solve (chain.json, matrix.json, target.json, solve.json): the system must be the one
rebuilt from the chain, and the solve, which need not return the chain's own
coefficients, must replay and give a chain that bounds z.

`discovery` also checks the ordered candidate list of `cubic_pencils_221_v1`, the
projected system rebuilt from its parameters and the projected solve, and requires
chain.json to be exactly the lift of that solve before checking it as a bundle.
`minimum` rebuilds the 38 projected columns, checks by exact elimination that none of the
8,436 column triples reaches the block totals of z, checks the declared four-column
witness and the rank, and optionally replays a support certificate for [A | -b] with
check_linear. `scan` regenerates every auxiliary-mark assignment of the fixed four-pencil
solution, compares each record and returns the minimum and its ties; with --limit it
returns only an upper bound.

Cells are (family, data, marks) with sorted distinct integer marks:

* F(t; S) and T(a, b; S) with an unordered root pair a <= b;
* P(X, Y, w; S) and R(X, Y, w; S) for disjoint triples X, Y of equal sum m and w
  outside both; Q(t, p; S) with t in S; and the four-face J(t, p; U).

The face table is the one of issue #52 (B7, "Cells and faces"). For the mark x at
zero-based position i, e = (-1)^i; a deletion has multiplier -e and a modification +e.
Nonsimple faces are dropped, each with a recorded reason.

Scope: explicit chain identities in the formal cubical model of SUMS.md and PENCILS.md.
A verified identity bounds the corrected cycle in that model. Nothing here concerns
general cross-pencil cancellation, the remaining odd primitive image or elliptic
vanishing.
"""
from collections import Counter
from fractions import Fraction
import hashlib
from itertools import combinations, permutations, product
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
FAMILIES = ("F", "P", "Q", "R", "T")
_RATIONAL = re.compile(r"^(0|-?[1-9][0-9]*)(/[1-9][0-9]*)?$")


class Rejected(ValueError):
    """A chain, matrix or solve does not prove what it claims."""


def require(ok, why):
    if not ok:
        raise Rejected(why)


def integer(x):
    return type(x) is int


def sort_sign(seq):
    """The sign of the permutation sorting seq, which must have distinct entries."""
    seq = list(seq)
    require(len(set(seq)) == len(seq), "a sorted list needs distinct entries")
    inversions = sum(1 for i in range(len(seq)) for j in range(i + 1, len(seq)) if seq[i] > seq[j])
    return -1 if inversions % 2 else 1


def add(chain, key, value):
    total = chain.get(key, 0) + value
    if total:
        chain[key] = total
    else:
        chain.pop(key, None)


# --- The corrected nine-sum cycle -------------------------------------------------------

def laurent():
    """F = D det(X_i^j - X_i^-j), with D = (X1 X2 X3)^2 T^-4 prod over masks I of (T - X_I^-1).

    Keys are exponent tuples (T, X1, X2, X3). The determinant is expanded over the six
    permutations and eight sign choices; D over the eight masks.
    """
    det = Counter()
    for perm in permutations((1, 2, 3)):
        for signs in product((1, -1), repeat=3):
            exponent = tuple(s * j for s, j in zip(signs, perm))
            det[exponent] += sort_sign(perm) * signs[0] * signs[1] * signs[2]
    d = {(-4, 2, 2, 2): 1}
    for mask in product((0, 1), repeat=3):
        step = Counter()
        for (t, *x), v in d.items():
            step[(t + 1, *x)] += v
            step[(t, *(xi - m for xi, m in zip(x, mask)))] -= v
        d = {k: v for k, v in step.items() if v}
    f = Counter()
    for (t, *x), u in d.items():
        for e, v in det.items():
            if v:
                f[(t, *(a + b for a, b in zip(x, e)))] += u * v
    return {k: v for k, v in f.items() if v}


def leading_terms(f=None):
    """The 140 T terms: one oriented quadruple (a, b, x, y) per term of F in normal position."""
    c = {}
    for (s, a, b, x), v in (f or laurent()).items():
        y = s - x
        if min(a, s - a) < min(b, s - b) < x < y:
            add(c, ("T", (min(a, b), max(a, b)), tuple(sorted((a, b, x, y)))), sort_sign((a, b, x, y)) * v)
    return c


def cone(chain, apex=0):
    """h_apex: prepend the apex to the marks of every F term; repeated marks give zero."""
    out = {}
    for (family, data, marks), v in chain.items():
        require(family == "F", "only F terms are coned")
        if apex not in marks:
            add(out, ("F", data, tuple(sorted((apex,) + marks))), sort_sign((apex,) + marks) * v)
    return out


def four_boundary(chain):
    """d of a four-chain of quadruples C(a, b; x, y) = T(a, b; a, b, x, y) and F terms.

    Three-mark T faces are identified by DEFECT (3): with one marked root t the partner
    is the least of the pair {b, u + v - b}; with both roots marked all three pairs of
    the marks agree, so the face is labelled by its marks alone. Returns (top, low): the
    T faces and the F faces.
    """
    top, low = {}, {}
    for (a, b, x, y), v in normal_part({k: w for k, w in chain.items() if k[0] == "T"}).items():
        marks = (a, b, x, y)
        for i, m in enumerate(marks):
            q = marks[:i] + marks[i + 1:]
            e = (-1 if i % 2 else 1) * sort_sign(q) * v
            if i < 2:
                t = marks[1 - i]
                add(top, ("T1", (t, min(m, x + y - m)), tuple(sorted(q))), -e)
            else:
                add(top, ("T2", (), tuple(sorted(q))), -e)
                add(low, ("F", a + b - m, tuple(sorted(q))), e)
    for (family, t, marks), v in chain.items():
        if family == "F":
            for i in range(len(marks)):
                add(low, ("F", t, marks[:i] + marks[i + 1:]), -(-1 if i % 2 else 1) * v)
    return top, low


def target():
    """z = c + h_0(R c): returns z and the counts (leading, lower faces, F terms)."""
    c = leading_terms()
    top, low = four_boundary(c)
    require(not top, "the leading terms have a nonzero top boundary")
    z = dict(c)
    for k, v in cone(low).items():
        add(z, k, v)
    top, low = four_boundary(z)
    require(not top and not low, "z is not a cycle")
    return z, (len(c), len(four_boundary(c)[1]), sum(1 for k in z if k[0] == "F"))


# --- Signed faces -----------------------------------------------------------------------

def j_label(t, p, U):
    """The four-face J(t, p; U) in its least admitted presentation."""
    require(t not in U, "J needs its evaluation point outside the marks")
    q = sum(U) - p
    choices = [(t, p), (t, q)]
    if p == q and any(u + v == p for u, v in combinations(U, 2)):
        choices.append((p - t, p))
    return min(choices)


def pencil(data):
    require(isinstance(data, tuple) and len(data) == 3, "a pencil is (X, Y, w)")
    X, Y, w = data
    require(isinstance(X, tuple) and isinstance(Y, tuple) and len(X) == len(Y) == 3, "X and Y are triples")
    require(all(map(integer, X + Y + (w,))), "pencil labels are integers")
    require(X == tuple(sorted(X)) and Y == tuple(sorted(Y)), "pencil triples are sorted")
    require(sum(X) == sum(Y) and len(set(X + Y + (w,))) == 7, "X and Y are disjoint of equal sum, w outside")
    return X, Y, w, sum(X)


def admissible(family, data, marks):
    require(family in FAMILIES + ("J",), f"unknown family {family}")
    require(isinstance(marks, tuple) and all(map(integer, marks)), "marks are integers")
    require(marks == tuple(sorted(set(marks))), "marks are sorted and distinct")
    if family == "F":
        require(integer(data), "F takes one integer")
    elif family in ("T", "Q", "J"):
        require(isinstance(data, tuple) and len(data) == 2 and all(map(integer, data)), f"{family} takes two integers")
        if family == "T":
            require(data[0] <= data[1], "T roots are sorted")
        if family == "Q":
            require(data[0] in marks, "Q needs t among its marks")
        if family == "J":
            require(data[0] not in marks, "J needs t outside its marks")
    else:
        X, Y, w, _ = pencil(data)
        if family == "R":
            require(set(marks) <= set(X + Y), "R marks lie in X and Y")
        else:
            require(w in marks and len(set(marks) & set(X)) == 2 and len(set(marks) & set(Y)) == 2,
                    "P marks are w and two from each triple")


def faces(cell):
    """Signed faces of one cell, and the reasons for the dropped (nonsimple) ones."""
    family, data, S = cell
    admissible(family, data, S)
    require(family != "J", "J cells are faces only")
    out, dropped = [], []
    for i, x in enumerate(S):
        e = -1 if i % 2 else 1
        U = S[:i] + S[i + 1:]
        if family == "F":
            out.append((("F", data, U), -e))
            dropped.append((x, "modifying F is nonsimple"))
        elif family == "T":
            out.append((("T", data, U), -e))
            if x in data:
                dropped.append((x, "modifying T at a root splits"))
            else:
                out.append((("F", data[0] + data[1] - x, U), e))
        elif family == "R":
            X, Y, w, m = pencil(data)
            out.append((("R", data, U), -e))
            out.append((("F", m - w - x, U), e))
        elif family == "P":
            X, Y, w, m = pencil(data)
            if x == w:
                out.append((("J", j_label(sum(U) - m, sum(u for u in U if u in X), U), U), -e))
                out.append((("R", data, U), e))
            else:
                out.append((("P", data, U), -e))
                fibre = X if x in X else Y
                out.append((("T", tuple(u for u in fibre if u != x), U), e))
        else:
            t, p = data
            if x == t:
                out.append((("J", j_label(t, p, U), U), -e))
                dropped.append((x, "modifying Q at t splits"))
            else:
                # Reorientation along P_p reverses three marks, so both terms carry +e.
                out.append((("T", tuple(sorted((t, sum(U) - t - p))), U), e))
                out.append((("T", tuple(sorted((t, p - x))), U), e))
    return out, dropped


def differential(chain):
    result = {}
    for cell, v in chain.items():
        for face, sign in faces(cell)[0]:
            add(result, face, sign * v)
    return result


# --- Reading chains ---------------------------------------------------------------------

def rational(text):
    require(isinstance(text, str) and _RATIONAL.match(text), "coefficients are reduced rational strings")
    q = Fraction(text)
    require(q and (str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}") == text,
            "coefficients are nonzero and reduced")
    return q


def label(family, data, marks):
    require(isinstance(marks, list), "marks are a list")
    if family in ("P", "R"):
        require(isinstance(data, list) and len(data) == 3 and all(isinstance(t, list) for t in data[:2]),
                "pencil data is [X, Y, w]")
        data = (tuple(data[0]), tuple(data[1]), data[2])
    elif family in ("T", "Q"):
        require(isinstance(data, list), f"{family} data is a list")
        data = tuple(data)
    key = (family, data, tuple(marks))
    require(family in FAMILIES, f"unknown five-cell family {family}")
    admissible(*key)
    require(len(key[2]) == 5, "five-cells carry five marks")
    return key


def read_chain(doc):
    """[[family, data, marks, coefficient], ...] sorted by label without repeats."""
    require(isinstance(doc, list), "a chain is a list")
    chain, labels = {}, []
    for entry in doc:
        require(isinstance(entry, list) and len(entry) == 4, "chain entries are [family, data, marks, value]")
        key = label(*entry[:3])
        labels.append(key)
        chain[key] = rational(entry[3])
    require(labels == sorted(set(labels)), "chain labels must be sorted and unique")
    return chain


def jsonable(data):
    return [jsonable(x) for x in data] if isinstance(data, tuple) else data


def encode(chain):
    """Compact JSON of sorted [family, data, marks, value] rows with one final LF."""
    rows = []
    for (family, data, marks), v in sorted(chain.items()):
        value = str(v.numerator) if Fraction(v).denominator == 1 else f"{v.numerator}/{v.denominator}"
        rows.append([family, jsonable(data), list(marks), value])
    return (json.dumps(rows, separators=(",", ":")) + "\n").encode()


def first_difference(actual, wanted):
    for key in sorted(set(actual) | set(wanted)):
        if actual.get(key, 0) != wanted.get(key, 0):
            return key, wanted.get(key, 0) - actual.get(key, 0)
    return None


def check_chain(chain, z=None):
    """Require dY = z on every row; returns counts by family."""
    z = z if z is not None else target()[0]
    diff = first_difference(differential(chain), z)
    require(diff is None, f"d Y differs from z first at {diff and diff[0]} with residual {diff and diff[1]}")
    return dict(sorted(Counter(k[0] for k in chain).items()))


def system(chain, z):
    """Rows: the union of z and every individual column support, sorted. Columns: chain order."""
    labels = sorted(chain)
    columns = [differential({k: 1}) for k in labels]
    rows = sorted(set(z).union(*columns))
    index = {r: i for i, r in enumerate(rows)}
    entries = sorted([index[r], j, str(m)] for j, col in enumerate(columns) for r, m in col.items())
    matrix = {"format": "encabulator/sparse-matrix-v1", "rows": len(rows), "columns": len(columns),
              "entries": entries}
    rhs = {"format": "encabulator/sparse-vector-v1", "length": len(rows),
           "entries": sorted([index[k], str(v)] for k, v in z.items())}
    return labels, rows, matrix, rhs


def linear_checker():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_pencils_check_linear", HERE / "check_linear.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_solve(cert, matrix, rhs, chain=None, labels=None):
    """Replay a solve on the rebuilt system.

    With chain, require the solve to return exactly its coefficients. With labels and z,
    return the chain the solution defines, so the caller can check dY = z directly.
    """
    linear = linear_checker()
    try:
        replay = linear.check(cert, matrix=matrix, rhs=rhs)
    except (linear.Rejected, KeyError, TypeError) as error:
        raise Rejected(f"the solve does not replay: {error}") from None
    require(replay.get("verdict") == "solution", "the certificate is not a solution")
    solution = cert["certificate"]["solution"]
    if chain is not None:
        labels = sorted(chain)
        want = [[j, encode({labels[j]: chain[labels[j]]}).decode().split('"')[-2]] for j in range(len(labels))]
        require(solution == want, "the solve does not return the chain coefficients")
    if labels is None:
        return replay, None
    return replay, {labels[j]: rational(v) if isinstance(v, str) else Fraction(v) for j, v in solution}


def family_rows(rows, z):
    count, nonzero = Counter(r[0] for r in rows), Counter(k[0] for k in z)
    return {f: [count[f], nonzero[f]] for f in sorted(count)}


def check_archive(folder):
    """chain.json, matrix.json, target.json and solve.json of one direct solve."""
    folder = Path(folder)
    load = lambda name: json.loads((folder / name).read_bytes())  # noqa: E731
    chain = read_chain(load("chain.json"))
    z, counts = target()
    families = check_chain(chain, z)
    labels, rows, matrix, rhs = system(chain, z)
    require(load("matrix.json") == matrix, "matrix.json differs from the rebuilt faces")
    require(load("target.json") == rhs, "target.json differs from the rebuilt cycle")
    check_solve(load("solve.json"), matrix, rhs, chain)
    return {"terms": len(chain), "families": families, "rows": len(rows), "nonzeros": len(matrix["entries"]),
            "target": {"terms": len(z), "leading": counts[0], "lower_faces": counts[1], "F": counts[2]},
            "rows_by_family": family_rows(rows, z),
            "chain_sha256": hashlib.sha256((folder / "chain.json").read_bytes()).hexdigest()}


def check_candidates(doc):
    """The ordered candidate list of cubic_pencils_221_v1, regenerated from its parameters."""
    require(isinstance(doc, dict) and doc.get("format") == "encabulator/pencil-candidates-v1"
            and set(doc) == {"format", "enumerator", "parameters", "count", "exhausted", "candidates"},
            "a candidate list has exactly format, enumerator, parameters, count, exhausted and candidates")
    require(doc["enumerator"] == "cubic_pencils_221_v1", "unknown enumerator")
    params = doc["parameters"]
    require(isinstance(params, dict) and set(params) == {"radius", "w"} and all(integer(params[k]) for k in params),
            "the enumerator takes integer radius and w")
    radius, w = params["radius"], params["w"]
    require(radius >= 1 and abs(w) > radius, "w must lie outside [-radius, radius]")
    want = [[list(X), list(Y)] for X, Y in pencil_pairs(radius)]
    given = doc["candidates"]
    require(isinstance(given, list) and doc["count"] == len(given), "count differs from the list")
    require(len({json.dumps(c) for c in given}) == len(given), "a candidate is repeated")
    require(given == want[:len(given)], "the candidates differ from the enumeration order")
    require(doc["exhausted"] is (len(given) == len(want)), "the exhausted flag does not match the enumeration")
    return radius, w, [(tuple(X), tuple(Y)) for X, Y in given]


def check_projected_discovery(folder):
    """candidates.json and projected/{matrix,target,solve}.json: the B6 half of a discovery."""
    folder = Path(folder)
    load = lambda name: json.loads((folder / name).read_bytes())  # noqa: E731
    radius, w, params = check_candidates(load("candidates.json"))
    require(len(params) == len(list(pencil_pairs(radius))), "a discovery needs the complete candidate list")
    _, _, columns = projected(radius, w)
    z, _ = target()
    b = block_totals(z)
    rows = sorted(set(b).union(*columns))
    index = {r: i for i, r in enumerate(rows)}
    matrix = {"format": "encabulator/sparse-matrix-v1", "rows": len(rows), "columns": len(columns),
              "entries": sorted([index[r], j, str(v)] for j, col in enumerate(columns) for r, v in col.items())}
    rhs = {"format": "encabulator/sparse-vector-v1", "length": len(rows),
           "entries": sorted([index[k], str(v)] for k, v in b.items())}
    require(load("projected/matrix.json") == matrix, "the projected matrix differs from the rebuilt columns")
    require(load("projected/target.json") == rhs, "the projected target differs from the block totals of z")
    _, weights = check_solve(load("projected/solve.json"), matrix, rhs, labels=list(range(len(columns))))
    selected = [(j, a) for j, a in sorted(weights.items()) if a]
    return {"candidates": len(params), "radius": radius, "w": w,
            "projected": {"rows": len(rows), "columns": len(columns), "nonzeros": len(matrix["entries"])},
            "selected": [[j, str(a)] for j, a in selected],
            "lift": [((*params[j], w), a) for j, a in selected]}


def check_discovery(folder):
    """The projected half, then chain.json as the lift of that solve and its full bundle."""
    folder = Path(folder)
    result = check_projected_discovery(folder)
    z, _ = target()
    chain = assemble(z, result.pop("lift"))
    raw = (folder / "chain.json").read_bytes()
    require(raw == encode(chain), "chain.json is not the lift of the projected solution")
    return dict(result, full=check_bundle(folder))


def check_bundle(folder):
    """A fresh solve of a rebuilt full system; the solution need not equal the chain."""
    folder = Path(folder)
    load = lambda name: json.loads((folder / name).read_bytes())  # noqa: E731
    raw = (folder / "chain.json").read_bytes()
    chain = read_chain(json.loads(raw))
    require(encode(chain) == raw, "chain.json is not in the canonical encoding")
    z, counts = target()
    families = check_chain(chain, z)
    labels, rows, matrix, rhs = system(chain, z)
    require(load("matrix.json") == matrix, "matrix.json differs from the rebuilt faces")
    require(load("target.json") == rhs, "target.json differs from the rebuilt cycle")
    _, fresh = check_solve(load("solve.json"), matrix, rhs, labels=labels)
    fresh = {k: v for k, v in fresh.items() if v}
    check_chain(fresh, z)
    return {"terms": len(chain), "families": families, "rows": len(rows), "nonzeros": len(matrix["entries"]),
            "solve_terms": len(fresh), "solve_equals_chain": fresh == chain,
            "rows_by_family": family_rows(rows, z), "chain_sha256": hashlib.sha256(raw).hexdigest()}


# --- The projection to block totals and the pencil columns ------------------------------

def normal_part(chain):
    """Oriented quadruples (a, b, x, y) of the T part; every T term must have two roots among its marks."""
    c = {}
    for (family, data, marks), v in chain.items():
        if family == "F":
            continue
        require(family == "T" and len(marks) == 4, f"a normal cycle has only T and F four-faces, not {family}")
        a, b = data
        require(a < b and a in marks and b in marks, "a normal T term carries both roots")
        x, y = (m for m in marks if m not in data)
        add(c, (a, b, x, y), sort_sign((a, b, x, y)) * v)
    return c


def block_totals(chain):
    """Four times each block total, keyed by (s, sorted pairs). Every orbit is kept."""
    out = {}
    for (a, b, x, y), v in normal_part(chain).items():
        s = x + y
        pairs = [(a, s - a), (b, s - b), (x, y)]
        require(all(p != q for p, q in pairs), "a pair is a fixed point of the reflection")
        sign = 1
        for k, (p, q) in enumerate(pairs):
            if p > q:
                pairs[k], sign = (q, p), -sign
        require(len(set(pairs)) == 3, "the three orbits must be distinct")
        add(out, (s, tuple(sorted(pairs))), sign * sort_sign(pairs) * v)
    return out


def pencil_pairs(radius):
    """Disjoint equal-sum triples (X, Y) in [-r, r]: for each new X, earlier Y of its sum in order."""
    buckets = {}
    for X in combinations(range(-radius, radius + 1), 3):
        for Y in buckets.get(sum(X), []):
            if not set(X) & set(Y):
                yield X, Y
        buckets.setdefault(sum(X), []).append(X)


def lift(X, Y, w):
    """L(X, Y, w): P, Q and R terms, then the T normalization at the first root."""
    data = (X, Y, w)
    pencil(data)
    m, out = sum(X), {}

    def term(family, d, marks, value):
        add(out, (family, d, tuple(sorted(marks))), sort_sign(marks) * value)

    for i in range(3):
        U = X[:i] + X[i + 1:]
        for j in range(3):
            V = Y[:j] + Y[j + 1:]
            sign = (-1) ** (i + j)
            term("P", data, (w,) + U + V, sign)
            t = sum(U + V) - m
            term("Q", (t, sum(U)), (t,) + U + V, -sign)
    for j in range(3):
        term("R", data, X + Y[:j] + Y[j + 1:], (-1) ** j)
    for (family, d, S), v in differential(out).items():
        require(family in ("T", "F"), f"the lift leaves a {family} face")
        if family == "T" and d[0] not in S:
            term("T", d, (d[0],) + S, v)
    return out


def projected(radius=4, w=None):
    """The pencil list, each lift and the projected matrix with rows sorted by block label."""
    w = radius + 1 if w is None else w
    params = list(pencil_pairs(radius))
    lifts = [lift(X, Y, w) for X, Y in params]
    columns = [block_totals(differential(L)) for L in lifts]
    return params, lifts, columns


def check_projected(folder, radius=4):
    """matrix.json, target.json and solve.json of the projected solve against rebuilt totals."""
    folder = Path(folder)
    load = lambda name: json.loads((folder / name).read_bytes())  # noqa: E731
    params, _, columns = projected(radius)
    z, _ = target()
    b = block_totals(z)
    rows = sorted(set(b).union(*columns))
    index = {r: i for i, r in enumerate(rows)}
    matrix = {"format": "encabulator/sparse-matrix-v1", "rows": len(rows), "columns": len(columns),
              "entries": sorted([index[r], j, str(v)] for j, col in enumerate(columns) for r, v in col.items())}
    rhs = {"format": "encabulator/sparse-vector-v1", "length": len(rows),
           "entries": sorted([index[k], str(v)] for k, v in b.items())}
    require(load("matrix.json") == matrix, "matrix.json differs from the rebuilt projected columns")
    require(load("target.json") == rhs, "target.json differs from the block totals of z")
    cert = load("solve.json")
    check_solve(cert, matrix, rhs)
    weights = [[i, v] for i, v in cert["certificate"]["solution"]]
    return {"rows": len(rows), "columns": len(columns), "nonzeros": len(matrix["entries"]),
            "solution": weights, "pencils": [[list(params[i][0]), list(params[i][1])] for i, _ in weights]}


# --- B6: a generic finite enlargement, explicit_finite_v1 ------------------------------

def check_explicit_enlargement(old, candidates, rhs, cert):
    """Old move columns S, candidate columns D and target z, all {row: value} on one row universe.

    The certificate is a solve of [S | D] x = z. A solution must satisfy S x + D a = z;
    the candidate coefficients a are returned with the indices they use. An inconsistent
    verdict must carry y with y S = 0, y D = 0 and y.z != 0 on the entire enlarged matrix.
    Returns ("filled", {candidate: coefficient}) or ("obstructed", y).
    """
    rows = sorted(set(rhs).union(*old, *candidates))
    index = {r: i for i, r in enumerate(rows)}
    columns = list(old) + list(candidates)
    matrix = {"format": "encabulator/sparse-matrix-v1", "rows": len(rows), "columns": len(columns),
              "entries": sorted([index[r], j, str(Fraction(v))] for j, c in enumerate(columns) for r, v in c.items() if v)}
    vector = {"length": len(rows), "entries": sorted([index[r], str(Fraction(v))] for r, v in rhs.items() if v)}
    linear = linear_checker()
    try:
        replay = linear.check(cert, matrix=matrix, rhs=vector)
    except (linear.Rejected, KeyError, TypeError) as error:
        raise Rejected(f"the enlargement solve does not replay: {error}") from None
    body = cert["certificate"]
    if replay.get("verdict") == "inconsistent":
        y = {rows[i]: Fraction(v) for i, v in body["witness"]}
        require(all(sum(y.get(r, 0) * Fraction(v) for r, v in c.items()) == 0 for c in columns),
                "the functional does not annihilate every old and new column")
        require(sum(y.get(r, 0) * Fraction(v) for r, v in rhs.items()) != 0, "the functional misses the target")
        return "obstructed", y
    x = {j: Fraction(v) for j, v in body["solution"]}
    total = {}
    for j, c in enumerate(columns):
        for r, v in c.items():
            total[r] = total.get(r, 0) + x.get(j, 0) * Fraction(v)
    require({r: v for r, v in total.items() if v} == {r: Fraction(v) for r, v in rhs.items() if v},
            "S x + D a differs from z")
    return "filled", {j - len(old): a for j, a in sorted(x.items()) if j >= len(old) and a}


def check_obstruction(y, old, candidates, rhs):
    """A functional proves the enlarged dictionary insufficient only if it kills every column."""
    for c in list(old) + list(candidates):
        require(sum(Fraction(y.get(r, 0)) * Fraction(v) for r, v in c.items()) == 0,
                "the old obstruction pairs nonzero with a new column, so it is stale")
    require(sum(Fraction(y.get(r, 0)) * Fraction(v) for r, v in rhs.items()) != 0, "the functional misses the target")
    return True


# --- B8: the projected minimum and the auxiliary-mark scan -----------------------------

def _reduce(basis, vector):
    """Reduce a sparse rational vector against an echelon basis {pivot: row}."""
    v = dict(vector)
    for pivot in sorted(basis):
        if v.get(pivot):
            f = v[pivot]
            for k, x in basis[pivot].items():
                y = v.get(k, 0) - f * x
                if y:
                    v[k] = y
                else:
                    v.pop(k, None)
    return v


def _insert(basis, vector):
    v = _reduce(basis, vector)
    if not v:
        return False
    pivot = min(v)
    inv = 1 / Fraction(v[pivot])
    row = {k: x * inv for k, x in v.items()}
    for q in list(basis):
        if basis[q].get(pivot):
            f = basis[q][pivot]
            new = dict(basis[q])
            for k, x in row.items():
                y = new.get(k, 0) - f * x
                if y:
                    new[k] = y
                else:
                    new.pop(k, None)
            basis[q] = new
    basis[pivot] = row
    return True


def exact_rank(columns):
    basis = {}
    return sum(1 for c in columns if _insert(basis, c))


def projected_minimum(columns, rhs, witness):
    """Every set of at most three columns misses rhs; the witness (indices, weights) hits it.

    Each smaller set extends to a triple when there are at least three columns, so the
    triples alone decide sizes one to three. Returns (triples, rank, nullity).
    """
    from itertools import combinations
    n = len(columns)
    require(n >= 3, "the triple oracle needs three columns")
    vectors = [{r: Fraction(v) for r, v in c.items()} for c in columns]
    b = {r: Fraction(v) for r, v in rhs.items()}
    triples = 0
    for subset in combinations(range(n), 3):
        basis = {}
        for j in subset:
            _insert(basis, vectors[j])
        require(_reduce(basis, b), f"columns {list(subset)} reach the target, so the minimum is below four")
        triples += 1
    indices, weights = witness
    total = {}
    for j, w in zip(indices, weights):
        for r, v in vectors[j].items():
            total[r] = total.get(r, 0) + Fraction(w) * v
    require({r: v for r, v in total.items() if v} == b, "the four-column witness does not give the target")
    rank = exact_rank(vectors)
    return triples, rank, n - rank


def augmented(columns, rhs, rows):
    """[A | -b] as a sparse matrix on the given row order, and the last-coordinate functional."""
    index = {r: i for i, r in enumerate(rows)}
    entries = [[index[r], j, str(v)] for j, col in enumerate(columns) for r, v in col.items()]
    entries += [[index[r], len(columns), str(-Fraction(v))] for r, v in rhs.items()]
    matrix = {"format": "encabulator/sparse-matrix-v1", "rows": len(rows), "columns": len(columns) + 1,
              "entries": sorted(entries)}
    return matrix, {"length": len(columns) + 1, "entries": [[len(columns), "1"]]}


def check_minimum(expected, support=None):
    """The B8 primary objective: minimum four in the 38 projected columns."""
    _, _, columns = projected()
    z, _ = target()
    b = block_totals(z)
    four = expected["projected"]["four_pencils"]
    triples, rank, nullity = projected_minimum(columns, b, (four["indices"], four["weights"]))
    result = {"columns": len(columns), "triples_excluded": triples, "rank": rank, "nullity": nullity,
              "minimum_support": 4, "witness": four["indices"]}
    if support is not None:
        rows = sorted(set(b).union(*columns))
        matrix, functional = augmented(columns, b, rows)
        linear = linear_checker()
        try:
            replay = linear.check(support, matrix=matrix, target=functional)
        except (linear.Rejected, KeyError, TypeError) as error:
            raise Rejected(f"the support certificate does not replay: {error}") from None
        require(replay["size"] == 5 and len(columns) in replay["support"],
                "the augmented support must be four columns and the target")
        result["support_certificate"] = {"support": replay["support"][:-1], "subsets_checked": replay["subsets_checked"]}
    return result


def fill_fixed_sums(residual):
    """Q differences on each block from its cyclic slots, then the cone of the F remainder at 0."""
    c = normal_part(residual)
    require(not block_totals(residual), "the residual has a nonzero block total")
    W = lambda a, b, x, y: c.get((a, b, x, y), 0) if a < b else -c.get((b, a, x, y), 0)  # noqa: E731
    blocks = {}
    for a, b, x, y in c:
        s = x + y
        blocks[(s, tuple(sorted({tuple(sorted(p)) for p in ((a, s - a), (b, s - b), (x, y))})))] = True
    moves = {}
    for s, orbits in sorted(blocks):
        rot = [orbits[k:] + orbits[:k] for k in range(3)]
        slots = [W(o[0][0], o[1][0], *o[2]) for o in rot]
        require(sum(slots) == 0, f"the slots of block {s, orbits} do not sum to zero")
        for (pair, A, B), coefficient in zip(rot[:2], (-Fraction(slots[2], 2), Fraction(slots[1], 2))):
            for t, sign in ((pair[0], 1), (pair[1], -1)):
                marks = (t,) + A + B
                add(moves, ("Q", (t, s), tuple(sorted(marks))), sign * sort_sign(marks) * coefficient)
    rest = dict(residual)
    for k, v in differential(moves).items():
        add(rest, k, -v)
    require(all(k[0] == "F" for k in rest), "the fixed-sum moves leave a non-F remainder")
    for k, v in cone(rest).items():
        add(moves, k, -v)
    return moves


def assemble(z, choices):
    """sum weight * lift(X, Y, mark), then the fixed-sum fill of the remainder; checks dY = z."""
    chain = {}
    for (X, Y, mark), weight in choices:
        for k, v in lift(X, Y, mark).items():
            add(chain, k, Fraction(weight) * v)
    residual = dict(z)
    for k, v in differential(chain).items():
        add(residual, k, -v)
    for k, v in fill_fixed_sums(residual).items():
        add(chain, k, v)
    check_chain(chain, z)
    return chain


def union_rows(z, chain):
    rows = set(z)
    for cell in chain:
        rows.update(face for face, _ in faces(cell)[0])
    return rows


SCAN_POLICY = {"rule": "elliptic-fill-v1: prepend the first root, fixed sum, cone at 0",
               "cost_order": ["terms", "rows", "marks"], "enumeration": "lexicographic product of the mark domains"}


def scan_binding(z, indices, weights, domains):
    """Recompute the input and policy digests a resume cursor must carry."""
    params = list(pencil_pairs(4))
    digest = lambda v: hashlib.sha256(json.dumps(v, separators=(",", ":"), sort_keys=True).encode()).hexdigest()  # noqa: E731
    data = {"target_sha256": hashlib.sha256(encode(z)).hexdigest(),
            "pencils": [[list(params[i][0]), list(params[i][1])] for i in indices],
            "weights": [str(Fraction(w)) for w in weights], "domains": domains}
    return {"input_sha256": digest(data), "policy_sha256": digest(SCAN_POLICY)}


def check_scan(scan, expected, limit=None):
    """Regenerate every assignment of the fixed four-pencil solution and compare the records.

    Returns the minimum and its ties. With limit, only the first `limit` records are
    replayed and the result is an upper bound for the scan, never a minimum. An interrupted
    scan carries a cursor bound to the input and policy digests; it is replayed in full and is
    likewise only an upper bound.
    """
    params = list(pencil_pairs(4))
    four = expected["projected"]["four_pencils"]
    indices, weights = four["indices"], [Fraction(w) for w in four["weights"]]
    domains = [[m for m in range(-5, 6) if m not in params[i][0] + params[i][1]] for i in indices]
    require(domains == four["allowed_w"], "the mark domains differ from the declared ones")
    require(scan.get("domains") == domains, "the scan used other mark domains")
    _, _, base = projected()
    for i, dom in zip(indices, domains):
        for m in dom:
            require(block_totals(differential(lift(*params[i], m))) == base[i],
                    f"pencil {i} with mark {m} changes its projected column")
    z, _ = target()
    records = scan.get("records")
    total = 1
    for dom in domains:
        total *= len(dom)
    require(isinstance(records, list) and scan.get("assignments") == total, "the scan does not cover the product")
    cursor = scan.get("cursor")
    if cursor is not None:
        # An interrupted scan: the cursor must sit after the last record and be bound to this
        # input and this policy. Every present record is replayed; the result is an upper bound.
        require(scan.get("complete") is False and len(records) < total, "a cursor belongs to an incomplete scan")
        require(cursor.get("next_ordinal") == len(records), "the cursor does not follow the last record")
        binding = scan_binding(z, indices, weights, domains)
        require(cursor.get("input_sha256") == binding["input_sha256"], "the cursor is bound to another input")
        require(cursor.get("policy_sha256") == binding["policy_sha256"], "the cursor is bound to another policy")
        limit = len(records) if limit is None else min(limit, len(records))
    require(limit is not None or len(records) == total, f"the scan has {len(records)} records for {total} assignments")
    require(len({json.dumps(r.get("marks")) for r in records if isinstance(r, dict)}) == len(records),
            "the scan repeats an assignment")
    order = list(product(*domains))
    stop = len(order) if limit is None else min(limit, len(order))
    best = None
    for ordinal in range(stop):
        record = records[ordinal] if ordinal < len(records) else None
        require(isinstance(record, dict) and record.get("ordinal") == ordinal, f"record {ordinal} is missing or misordered")
        require(tuple(record.get("marks", ())) == order[ordinal], f"record {ordinal} has the wrong marks")
        chain = assemble(z, [((*params[i], m), w) for i, m, w in zip(indices, order[ordinal], weights)])
        score = (len(chain), len(union_rows(z, chain)), order[ordinal])
        require((record.get("terms"), record.get("rows")) == score[:2], f"record {ordinal} misstates its score")
        require(record.get("chain_sha256") == hashlib.sha256(encode(chain)).hexdigest(),
                f"record {ordinal} has a stale chain digest")
        best = score if best is None or score < best else best
    complete = stop == total and len(records) == total
    ties = sorted(r["rows"] for r in records[:stop] if r["terms"] == best[0])
    return {"assignments": total, "replayed": stop, "complete": complete,
            "status": "minimum_in_domain" if complete else "upper_bound",
            "incumbent": {"terms": best[0], "rows": best[1], "marks": list(best[2])}, "term_ties": len(ties)}


def main(argv):
    if not argv or argv[0] not in ("target", "chain", "archive", "projected", "bundle", "minimum", "scan",
                                   "discovery"):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        if argv[0] == "target":
            z, counts = target()
            result = {"terms": len(z), "leading": counts[0], "lower_faces": counts[1], "F": counts[2]}
        elif argv[0] == "chain":
            chain = read_chain(json.loads(Path(argv[1]).read_bytes()))
            result = {"terms": len(chain), "families": check_chain(chain),
                      "chain_sha256": hashlib.sha256(Path(argv[1]).read_bytes()).hexdigest()}
        elif argv[0] == "archive":
            result = check_archive(argv[1])
        elif argv[0] == "bundle":
            result = check_bundle(argv[1])
        elif argv[0] == "discovery":
            result = check_discovery(argv[1])
        elif argv[0] == "minimum":
            result = check_minimum(json.loads(Path(argv[1]).read_bytes()),
                                   json.loads(Path(argv[2]).read_bytes()) if len(argv) > 2 else None)
        elif argv[0] == "scan":
            limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else None
            result = check_scan(json.loads(Path(argv[1]).read_bytes()), json.loads(Path(argv[2]).read_bytes()), limit)
        else:
            result = check_projected(argv[1])
    except (Rejected, KeyError, TypeError, ValueError, IndexError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
