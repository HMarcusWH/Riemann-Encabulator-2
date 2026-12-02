"""Independent Fraction models for higher real poles and finite disk feasibility."""

from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from random import Random
import sys


def encode(items):
    return ",".join(map(str, items)) or "-"


def encode_terms(terms):
    return encode(f"{pole}:{order}:{value}" for pole, order, value in terms)


def jets(terms, center, count):
    """Solve (pole-center-t)^order times the unknown series by coefficient matching."""
    groups = defaultdict(Fraction)
    for pole, order, value in terms:
        groups[pole, order] += value
    expected_groups = encode_terms((pole, order, groups[pole, order]) for pole, order in sorted(groups))
    out = [Fraction(0)] * count
    for (pole, order), numerator in groups.items():
        if not numerator:
            continue
        if pole == center:
            return "POLE", expected_groups
        divisor = [Fraction(1)]
        for _ in range(order):
            divisor = [divisor[0] * (pole - center)] + [
                high * (pole - center) - low for low, high in zip(divisor, divisor[1:])
            ] + [-divisor[-1]]
        coefficients = []
        for j in range(count):
            target = numerator if j == 0 else Fraction(0)
            for i, d in enumerate(divisor[1:j+1], 1):
                target -= d * coefficients[j - i]
            coefficients.append(target / divisor[0])
        out = [a + b for a, b in zip(out, coefficients)]
    return encode(out), expected_groups


def feasible(points, sigma, lower, upper, cap):
    """Intersect the pole's permitted ordinate interval with the open window."""
    if not points:
        return "EMPTY"
    if cap is None:
        return "DISK"
    for a, b in points:
        vertical_budget = cap * cap - (sigma - a) ** 2
        if vertical_budget <= 0:
            continue
        if lower < b < upper:
            return "DISK"
        closest_endpoint = lower if b <= lower else upper
        if (b - closest_endpoint) ** 2 < vertical_budget:
            return "DISK"
    return "CAP"


def fixtures():
    random = Random(774901)

    def scalar(a=-5, b=6):
        return Fraction(random.randrange(a, b), random.randrange(1, 5))

    for i in range(120):
        center = scalar()
        count = i % 8
        pool = [scalar() for _ in range(4)] + [center]
        terms = [(random.choice(pool), random.randrange(1, 7), scalar())
                 for _ in range(i % 11)]
        if i % 3 == 0:
            pole = random.choice(pool)
            value = scalar()
            terms.extend(((pole, 2, value), (pole, 2, -value)))
        random.shuffle(terms)
        expected, groups = jets(terms, center, count)
        yield ("J", center, count, encode_terms(terms), groups, expected)

    cases = [
        ([(0, 0)], 1, -10, 1, 2),
        ([(0, 6)], 3, 0, 2, 5),
        ([(0, 6)], 3, 0, 2, 6),
        ([(0, -6)], 3, -2, 0, 5),
        ([(0, -6)], 3, -2, 0, 6),
        ([(0, -1), (0, 1)], 1, Fraction(-1, 4), Fraction(1, 4), None),
        ([(0, -1), (0, 1)], 1, Fraction(-1, 4), Fraction(1, 4), 2),
        ([(0, 0), (-1, 0)], 2, -1, 1, None),
        ([], 1, -1, 1, 1),
    ]
    for i in range(460):
        sigma, lower = scalar(), scalar(-21, 21)
        upper = lower + scalar(1, 16)
        pairs = [(sigma - scalar(1, 16), scalar(-20, 20)) for _ in range(i % 12)]
        points = list(dict.fromkeys(pairs))
        cap = None if i % 8 == 0 else scalar(1, 18)
        cases.append((points, sigma, lower, upper, cap))
    for points, sigma, lower, upper, cap in cases:
        yield ("D", sigma, lower, upper, "-" if cap is None else cap,
               encode(f"{a}:{b}" for a, b in points), feasible(points, sigma, lower, upper, cap))


def run(root, write=False):
    counts = {}
    rows = []
    for family, *fields in fixtures():
        counts[family] = counts.get(family, 0) + 1
        case = f"REF-S07-{family}{counts[family]:03d}"
        rows.append("|".join(map(str, (case, family, *fields))))
    expected = ("\n".join(rows) + "\n").encode()
    path = root / "tests" / "data" / "s07.tsv"
    if write:
        path.write_bytes(expected)
    if path.read_bytes() != expected:
        raise ArithmeticError("S07 fixtures differ from independent Fraction geometry and jets")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: s07_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
