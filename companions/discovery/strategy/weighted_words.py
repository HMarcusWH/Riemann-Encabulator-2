"""Propose state-prefix or streamed split proofs without a dense JSON weight table."""
from itertools import product

from .common import ZERO, dot, matrix, require, vector
from .word_stream import integral, layout, weights


def train(goal, work):
    """Apply each operator once per source state, then distribute to destinations."""
    require("weightTrain" in goal, "missing transition matrices")
    n = goal["dimension"]
    letters = [matrix(a, n, n, work) for a in goal["operators"]]
    state = [vector(goal["initial"], n, work)]
    history = []
    for mask, layer in zip(goal["masks"], goal["weightTrain"], strict=True):
        width = len(layer[0][0])
        following = [[ZERO]*n for _ in range(width)]
        for i, block in zip(mask, layer, strict=True):
            for x, row in zip(state, block, strict=True):
                work.tick(n*n + width)
                image = [dot(v, x, work) for v in letters[i]]
                for weight, y in zip(vector(row, width, work), following, strict=True):
                    if weight:
                        for k in range(n):
                            y[k] = work.add(y[k], work.mul(weight, image[k]))
        work.tick(width*n)
        history.append([list(map(str, y)) for y in following])
        state = following
    return {"statePrefixes": history[:-1], "value": history[-1][0]}


def stream(goal, path, work):
    """Walk the prefix tree once. Each row accumulates across the suffix columns."""
    require("weightStream" in goal, "missing weight stream")
    masks, n = goal["masks"], goal["dimension"]
    split, size = layout(masks, n)
    letters = [matrix(a, n, n, work) for a in goal["operators"]]
    start = vector(goal["initial"], n, work)
    work.tick(n*size)
    columns = [[0]*n for _ in range(size)]

    def act(i, x):
        work.tick(n*n)
        return [dot(row, x, work) for row in letters[i]]

    with weights(goal["weightStream"], path, work) as read:
        def visit(t, x):
            if t == split:
                x = [integral(z) for z in x]
                for column in columns:
                    w = read()
                    for k in range(n):
                        column[k] = work.add(column[k], work.mul(w, x[k]))
            else:
                for i in masks[t]:
                    visit(t+1, act(i, x))

        visit(0, start)
    total = [ZERO]*n
    for suffix, x in zip(product(*masks[split:]), columns, strict=True):
        for i in suffix:
            x = act(i, x)
        total = [work.add(a, b) for a, b in zip(total, x, strict=True)]
    return {"split": split, "value": list(map(str, total))}
