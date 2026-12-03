"""Refined-cell integration oracle using global polynomials over Fraction."""

from fractions import Fraction
from math import comb
from pathlib import Path
from random import Random
import sys


def absolute_coefficients(poly, left, right):
    width = right - left
    return [sum(c * comb(k, i) * (-left)**(k - i) / width**k
                for k, c in enumerate(poly) if k >= i)
            for i in range(len(poly))]


def integral(factors, left, right):
    product = [Fraction(1)]
    for polynomial in factors:
        new = [Fraction(0)] * (len(product) + len(polynomial) - 1)
        for i, a in enumerate(product):
            for j, b in enumerate(polynomial):
                new[i + j] += a * b
        product = new
    return sum(c * (right**(i+1) - left**(i+1)) / (i+1) for i, c in enumerate(product))


def flat(values):
    return ",".join(map(str, values))


def run(root, write=False):
    target = root / "tests" / "data" / "s03.tsv"
    random = Random(303)
    candidates = [Fraction(-3, 2), Fraction(-1, 2), Fraction(0),
                  Fraction(1, 3), Fraction(1), Fraction(3, 2)]
    rows = []
    for case in range(48):
        knots = [sorted([Fraction(-2), Fraction(2), *random.sample(candidates, random.randrange(0, 4))])
                 for _ in range(3)]
        polynomials = [[[Fraction(random.randrange(-4, 5), random.randrange(1, 4))
                         for _ in range(random.randrange(1, 5))]
                        for _ in range(len(t) - 1)] for t in knots]
        global_polys = [[absolute_coefficients(poly, left, right)
                         for poly, left, right in zip(p, t, t[1:])]
                        for t, p in zip(knots, polynomials)]
        refined = sorted({point for table in knots for point in table})
        total = Fraction(0)
        for left, right in zip(refined, refined[1:]):
            middle = (left + right) / 2
            active = [next(poly for poly, a, b in zip(p, t, t[1:]) if a < middle < b)
                      for p, t in zip(global_polys, knots)]
            total += integral(active, left, right)
        fields = [flat(t) + ":" + ";".join(flat(poly) for poly in p)
                  for t, p in zip(knots, polynomials)]
        rows.append("|".join((f"REF-S03-{case:03d}", *fields, str(total))))
    expected = ("\n".join(rows) + "\n").encode()
    if write:
        target.write_bytes(expected)
    if target.read_bytes() != expected:
        raise ArithmeticError("S03 exact integration fixture mismatch")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: s03_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
