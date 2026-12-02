"""Independent Fraction controls for finite P22 moment, pencil and core claims."""

from fractions import Fraction as Q
from itertools import permutations, product
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def determinant(matrix):
    return sum(
        (-1) ** sum(a > b for i, a in enumerate(order) for b in order[i + 1:])
        * prod(matrix[row][column] for row, column in enumerate(order))
        for order in permutations(range(len(matrix)))
    )


def prod(values):
    result = Q(1)
    for value in values:
        result *= value
    return result


def multiply(left, right):
    return [[sum(a * b for a, b in zip(row, column, strict=True))
             for column in zip(*right, strict=True)] for row in left]


def rank(rows):
    rows = [list(map(Q, row)) for row in rows]
    rank = 0
    for column in range(len(rows[0])):
        pivot = next((r for r in range(rank, len(rows)) if rows[r][column]), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        for r in range(rank + 1, len(rows)):
            ratio = rows[r][column] / rows[rank][column]
            rows[r] = [entry - ratio * p for entry, p in zip(rows[r], rows[rank], strict=True)]
        rank += 1
    return rank


def case_rows():
    for cutoff, parity in product(range(21), (0, 1)):
        nodes = range(parity, cutoff + 1)
        rows = [[(2 if n else 1) * n ** (2 * j + parity) for n in nodes] for j in range(4)]
        label = "ODD" if parity else "EVEN"
        yield "p22a", f"REF-P22A-KERNEL-{label}-{cutoff:02}", [len(nodes) - rank(rows)]

    e_positive = [Q(1), Q(-4, 5), Q(2, 5), Q(-4, 35), Q(1, 70), Q(0)]
    v_positive = [Q(0), Q(42), Q(-48), Q(27), Q(-8), Q(1)]
    e = e_positive[1:][::-1] + e_positive
    v = [-value for value in v_positive[1:][::-1]] + v_positive
    nodes = range(-5, 6)
    t = [n * value for n, value in zip(nodes, v, strict=True)]
    if any(sum(n ** j * value for n, value in zip(nodes, e, strict=True)) for j in (0, 2, 4, 6)):
        raise ValueError("the manuscript center section fails an even moment")
    if any(sum(n ** j * value for n, value in zip(nodes, v, strict=True)) for j in (1, 3, 5, 7)):
        raise ValueError("the manuscript odd seed fails an odd moment")
    yield "p22a", "REF-P22A-K5-PARITY", e + v + t
    for index, beta in enumerate((Q(1, 7), Q(2, 3), Q(1), Q(2), Q(5))):
        x = [[(beta + n * n) * value for n, value in zip(nodes, column, strict=True)]
             for column in (t, e)]
        gram = multiply(x, list(zip(*x, strict=True)))
        yield "p22a", f"REF-P22A-PAPER-GRAM-{index}", [gram[0][0], gram[0][1], gram[1][1],
                                                     determinant(gram)]

    domain = [[2, 1], [1, 3]]
    codomain = [[3, 1, 0], [1, 2, 1], [0, 1, 2]]
    operator = [[1, 2], [0, -1], [3, 1]]
    inverse = [[Q(3, 5), Q(-1, 5)], [Q(-1, 5), Q(2, 5)]]
    rhs = multiply(list(zip(*operator, strict=True)), codomain)
    adjoint = multiply(inverse, rhs)
    if multiply(domain, adjoint) != rhs:
        raise ValueError("direct metric adjoint violates the defining identity")
    yield "p22a", "REF-P22A-RECTANGULAR-ADJOINT", [x for row in adjoint for x in row]

    source = [2, -3, 5, 1, -2, 2, 1]
    factors = [Q(2, 3) + n * n for n in range(-3, 4)]
    chart = [x * factor for x, factor in zip(source, factors, strict=True)]
    yield "p22a", "REF-P22A-CENTERED-CHART", chart
    yield "p22a", "REF-P22A-PHYSICAL-TOLERANCE", [Q(9, 4), Q(841, 9)]

    he = [[2, 1], [1, -1]]
    ge = [[3, 1], [1, 2]]
    ho = [[1, 2, -1], [2, 0, 1], [-1, 1, 3]]
    go = [[4, 1, 0], [1, 3, 1], [0, 1, 2]]
    vector = [[1, 2], [0, -1], [3, 1]]
    left = multiply(ho, multiply(vector, ge))
    right = multiply(go, multiply(vector, he))
    yield "p22b", "REF-P22B-RECTANGULAR-ACTION", [
        left[i][j] - right[i][j] for i, j in product(range(3), range(2))
    ]
    yield "p22b", "REF-P22B-PENCIL-SPD", [determinant([[2, 1], [1, 2]]),
                                         determinant([[1, 1], [1, 1]])]
    eigenvalue = Q(2, 1)
    yield "p22b", "REF-P22B-PHYSICAL-COLLISION", [int(eigenvalue == Q(4, 2)),
                                                 int(eigenvalue == Q(2, 2))]
    nodes = (1, 2, 3)
    squared = [node * node for node in nodes]
    even = [squared[(i + 2) % 3] - squared[(i + 1) % 3] for i in range(3)]
    odd = [node * entry for node, entry in zip(nodes, even, strict=True)]
    if (sum(even) or sum(a * x for a, x in zip(squared, even, strict=True))
            or sum(Q(x, j) for j, x in zip(nodes, odd, strict=True))
            or sum(j * x for j, x in zip(nodes, odd, strict=True))):
        raise ValueError("the limiting K=3 frames violate the manuscript moment constraints")
    spectra = []
    for frame in (even, odd):
        metric = sum(x * x for x in frame)
        form = sum(a * x * x for a, x in zip(squared, frame, strict=True))
        spectra.extend([form, metric, Q(form, metric)])
    yield "p22b", "REF-P22B-PAPER-K3-LIMIT", spectra

    accepted = 0
    for a, b, c in product(range(-12, 5), range(-4, 5), range(-4, 5)):
        h = [[Q(a, 12), Q(b, 12)], [Q(b, 12), Q(c, 12)]]
        projector_complement = [[0, 0], [0, 1]]
        leakage = multiply(projector_complement, h)
        norm_sq = sum(x * x for row in leakage for x in row)
        if norm_sq <= Q(1, 16) and h[0][0] + Q(11, 12) >= 0:
            shifted = [[entry + (i == j) for j, entry in enumerate(row)]
                       for i, row in enumerate(h)]
            if shifted[0][0] < 0 or shifted[1][1] < 0 or determinant(shifted) < 0:
                raise ValueError("a verified core condition allows a negative ambient principal minor")
            accepted += 1
    yield "p22c", "REF-P22C-CORE-SHIFT-GRID", [17 * 9 * 9, accepted]


def run():
    grouped = {card: [] for card in ("p22a", "p22b", "p22c")}
    for card, identity, values in case_rows():
        grouped[card].append((identity, values))
    for card, rows in grouped.items():
        expected = "".join(f"{identity}\t{','.join(map(str, values))}\n" for identity, values in rows)
        fixture = ROOT / "tests" / "fixtures" / f"{card}_production.tsv"
        if fixture.read_bytes() != expected.encode("ascii"):
            raise ValueError(f"{card} fixture differs from independent rational replay")
        for identity, _ in rows:
            print(f"REFERENCE_CASE {identity}: PASS")


if __name__ == "__main__":
    run()
