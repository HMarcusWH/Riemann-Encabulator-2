"""Gaps of complete integer sum windows by formula, literal sum or matrix (issue #52, B5).

    python3 -IB verification/check_integer_window.py GOAL.json [RESULT.json]

A window has the integer points [-L, L], all sums [-R, R], every orbit triple of each sum
and the two differences per block as moves: the B0 dictionary. For R < 4 both gaps are
zero. Otherwise, with A = L - 2, t = R - 4 and m_s = max(0, floor((2A + 1 - |s|) / 2)):

    full gap = sum_{s=-t}^{t} binom(m_s, 3),     odd gap = sum_{s=0}^{t} binom(m_s, 3).

The fast route evaluates both with a constant number of integer operations, by the
hockey-stick identity on C(j) = binom(j, 4). The literal route sums the formula term by
term. The matrix route builds the block wedges and computes the gap, the number of blocks
minus the rank, by exact fraction-free elimination.

Scope:

- **When the formula applies.** Only to complete windows over Z with the declared
  dictionary. An explicit window with a missing sum, torsion, a truncated pair list or an
  extra relation goes to the matrix route, or is refused when the matrix is too large.
- **What a formula value rests on.** The derivation in qa/integration/beilinson-soule/
  integer-window/README.md, which is listed as an assumption. A finite sweep is not a
  theorem receipt.
"""
import hashlib
from itertools import combinations, product
import json
from math import comb, gcd
from pathlib import Path
import sys

GOAL = "encabulator/integer-sum-window-goal-v1"
RESULT = "encabulator/integer-sum-window-v1"
RULE_VERSION = 1
DICTIONARY = {"id": "odd-sums", "orientation": "first-minus-second", "relations": "two-differences-per-block",
              "odd": "joint-inversion", "field": "Q",
              "source": "https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52#issuecomment-8083365419"}
MAX_DIGITS = 30
MATRIX_WORK = 5_000_000
DERIVATION = "B5 derivation: F = D H with extrema shrinking T by four and each point by two (B2), then m_s orbits"


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


DICTIONARY_DIGEST = digest(DICTIONARY)


def bounded(value, what, low):
    require(type(value) is int, f"{what} must be an integer")
    require(len(str(abs(value))) <= MAX_DIGITS, f"{what} has more than {MAX_DIGITS} digits")
    require(value >= low, f"{what} must be at least {low}")
    return value


def c4(j):
    return comb(j, 4) if j >= 4 else 0


def fast(L, R):
    """(zero_sum, positive_sums) in constant integer operations."""
    if R < 4:
        return 0, 0
    A, t = L - 2, R - 4
    u, v = (t + 1) // 2, t // 2
    p = c4(A + 1) - c4(A + 1 - u) + c4(A) - c4(A - v)
    z = comb(A, 3) if A >= 3 else 0
    return z, p


def literal(L, R):
    """The same pair by summing binom(m_s, 3) over s, term by term."""
    if R < 4:
        return 0, 0
    A, t = L - 2, R - 4
    m = [max(0, (2 * A + 1 - s) // 2) for s in range(t + 1)]
    return comb(m[0], 3), sum(comb(x, 3) for x in m[1:])


def wedges(points, sums, odd, modulus=None, pairs=None):
    """Block wedge columns of the window: rows are point triples, one column per block.

    In the odd sector only sums s <= 0 are kept, and each nonzero sum is folded with the
    joint inversion x -> -x, which maps its triples to those of -s.
    """
    pts = sorted(points)
    neg = (lambda x: (-x) % modulus) if modulus else (lambda x: -x)
    rows = {r: i for i, r in enumerate(combinations(pts, 3))}
    by_sum = {}
    for a, b in combinations(pts, 2):
        if pairs is None or (a, b) in pairs:
            by_sum.setdefault((a + b) % modulus if modulus else a + b, []).append((a, b))
    columns = []
    for s in sorted(set(sums)):
        if odd and s > 0:
            continue
        for triple in combinations(by_sum.get(s, []), 3):
            col = {}
            for q in product(*triple):
                sign = (-1) ** sum(x > y for x, y in combinations(q, 2))
                sign *= (-1) ** sum(x != pair[0] for x, pair in zip(q, triple))
                targets = [tuple(sorted(q))]
                if odd and s != 0:
                    targets.append(tuple(sorted(neg(x) for x in q)))
                for target in targets:
                    require(target in rows, "the odd sector needs a window closed under negation")
                    col[rows[target]] = col.get(rows[target], 0) + sign
            columns.append({k: x for k, x in col.items() if x})
    return len(rows), columns


def rank(columns):
    basis = {}
    for column in columns:
        v = dict(column)
        while v:
            pivot = max(v)
            if pivot not in basis:
                basis[pivot] = v
                break
            u = basis[pivot]
            a, b = u[pivot], v[pivot]
            w = {}
            for i in u.keys() | v.keys():
                x = a * v.get(i, 0) - b * u.get(i, 0)
                if x:
                    w[i] = x
            g = 0
            for x in w.values():
                g = gcd(g, x)
            v = {i: x // g for i, x in w.items()} if g else {}
    return len(basis)


def matrix_size(points, sums, modulus=None, pairs=None):
    pts = sorted(points)
    counts = {}
    for a, b in combinations(pts, 2):
        if pairs is None or (a, b) in pairs:
            s = (a + b) % modulus if modulus else a + b
            counts[s] = counts.get(s, 0) + 1
    blocks = sum(comb(counts.get(s, 0), 3) for s in set(sums))
    return comb(len(pts), 3), blocks


def materialized(points, sums, sector, modulus=None, extra=(), pairs=None):
    rows, blocks = matrix_size(points, sums, modulus, pairs)
    require(rows * max(blocks, 1) <= MATRIX_WORK, f"the matrix has {rows} rows and {blocks} blocks: too large to check")
    _, columns = wedges(points, sums, sector == "odd", modulus, pairs)
    gap = len(columns) - rank(columns)
    relations = []
    for relation in extra:
        # An extra relation is a block vector r with W r = 0; together they cut the gap by their rank.
        require(isinstance(relation, list) and len(relation) == len(columns) and all(type(x) is int for x in relation),
                "an extra relation lists one integer per block")
        image = {}
        for k, x in enumerate(relation):
            for i, a in columns[k].items():
                image[i] = image.get(i, 0) + a * x
        require(not any(image.values()), "an extra relation is not in the kernel of the block wedges")
        relations.append({k: x for k, x in enumerate(relation) if x})
    return gap - rank(relations)


def read_goal(goal):
    require(isinstance(goal, dict) and goal.get("format") == GOAL, "unknown goal format")
    keys = {"format", "dictionary_digest", "rule_version", "sector", "window", "materialize"}
    require(set(goal) == keys, f"the goal needs {sorted(keys)}")
    require(goal["dictionary_digest"] == DICTIONARY_DIGEST, "stale dictionary digest: rebuild the goal")
    require(goal["rule_version"] == RULE_VERSION, "unknown rule version")
    require(goal["sector"] in ("full", "odd"), "the sector is full or odd")
    require(type(goal["materialize"]) is bool, "materialize is true or false")
    w = goal["window"]
    require(isinstance(w, dict), "the window is an object")
    if set(w) == {"L", "R"}:
        L, R = bounded(w["L"], "L", 2), bounded(w["R"], "R", 0)
        return L, R, None
    require(set(w) <= {"group", "modulus", "points", "sums", "pairs", "extra_relations"} and {"points", "sums"} <= set(w),
            "an explicit window lists points and sums")
    points, sums = w["points"], w["sums"]
    require(isinstance(points, list) and isinstance(sums, list) and all(type(x) is int for x in points + sums),
            "points and sums are integers")
    require(len(points) <= 400 and len(sums) <= 800, "the explicit window is too long")
    group = w.get("group", "integer")
    modulus = w.get("modulus")
    reasons = []
    if group != "integer":
        reasons.append("torsion: the group is not Z")
    L = max((abs(x) for x in points), default=0)
    R = max((abs(x) for x in sums), default=0)
    # Sparse labels may be arbitrarily far apart. Compare sizes before constructing
    # the complete reference intervals, even when only checking applicability.
    if len(points) != 2 * L + 1 or sorted(points) != list(range(-L, L + 1)):
        reasons.append("the points are not a complete window [-L, L]")
    if len(sums) != 2 * R + 1 or sorted(sums) != list(range(-R, R + 1)):
        reasons.append("the sums are not a complete window [-R, R]")
    pairs = w.get("pairs", "all")
    if pairs != "all":
        require(isinstance(pairs, list) and all(isinstance(q, list) and len(q) == 2 and q[0] < q[1] for q in pairs),
                "pairs are 'all' or a list of increasing pairs")
        pairs = {tuple(q) for q in pairs}
        reasons.append("the pair list is truncated")
    else:
        pairs = None
    if w.get("extra_relations"):
        reasons.append("extra relations are present")
    if L < 2:
        reasons.append("L is below two")
    return L, R, {"points": points, "sums": sums, "modulus": modulus if group != "integer" else None,
                  "reasons": reasons, "extra": w.get("extra_relations") or [], "pairs": pairs}


def evaluate(goal):
    """The result document for a goal: formula when it applies, matrix when asked or needed."""
    L, R, explicit = read_goal(goal)
    sector = goal["sector"]
    out = {"format": RESULT, "L": str(L), "R": str(R), "sector": sector, "dictionary_digest": DICTIONARY_DIGEST,
           "rule_version": RULE_VERSION}
    reasons = explicit["reasons"] if explicit else []
    if reasons:
        gap = materialized(explicit["points"], explicit["sums"], sector, explicit["modulus"], explicit["extra"],
                           explicit["pairs"])
        out.update({"zero_sum": None, "positive_sums": None, "formula_value": None, "materialized_gap": str(gap),
                    "comparison": "general-matrix-route", "route_reasons": reasons, "assumptions": []})
        return out
    z, p = fast(L, R)
    value = z + 2 * p if sector == "full" else z + p
    out.update({"zero_sum": str(z), "positive_sums": str(p), "formula_value": str(value), "materialized_gap": None,
                "comparison": "formula-only", "assumptions": [DERIVATION]})
    if goal["materialize"]:
        require(2 * L + 1 <= 400 and 2 * R + 1 <= 800,
                "materialized window too large for the explicit point or sum limits")
        points = list(range(-L, L + 1))
        gap = materialized(points, list(range(-R, R + 1)), sector)
        out.update({"materialized_gap": str(gap), "comparison": "equal" if gap == value else "differ"})
        require(gap == value, f"the matrix gives {gap}, the formula {value}")
    return out


def check(goal, result):
    want = evaluate(goal)
    require(result == want, "the result differs from the recomputation")
    return want


def strict_load(data):
    def pairs(items):
        keys = [k for k, _ in items]
        require(len(keys) == len(set(keys)), "duplicate JSON keys")
        return dict(items)

    def no_float(_):
        raise Rejected("floats are not allowed")
    return json.loads(data, object_pairs_hook=pairs, parse_float=no_float)


def main(argv):
    if len(argv) not in (1, 2):
        print((__doc__ or "usage: GOAL.json [RESULT.json]").partition("\n")[0], file=sys.stderr)
        return 2
    try:
        goal = strict_load(Path(argv[0]).read_bytes())
        out = evaluate(goal) if len(argv) == 1 else check(goal, strict_load(Path(argv[1]).read_bytes()))
    except (Rejected, json.JSONDecodeError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(out, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
