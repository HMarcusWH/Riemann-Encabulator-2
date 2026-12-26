"""Finite cube12-v1 and cube12-compiled-v1 controls for AF2/AF4.

The source is PR 7 of the BS research project. The compiled table has
integer coefficients for four times the correction. Its specialization
uses the same group, orientation and J checker as direct16-v1.
"""

import json
import sys
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import combinations_with_replacement, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import direct16 as ref


def cube_columns():
    labels = tuple(product(range(2), repeat=3))
    groups = {}
    for i, j in combinations_with_replacement(range(8), 2):
        key = tuple(x + y for x, y in zip(labels[i], labels[j]))
        groups.setdefault(key, []).append((i, j))
    return [(x, y) for group in groups.values() for x in group for y in group if x != y]


def rule():
    raw = (HERE.parent / "w3-cube" / "solve.json").read_bytes()
    ref.need(
        sha256(raw).hexdigest()
        == "f57f5fe02e0c9176e4f1010732367e5b4ad01e304dc93aab255be2cd5f6ff44f",
        "changed cube source",
    )
    cols = cube_columns()
    return [
        (cols[i], Fraction(v)) for i, v in json.loads(raw)["certificate"]["solution"]
    ]


def expand(A, cubic, weights):
    """Expand uncollected directed pairs on the free labels."""
    P, O, z = cubic
    ref.need(A.total(P) == A.total(O), "unequal group sums")
    out = {}
    zero = A.zero
    for pole, s in [(p, 1) for p in P] + [(z, -1)]:
        for fibre, sign in ((O, s), (P, -s)):
            u, v, w = (A.sub(x, pole) for x in fibre)
            for x, y in ((u, v), (A.add(u, v), w)):
                a = (zero, y, x, A.add(x, y))
                l = a + tuple(A.add(pole, t) for t in a)
                for ((i, j), (k, h)), q in weights:
                    X, Y = (l[i], l[j]), (l[k], l[h])
                    if sorted(X) != sorted(Y):
                        ref.bump(out, (X, Y), -sign * 4 * q)
            for t in (u, v, w):
                if t != zero:
                    ref.bump(out, ((zero, zero), (t, A.neg(t))), sign)
    return out


def compile_rule():
    A = ref.free(6)
    a, b, c, d, e, z = (tuple(int(i == j) for j in range(6)) for i in range(6))
    cubic = (a, b, c), (d, e, A.sub(A.total((a, b, c)), A.add(d, e))), z
    out = expand(A, cubic, rule())
    table = {}
    for (x, y), v in out.items():
        ref.need(v.denominator == 1, "expected integral quarter-coefficients")
        ref.bump(table, (ref.pair(*x), ref.pair(*y)), int(v))
    ref.need((len(out), len(table)) == (151, 148), "unexpected template support")
    ref.tensors4(A, cubic, table)
    direct = ref.column4(A, cubic)
    ref.need(
        len(direct) == 182
        and ref.local_expansion(A, table) == ref.local_expansion(A, direct),
        "disagreement with direct16",
    )
    return table


def encode(table):
    doc = {
        "rule": "cube12-compiled-v1",
        "denominator": 4,
        "entries": [[x, y, v] for (x, y), v in sorted(table.items())],
    }
    return (json.dumps(doc, separators=(",", ":")) + "\n").encode()


def column4(A, cubic, table, allowed=None, *, formal=False):
    """Specialize, preserve multiplicities and direction, then check every tensor row."""
    P, O, z = cubic
    ref.need(len(P) == len(O) == 3 and A.total(P) == A.total(O), "unequal group sums")
    if not formal:
        ref.validate_cubic(A, cubic)
    letters = P + O[:2] + (z,)

    @lru_cache(None)
    def sub(v):
        return A.total(
            (x if a > 0 else A.neg(x))
            for x, a in zip(letters, v, strict=True)
            for _ in range(abs(a))
        )

    result = {}
    for (U, W), value in table.items():
        ref.need(len(U) == len(W) == 2, "wrong quadratic multiplicity")
        ref.need(
            type(value) is int and value != 0, "expected nonzero integer numerator"
        )
        X, Y = ref.pair(*map(sub, U)), ref.pair(*map(sub, W))
        if X != Y:
            ref.bump(result, (X, Y), value)
    ref.need(
        allowed is None or result.keys() <= set(allowed), "missing allowed quadratic"
    )
    ref.tensors4(A, cubic, result)
    return result


def compare(p, table):
    A, keys = ref.prime_cubics(p)
    cols = {}
    for key in keys:
        col = column4(A, key, table)
        ref.need(
            ref.local_expansion(A, col) == ref.local_expansion(A, ref.column4(A, key)),
            "different local tensors",
        )
        cols[key] = col
    rank, cycles = ref.kernel(A, keys)
    ref.need(
        rank == (p - 1) // 2 and rank + len(cycles) == len(keys), "incomplete kernel"
    )
    for v in cycles:
        q = {}
        for key, weight in v.items():
            ref.axpy(q, cols[key], Fraction(weight) / 4)
        lines = ref.linear_correction(A, ref.remainder(A, v, q, {}))
        ref.need(not ref.remainder(A, v, q, lines), "nonzero full J residual")
    stats = (len(keys), max(map(len, cols.values())), len(cycles))
    expected = {
        3: (8, 14, 7),
        5: (72, 42, 70),
        7: (328, 72, 325),
        11: (2748, 113, 2743),
        13: (6118, 125, 6112),
    }
    ref.need(stats == expected[p], "unexpected corpus or support change")
    return stats


if __name__ == "__main__":
    table = compile_rule()
    raw = encode(table)
    ref.need((HERE / "cube12-compiled-v1.json").read_bytes() == raw, "template drift")
    print("cube12-compiled-v1", sha256(raw).hexdigest(), flush=True)
    for p in (3, 5, 7, 11, 13) if "--full" in sys.argv else (3, 5):
        print(p, *compare(p, table), flush=True)
