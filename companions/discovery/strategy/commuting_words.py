"""Propose the weighted sum of ordered matrix words, optionally grouped."""
from itertools import product
from math import comb
from .common import ONE, ZERO, dot, matrix, number, require, vector


def classes(total, count):
    if count == 1:
        yield (total,), 1
        return
    for i in range(total+1):
        for rest, multiplicity in classes(total-i, count-1):
            yield (i, *rest), comb(total, i)*multiplicity


def grouped_terms(problem, operators, work):
    masks = problem["masks"]
    active = masks[0]
    require(all(row == active for row in masks), "different slot masks")
    for pos, i in enumerate(active):
        for j in active[pos+1:]:
            a, b = operators[i], operators[j]
            for u, v in zip(a, b, strict=True):
                for x, y in zip(zip(*a), zip(*b), strict=True):
                    work.tick()
                    require(dot(u, y, work) == dot(v, x, work), "noncommuting operators")
    weights = {}
    if "weights" in problem:
        for word, raw in zip(product(*masks), problem["weights"], strict=True):
            work.tick(len(word))
            counts = tuple(word.count(k) for k in active)
            weight = number(raw)
            require(weights.setdefault(counts, weight) == weight, "asymmetric weights")
    for counts, multiplicity in classes(len(masks), len(active)):
        work.tick()
        weight = work.mul(multiplicity, weights.get(counts, ONE))
        yield [k for k, count in zip(active, counts, strict=True) for _ in range(count)], weight


def propose(problem, work, grouped):
    n = problem["dimension"]
    operators = [matrix(a, n, n, work) for a in problem["operators"]]
    start = vector(problem["initial"], n, work)
    if grouped:
        terms = grouped_terms(problem, operators, work)
    else:
        weights = problem.get("weights")
        terms = ((word, number(weights[i]) if weights else ONE)
                 for i, word in enumerate(product(*problem["masks"])))
    total = [ZERO]*n
    for word, weight in terms:
        work.tick()
        x = start
        for k in word:
            work.tick(n)
            x = [dot(row, x, work) for row in operators[k]]
        total = [work.add(t, work.mul(weight, v)) for t, v in zip(total, x, strict=True)]
    return {"value": list(map(str, total))}
