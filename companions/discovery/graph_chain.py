"""Generate graph products and propose a finite disjoint-translate witness."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "verification"))
from check_graph_chain import matrices, check_graph_chain
from translate_rank import propose


def pilot(m):
    # [tag,q,r] represents the graph or point with parameter (q+r*t)/2.
    # No filling indices or coefficients are given to the linear search.
    def cycle(params):
        return [
            [sign, [["P", *x] if i == j else ["G", *v] for i, v in enumerate(params)]]
            for j, (a, b) in enumerate(params)
            for sign, x in ((1, (a // 2, b // 2)), (-1, (a, b)), (1, (4, 0)))
        ]

    c, t = (12, 0), (0, 2)
    return dict(
        model="Q(t)/mobius-product-v1",
        n=2,
        weight=m,
        bases=[cycle([c] * m)],
        cycles=[cycle([c] * m), cycle([t] + [c] * (m - 1))],
        dictionary=[[[1, [["G", *a] for a in params]]] for params in product((c, t), repeat=m)],
    )


def solve(goal):
    A, T = matrices(goal)
    case, _ = propose(A, T, 2, len(goal["cycles"]))
    evidence = {k: v for k, v in case.items() if k in ("A", "T", "witness", "dependence")}
    return evidence, check_graph_chain(goal, evidence)


if __name__ == "__main__":
    for m in (3, 4):
        print(solve(pilot(m))[1])
