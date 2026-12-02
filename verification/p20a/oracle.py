"""Independent Fraction fixtures and certificate checks for the P20a prototype."""

from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, permutations, product
from math import factorial, prod
from random import Random


def gaussian_rank(matrix, columns):
    work = [list(row) for row in matrix]
    rank = 0
    for column in range(columns):
        pivot_row = next((i for i in range(rank, len(work)) if work[i][column]), None)
        if pivot_row is None:
            continue
        work[rank], work[pivot_row] = work[pivot_row], work[rank]
        pivot = work[rank][column]
        for i in range(rank + 1, len(work)):
            ratio = work[i][column] / pivot
            work[i][column:] = [
                value - ratio * leading
                for value, leading in zip(work[i][column:], work[rank][column:], strict=True)
            ]
        rank += 1
    return rank


def leibniz(matrix):
    indices = range(len(matrix))
    pairs = tuple(combinations(indices, 2))
    return sum(
        (-1) ** sum(order[i] > order[j] for i, j in pairs)
        * prod(matrix[i][order[i]] for i in indices)
        for order in permutations(indices)
    )


@dataclass(frozen=True)
class Case:
    name: str
    columns: int
    matrix: tuple[tuple[Fraction, ...], ...]
    rank: int
    determinant: Fraction | None

    @property
    def rows(self):
        return len(self.matrix)


def named_matrices():
    yield "empty-square", 0, ()
    yield "empty-rows", 4, ()
    yield "empty-columns", 0, ((), (), ())
    yield "zero-rectangle", 3, ((0, 0, 0), (0, 0, 0))
    yield "singular-square", 3, ((2, 1, 3), (-4, -2, -6), (0, 1, 1))
    yield "signed-row-clearing", 2, ((0, Fraction(1, 2)), (Fraction(2, 3), Fraction(1, 5)))
    yield "skipped-columns", 4, ((0, 1, 2, 1), (0, 2, 4, 0), (0, -1, -2, 3))

    denominator = (1 << 127) - 1
    yield "separate-determinant-width", 2, ((Fraction(1, denominator), 0), (0, Fraction(1, denominator)))
    large = (1 << 63) - 1
    yield "cancelled-products", 2, ((large, large - 1), (large + 1, large))

    for order in range(1, 6):
        yield f"hilbert-{order}", order, [
            [Fraction(1, i + j + 1) for j in range(order)] for i in range(order)
        ]
        nodes = [Fraction(2 * i - 3, (i % 3) + 1) for i in range(order)]
        yield f"vandermonde-{order}", order, [[x**j for j in range(order)] for x in nodes]


def exhaustive_matrices():
    for rows, columns in ((1, 1), (1, 2), (2, 1), (2, 2), (2, 3), (3, 2)):
        for ordinal, values in enumerate(product((-1, 0, 1), repeat=rows * columns)):
            matrix = [values[i : i + columns] for i in range(0, rows * columns, columns)]
            yield f"exhaustive-{rows}x{columns}-{ordinal}", columns, matrix


def seeded_matrices():
    rng = Random(0x50323041)

    def entry():
        return Fraction(rng.randrange(-4, 5), rng.randrange(1, 8))

    for rows, columns in ((2, 4), (3, 2), (3, 4), (4, 4), (4, 5), (5, 5)):
        for ordinal in range(5):
            matrix = [[entry() for _ in range(columns)] for _ in range(rows)]
            yield f"seeded-{rows}x{columns}-{ordinal}", columns, matrix
    for rows, columns in ((3, 5), (5, 3), (4, 4), (5, 5)):
        for ordinal in range(4):
            left = [(entry(), entry()) for _ in range(rows)]
            right = [(entry(), entry()) for _ in range(columns - 1)]
            matrix = [[0, *(a * x + b * y for x, y in right)] for a, b in left]
            yield f"seeded-dependent-{rows}x{columns}-{ordinal}", columns, matrix


def fixtures():
    """Return the encoded input stream and the independent expected cases."""
    requests = []
    cases = []
    for corpus in (named_matrices, exhaustive_matrices, seeded_matrices):
        for name, columns, entries in corpus():
            matrix = tuple(tuple(map(Fraction, row)) for row in entries)
            rank = gaussian_rank(matrix, columns)
            determinant = Fraction(leibniz(matrix)) if len(matrix) == columns else None
            if determinant is not None and (rank == columns) != bool(determinant):
                raise ArithmeticError(f"{name}: independent rank and determinant disagree")
            if name.startswith("hilbert-"):
                closed_form = Fraction(
                    prod(factorial(k) ** 4 for k in range(columns)),
                    prod(factorial(k) for k in range(2 * columns)),
                )
                if determinant != closed_form:
                    raise ArithmeticError(f"{name}: Hilbert determinant identity differs")
            if name.startswith("vandermonde-") and columns > 1:
                nodes = [row[1] for row in matrix]
                if determinant != prod(right - left for left, right in combinations(nodes, 2)):
                    raise ArithmeticError(f"{name}: Vandermonde determinant identity differs")
            values = ",".join(str(value) for row in matrix for value in row) or "-"
            requests.append(f"{name}\t{len(matrix)}\t{columns}\t{values}\n")
            cases.append(Case(name, columns, matrix, rank, determinant))
    return "".join(requests).encode("ascii"), cases


def parse_csv(field, item):
    if field == "-":
        return ()
    fields = field.split(",")
    values = tuple(map(item, fields))
    if any(str(value) != text for value, text in zip(values, fields, strict=True)):
        raise ValueError(f"noncanonical value in {field!r}")
    return values


def require(condition, case, message):
    if not condition:
        raise ValueError(f"{case.name}: {message}")


def check_case(line, case):
    name, determinant, rank, rows, columns, dependencies = line.split("\t")
    require(name == case.name, case, f"wrong case identity {name!r}")
    expected_determinant = "-" if case.determinant is None else str(case.determinant)
    require(determinant == expected_determinant, case, "wrong original-coordinate determinant")
    actual_rank = int(rank)
    require(rank == str(actual_rank) and 0 <= actual_rank <= min(case.rows, case.columns), case,
            "invalid rank representation or bounds")

    selected_rows = parse_csv(rows, int)
    selected_columns = parse_csv(columns, int)
    for indices, bound in ((selected_rows, case.rows), (selected_columns, case.columns)):
        require(len(indices) == len(set(indices)) == actual_rank, case, "wrong or duplicate pivot indices")
        require(all(0 <= index < bound for index in indices), case, "out-of-range pivot index")
    free = [column for column in range(case.columns) if column not in selected_columns]
    coefficients = parse_csv(dependencies, Fraction)
    require(len(coefficients) == actual_rank * len(free), case, "wrong dependency shape")

    minor = [[case.matrix[i][j] for j in selected_columns] for i in selected_rows]
    require(bool(leibniz(minor)), case, "singular selected minor in original coordinates")
    for row in case.matrix:
        for k, column in enumerate(free):
            reconstructed = sum(row[pivot] * coefficients[i * len(free) + k]
                                for i, pivot in enumerate(selected_columns))
            require(reconstructed == row[column], case, "free-column reconstruction differs")

    require(actual_rank == case.rank, case, "rank differs from rational Gaussian elimination")
    if name == "skipped-columns":
        require((selected_rows, selected_columns, coefficients) == ((0, 1), (1, 3), (0, 2, 0, 0)),
                case, "deterministic worked certificate differs")
    if name == "signed-row-clearing":
        require(determinant == "-1/3" and selected_rows == (1, 0), case, "worked swap sign or row order differs")


def check_output(actual: bytes, cases):
    """Check the exact responses and both halves of each returned certificate."""
    lines = actual.decode("ascii").split("\n")
    if lines[-1] != "" or len(lines) != len(cases) + 1:
        raise ValueError("unexpected P20a response line count or missing final newline")
    for line, case in zip(lines[:-1], cases, strict=True):
        check_case(line, case)
