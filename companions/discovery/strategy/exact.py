"""Conventional exact constructors used by the strategy actions."""
from discover import Span

from .common import ONE, ZERO, identity, require, vector
from .problems import system


class Factor:
    """RREF of [A | b | I] records the effect of every row operation."""

    def __init__(self, rows, rhs, n, budget):
        m = len(rows)
        augmented = [list(row) + [rhs[i]] + unit
                     for i, (row, unit) in enumerate(zip(rows, identity(m), strict=True))]
        pivots = []
        for j in range(n):
            k = len(pivots)
            pivot = next((i for i in range(k, m) if augmented[i][j]), None)
            if pivot is None:
                continue
            augmented[k], augmented[pivot] = augmented[pivot], augmented[k]
            divisor = augmented[k][j]
            augmented[k] = [budget.div(v, divisor) for v in augmented[k]]
            for i, row in enumerate(augmented):
                if i != k and row[j]:
                    augmented[i] = budget.scaled_subtract(row, row[j], augmented[k])
            pivots.append(j)
        self.n, self.m = n, m
        self.work = budget
        self.augmented = augmented
        self.pivots = pivots
        self.rhs = rhs
        self.obstruction = next((row[n+1:] for row in augmented[len(pivots):] if row[n]), None)
        self.point = [ZERO] * n
        for i, j in enumerate(pivots):
            self.point[j] = augmented[i][n]

    def direction(self, j):
        direction = [ZERO] * self.n
        direction[j] = ONE
        for i, p in enumerate(self.pivots):
            direction[p] = -self.augmented[i][j]
        return direction

    def observe(self, target):
        if self.obstruction is not None:
            return {"kind": "inconsistent", "left": self.obstruction}
        residual = list(target)
        lam = [ZERO] * self.m
        for i, j in enumerate(self.pivots):
            if not target[j]:
                continue
            row = self.augmented[i]
            residual = self.work.scaled_subtract(residual, target[j], row[:self.n])
            lam = [self.work.add(x, self.work.mul(target[j], y))
                   for x, y in zip(lam, row[self.n+1:], strict=True)]
        nonzero = next((j for j, v in enumerate(residual) if v), None)
        if nonzero is None:
            return {"kind": "forced", "point": self.point, "lambda": lam,
                    "value": self.work.dot(lam, self.rhs)}
        return {"kind": "ambiguous", "point": self.point, "direction": self.direction(nonzero)}

    def solve(self):
        if self.obstruction is not None:
            return {"kind": "inconsistent", "left": self.obstruction}
        if len(self.pivots) == self.n:
            return {"kind": "unique", "solution": self.point,
                    "inverse": [r[self.n+1:] for r in self.augmented]}
        free = next(j for j in range(self.n) if j not in self.pivots)
        return {"kind": "nonunique", "solution": self.point, "direction": self.direction(free)}


def dense(problem, budget):
    n, a, b = system(problem, budget, derived=True)
    return Factor(a, b, n, budget).solve()


def position(target, basis, n, budget):
    """Express a new observation in a reused ordered basis."""
    span = Span(n, budget)
    for row in basis:
        require(span.insert(row), "dependent proposed basis")
    residual, coefficients = span.reduce(target)
    require(not any(residual), "new target is outside the retained observable span")
    return coefficients


def coordinate_blocks(problem, budget):
    """Cheap exact split on the common support graph, including the metric."""
    n = problem["dimension"]
    graph = [set() for _ in range(n)]
    for a in [*problem["operators"], problem["metric"]]:
        for i in range(n):
            for j in range(i):
                budget.tick()
                if a[i][j] != "0" or a[j][i] != "0":
                    graph[i].add(j)
                    graph[j].add(i)
    remaining = set(range(n))
    groups = []
    while remaining:
        todo = [min(remaining)]
        group = set()
        while todo:
            i = todo.pop()
            if i not in group:
                group.add(i)
                todo.extend(graph[i] - group)
        remaining -= group
        groups.append(sorted(group))
    require(len(groups) > 1, "common coordinate support is connected")
    order = [i for group in groups for i in group]
    basis = [[ONE if i == j else ZERO for j in order] for i in range(n)]
    inverse = [[ONE if i == j else ZERO for j in range(n)] for i in order]
    reduced = [[[a[i][j] for j in order] for i in order] for a in problem["operators"]]
    return {"basis": basis, "inverse": inverse, "sizes": [len(g) for g in groups],
            "reduced": reduced, "leaf_dispositions": []}
