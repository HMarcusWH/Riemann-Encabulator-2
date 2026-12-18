"""Regenerate stability proofs. Write each one only after exact replay."""

from argparse import ArgumentParser
import json
from math import lcm
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay

if not __debug__:
    raise RuntimeError("Enable assertions for the research LP proposer.")

D = replay.load("discover")
import numpy as np
from scipy.optimize import linprog


def graph(k, r):
    m = 1 << (r + 1)
    constraints = np.zeros((2*m, m+2), dtype=np.int64)
    changes = []
    for edge in range(2*m):
        x = format(edge, f"0{r+2}b")
        a = int(x[1:-1], 2)
        b = int(D.advance(x, k)[1:-1], 2)
        constraints[edge, edge//2] += 1
        constraints[edge, edge % m] -= 1
        constraints[edge, m] = 4 * (edge % 4 == 2) - 1
        constraints[edge, m+1] = 1
        changes.append([int(b & j == j) - int(a & j == j)
                        for j in range(1, 2**r, 2) if j != 3])
    return constraints, changes


def separate(matrix, changes, c, sign):
    obj = [sign * D.dot(row, c) for row in changes]
    m = matrix.shape[1] - 2
    lp = linprog(-np.array(obj, dtype=float), A_eq=matrix.T,
                 b_eq=np.r_[np.zeros(m+1), 1.0], method="highs-ds")
    if not lp.success:
        raise ArithmeticError(lp.message)
    f = {i: D.Q(x) for i, x in enumerate(lp.x) if x > 1e-10}
    p = tuple(D.Q(-x) for x in lp.eqlin.marginals)
    # Reject any rounding that loses feasibility or equality of LP objectives.
    assert sum(f.values()) == 1 and all(v > 0 for v in f.values())
    assert all(sum(int(matrix[i, j]) * v for i, v in f.items()) == 0
               for j in range(m+1))
    assert p[-1] == sum(obj[i] * v for i, v in f.items())
    assert all(p[i//2] - p[i % m] + p[m] * int(matrix[i, m]) + p[-1] >= obj[i]
               for i in range(len(obj)))
    return p[-1], f, p


def pack(k, r, mode, base, solved, tight, tests):
    columns = list(base.values())
    compact = {}
    upper = []
    for _, _, weights in solved.values():
        denom = lcm(*(x.denominator for x in weights.values()))
        row = [denom]
        for j, value in weights.items():
            row.extend([compact.setdefault(j, len(compact)), int(denom * value)])
        upper.append(row)
    bound, c, _ = solved[tight]
    return dict(rule=k, width=r, mode=mode, bound=str(bound), score=D.ds(c),
                tight=list(solved).index(tight),
                potentials=[D.ds(p) for _, _, p in tests],
                columns=[columns[j] for j in compact], upper=upper)


def search(k, r, mode):
    matrix, changes = graph(k, r)
    base = D.initial(k, r)
    real = np.array(list(base), dtype=float)
    solved = {row: D.lp(row, list(base), real) for row in D.functionals(r, mode)}
    for _ in range(2000):
        row = max(solved, key=lambda a: solved[a][0])
        _, c, _ = solved[row]
        # Refresh any winner violating an old cut. Earlier upper proofs stay valid.
        if any(abs(D.dot(c, z)) > 1 for z in base):
            solved[row] = D.lp(row, list(base), np.array(list(base), dtype=float))
            continue
        tests = [separate(matrix, changes, c, s) for s in (-1, 1)]
        if max(cost for cost, _, _ in tests) <= 1:
            return pack(k, r, mode, base, solved, row, tests)
        for cost, flow, _ in tests:
            if cost > 1:
                z = D.linear([(v, changes[i]) for i, v in flow.items()])
                assert z not in base
                base[z] = {str(i): str(v) for i, v in flow.items()}
    raise ArithmeticError("separation budget exhausted")


def encode(proof):
    def compact(x):
        return json.dumps(x, separators=(",", ":"))

    keys = ("rule", "width", "mode", "bound", "score", "tight", "potentials", "columns")
    lines = [f'  "{key}":{compact(proof[key])},' for key in keys]
    lines.append('  "upper":[')
    lines.append(",\n".join(compact(row) for row in proof["upper"]))
    return "{\n" + "\n".join(lines) + "\n  ]\n}"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new directory for verified JSON proofs")
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=False)
    for r in range(2, 6):
        rules = [k for k in replay.classify(r) if replay.mirror(k) >= k]
        for mode in replay.cases(r):
            # Two proofs per file for the larger lists of directions.
            chunk = 2 if len(replay.directions(r, mode)) > 100 else len(rules)
            for i in range(0, len(rules), chunk):
                records = []
                for k in rules[i:i + chunk]:
                    raw = encode(search(k, r, mode))
                    bound = replay.verify(json.loads(raw), k, r, mode)
                    records.append(raw)
                    print(r, mode, k, bound, flush=True)
                name = f"r{r}-{mode}-{1 + i//chunk}.json"
                data = "[\n" + ",\n".join(records) + "\n]\n"
                (out / name).write_text(data, encoding="utf-8")


if __name__ == "__main__":
    main()
