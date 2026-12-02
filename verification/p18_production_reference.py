#!/usr/bin/env python3
"""Direct Fraction fixtures for the public producer paths of P18a and P18b."""

import argparse
from fractions import Fraction as Q
from pathlib import Path

from p18a.replay import compare, distance, opposed, pos, remainder, scalar_change

ROOT = Path(__file__).resolve().parents[1]


def vector(raw):
    return () if raw == "-" else tuple(map(Q, raw.split(",")))


def render(values):
    if isinstance(values, str):
        return values
    return ",".join(str(item).lower() if isinstance(item, bool) else str(item) for item in values)


def bound(pair, *, signed=False):
    if isinstance(pair, str):
        return pair
    value, budget = pair
    return value, budget, 0 <= (abs(value) if signed else value) <= budget


def evaluate_a(operation, raw):
    parts = raw.split(";")
    if operation == "polarity":
        return {1: "Positive", -1: "Negative"}.get(int(raw), "Polarity")
    if operation == "scalar":
        return bound(scalar_change(*map(Q, parts)), signed=True)
    polarity = int(parts[0])
    if operation == "opposed":
        charge, discrepancy, cost, residual, budget = opposed(polarity, *map(Q, parts[1:]))
        return charge, discrepancy, cost, *bound((residual, budget))
    inputs = tuple(map(vector, parts[1:]))
    if operation == "signed":
        return bound(compare(polarity, *inputs), signed=True)
    if operation == "distance":
        return bound(distance(polarity, *inputs))
    if operation == "remainder":
        return bound(remainder(polarity, *inputs))
    raise ValueError(f"unknown P18a operation {operation}")


def conservation(fields):
    n, t, p, m, reference = fields
    if n != t + p + m:
        return "CountConservation"
    if n >= 2**127:
        return "Arithmetic(Overflow)"
    center = (reference - t) / 2
    e, o = p - center, m - center
    if e - o != p - m or e + o != n - reference:
        raise ArithmeticError("centered conservation")
    return center, e, o, p - m, n - reference


def transfer(polarity, cells):
    raw = cost = discrepancy = removal = Q(0)
    for cell in cells:
        n, t, _, _, _, raw_charge, removed_charge, height, weight = cell
        terms = conservation(cell[:5])
        if isinstance(terms, str):
            return terms
        _, e, o, survivor, difference = terms
        if (abs(raw_charge) > n or abs(removed_charge) > t
                or (n - raw_charge) % 2 or (t - removed_charge) % 2
                or raw_charge != survivor + removed_charge):
            return "ChargeConservation"
        if weight < 0:
            return "NegativeWeight"
        if height < max(abs(raw_charge), abs(survivor)):
            return "Height"
        raw += weight * pos(polarity * raw_charge)**2
        cost += weight * opposed(polarity, e, o)[2]
        discrepancy += weight * difference**2
        removal += weight * 2 * height * abs(removed_charge)
    return cost, discrepancy, removal, *bound((raw, cost + discrepancy + removal))


def two_shell(vectors, samples):
    a, b, c, d = vectors
    target = budget = Q(0)
    for weight, x, y, f, u1, u2 in samples:
        if weight < 0:
            return "NegativeWeight"
        target += weight * (a*d - b*c)**2 * f**2
        budget += weight * (a*a + b*b + c*c + d*d) * (
            (f*a - u1*x)**2 + (f*b - u1*y)**2 + (f*c - u2*x)**2 + (f*d - u2*y)**2
        )
    return bound((target, budget))


def evaluate_b(operation, raw):
    first, *rest = raw.split(";")
    if operation == "conservation":
        return conservation(vector(first))
    if operation == "transfer":
        return transfer(int(first), tuple(map(vector, rest)))
    if operation == "scalar-shell":
        return two_shell(vector(first), ((Q(1), *vector(rest[0])),))
    if operation == "weighted-shell":
        return two_shell(vector(first), tuple(map(vector, rest)))
    raise ValueError(f"unknown P18b operation {operation}")


P18A_CASES = (
    ("POLARITY-NEGATIVE", "polarity", "-1"),
    ("POLARITY-POSITIVE", "polarity", "1"),
    ("POLARITY-INVALID", "polarity", "0"),
    ("ENERGY-SCALAR", "scalar", "3/2;-1/2;3/2"),
    ("ENERGY-HEIGHT", "scalar", "3/2;0;1"),
    ("ENERGY-SIGNED-POS", "signed", "1;-2/3,5/4;2,-1/2;1,3/2;2,3/2"),
    ("ENERGY-SIGNED-NEG", "signed", "-1;-2/3,5/4;2,-1/2;1,3/2;2,3/2"),
    ("ENERGY-ZERO-WEIGHT-HEIGHT", "signed", "1;0;2;1;1"),
    ("DISTANCE-FRACTION", "distance", "-1;2/3,5/4;2,-1/2;1,3/2"),
    ("DISTANCE-NEGATIVE-WEIGHT", "distance", "1;-1;0;0"),
    ("OPPOSED-ACTIVE", "opposed", "1;5/2;-1/3"),
    ("OPPOSED-REVERSED", "opposed", "-1;5/2;-1/3"),
    ("OPPOSED-WEIGHTED", "remainder", "1;1/2,2/3,3/4;2,-1/2,0;1,3/2,-1"),
    ("OPPOSED-NEGATIVE-WEIGHT", "remainder", "-1;-1;0;0"),
)

CELLS = "8,2,5,1,6,6,2,6,1/2;6,2,1,3,5,-4,-2,4,3"
P18B_CASES = (
    ("CONSERVATION-NEGATIVE-CENTER", "conservation", "8,6,1,1,3/2"),
    ("CONSERVATION-BAD-PARTITION", "conservation", "8,5,1,1,3/2"),
    ("CONSERVATION-CAPACITY", "conservation", f"{2**127},0,{2**127},0,0"),
    ("TRANSFER-POSITIVE", "transfer", "1;" + CELLS),
    ("TRANSFER-NEGATIVE", "transfer", "-1;" + CELLS),
    ("TRANSFER-EMPTY", "transfer", "-1"),
    ("TRANSFER-BAD-CHARGE", "transfer", "1;8,2,5,1,6,5,1,6,1/2"),
    ("CALIBRATION-SCALAR", "scalar-shell", "1,1/2,1,-1;0,1/3,3/2,2,-1/2"),
    ("CALIBRATION-COLLINEAR", "scalar-shell", "1,2,2,4;1,1,2,0,1"),
    ("CALIBRATION-WEIGHTED", "weighted-shell", "1,0,0,1;1/2,1,0,2,2,0;3,0,0,1,1,1"),
    ("CALIBRATION-NEGATIVE-WEIGHT", "weighted-shell", "1,0,0,1;-1,1,0,1,2,0"),
)


def run(root=ROOT, *, write=False):
    for family, cases, evaluate in (("P18A", P18A_CASES, evaluate_a), ("P18B", P18B_CASES, evaluate_b)):
        rows = [f"REF-{family}-{identity}\t{op}\t{args}\t{render(evaluate(op, args))}\n"
                for identity, op, args in cases]
        path = root / f"tests/fixtures/{family.lower()}-production.tsv"
        expected = "".join(rows)
        if write:
            path.write_text(expected, encoding="ascii")
        elif path.read_text(encoding="ascii") != expected:
            raise ValueError(f"{family} production fixture differs from the Fraction model")
        for row in rows:
            print(f"REFERENCE_CASE {row.split(chr(9), 1)[0]}: PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the committed fixture")
    run(write=parser.parse_args().write)
