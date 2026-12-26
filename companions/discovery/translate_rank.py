"""Propose rank_only translate cases with a factorization witness (issue #52, B11).

Given A and T_n as sparse-matrix-v1 files, compute r_n = rank [A | T_n] - rank A by
exact elimination and propose T_n = A X + L Y, where L holds the columns of T_n that are
independent modulo A. The case it writes is replayed by
verification/check_translate_rank.py, which recomputes the rank and checks the
factorization on every row. Chain pilots are not proposed: there is no audited encoder.

    python3 -B companions/discovery/translate_rank.py --A A.json --T T.json --n 2 --inputs 1 --out CASE.json
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys


def columns(doc):
    out = [dict() for _ in range(doc["columns"])]
    for i, j, v in doc["entries"]:
        out[j][i] = Fraction(v)
    return out


def text(q):
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def propose(A_doc, T_doc, n, inputs):
    """Reduce each T column against A and the L columns chosen so far; record coordinates."""
    A, T = columns(A_doc), columns(T_doc)
    basis, coords = {}, {}  # pivot -> (row vector, {("A"|"L", index): coefficient})
    L = []

    def reduce(vector, combo):
        v, c = dict(vector), dict(combo)
        for p in sorted(basis):
            f = v.get(p)
            if f:
                row, rc = basis[p]
                for k, x in row.items():
                    v[k] = v.get(k, 0) - f * x
                for k, x in rc.items():
                    c[k] = c.get(k, 0) - f * x
                v = {k: x for k, x in v.items() if x}
        return v, {k: x for k, x in c.items() if x}

    def insert(v, c):
        p = min(v)
        inv = 1 / v[p]
        basis[p] = ({k: x * inv for k, x in v.items()}, {k: x * inv for k, x in c.items()})

    rank_a = 0
    for j, col in enumerate(A):
        v, c = reduce(col, {("A", j): Fraction(1)})
        if v:
            insert(v, c)
            rank_a += 1
    X, Y = [], []
    for col in T:
        v, c = reduce(col, {})
        if v:
            L.append(col)
            combo = dict(c)
            combo[("L", len(L) - 1)] = Fraction(1)  # v = col + sum c vec, and col is the new L column
            insert(v, combo)
            v, c = reduce(col, {})
        # col = -(combination recorded in c), since reduce subtracts multiples of basis rows
        X.append(sorted([k[1], text(-x)] for k, x in c.items() if k[0] == "A"))
        Y.append(sorted([k[1], text(-x)] for k, x in c.items() if k[0] == "L"))
    rows = A_doc["rows"]
    case = {"format": "encabulator/translate-rank-case-v1", "mode": "rank_only", "n": n, "inputs": inputs,
            "A": A_doc, "T": T_doc}
    if len(L) <= n * inputs - 1:
        case["witness"] = {"X": X, "Y": Y, "L": {"format": "encabulator/sparse-matrix-v1", "rows": rows,
                                                 "columns": len(L),
                                                 "entries": sorted([i, j, text(v)] for j, c in enumerate(L)
                                                                   for i, v in c.items())}}
    return case, len(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--A", type=Path, required=True)
    ap.add_argument("--T", type=Path, required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--inputs", type=int, default=1)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    case, r_n = propose(json.loads(a.A.read_bytes()), json.loads(a.T.read_bytes()), a.n, a.inputs)
    with open(a.out, "x") as stream:
        json.dump(case, stream, separators=(",", ":"))
        stream.write("\n")
    print(json.dumps({"r_n": r_n, "witness": "witness" in case}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
