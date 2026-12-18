"""Enumerate allowed sets of edge patterns between independent-set layers."""
from collections import Counter
from itertools import combinations


def require(condition, message):
    if not condition:
        raise ValueError(message)


def step(row, matrix):
    return tuple(sum(x * a for x, a in zip(row, col, strict=True))
                 for col in zip(*matrix, strict=True))


def bits(mask, n):
    return [i for i in range(n) if mask >> i & 1]


def rotate(mask, offset, n):
    return ((mask << offset) | (mask >> (n - offset))) & ((1 << n) - 1)


def orbit_data(n):
    canonical = [min(rotate(x, j, n) for j in range(n)) for x in range(1 << n)]
    independent = [x for x in range(1 << n) if not x & rotate(x, 1, n)]
    sizes = Counter(canonical[x] for x in independent)
    reps = sorted(sizes)
    start = tuple(sizes[x] * (-1) ** x.bit_count() for x in reps)
    require(sum(start) == 1, "circumference must have signed count 1")
    return canonical, independent, reps, start


def model(n):
    """Class labels are minimum raw masks producing the same transfer matrix."""
    canonical, independent, reps, start = orbit_data(n)

    def matrix(seam):
        rows = []
        for a in reps:
            forbidden = 0
            for i in bits(a, n):
                forbidden |= rotate(seam, i, n)
            row = Counter()
            for b in independent:
                if not b & forbidden:
                    row[canonical[b]] += (-1) ** b.bit_count()
            rows.append(tuple(row[b] for b in reps))
        return tuple(rows)

    table = {}
    by_rotation = {}
    for seam in sorted(set(canonical)):
        by_rotation[seam] = table.setdefault(matrix(seam), seam)
    classes = [by_rotation[s] for s in canonical]
    return start, {s: mat for mat, s in table.items()}, classes


def obstruction(start, matrices, group):
    """Check all extensions of a spanning set. Keep actual words as witnesses."""
    pivots = {}
    queue = []

    def add(word, row):
        residual = row
        for i, basis in pivots.items():
            a = residual[i]
            if a:
                residual = tuple(basis[i] * x - a * y
                                 for x, y in zip(residual, basis, strict=True))
        for i, x in enumerate(residual):
            if x:
                pivots[i] = residual
                queue.append((word, row))
                break

    add((), start)
    # List iteration visits new independent rows added during the traversal.
    for word, row in queue:
        for seam in group:
            y = step(row, matrices[seam])
            if sum(y) != 1:
                return word + (seam,), sum(y)
            add(word + (seam,), y)
    return None


def maximal_cliques(neighbors):
    """Bron–Kerbosch with a pivot on the graph of compatible pairs."""
    def visit(selected, candidates, excluded):
        if not (candidates or excluded):
            yield frozenset(selected)
            return
        pivot = max(candidates | excluded, key=lambda x: len(candidates & neighbors[x]))
        for vertex in sorted(candidates - neighbors[pivot]):
            yield from visit(selected | {vertex}, candidates & neighbors[vertex],
                             excluded & neighbors[vertex])
            candidates.remove(vertex)
            excluded.add(vertex)

    yield from visit(set(), set(neighbors), set())


def maximal_survivors(cliques, triples):
    # Every surviving subalphabet of a clique must omit at least one member
    # of each failed triple contained in the clique.
    seen = set()
    good = set()

    def split(group):
        if group in seen:
            return
        seen.add(group)
        for t in triples:
            if t <= group:
                for vertex in t:
                    split(group - {vertex})
                return
        good.add(group)

    for g in cliques:
        split(g)
    return sorted(tuple(sorted(g)) for g in good if not any(g < h for h in good))


def search(start, matrices):
    failed = {}

    def safe(group):
        evidence = obstruction(start, matrices, group)
        if evidence is not None:
            failed[group] = evidence
            return False
        return True

    valid = [s for s in sorted(matrices) if safe((s,))]
    neighbors = {s: set() for s in valid}
    for a, b in combinations(valid, 2):
        if safe((a, b)):
            neighbors[a].add(b)
            neighbors[b].add(a)

    cliques = list(maximal_cliques(neighbors))
    triples = sorted({t for g in cliques for t in combinations(sorted(g), 3)})
    bad = [frozenset(t) for t in triples if not safe(t)]
    families = maximal_survivors(cliques, bad)
    # These are upper candidates only. replay.py must prove each one safe.
    return families, failed, len(cliques)
