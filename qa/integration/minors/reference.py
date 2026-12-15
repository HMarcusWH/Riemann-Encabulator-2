"""Regenerate a family of bidiagonal chains and its off-prime counterexamples."""
import itertools
import json
from fractions import Fraction as Q
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "companions/discovery/analysis"))
from minor_errors import analyze_cut


def sample(m, lo, hi):
    n = len(lo)
    y = [[int(i == j) for j in range(n)] for i in range(n)]
    z = [[y[i][j] - lo[i][j] - hi[i][j] for j in range(n)] for i in range(n)]
    goal = dict(field="Q", rows=list(range(n)), columns=list(range(n)), modulus=m,
                maxErrorSquared=str(sum(x*x for row in lo for x in row)))
    for key, matrix in zip("YZGE", (y, z, hi, lo), strict=True):
        goal[key] = [list(map(str, row)) for row in matrix]
    return analyze_cut(goal)


def chain(base, powers):
    n, m = len(powers)+1, base**sum(powers)
    lo = [[0]*n for _ in range(n)]
    hi = [[0]*n for _ in range(n)]
    hi[0][-1] = m
    for j, power in enumerate(powers):
        lo[j+1][j] = Q(1, base**power)
    w = sample(m, lo, hi)
    # The triangular perturbed block has det 1. Its corner correction
    # creates exactly one dependent row since m*prod(1/base**power)=1.
    if (w["rankZ"], w["row"]["rankLower"], w["detB"], w["detZ"]) != (n-1, n-1, "1", "0"):
        raise ValueError("chain mismatch")
    return w


def main():
    count = 0
    for base in (2, 3, 6):
        for size in range(1, 5):
            for powers in itertools.product((1, 2, 4), repeat=size):
                chain(base, powers)
                count += 1
        if chain(base, (1, 1, 1, 12))["uniform"]["rankLower"] != 3:
            raise ValueError("uniform factor no longer shows a loss")
    for m in (256, 81, 125):
        h = Q(1, m-1)
        w = sample(m, [[0, 0], [h, -h]], [[0, m], [0, 0]])
        if w["rankZ"] != 1 or w["row"]["rankLower"] != 1 or Q(w["detB"]) != m*h:
            raise ValueError("local-to-global control failed")
    print(json.dumps({"chains": count, "localObstructions": 3, "uniformLosses": 3}, sort_keys=True))


if __name__ == "__main__":
    main()
