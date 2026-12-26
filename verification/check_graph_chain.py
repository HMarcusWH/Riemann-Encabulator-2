"""Finite charts over Q(t). G(a) is y=(x-a)/(x-2), omitting 1 in each coordinate.

The determinant a-2 is nonzero. On x=0 the surviving point is a/2.
At infinity y=1 is excluded. On y=0 and infinity we have x=a and 2.
All retained faces have multiplicity one and avoid corners. Products use
disjoint coordinates. d uses zero minus infinity with alternating signs.
The model has no authority to settle the motivic comparison.
"""

from collections import Counter
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_translate_rank as tr
from check_linear import canonical, require


def const(c):
    return c, 0, 0, 0


def translate(chain, j):
    out = Counter()
    for cells, v in chain.items():
        moved = []
        for kind, (q, r, s, h) in cells:
            require(not s and not h, "u must be fresh")
            moved.append((kind, (q, r, r if j == 1 else 0, r if j == 2 else 0)))
        out[tuple(moved)] += v
    return out


def boundary(chain):
    out = Counter()
    for cells, c in chain.items():
        sign = 1
        for i, (kind, a) in enumerate(cells):
            require(kind in ("G", "P") and a not in (const(0), const(1)), "invalid face")
            if kind == "P":
                sign = -sign
                continue
            require(a != const(2), "graph degenerates")
            half = tuple(Fraction(v, 2) for v in a)
            for x, e in ((half, 1), (a, -1), (const(2), 1)):
                require(x not in (const(0), const(1)), "corner or missing face")
                out[cells[:i] + (("P", x),) + cells[i + 1 :]] += sign * c * e
    return Counter({k: v for k, v in out.items() if v})


def source(terms, m, degree):
    require(isinstance(terms, list) and 1 <= len(terms) <= 512, "chain length")
    out = Counter()
    for c, word in terms:
        require(type(c) is int and 0 < abs(c) <= 1000 and len(word) == m, "codimension")
        cells = []
        for kind, q, r in word:
            require(all(type(v) is int and abs(v) <= 10000 for v in (q, r)), "parameter")
            cells.append((kind, (Fraction(q, 2), Fraction(r, 2), 0, 0)))
        require(sum(1 + (k == "G") for k, a in cells) == degree, "wrong degree")
        out[tuple(cells)] += c
    boundary(out)
    require(any(out.values()), "zero pilot input")
    return out


def matrices(goal):
    require(
        set(goal) == {"model", "weight", "n", "cycles", "bases", "dictionary"}
        and goal["model"] == "Q(t)/mobius-product-v1",
        "unsupported chart",
    )
    m = goal["weight"]
    require(
        type(m) is int and m in (3, 4) and type(goal["n"]) is int and goal["n"] == 2,
        "only weights 3 and 4 and two translates",
    )
    require(
        1 <= len(goal["cycles"]) <= 8
        and len(goal["bases"]) <= 8
        and len(goal["dictionary"]) <= 128
        and sum(map(len, goal["dictionary"])) <= 1024,
        "pilot capacity",
    )
    A, T = [], []
    for terms in goal["bases"]:
        b = source(terms, m, 2 * m - 1)
        require(not boundary(b) and all(not a[1] for w in b for k, a in w), "not closed over base")
        A.append(b)
    cycles = [source(x, m, 2 * m - 1) for x in goal["cycles"]]
    require(all(not boundary(c) for c in cycles), "input is not closed")
    for j in (1, 2):
        for c in cycles:
            z = translate(c, j)
            require(not boundary(z), "translated input is not closed")
            T.append(z)
        for terms in goal["dictionary"]:
            y = source(terms, m, 2 * m)
            col = boundary(translate(y, j))
            require(col == translate(boundary(y), j) and not boundary(col), "pullback or d squared")
            A.append(col)
    labels = sorted(set().union(*A, *T))
    require(len(labels) <= 4096, "row limit")
    ids = {key: i for i, key in enumerate(labels)}

    def matrix(columns):
        return dict(
            format="encabulator/sparse-matrix-v1",
            rows=len(ids),
            columns=len(columns),
            entries=sorted(
                [ids[key], j, str(c)] for j, col in enumerate(columns) for key, c in col.items() if c
            ),
        )

    return matrix(A), matrix(T)


def check_graph_chain(goal, evidence):
    A, T = matrices(goal)
    require(
        set(evidence) <= {"A", "T", "witness", "dependence"}
        and canonical([evidence["A"], evidence["T"]]) == canonical([A, T]),
        "chart matrix mismatch",
    )
    result = tr.check_case(
        dict(
            evidence,
            format="encabulator/translate-rank-case-v1",
            mode="rank_only",
            n=2,
            inputs=len(goal["cycles"]),
        )
    )
    return dict(result, model=goal["model"], weight=goal["weight"], charted=True,
                open_obligations=list(tr.CLOSURE_HYPOTHESES))
