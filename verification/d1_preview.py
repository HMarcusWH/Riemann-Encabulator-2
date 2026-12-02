"""Deterministic, untimed exact references for proposed D1 workloads."""

import json
from fractions import Fraction
from math import comb, factorial, lcm, prod


def require(condition, message):
    if not condition:
        raise ArithmeticError(message)


def magnitude_bits(value):
    return abs(value).bit_length()


def fraction_bits(value):
    return max(magnitude_bits(value.numerator), value.denominator.bit_length())


def fits_legacy_rational(value):
    return (
        -(1 << 63) <= value.numerator < (1 << 63)
        and 0 < value.denominator < (1 << 63)
    )


def hilbert(order):
    return [[Fraction(1, row + column + 1) for column in range(order)] for row in range(order)]


def residual_reference(order, shift):
    total = Fraction(0)
    max_bits = 0
    first_i64_excess = None
    for row, entries in enumerate(hilbert(order)):
        for column, entry in enumerate(entries):
            residual = entry - (shift if row == column else 0)
            squared = residual * residual
            total += squared
            for stage, value in (("residual", residual), ("square", squared), ("sum", total)):
                max_bits = max(max_bits, fraction_bits(value))
                if first_i64_excess is None and not fits_legacy_rational(value):
                    first_i64_excess = {"row": row, "column": column, "stage": stage}

    # Each anti-diagonal contributes identical 1/k^2 values. The shift
    # contributes -2*tau*trace(H) + n*tau^2 to that unshifted squared norm.
    unshifted = sum(Fraction(min(k, 2 * order - k), k * k) for k in range(1, 2 * order))
    trace = sum(Fraction(1, 2 * row + 1) for row in range(order))
    require(
        total == unshifted - 2 * shift * trace + order * shift**2,
        "residual identity mismatch",
    )
    require(total >= shift**2, "unexpected acceptance of empty-factor Hilbert certificate")
    require(first_i64_excess is not None, "expected an i64 component excess on order 13")
    return {
        "order": order,
        "shift": str(shift),
        "factor_columns": 0,
        "residual_squared": str(total),
        "threshold_squared": str(shift**2),
        "criterion": "Inconclusive",
        "largest_reduced_component_bits": max_bits,
        "first_i64_component_excess": first_i64_excess,
    }


def hilbert_solution_identity(order):
    # The coefficient at 1/(t+j+1) is the residue of
    # 1 - product(t-k, k=0..n-1) / product(t+j+1, j=0..n-1).
    # Evaluating at t=0,...,n-1 gives Hx=1.
    return [
        (-1) ** (order - 1 - column)
        * order
        * comb(order - 1, column)
        * comb(order + column, column)
        for column in range(order)
    ]


def solve_and_determinant_reference(order):
    matrix = hilbert(order)
    scales = [lcm(*(entry.denominator for entry in row)) for row in matrix]
    # The last column is the scaled RHS since each original RHS entry is 1.
    augmented = [
        [entry.numerator * (scale // entry.denominator) for entry in row] + [scale]
        for row, scale in zip(matrix, scales)
    ]
    require(
        all(
            [Fraction(value, scale) for value in row] == expected + [Fraction(1)]
            for row, scale, expected in zip(augmented, scales, matrix)
        ),
        "row clearing changed the original system",
    )
    input_bits = max(magnitude_bits(value) for row in augmented for value in row)
    stored_bits = input_bits
    product_bits = 0
    update_bits = 0
    previous_pivot = 1
    for k in range(order - 1):
        pivot = augmented[k][k]
        require(pivot != 0, "unexpected zero Hilbert pivot")
        for row in range(k + 1, order):
            for column in range(k + 1, order + 1):
                left = pivot * augmented[row][column]
                right = augmented[row][k] * augmented[k][column]
                product_bits = max(product_bits, magnitude_bits(left), magnitude_bits(right))
                difference = left - right
                update_bits = max(update_bits, magnitude_bits(difference))
                value, remainder = divmod(difference, previous_pivot)
                require(remainder == 0, "inexact Bareiss division")
                augmented[row][column] = value
                stored_bits = max(stored_bits, magnitude_bits(value))
            augmented[row][k] = 0
        previous_pivot = pivot

    scale_product = prod(scales)
    determinant = Fraction(augmented[-1][order - 1], scale_product)
    # Factorial product for the Cauchy determinant specialized to H.
    determinant_identity = Fraction(
        prod(factorial(k) ** 4 for k in range(order)),
        prod(factorial(k) for k in range(2 * order)),
    )
    require(
        determinant == determinant_identity and determinant > 0,
        "determinant identity mismatch",
    )

    solution = [Fraction(0)] * order
    for row in reversed(range(order)):
        subtotal = sum(
            augmented[row][column] * solution[column] for column in range(row + 1, order)
        )
        solution[row] = (Fraction(augmented[row][-1]) - subtotal) / augmented[row][row]
    require(solution == hilbert_solution_identity(order), "closed-form solution mismatch")
    require(
        all(sum(entry * value for entry, value in zip(row, solution)) == 1 for row in matrix),
        "solution fails the original equations",
    )
    return {
        "order": order,
        "determinant": str(determinant),
        "solution": [str(value) for value in solution],
        "widths": {
            "augmented_input_max": input_bits,
            "stored_elimination_max": stored_bits,
            "unreduced_product_max": product_bits,
            "unreduced_update_max": update_bits,
            "determinant_scale_product": scale_product.bit_length(),
            "determinant_denominator": determinant.denominator.bit_length(),
            "solution_component_max": max(map(fraction_bits, solution)),
        },
    }


def control_reference():
    largest_i64 = Fraction((1 << 63) - 1)
    temporary = largest_i64 + 1
    final = temporary - 1
    require(
        not fits_legacy_rational(temporary) and fits_legacy_rational(final),
        "i64 capacity control failed",
    )

    a, r, shift, scale = Fraction(5, 2), 1, Fraction(1, 2), 2
    residual = a - shift - r**2
    proper_residual = scale**2 * (a - shift) - (scale * r)**2
    uniform_residual = scale * (a - shift) - (scale * r)**2
    require(proper_residual == scale**2 * residual, "scaled residual identity mismatch")
    require(
        residual**2 >= shift**2
        and proper_residual**2 >= (scale**2 * shift)**2
        and uniform_residual**2 < (scale * shift)**2,
        "uniform scaling counterexample failed",
    )
    return {
        "i64_temporary": str(temporary),
        "i64_final": str(final),
        "factor_residuals": {
            "original": str(residual),
            "proper_scale": str(proper_residual),
            "uniform_scale": str(uniform_residual),
        },
    }


if __name__ == "__main__":
    records = {
        "scope": "untimed verification-only workload preview",
        "width_convention": "magnitude bits before sign, padding and metadata",
        "hilbert_13_residuals": [
            residual_reference(13, shift) for shift in (Fraction(1), Fraction(1, 2), Fraction(1, 13))
        ],
        "hilbert_32_system": solve_and_determinant_reference(32),
        "controls": control_reference(),
    }
    print(json.dumps(records, indent=2, sort_keys=True))
