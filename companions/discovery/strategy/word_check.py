"""Independent replay of exact ordered word sums on the original weighted problem."""
from itertools import combinations, product
from .common import ONE, ZERO, dot, fields, matrix, require, transpose, vector
from .problems import legacy_word_shape


def verify(goal, cert, grouped, meter):
    require(legacy_word_shape(goal), "outside ordered enumeration profile")
    fields(cert, ("value",))
    n, masks = goal["dimension"], goal["masks"]
    v = vector(goal["initial"], n, meter)
    ops = [matrix(a, n, n, meter) for a in goal["operators"]]
    weights = goal.get("weights")

    def apply(i, x):
        meter.tick(n)
        return [dot(row, x, meter) for row in ops[i]]

    def accumulate(total, weight, x):
        return [meter.add(a, meter.mul(weight, b)) for a, b in zip(total, x, strict=True)]

    if grouped:
        letters = masks[0]
        require(all(m == letters for m in masks), "unproved mask symmetry")
        for i, j in combinations(letters, 2):
            a, b = ops[i], ops[j]
            at, bt = transpose(a, n), transpose(b, n)
            for x, y in product(range(n), repeat=2):
                meter.tick()
                require(dot(a[x], bt[y], meter) == dot(b[x], at[y], meter), "nonzero commutator")
        class_weights = {}
        if weights is not None:
            for word, raw in zip(product(*masks), weights, strict=True):
                meter.tick(len(word))
                key = tuple(sorted(word))
                require(class_weights.setdefault(key, raw) == raw, "weight depends on order")

        # Pascal recurrence: each partial word has exactly one final letter.
        # Keep a canonical representative per class rather than an ordered word tree.
        layer = {(): (1, v)}
        for mask in masks:
            nxt = {}
            for prefix, (multiplicity, x) in layer.items():
                for i in mask:
                    meter.tick()
                    key = tuple(sorted((*prefix, i)))
                    if key not in nxt:
                        nxt[key] = (multiplicity, apply(i, x))
                    else:
                        count, known = nxt[key]
                        nxt[key] = (count + multiplicity, known)
            layer = nxt
        total = [ZERO]*n
        for key, (count, x) in layer.items():
            w = vector([class_weights[key]], 1, meter)[0] if weights is not None else ONE
            total = accumulate(total, meter.mul(count, w), x)
    else:
        # Stream one prefix at a time, in lexicographic leaf order.
        index = 0

        def visit(depth, x):
            nonlocal index
            if depth == len(masks):
                w = vector([weights[index]], 1, meter)[0] if weights is not None else ONE
                index += 1
                return accumulate([ZERO]*n, w, x)
            subtotal = [ZERO]*n
            for i in masks[depth]:
                y = visit(depth + 1, apply(i, x))
                subtotal = [meter.add(a, b) for a, b in zip(subtotal, y, strict=True)]
            return subtotal
        total = visit(0, v)

    require(vector(cert["value"], n, meter, 4096) == total, "wrong ordered sum")
    return {"kind": "orderedWordSumV1", "value": list(map(str, total))}


def verify_slots(goal, cert, meter):
    """Recompute every prefix by linearity, applying individual letters to the previous sum."""
    fields(cert, ("prefixes", "value"))
    require("weights" not in goal, "flat word weights do not certify separability")
    require(not {"weightTrain", "weightStream"}.intersection(goal),
            "slot sums require unit or separable weights")
    masks, n = goal["masks"], goal["dimension"]
    prefixes = cert["prefixes"]
    require(type(prefixes) is list and len(prefixes) == len(masks)-1,
            "expected one vector for each nonfinal prefix")
    ops = [matrix(a, n, n, meter) for a in goal["operators"]]
    previous = vector(goal["initial"], n, meter)
    for t, (mask, claim) in enumerate(zip(masks, [*prefixes, cert["value"]], strict=True)):
        coeffs = (vector(goal["slotWeights"][t], len(mask), meter)
                  if "slotWeights" in goal else [ONE] * len(mask))
        # Every word of length t+1 extends exactly one earlier word by exactly one letter.
        # Linear action therefore partitions the complete sum, even for noncommuting letters.
        subtotal = [ZERO] * n
        for letter, scalar in zip(mask, coeffs, strict=True):
            meter.tick(1 + n*n)
            for j, row in enumerate(ops[letter]):
                action = dot(row, previous, meter)
                subtotal[j] = meter.add(subtotal[j], meter.mul(scalar, action))
        meter.tick(n)
        require(vector(claim, n, meter, 4096) == subtotal, "wrong ordered prefix sum")
        previous = subtotal
    return {"kind": "orderedWordSumV1", "value": list(map(str, previous))}


def verify_states(goal, cert, meter):
    """Reconstruct mixtures before applying each operator. Check even masked states."""
    require("weightTrain" in goal, "state proof requires transitions")
    fields(cert, ("value", "statePrefixes"))
    masks, n = goal["masks"], goal["dimension"]
    prefixes = cert["statePrefixes"]
    require(type(prefixes) is list and len(prefixes) == len(masks)-1, "state prefix count")
    letters = [matrix(a, n, n, meter) for a in goal["operators"]]
    previous = [vector(goal["initial"], n, meter)]
    for mask, layer, claim in zip(masks, goal["weightTrain"], [*prefixes, [cert["value"]]], strict=True):
        width = len(layer[0][0])
        meter.tick(width*n)
        expected = matrix(claim, width, n, meter, 4096)
        next_state = [[ZERO]*n for _ in range(width)]
        coordinates = transpose(previous, n)
        for i, block in zip(mask, layer, strict=True):
            cols = transpose(matrix(block, len(previous), width, meter), width)
            for column, state in zip(cols, next_state, strict=True):
                meter.tick(n*(len(column)+n))
                mixed = [dot(column, v, meter) for v in coordinates]
                for k, row in enumerate(letters[i]):
                    state[k] = meter.add(state[k], dot(row, mixed, meter))
        require(next_state == expected, "state prefix mismatch")
        previous = next_state
    return {"kind": "orderedWordSumV1", "value": list(map(str, previous[0]))}


def verify_stream(goal, cert, path, meter):
    """Replay lexicographic rows, then collapse one suffix slot at a time."""
    from .word_stream import integral, layout, weights
    require("weightStream" in goal, "stream proof requires a weight descriptor")
    fields(cert, ("value", "split"))
    masks, n = goal["masks"], goal["dimension"]
    split, size = layout(masks, n)
    require(type(cert["split"]) is int and cert["split"] == split, "wrong stream split")
    expected = vector(cert["value"], n, meter, 4096)
    letters = [matrix(a, n, n, meter) for a in goal["operators"]]
    initial = vector(goal["initial"], n, meter)
    meter.tick(size*n)
    layer = [[0]*n for _ in range(size)]
    with weights(goal["weightStream"], path, meter) as read:
        for prefix in product(*masks[:split]):
            meter.tick(n*n*split)
            x = initial
            for i in prefix:
                x = [dot(row, x, meter) for row in letters[i]]
            x = [integral(z) for z in x]
            for j in range(size):
                w = read()
                layer[j] = [meter.add(u, meter.mul(v, w)) for u, v in zip(layer[j], x, strict=True)]

    # Each contiguous run shares its first remaining letter. Combine equal tails.
    for mask in masks[split:]:
        stride = len(layer) // len(mask)
        meter.tick(stride*n)
        combined = [[ZERO]*n for _ in range(stride)]
        for j, x in enumerate(layer):
            meter.tick(n*n)
            operator = letters[mask[j // stride]]
            target = combined[j % stride]
            for k, row in enumerate(operator):
                target[k] = meter.add(target[k], dot(row, x, meter))
        layer = combined
    require(len(layer) == 1 and layer[0] == expected, "streamed sum mismatch")
    return {"kind": "orderedWordSumV1", "value": list(map(str, expected))}
