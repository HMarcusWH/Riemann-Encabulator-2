"""Problem shape checks and deterministic subproblem projections."""
from math import prod

from .common import bounded_int, fields, identity, matrix, plain, require, vector

LIMIT_TERMS = 3072
LIMIT_DEGREE = 12


def dimension(problem):
    require(type(problem) is dict and "dimension" in problem, "missing dimension")
    return bounded_int(problem["dimension"], 1, 24, "dimension")


def observations(problem, n, budget):
    require(type(problem["rows"]) is list and len(problem["rows"]) <= 24, "observation limit")
    m = len(problem["rows"])
    return matrix(problem["rows"], m, n, budget), vector(problem["rhs"], m, budget)


def poly_terms(raw, n, budget=None, expanded=False):
    """The verifier checks shape too. Coefficient order has no mathematical meaning."""
    from .common import number
    require(type(raw) is list and len(raw) <= (2 * LIMIT_TERMS if expanded else LIMIT_TERMS), "polynomial size limit")
    result = []
    exponent_set = set()
    for item in raw:
        fields(item, ("exp", "coef"))
        exp = item["exp"]
        require(type(exp) is list and len(exp) == n, "invalid exponent shape")
        require(all(type(e) is int and 0 <= e <= LIMIT_DEGREE for e in exp)
                and sum(exp) <= LIMIT_DEGREE, "polynomial degree limit")
        exp = tuple(exp)
        require(exp not in exponent_set, "repeated monomial")
        exponent_set.add(exp)
        coefficient = number(item["coef"], 4096 if expanded else 256)
        require(coefficient != 0, "use no terms for zero")
        if budget:
            budget.tick()
            budget.observe(coefficient)
        result.append((exp, coefficient))
    return result


def vector_field(value, n, nvars, budget=None, expanded=False):
    require(type(value) is list and len(value) == n and all(type(p) is list for p in value),
            "invalid vector field")
    require(sum(len(p) for p in value) <= (2 * LIMIT_TERMS if expanded else LIMIT_TERMS),
            "vector field term limit")
    return [poly_terms(p, nvars, budget, expanded) for p in value]


def tangent(problem, budget=None):
    fields(problem, ("kind", "dimension", "vector_field", "points", "word", "target", "rows", "rhs"))
    require(problem["kind"] == "tangent_observable", "not a tangent target")
    n = dimension(problem)
    f = vector_field(problem["vector_field"], n, n, budget)
    ps = problem["points"]
    require(type(ps) is list and len(ps) <= 16, "anchor limit")
    points = [vector(p, n, budget) for p in ps]
    word = problem["word"]
    require(type(word) is list and len(word) <= 128 and
            all(type(i) is int and 0 <= i < len(ps) for i in word), "invalid tangent word")
    h = vector(problem["target"], n, budget)
    rows, rhs = observations(problem, n, budget)
    return n, f, points, word, h, rows, rhs


def system(problem, budget=None, derived=False):
    fields(problem, ("kind", "dimension", "matrix", "rhs"), ("operators", "metric"))
    require(problem["kind"] == "linear_solve", "not a linear solve")
    n = dimension(problem)
    digits = 4096 if derived else 256
    a = matrix(problem["matrix"], n, n, budget, digits)
    b = vector(problem["rhs"], n, budget, digits)
    if "operators" in problem:
        require(type(problem["operators"]) is list and len(problem["operators"]) <= 5,
                "auxiliary operator limit")
        for operator in problem["operators"]:
            matrix(operator, n, n, budget, digits)
    if "metric" in problem:
        matrix(problem["metric"], n, n, budget, digits)
    return n, a, b


def linear_leaf(problem):
    return {k: problem[k] for k in ("kind", "dimension", "matrix", "rhs")}


def block_goal(problem):
    n = problem["dimension"]
    return {"kind": "block_decomposition", "dimension": n,
            "operators": [problem["matrix"], *problem.get("operators", [])],
            "metric": problem.get("metric", plain(identity(n)))}


def polynomial_goal(problem):
    return {"kind": "polynomial", "dimension": problem["dimension"],
            "vector_field": problem["vector_field"], "outputs": [problem["target"]]}


def filter_problem(problem):
    return {k: v for k, v in problem.items() if k != "dimension"}


def filter_shape(problem, n, budget):
    fields(problem, ("kind", "dimension", "rows", "columns", "rowMajor", "signs"))
    h = bounded_int(problem["rows"], 1, 4096, "filter rows")
    require(bounded_int(problem["columns"], 1, 24, "columns") == n, "filter dimension mismatch")
    require(problem["signs"] in (["-1"], ["1"], ["-1", "1"]), "filter signs")
    budget.tick(n*h)
    vector(problem["rowMajor"], n*h, budget)


def legacy_word_shape(problem):
    """Only call after validating masks. Keep enumeration within the original limits."""
    masks = problem["masks"]
    return (not {"slotWeights", "weightTrain", "weightStream"}.intersection(problem)
            and len(masks) <= 8 and prod(map(len, masks)) <= 65536)


def word_shape(problem, n, budget):
    forms = ("weights", "slotWeights", "weightTrain", "weightStream")
    fields(problem, ("kind", "dimension", "operators", "initial", "masks"), forms)
    ops, masks = problem["operators"], problem["masks"]
    require(type(ops) is list and 1 <= len(ops) <= 8, "operator alphabet size")
    require(type(masks) is list and 1 <= len(masks) <= 10, "word length")
    require(sum(k in problem for k in forms) <= 1, "conflicting word weights")
    budget.tick(n+n*n*len(ops))
    vector(problem["initial"], n, budget)
    for op in ops:
        matrix(op, n, n, budget)
    count = 1
    for m in masks:
        require(type(m) is list and 1 <= len(m) <= len(ops) and
                all(type(i) is int and 0 <= i < len(ops) for i in m) and
                sorted(set(m)) == m, "slot mask")
        count *= len(m)
        require(count <= 1 << 20, "ordered word count")
    if "weights" in problem:
        require(legacy_word_shape(problem), "flat weight limits")
        budget.tick(count)
        vector(problem["weights"], count, budget)
    if "slotWeights" in problem:
        rows = problem["slotWeights"]
        require(type(rows) is list and len(rows) == len(masks), "slot weight count")
        for mask, row in zip(masks, rows, strict=True):
            budget.tick(len(mask))
            vector(row, len(mask), budget)
    if "weightTrain" in problem:
        train = problem["weightTrain"]
        require(type(train) is list and len(train) == len(masks), "train slot count")
        width = 1
        for mask, layer in zip(masks, train, strict=True):
            require(type(layer) is list and len(layer) == len(mask), "train mask size")
            first = layer[0]
            require(type(first) is list and len(first) == width and type(first[0]) is list,
                    "train source width")
            next_width = bounded_int(len(first[0]), 1, 8, "train destination width")
            budget.tick(len(mask)*width*next_width)
            for block in layer:
                matrix(block, width, next_width, budget)
            width = next_width
        require(width == 1, "train must finish at width one")
    if "weightStream" in problem:
        from .word_stream import validate
        validate(problem["weightStream"], count)


def shape(problem, budget):
    n = dimension(problem)
    tag = problem.get("kind")
    if tag == "positiveRealHingeV1":
        filter_shape(problem, n, budget)
    elif tag == "orderedWordSumV1":
        word_shape(problem, n, budget)
    elif tag == "linear_solve":
        system(problem, budget)
    elif tag == "tangent_observable":
        tangent(problem, budget)
    elif tag == "polynomial":
        fields(problem, ("kind", "dimension", "vector_field", "outputs"))
        vector_field(problem["vector_field"], n, n, budget)
        outputs = problem["outputs"]
        require(type(outputs) is list and len(outputs) <= 24, "output row limit")
        matrix(outputs, len(outputs), n, budget)
    elif tag == "polynomial_blocks":
        fields(problem, ("kind", "dimension", "vector_field", "metric"))
        vector_field(problem["vector_field"], n, n, budget)
        matrix(problem["metric"], n, n, budget)
    elif tag == "block_decomposition":
        fields(problem, ("kind", "dimension", "operators", "metric"))
        ops = problem["operators"]
        require(type(ops) is list and 1 <= len(ops) <= 6, "operator limit")
        for a in ops:
            matrix(a, n, n, budget)
        matrix(problem["metric"], n, n, budget)
    elif tag in ("quotient", "observable"):
        from verify import parse_problem
        parse_problem(problem, budget)
    else:
        raise ValueError("unsupported problem kind")
    return n
