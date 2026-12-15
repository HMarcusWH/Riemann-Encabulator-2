"""Propose ordered matrix word sums by enumeration, grouping or slot composition."""
from itertools import product
from math import comb
from .common import ONE, ZERO, dot, matrix, number, require, vector
from .problems import legacy_word_shape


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
    require(legacy_word_shape(problem), "outside ordered enumeration profile")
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


def propose_slots(problem, work):
    """Multiply sums of operators in slot order. No word expansion or permutation."""
    require("weights" not in problem, "flat word weights do not certify separability")
    require(not {"weightTrain", "weightStream"}.intersection(problem),
            "slot sums require unit or separable weights")
    n = problem["dimension"]
    ops = [matrix(a, n, n, work) for a in problem["operators"]]
    v = vector(problem["initial"], n, work)
    prefixes = []
    for t, mask in enumerate(problem["masks"]):
        coeffs = (vector(problem["slotWeights"][t], len(mask), work)
                  if "slotWeights" in problem else None)
        combined = [[ZERO] * n for _ in range(n)]
        for position, letter in enumerate(mask):
            work.tick()
            for dest, row in zip(combined, ops[letter], strict=True):
                for j, entry in enumerate(row):
                    if coeffs is not None:
                        entry = work.mul(coeffs[position], entry)
                    dest[j] = work.add(dest[j], entry)
        work.tick(n*n + n)  # Account for sparse dot scans and the emitted vector.
        v = [dot(row, v, work) for row in combined]
        prefixes.append(list(map(str, v)))
    return {"prefixes": prefixes[:-1], "value": prefixes[-1]}
