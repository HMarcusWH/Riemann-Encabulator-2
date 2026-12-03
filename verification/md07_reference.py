"""Independently expand and replay exact semialgebraic bound certificates."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
import json
from pathlib import Path
from random import Random
import subprocess


COMPANION = Path(__file__).resolve().parents[1] / "companions" / "proof-runtime"


def total(*polynomials):
    terms = defaultdict(Q)
    for polynomial in polynomials:
        for powers, coefficient in polynomial.items():
            terms[powers] += coefficient
    return {powers: coefficient for powers, coefficient in terms.items() if coefficient}


def scaled(polynomial, factor):
    return {powers: coefficient * factor for powers, coefficient in polynomial.items() if coefficient * factor}


def product(left, right):
    terms = defaultdict(Q)
    for powers, coefficient in left.items():
        for other_powers, other_coefficient in right.items():
            monomial = tuple(map(sum, zip(powers, other_powers, strict=True)))
            terms[monomial] += coefficient * other_coefficient
    return {powers: coefficient for powers, coefficient in terms.items() if coefficient}


def evaluate(polynomial, point):
    result = Q(0)
    for powers, coefficient in polynomial.items():
        for power, coordinate in zip(powers, point, strict=True):
            coefficient *= coordinate ** power
        result += coefficient
    return result


def wire(polynomial):
    return [{"exponents": powers, "coefficient": str(coefficient)} for powers, coefficient in sorted(polynomial.items())]


def random_factor(rng, variables):
    terms = {}
    for _ in range(rng.randrange(1, 7)):
        term = tuple(rng.randrange(3) for _ in range(variables))
        coefficient = Q(rng.randrange(-7, 8), rng.randrange(1, 6))
        if coefficient:
            terms[term] = coefficient
    return terms


def certificate(rng, index):
    variables = index % 3 + 2
    origin = (0,) * variables
    unit = {origin: Q(1)}
    x = {(1,) + origin[1:]: Q(1)}
    y = {(0, 1) + origin[2:]: Q(1)}
    y_minus_one = total(y, scaled(unit, -1))
    line = total(x, y_minus_one)
    free = [random_factor(rng, variables) for _ in range(index % 4)]
    x_multiplier = [unit, random_factor(rng, variables)]
    y_multiplier = [unit, random_factor(rng, variables)]
    equality_multiplier = total(scaled(unit, -3), random_factor(rng, variables))

    def squares(factors):
        return total(*(product(factor, factor) for factor in factors))

    slack = total(squares(free), product(squares(x_multiplier), x),
                  product(squares(y_multiplier), scaled(y_minus_one, -1)), product(equality_multiplier, line))
    sign = -1 if index % 2 else 1
    bound = Q(rng.randrange(-10, 10), rng.randrange(1, 10))
    objective = total({origin: bound}, scaled(slack, sign))
    for x_value in [Q(0), Q(1, 2), Q(2)]:
        point = (x_value, 1 - x_value) + tuple(Q(i - 2, 3) for i in range(variables - 2))
        if sign * (evaluate(objective, point) - bound) < 0:
            raise ArithmeticError("independent exact lower or upper inequality failed")
    problem = {
        "variables": variables,
        "objective": wire(objective),
        "inequalities": [{"polynomial": wire(x), "relation": "nonnegative"},
                         {"polynomial": wire(y_minus_one), "relation": "nonpositive"}],
        "equalities": [wire(line)],
    }
    witness = {
        "kind": "lower" if sign == 1 else "upper",
        "value": str(bound),
        "remainder": list(map(wire, free)),
        "inequalityMultipliers": [list(map(wire, x_multiplier)), list(map(wire, y_multiplier))],
        "equalityMultipliers": [wire(equality_multiplier)],
    }
    return problem, witness, bool(equality_multiplier)


def replay():
    rng = Random(2307)
    cases = [certificate(rng, i) for i in range(96)]
    script = """
import {readFileSync} from 'node:fs';
import {verifySemialgebraicBound as verify} from '@riemann-encabulator/proof-runtime/domains/ideal';
const cases = JSON.parse(readFileSync(0,'utf-8'));
console.log(JSON.stringify(cases.map(([p,w]) => {
    const flipped = [p.inequalities[0], {...p.inequalities[1],relation:'nonnegative'}];
    return [verify(p,w),verify(p,{...w,kind:w.kind === 'lower' ? 'upper' : 'lower'}),
        verify({...p,inequalities:flipped},w),verify(p,{...w,equalityMultipliers:[[]]})];
})));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", script], input=json.dumps(cases),
        capture_output=True, encoding="utf-8", cwd=COMPANION, timeout=60,
    )
    if result.returncode:
        raise RuntimeError(f"Node semialgebraic replay failed\n{result.stderr}")
    results = json.loads(result.stdout)
    for i, ((_, _, has_equality), observed) in enumerate(zip(cases, results, strict=True)):
        wanted = [True, False, False, not has_equality]
        if observed != wanted:
            raise ArithmeticError(f"case {i}: expected {wanted}, got {observed}")
    print(f"PASS: {4 * len(cases)} exact coefficient checks over {len(cases)} independently expanded witnesses")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True, help="replay the exact Fraction oracle")
    parser.parse_args()
    replay()
