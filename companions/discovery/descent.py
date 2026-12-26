"""Propose finite descent witnesses for defect four and three (issue #52, B10).

    python3 -IB companions/discovery/descent.py example NAME
    python3 -IB companions/discovery/descent.py fill PENCIL_CHAIN.json

A bounded proposer over enumerated choices:
- **Prepend.** It tries each zero of the degree-two line.
- **Reorientation.** It tries both pairs to reverse.
- **Fixed pencil.** It takes the first fresh cone point from a candidate list and finds the
  filling a' by an exact solve over every four-mark list on at most two fibres.

The independent checker verification/check_descent.py replays every witness. Geometric
premises are only named here, never verified.
"""
import argparse
from fractions import Fraction
from itertools import combinations
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("_descent_check", ROOT / "verification" / "check_descent.py")
cd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cd)


def witness(rule, **fields):
    return dict({"format": cd.FORMAT, "rule": rule, "source": cd.SOURCE, "premises": list(cd.GEOMETRIC[rule])},
                **fields)


def aligned_cell(marks, r, second="M", aligned=()):
    return {"bundle_degree": r, "marks": list(marks), "distinguished": "O",
            "lines": {"O": {"degree": 0, "aligned": list(marks)}, second: {"degree": 2, "aligned": list(aligned)}}}


def prepend_entry(cell, coefficient, zeros, line="M"):
    """Try each listed zero in turn and keep the first that the checker accepts."""
    p = cd.read_presentation(cell)
    errors = []
    for z in dict.fromkeys(zeros):
        try:
            cd.prepend(p, cell["bundle_degree"], line, z, list(zeros))
        except cd.Rejected as error:
            errors.append(f"{z}: {error}")
            continue
        return {"cell": cell, "coefficient": coefficient, "line": line, "point": z, "zeros": list(zeros)}
    raise cd.Rejected("no listed zero works: " + "; ".join(errors))


def reorientation(marks, fibres, point):
    for pair in (list(fibres[1][:2]), list(fibres[0][:2])):
        doc = witness("two_pair_reorientation", marks=list(marks), fibres=[list(f) for f in fibres], reverse=pair,
                      point=point, zeros=[point])
        try:
            cd.check(doc)
        except cd.Rejected:
            continue
        return doc
    raise cd.Rejected("neither reversal gives an evaluation presentation")


def fill(pencil, chain, candidates):
    """The fixed-pencil witness: a filling on lists with at most two fibres, by an exact solve."""
    order, fibre_of = {}, {}
    for k, f in enumerate(pencil["fibres"]):
        for x in f:
            fibre_of[x] = k
            order.setdefault(x, len(order))
    a = cd.read_chain(order, chain, 4, "the chain")
    b = cd.boundary(order, a)
    doc = witness("fixed_pencil", pencil=pencil, chain=chain, filling=[], fresh_point="")
    used = {m for k in a for m in k}
    doc["fresh_point"] = next(p for p in candidates if p not in used)
    if any(len({fibre_of[m] for m in k}) == 3 for k in b):
        return doc
    points = sorted({x for k in b for m in k for x in pencil["fibres"][fibre_of[m]]}, key=order.__getitem__)
    columns = [c for c in combinations(points, 4) if len({fibre_of[m] for m in c}) <= 2]
    images = [cd.boundary(order, {c: Fraction(1)}) for c in columns]
    solution = solve(images, b)
    if solution is None:
        raise cd.Rejected("b has no filling on lists with at most two fibres")
    doc["filling"] = [[list(c), text(v)] for c, v in zip(columns, solution) if v]
    return doc


def solve(columns, target):
    rows = sorted({r for c in columns for r in c} | set(target), key=repr)
    index = {r: i for i, r in enumerate(rows)}
    n = len(columns)
    m = [[Fraction(0)] * (n + 1) for _ in rows]
    for j, c in enumerate(columns):
        for r, v in c.items():
            m[index[r]][j] = Fraction(v)
    for r, v in target.items():
        m[index[r]][n] = Fraction(v)
    pivots, row = [], 0
    for col in range(n):
        piv = next((i for i in range(row, len(m)) if m[i][col]), None)
        if piv is None:
            continue
        m[row], m[piv] = m[piv], m[row]
        f = m[row][col]
        m[row] = [x / f for x in m[row]]
        for i in range(len(m)):
            if i != row and m[i][col]:
                g = m[i][col]
                m[i] = [x - g * y for x, y in zip(m[i], m[row])]
        pivots.append(col)
        row += 1
    if any(m[i][n] for i in range(row, len(m))):
        return None
    out = [Fraction(0)] * n
    for i, col in enumerate(pivots):
        out[col] = m[i][n]
    return out


def text(x):
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


PENCIL = {"id": "four-fibres", "evaluation": False,
          "fibres": [["p1", "p2", "p3"], ["q1", "q2", "q3"], ["r1", "r2", "r3"], ["s1", "s2", "s3"]]}


def five_boundary(marks):
    return [[list(marks[:i] + marks[i + 1:]), (-1) ** i] for i in range(len(marks))]


def examples():
    out = {}
    out["defect4-prepend"] = witness("defect4_prepend", defect=4, cells=[
        prepend_entry(aligned_cell("abcd", 4), 1, ["z", "w"]),
        prepend_entry(aligned_cell("abce", 4), -2, ["y", "x"])])
    out["defect4-double-zero"] = witness("defect4_prepend", defect=4,
                                         cells=[prepend_entry(aligned_cell("abcd", 4), 3, ["z", "z"])])
    out["evaluation-prepend"] = witness("evaluation_prepend", defect=3,
                                        cells=[prepend_entry(aligned_cell("abcd", 3, "L"), 1, ["t"], line="L")])
    out["two-pair"] = reorientation(["a", "b", "d", "e"], [["a", "b", "c"], ["d", "e", "f"]], "t")
    out["two-pair-ramified"] = reorientation(["a", "b", "d", "e"], [["a", "b", "a"], ["d", "e", "e"]], "t")
    chain = five_boundary(("p1", "q1", "r1", "s1", "p2")) + [[["p1", "p2", "p3", "q1"], 1], [["p1", "p2", "q1", "q2"], 1]]
    out["fixed-pencil"] = fill(PENCIL, chain, ["o", "o2"])
    out["fixed-pencil-ramified"] = fill(
        {"id": "ramified", "evaluation": False, "fibres": [["p1", "p2", "p2"], ["q1", "q2", "q3"], ["r1", "r2", "r3"]]},
        [[["p1", "p2", "q1", "q2"], 1], [["q1", "q2", "q3", "r1"], -1]], ["o"])
    out["fixed-pencil-residual"] = fill(PENCIL, [[["p1", "q1", "r1", "s1"], 1]], ["o"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    e = sub.add_parser("example")
    e.add_argument("name", choices=sorted(examples()))
    f = sub.add_parser("fill")
    f.add_argument("problem", type=Path, help="{pencil, chain, candidates}")
    args = ap.parse_args(argv)
    try:
        if args.command == "example":
            out = examples()[args.name]
        else:
            problem = cd.strict_load(args.problem.read_bytes())
            out = fill(problem["pencil"], problem["chain"], problem["candidates"])
    except cd.Rejected as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(out, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
