"""Conventional exact constructors used by the strategy actions."""
from discover import ObservationFactor as Factor, Span

from .common import ONE, ZERO, require
from .problems import system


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


class ConnectedSupport(ValueError):
    """Coordinate separation failed. Other reducing frames may exist."""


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
    if len(groups) <= 1:
        raise ConnectedSupport("common coordinate support is connected")
    order = [i for group in groups for i in group]
    basis = [[ONE if i == j else ZERO for j in order] for i in range(n)]
    inverse = [[ONE if i == j else ZERO for j in range(n)] for i in order]
    reduced = [[[a[i][j] for j in order] for i in order] for a in problem["operators"]]
    return {"basis": basis, "inverse": inverse, "sizes": [len(g) for g in groups],
            "reduced": reduced, "leaf_dispositions": []}
