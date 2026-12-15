"""C24. Small exact comparisons only. No estimator, solver selection or theorem promotion."""
import argparse
import json
import subprocess
from collections import deque
from fractions import Fraction
from itertools import permutations, product
from math import prod
from pathlib import Path


def require(test, label):
    if not test:
        raise ValueError(f"comparison failed: {label}")


def bits(keys):
    for row in product((0, 1), repeat=len(keys)):
        yield dict(zip(keys, row, strict=True))


def contract(edges, cut, order):
    """Eliminate binary variables one at a time, retaining labels on every factor."""
    factors = [(edge, {(a, b): 2 + i + 3*a - b + a*b for a, b in product((0, 1), repeat=2)})
               for i, edge in enumerate(edges)]

    def evaluate(selected, labels):
        return prod(values[tuple(labels[k] for k in keys)] for keys, values in selected)

    for x in order:
        touched = [f for f in factors if x in f[0]]
        factors = [f for f in factors if x not in f[0]]
        keys = sorted({v for edge, _ in touched for v in edge if v != x})
        table = {tuple(row.values()): sum(evaluate(touched, {**row, x: bit}) for bit in (0, 1))
                 for row in bits(keys)}
        factors.append((keys, table))
    return cut, tuple(evaluate(factors, row) for row in bits(cut))


def graph_cases():
    shapes = [
        (4, [(0, 1), (1, 2), (2, 3)]),
        (5, [(0, 1), (1, 2), (1, 3), (3, 4)]),
        (6, [(0, 1), (1, 2), (3, 4), (4, 5), (0, 3), (1, 4), (2, 5)]),
    ]
    outputs = []
    for n, edges in shapes:
        cut = (0, n-1)
        expected = [0]*4
        for assignment in product((0, 1), repeat=n):
            cost = 1
            for i, (x, y) in enumerate(edges):
                a, b = assignment[x], assignment[y]
                cost *= (2+i if a == 0 else 5+i) - (b if a == 0 else 0)
            expected[2*assignment[0] + assignment[-1]] += cost
        goal = cut, tuple(expected)
        order = list(range(1, n-1))
        require(contract(edges, cut, order) == contract(edges, cut, order[::-1]) == goal, "cut contraction")
        # A relabelled cut with unchanged entries is a different target.
        require((cut[::-1], goal[1]) != goal and contract(edges, cut[::-1], order) != goal, "cut label")
        outputs.append(expected)
    return {"id": "O002", "pathTreeGrid": outputs, "contractionOrders": 2}


def permutation_tensors():
    # Coordinates are monomials x[0,j0] x[1,j1] x[2,j2] x[3,j3].
    # Enumerate Hamiltonian tours by fixing the first vertex. Independently
    # test whether iterating each successor map traverses one complete orbit.
    indices = range(4)
    tours = set()
    for suffix in permutations([1, 2, 3]):
        path = (0, *suffix, 0)
        edges = dict(zip(path[:-1], path[1:], strict=True))
        tours.add(tuple(edges[i] for i in indices))
    monomials = list(product(indices, repeat=4))
    signed = {}
    for prime in (2, 7):
        expansion = {}
        for perm in permutations(indices):
            inversions = sum(perm[i] > perm[j] for i in indices for j in range(i+1, 4))
            expansion[perm] = (1, int(perm in tours), (-1)**inversions % prime)
        checked = []
        for p in monomials:
            if len(set(p)) != 4:
                checked.append((0, 0, 0))
                continue
            unused, cycles = set(indices), 0
            while unused:
                v = min(unused)
                cycles += 1
                while v in unused:
                    unused.remove(v)
                    v = p[v]
            checked.append((1, int(cycles == 1), (-1)**(4-cycles) % prime))
        require(checked == [expansion.get(p, (0, 0, 0)) for p in monomials], "field-aware coefficients")
        signed[prime] = [row[2] for row in checked]
        require(sum(x[0] for x in checked) == 24 and sum(x[1] for x in checked) == 6, "support")
    require(signed[2] != signed[7] and 6 in signed[7] and 6 not in signed[2], "characteristic substitution")
    return {"id": "O003", "fieldCharacteristics": [2, 7], "coordinatesPerField": len(monomials),
            "hamiltonianMonomials": len(tours), "permanentMonomials": 24}


def fourier():
    # Unitary four-point DFT with root -i in Q(i). Pair arithmetic is exact.
    # A two-butterfly device feeds both first-stage pairs back for a second pass.
    roots = [(1, 0), (0, -1), (-1, 0), (0, 1)]

    def direct(x):
        return tuple(tuple(Fraction(sum(v*roots[(j*k) % 4][axis] for j, v in enumerate(x)), 2)
                           for axis in (0, 1)) for k in range(4))

    def circuit(x):
        even, odd = (x[0]+x[2], x[0]-x[2]), (x[1]+x[3], x[1]-x[3])
        raw = [(even[0]+odd[0], 0), (even[0]-odd[0], 0), (even[1], -odd[1]), (even[1], odd[1])]
        scaled = tuple((Fraction(u, 2), Fraction(v, 2)) for u, v in raw)
        return scaled, len(even) + len(odd)

    cases = list(product((-1, 0, 1), repeat=4))
    changed = False
    for x in cases:
        raw, feedback = circuit(x)
        ordered = tuple(raw[i] for i in (0, 2, 1, 3))
        require((ordered, feedback) == (direct(x), 4), "Fourier permutation, normalization and feedback")
        changed |= raw != direct(x)
        require((ordered, 0) != (direct(x), 4), "dropped feedback charge")
    require(changed, "omitted bit reversal")
    return {"id": "O004", "field": "Q(i)", "inputs": len(cases), "scale": "1/2", "feedbackValues": 4}


# Strassen's seven products. Each triple contains the coefficients of one
# left form, one right form and its contribution to the row-major output.
TERMS = [
    [[1, 0, 0, 1], [1, 0, 0, 1], [1, 0, 0, 1]],
    [[0, 0, 1, 1], [1, 0, 0, 0], [0, 0, 1, -1]],
    [[1, 0, 0, 0], [0, 1, 0, -1], [0, 1, 0, 1]],
    [[0, 0, 0, 1], [-1, 0, 1, 0], [1, 0, 1, 0]],
    [[1, 1, 0, 0], [0, 0, 0, 1], [-1, 1, 0, 0]],
    [[-1, 0, 1, 0], [1, 1, 0, 0], [0, 0, 0, 1]],
    [[0, 1, 0, -1], [0, 0, 1, 1], [1, 0, 0, 0]],
]


def multiplication(entries):
    def expansion(terms):
        return [sum(x[i]*y[j]*z[k] for x, y, z in terms) for i, j, k in product(range(4), repeat=3)]
    for i, j in product(range(4), repeat=2):
        a = [int(x == i) for x in range(4)]
        b = [int(x == j) for x in range(4)]
        entries.extend(sum(a[2*u+k]*b[2*k+v] for k in range(2)) for u, v in product(range(2), repeat=2))
    require(expansion(TERMS) == entries, "matrix multiplication identity")
    damaged = [[*TERMS[0][:2], [0, 0, 0, 1]], *TERMS[1:]]
    require(expansion(damaged) != entries, "altered multiplication term")
    return {"id": "O006", "productsInDecomposition": len(TERMS), "coordinates": len(entries)}


def polytope(edges):
    # Vertices of 0 <= x_i <= 1. Two vertices share an edge exactly when
    # they have two independent tight constraints in common. Independently
    # generate the edge set by taking one coordinate step at each vertex.
    points = list(product((0, 1), repeat=3))
    tight = [set(enumerate(x)) for x in points]
    adjacency = {(i, j) for i, j in permutations(range(8), 2) if len(tight[i] & tight[j]) == 2}
    steps = {(i, i ^ (1 << bit)) for bit in range(3) for i in range(8)}
    require(adjacency == steps, "cube adjacency")
    edges.extend(sorted(adjacency))
    distances = [[0 if i == j else 1 if (i, j) in adjacency else 99 for j in range(8)] for i in range(8)]
    additions = 0
    for k, i, j in product(range(8), repeat=3):
        distances[i][j] = min(distances[i][j], distances[i][k] + distances[k][j])
        additions += 1
    for start in range(8):
        found = {start: 0}
        queue = deque([start])
        while queue:
            node = queue.popleft()
            for u, v in steps:
                if node == u and v not in found:
                    found[v] = found[u] + 1
                    queue.append(v)
        require(distances[start] == [found[i] for i in range(8)], "independent shortest paths")
    walk = [0, 1, 3, 2, 6, 7]
    require(all((i, j) in steps for i, j in zip(walk, walk[1:])), "pivot walk")
    require(distances[0][7] == 3 and distances[0][7] not in (len(walk)-1, additions), "distance substitution")
    return {"id": "O009", "edges": len(edges)//2, "distance": distances[0][7],
            "pivotsInExampleWalk": len(walk)-1, "distanceAdditions": additions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", action="store_true", help="also check CP and shortest paths via Node")
    args = parser.parse_args()
    entries, edges = [], []
    results = [graph_cases(), permutation_tensors(), fourier(), multiplication(entries), polytope(edges)]
    if args.runtime:
        subprocess.run(["node", str(Path(__file__).with_name("runtime.mjs"))],
                       input=json.dumps({"terms": TERMS, "entries": entries, "edges": edges}), text=True, check=True)
    print(json.dumps({"scope": "comparison-only", "runtime": args.runtime, "results": results}, sort_keys=True))


if __name__ == "__main__":
    main()
