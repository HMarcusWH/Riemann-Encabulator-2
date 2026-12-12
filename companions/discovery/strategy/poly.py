"""Discover minimal rational linear lumpings of sparse polynomial vector fields."""

from fractions import Fraction

from discover import Span

from .common import BudgetStop
from .poly_verify import parse_problem


ZERO = Fraction(0)
ONE = Fraction(1)
MAX_TERMS = 60_000
MAX_CERT_TERMS = 6_144
DECIMAL_LIMIT = 10 ** 4096


def accumulate(poly, exponent, value, budget):
    """Canonical sparse accumulation, including exact cancellations."""
    candidate = budget.add(poly.get(exponent, ZERO), value)
    if candidate:
        if exponent not in poly and len(poly) >= MAX_TERMS:
            raise BudgetStop("polynomial term budget")
        poly[exponent] = candidate
    else:
        poly.pop(exponent, None)


def combine(weights, fields, budget):
    """Form a scalar linear combination before making a substitution."""
    result = {}
    for weight, poly in zip(weights, fields, strict=True):
        if weight:
            for exponent, value in poly.items():
                accumulate(result, exponent, budget.mul(weight, value), budget)
    return result


def differentiation_terms(poly, budget):
    for exponent, coefficient in poly.items():
        for j, power in enumerate(exponent):
            budget.tick()
            if power:
                alpha = exponent[:j] + (power - 1,) + exponent[j + 1:]
                yield alpha, j, budget.mul(coefficient, Fraction(power))


def gradient_rows(row, fields, n, budget):
    images = {}
    for alpha, j, value in differentiation_terms(combine(row, fields, budget), budget):
        images.setdefault(alpha, [ZERO] * n)[j] = value
    return sorted(images.items())


def sparse_jacobian_coefficients(fields, n, budget):
    matrices = {}
    width = n * n
    dense_at = max(8, (width + 3) // 4)
    for i, poly in enumerate(fields):
        for alpha, j, value in differentiation_terms(poly, budget):
            budget.tick()
            # At a fixed (component, coordinate), differentiation is injective
            # on monomials with a nonzero power of that coordinate.
            entries = matrices.setdefault(alpha, {})
            entries[i * n + j] = value
            if type(entries) is dict and len(entries) >= dense_at:
                budget.tick(width)
                flat = [ZERO] * width
                for index, coefficient in entries.items():
                    flat[index] = coefficient
                matrices[alpha] = flat
    return matrices


def coefficient_items(entries):
    if type(entries) is dict:
        return entries.items()
    return ((i, value) for i, value in enumerate(entries) if value)


def dense_coefficient(entries, n, budget):
    budget.tick(n * n)
    result = [[ZERO] * n for _ in range(n)]
    for index, value in coefficient_items(entries):
        i, j = divmod(index, n)
        result[i][j] = value
    return result


def jacobian_coefficients(fields, n, budget):
    """The conventional dense coefficient pencil, kept as a control."""
    matrices = {}
    for i, poly in enumerate(fields):
        for alpha, j, value in differentiation_terms(poly, budget):
            if alpha not in matrices:
                budget.tick(n * n)
                matrices[alpha] = [[ZERO] * n for _ in range(n)]
            matrices[alpha][i][j] = value
    return sorted(matrices.items())


def dot(left, right, budget):
    value = ZERO
    for a, b in zip(left, right, strict=True):
        budget.tick()
        if a and b:
            value = budget.add(value, budget.mul(a, b))
    return value


def invariant_closure(outputs, fields, n, budget, algorithm):
    span = Span(n, budget)
    origins = []
    for index, row in enumerate(outputs):
        if span.insert(row):
            origins.append(["output", index])
    cursor = 0
    if algorithm == "dense":
        matrices = jacobian_coefficients(fields, n, budget)
    while cursor < len(span.basis) < n:
        row = span.basis[cursor]
        if algorithm == "streamed":
            images = gradient_rows(row, fields, n, budget)
        else:
            images = (
                (alpha, [dot(row, column, budget) for column in zip(*matrix, strict=True)])
                for alpha, matrix in matrices
            )
        for alpha, image in images:
            if span.insert(image):
                origins.append(["gradient", cursor, list(alpha)])
                if len(span.basis) == n:
                    break
        cursor += 1
    return span, origins


def section_for(span, n, budget):
    """Solve E S = T, where the normalized echelon basis satisfies E = T D."""
    d = len(span.basis)
    section = [[ZERO] * d for _ in range(n)]
    for i in reversed(range(d)):
        pivot, row, coordinates = span.echelon[i]
        result = coordinates[:] + [ZERO] * (d - len(coordinates))
        for j in range(i + 1, d):
            later = span.echelon[j][0]
            scale = row[later]
            if scale:
                result = budget.scaled_subtract(result, scale, section[later])
        section[pivot] = result
    return section


def product(left, right, budget):
    result = {}
    for a, u in left.items():
        for b, v in right.items():
            exponent = tuple(i + j for i, j in zip(a, b, strict=True))
            accumulate(result, exponent, budget.mul(u, v), budget)
    return result


class Substitution:
    """Memoize each power of a substituted linear coordinate."""

    def __init__(self, section, dimension, budget):
        self.budget = budget
        self.one = {(0,) * dimension: ONE}
        self.powers = []
        for row in section:
            linear = {}
            for j, q in enumerate(row):
                if q:
                    exponent = (0,) * j + (1,) + (0,) * (dimension - j - 1)
                    linear[exponent] = q
            self.powers.append([self.one, linear])
        self.zero_slots = [i for i, chain in enumerate(self.powers) if not chain[1]]

    def apply(self, poly):
        result = {}
        for exponent, coefficient in poly.items():
            self.budget.tick(len(self.zero_slots))
            if any(exponent[i] for i in self.zero_slots):
                continue
            term = self.one
            for p, powers in zip(exponent, self.powers, strict=True):
                self.budget.tick()
                if not p:
                    continue
                while len(powers) <= p:
                    powers.append(product(powers[-1], powers[1], self.budget))
                term = product(term, powers[p], self.budget)
                if not term:
                    break
            for m, q in term.items():
                accumulate(result, m, self.budget.mul(q, coefficient), self.budget)
        return result


def wire_coefficient(value):
    # Avoid Python's variable run-time limit on decimal string conversion.
    if abs(value.numerator) >= DECIMAL_LIMIT or value.denominator >= DECIMAL_LIMIT:
        raise BudgetStop("polynomial coefficient exceeds certificate digit cap")
    return str(value)


def wire_matrix(matrix):
    return [[wire_coefficient(x) for x in row] for row in matrix]


def wire_polynomial(poly):
    return [{"exp": list(exponent), "coef": wire_coefficient(value)}
            for exponent, value in sorted(poly.items())]


def propose(problem, budget, *, closure="streamed", reduction="combine"):
    """Return a minimum output-preserving lumping candidate for an independent check.

    The dense path and substitute-first path are equal-goal transparent controls.
    Their order of arithmetic differs, so compare operation counts with that caveat.
    """
    if closure not in ("streamed", "dense") or reduction not in ("combine", "substitute"):
        raise ValueError("unknown polynomial strategy")
    n, fields, outputs = parse_problem(problem)
    for poly in fields:
        for q in poly.values():
            budget.observe(q)
    for row in outputs:
        for q in row:
            budget.observe(q)
    span, origins = invariant_closure(outputs, fields, n, budget, closure)
    basis = span.basis
    d = len(basis)
    section = section_for(span, n, budget)
    columns = list(zip(*section, strict=True))
    output_map = [[dot(row, column, budget) for column in columns] for row in outputs]
    substitute = Substitution(section, d, budget)
    if not d:
        reduced = []
    elif reduction == "combine":
        reduced = [substitute.apply(combine(row, fields, budget)) for row in basis]
    else:
        pulled_fields = [substitute.apply(poly) for poly in fields]
        reduced = [combine(row, pulled_fields, budget) for row in basis]
    if sum(map(len, reduced)) > MAX_CERT_TERMS:
        raise BudgetStop("reduced polynomial certificate term cap")
    return {
        "basis": wire_matrix(basis),
        "section": wire_matrix(section),
        "output_map": wire_matrix(output_map),
        "reduced": [wire_polynomial(poly) for poly in reduced],
        "origins": origins,
    }
