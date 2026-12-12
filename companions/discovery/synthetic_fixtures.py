"""Reproducible, underdetermined integer inputs for exact observable tests."""

from hashlib import shake_256


WIDTHS = (16, 32, 64, 128, 256, 512)


def _bytes(family, label, size):
    domain = f"encabulator-width-v2:{family}:{label}".encode("ascii")
    return shake_256(domain).digest(size)


def _dot(left, right):
    return sum(a * b for a, b in zip(left, right, strict=True))


def _lift(action, basis, lower):
    """Choose upper rows of M so B M = action B for B = [I | D]."""
    rank = len(basis)
    upper = []
    for row, coefficients in zip(basis, action, strict=True):
        upper.append([_dot(coefficients, b) - _dot(row[rank:], t)
                      for b, t in zip(zip(*basis), zip(*lower), strict=True)])
    return upper + lower


def _evaluate(target, operators, word, point):
    # Apply the full matrices to a column, independently of row propagation.
    for index in reversed(word):
        point = [_dot(row, point) for row in operators[index]]
    return _dot(target, point)


def _case(width, family, rank, length, dense):
    n = 2 * rank
    identity = [[int(i == j) for j in range(rank)] for i in range(rank)]

    def block(label, columns, minimum):
        raw = iter(_bytes(family, label, rank * columns))
        return [[minimum + next(raw) % 4 for _ in range(columns)] for _ in range(rank)]

    # Keep the linear maps and word fixed as only the operand width changes.
    mixing = block("mixing", rank, 3)
    basis = [unit + row for unit, row in zip(identity, mixing, strict=True)]
    target = basis[0]
    # Repeated use of I + shift from e_0 spans all rank directions. Both
    # actions preserve the span, so its dimension is the exact quotient rank.
    shift = [[int(j in (i, i + 1)) for j in range(rank)] for i in range(rank)]
    operators = []
    for index, action in enumerate((shift, block("action", rank, 2))):
        lower = (block(f"lower:{index}", n, 1) if dense
                 else [[0] * rank + unit for unit in identity])
        operators.append(_lift(action, basis, lower))
    # The positive action makes coordinate 1 observable in the result, even
    # though the first observation alone places no constraint on it.
    word = [0, 1] + [x % 2 for x in _bytes(family, "word", length - 2)]

    # Scaling the rows exercises rational duals. Changing the final RHS by
    # one violates the exact sum relation for every family.
    rows = [[p * x for x in row] for p, row in zip((11, 13, 17), basis)]
    rows.append([sum(column) for column in zip(*rows)])

    # Opposite signs on the two halves and D >= 3 keep every observation
    # larger in magnitude than any planted coordinate. Leave headroom for
    # the kernel displacement (D[:, 0], -e_0) within the same bit width.
    high = 1 << (width - 1)
    point = []
    for i in range(n):
        raw = _bytes(family, f"point:{width}:{i}", width // 8)
        magnitude = high + 8 + int.from_bytes(raw, "big") % (high - 16)
        point.append(magnitude if i < rank else -magnitude)
    alternate = [point[i] + mixing[i][0] for i in range(rank)] + point[rank:]
    alternate[rank] -= 1
    rhs = [_dot(row, point) for row in rows]
    expected = _evaluate(target, operators, word, point)
    if (point[0] == alternate[0] or abs(point[0]) in map(abs, rhs)
            or rhs != [_dot(row, alternate) for row in rows]
            or expected != _evaluate(target, operators, word, alternate)):
        raise RuntimeError(f"invalid synthetic witnesses for {family} at width {width}")

    def strings(matrix):
        return [list(map(str, row)) for row in matrix]

    problem = {
        "kind": "observable", "dimension": n,
        "operators": [strings(matrix) for matrix in operators],
        "target": list(map(str, target)), "word": word,
        "rows": strings(rows), "rhs": list(map(str, rhs)),
    }
    vectors = [target, rhs, *rows, *operators[0], *operators[1]]
    return {
        "case_id": f"{family}-{width}", "family": family, "rank": rank,
        "problem": problem, "point": point, "alternate": alternate, "expected": expected,
        "input_bits": max(x.bit_length() for vector in vectors for x in vector),
    }


def cases(width):
    """Yield the fixed families, with witnesses kept outside the public problem."""
    if type(width) is not int or width not in WIDTHS:
        raise ValueError(f"unsupported synthetic width {width!r}")
    yield _case(width, "sparse_short", rank=2, length=4, dense=False)
    yield _case(width, "dense_long", rank=2, length=48, dense=True)
    yield _case(width, "dense_mid", rank=3, length=18, dense=True)
