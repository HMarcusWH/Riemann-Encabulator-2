"""Verify sparse prime-frequency fixtures through exact rational values and a sieve."""

from fractions import Fraction
from itertools import product
from math import isqrt, prod
from pathlib import Path
import sys


FIXTURE = Path("tests/fixtures/x12_sparse_frequency.tsv")


def primes_through(limit):
    marked = [True] * (limit + 1)
    marked[:2] = [False, False]
    for base in range(2, isqrt(limit) + 1):
        if marked[base]:
            for multiple in range(base * base, limit + 1, base):
                marked[multiple] = False
    return tuple(base for base, is_prime in enumerate(marked) if is_prime)


PRIMES = primes_through(1024)


def encode(terms):
    return ",".join(f"{base}:{power}" for base, power in terms) or "-"


def rational_value(terms):
    return prod((Fraction(base) ** power for base, power in terms), start=Fraction(1))


def factor_integer(value):
    factors = {}
    for prime in PRIMES:
        while value % prime == 0:
            value //= prime
            factors[prime] = factors.get(prime, 0) + 1
        if value == 1:
            return factors
    if value != 1:
        raise ArithmeticError("fixture value has a factor outside the independent sieve")
    return factors


def canonical(value):
    numerator = factor_integer(value.numerator)
    denominator = factor_integer(value.denominator)
    terms = list(numerator.items())
    terms.extend((base, -power) for base, power in denominator.items())
    return sorted(terms)


def validate(terms, maximum, budget):
    if len(terms) > maximum:
        return f"TERM_LIMIT:{len(terms)},{maximum}", budget
    previous = None
    for index, (base, exponent) in enumerate(terms):
        if exponent == 0:
            return f"ZERO_EXPONENT:{index}", budget
        if previous is not None and base <= previous:
            return f"UNORDERED_PRIME:{index}", budget
        if base > PRIMES[-1]:
            raise ArithmeticError("validation fixture base exceeds the independent sieve")
        if base < 2 or (base % 2 == 0 and base != 2):
            return f"NON_PRIME:{index}", budget
        first_factor = next((p for p in PRIMES if p <= isqrt(base) and base % p == 0), None)
        last_candidate = first_factor if first_factor is not None else isqrt(base)
        trials = max(0, (last_candidate - 1) // 2)
        if trials > budget:
            return "TRIAL_BUDGET", 0
        budget -= trials
        if first_factor is not None:
            return f"NON_PRIME:{index}", budget
        previous = base
    return "OK", budget


def first_duplicate(keys, budget):
    seen = {}
    for second, key in enumerate(keys):
        value = rational_value(key)
        if value in seen:
            first = seen[value]
            cost = second * (second - 1) // 2 + first + 1
            return f"PAIR:{first},{second}" if cost <= budget else "COMPARISON_BUDGET"
        seen[value] = second
    required = len(keys) * (len(keys) - 1) // 2
    return "NONE" if required <= budget else "COMPARISON_BUDGET"


def records():
    key_a = ((2, 3), (3, -2), (7, 1))
    key_b = ((2, -3), (5, 2), (7, -2))
    inverse_a = tuple((base, -power) for base, power in key_a)
    singleton = ((11, -1),)
    other = ((3, 5), (11, 2))
    checks = [
        ((), 0, 0),
        (key_a, 2, 10),
        (key_a, 3, 0),
        (((2, -(2**63)), (3, 2**63 - 1)), 2, 0),
        (((2, 0),), 1, 0),
        (((3, 1), (2, -1)), 2, 0),
        (((3, 1), (3, -1)), 2, 0),
        (((2, 1), (4, 1)), 2, 0),
        (((49, 1),), 1, 2),
        (((49, 1),), 1, 3),
        (((7, -1), (97, 1)), 2, 3),
        (((7, -1), (97, 1)), 2, 4),
        (((97, -1), (121, 2)), 2, 10),
        (((97, -1), (121, 2)), 2, 8),
        (((1009, 1),), 1, 20),
    ]
    checks.extend((((base, 1),), 1, 4) for base in (0, 1, 2, 3, 7, 9, 15, 17, 25))
    for index, (terms, maximum, budget) in enumerate(checks, 1):
        result, remaining = validate(terms, maximum, budget)
        yield f"REF-X12-FREQ-V{index:02}", "V", f"{encode(terms)};{maximum};{budget}", f"{result};{remaining}"

    keys = [(), key_a, key_b, inverse_a, singleton, other]
    for index, (left, right) in enumerate(product(keys, repeat=2), 1):
        expected = canonical(rational_value(left) * rational_value(right))
        length = len(expected)
        maximum = length - 1 if length and index % 5 == 0 else length
        capacity = length - 1 if length and index % 7 == 0 else length + 1
        if length > maximum:
            result = f"TERM_LIMIT:{length},{maximum}"
        elif length > capacity:
            result = f"WORKSPACE:{length},{capacity}"
        else:
            result = f"OK:{encode(expected)}"
        yield f"REF-X12-FREQ-P{index:02}", "P", f"{encode(left)};{encode(right)};{maximum};{capacity}", result

    scans = [
        ((), 0), ((key_a,), 0), (((), ()), 0), (((), ()), 1),
        ((key_a, key_b, singleton), 2), ((key_a, key_b, singleton), 3),
        ((key_a, key_b, key_a, key_b), 2), ((key_a, key_b, key_a, key_b), 3),
        ((key_a, key_b, singleton, key_a), 3), ((key_a, key_b, singleton, key_a), 4),
        ((key_a, key_b, singleton, key_b), 4), ((key_a, key_b, singleton, key_b), 5),
        ((key_a, key_b, singleton, singleton), 5), ((key_a, key_b, singleton, singleton), 6),
        ((key_a, (), singleton, (), key_a), 5), ((other, inverse_a, key_a, other), 42),
    ]
    for index, (keys, budget) in enumerate(scans, 1):
        encoded = "/".join(encode(key) for key in keys) or "~"
        yield f"REF-X12-FREQ-D{index:02}", "D", f"{encoded};{budget}", first_duplicate(keys, budget)


def run(root, write=False):
    path = root / FIXTURE
    rows = list(records())
    if len({row[0] for row in rows}) != len(rows):
        raise ArithmeticError("repeated sparse-frequency case identifier")
    expected = ("# case\toperation\targuments\texpected\n"
                + "".join("\t".join(row) + "\n" for row in rows)).encode()
    if write:
        path.write_bytes(expected)
    if path.read_bytes() != expected:
        raise ArithmeticError("sparse-frequency fixtures differ from independent rational checks")
    for case, *_ in rows:
        print(f"REFERENCE_CASE {case}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: x12_sparse_frequency_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
