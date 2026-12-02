#!/usr/bin/env python3
"""Generate X02 controls with independent unbounded Fraction arithmetic."""

from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path


FIXTURE = Path(__file__).parent.parent / "tests/fixtures/x02_moments.tsv"


def nullspace(matrix, columns):
    """Ordinary rational RREF with a canonical unit row for each free variable."""
    rows = [list(map(Fraction, row)) for row in matrix]
    pivot_columns = []
    for c in range(columns):
        rank = len(pivot_columns)
        candidates = [i for i in range(rank, len(rows)) if rows[i][c]]
        if not candidates:
            continue
        i = candidates[0]
        rows[rank], rows[i] = rows[i], rows[rank]
        scale = rows[rank][c]
        rows[rank] = [entry / scale for entry in rows[rank]]
        for i, row in enumerate(rows):
            if i != rank:
                rows[i] = [a - row[c] * b for a, b in zip(row, rows[rank])]
        pivot_columns.append(c)
    free = [j for j in range(columns) if j not in pivot_columns]
    basis = [[Fraction(0) for _ in free] for _ in range(columns)]
    for i, variable in enumerate(free):
        basis[variable][i] = Fraction(1)
    for i, variable in enumerate(pivot_columns):
        basis[variable] = [-rows[i][j] for j in free]
    return len(pivot_columns), len(free), basis


def canonical_basis(cutoff, parity, orders):
    """Generate actual parity lifts then evaluate the direct centered powers."""
    indices = range(-cutoff, cutoff + 1)
    nodes = {
        "full": indices,
        "even": range(cutoff + 1),
        "odd": range(1, cutoff + 1),
    }[parity]
    columns = []
    for selected in nodes:
        column = []
        for n in indices:
            if n == selected:
                column.append(1)
            elif parity != "full" and n == -selected:
                column.append(-1 if parity == "odd" else 1)
            else:
                column.append(0)
        columns.append(column)
    matrix = [[sum(a * n**j for a, n in zip(c, indices)) for c in columns] for j in orders]
    rank, free, kernel = nullspace(matrix, len(columns))
    reconstructed = [sum(column[i] * kernel[k][j] for k, column in enumerate(columns))
                     for i in range(len(indices)) for j in range(free)]
    return rank, free, reconstructed


def shell_reference(n):
    """Solve the independent raw interior moment equations for the shells."""
    k = n + 1
    grid = range(-k, k + 1)
    inner = range(-n, n + 1)
    slope = Fraction(sum(j**4 for j in grid), sum(j**2 for j in grid))
    cubic = [j**3 - slope*j for j in grid]
    outer = cubic[-1] / k
    s0 = len(inner)
    s2 = sum(j**2 for j in inner)
    s4 = sum(j**4 for j in inner)
    b0, b2 = -2 * outer, -2 * k*k * outer
    determinant = s0*s4 - s2*s2
    constant = (s4*b0 - s2*b2) / determinant
    quadratic = (s0*b2 - s2*b0) / determinant
    odd_linear = -2*k*cubic[-1] / s2
    even_shell = [outer if abs(j) == k else constant + quadratic*j*j for j in grid]
    odd_shell = [j*outer if abs(j) == k else j*odd_linear for j in grid]
    cubic_correction = [g - c for g, c in zip(cubic, odd_shell)]
    transport_correction = [j*e - c for j, e, c in zip(grid, even_shell, odd_shell)]
    return slope, cubic, even_shell, odd_shell, cubic_correction, transport_correction


def vector(values):
    return ",".join(map(str, values)) or "-"


def embedding_cases():
    for data, width in [([Fraction(7, 3)], 1), ([0], 5), ([-2, 1, 3], 7),
                        ([Fraction(1, 2), 0, -1, 2, Fraction(-5, 3)], 9)]:
        radius = (width - 1) // 2
        inner = len(data) // 2
        padded = [data[i + inner] if abs(i) <= inner else 0
                  for i in range(-radius, radius + 1)]
        moments = [sum(x * i**order for i, x in zip(range(-radius, radius + 1), padded))
                   for order in range(5)]
        form = sum(a * b * (i + j + 1) * (-1)**(i + j)
                   for i, a in enumerate(data) for j, b in enumerate(data))
        metric = sum((i + 2) * q*q for i, q in enumerate(data))
        yield ["embedding", width, vector(data), vector(padded), vector(moments), form, metric]


def cases():
    for k in range(5):
        for parity in ("full", "even", "odd"):
            for count in range(2*k + 2):
                orders = list(range(count))
                rank, free, result = canonical_basis(k, parity, orders)
                yield ["basis", k, parity, f"c{count}", rank, free, vector(result)]
    for k, orders in [
        (0, [0, 0, 10]), (1, [1, 0, 1, 23]), (2, [2, 2, 4]),
        (3, [0, 1, 3, 5, 6]), (4, [7, 1, 9]), (5, [3, 1, 3]),
    ]:
        for parity in ("full", "even", "odd"):
            rank, free, result = canonical_basis(k, parity, orders)
            yield ["basis", k, parity, f"a{vector(orders)}", rank, free, vector(result)]
    for k in range(1, 13):
        slope, cubic, even_shell, odd_shell, a, delta = shell_reference(k)
        yield ["shell", k, slope, vector(cubic), vector(even_shell), vector(odd_shell), vector(a), vector(delta)]
    yield from embedding_cases()


def case_ids(row_number, row):
    yield f"REF-X02-{row_number:03d}"
    if row.startswith("shell\t"):
        yield f"REF-X02-CUBIC-{row_number:03d}"


def run(write=False):
    generated = "".join("\t".join(map(str, case)) + "\n" for case in cases())
    if write:
        FIXTURE.write_text(generated, encoding="ascii")
    elif generated != FIXTURE.read_text(encoding="ascii"):
        raise SystemExit("X02 moment and cubic controls differ from the committed fixture")
    seen = [case for i, row in enumerate(generated.splitlines()) for case in case_ids(i, row)]
    for case in seen:
        print(f"REFERENCE_CASE {case}: PASS")
    print(f"X02 exact cases: {len(seen)}")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the committed fixture")
    run(parser.parse_args().write)


if __name__ == "__main__":
    main()
