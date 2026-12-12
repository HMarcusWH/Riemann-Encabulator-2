"""Optional bounded modular proposer for a single spectral-inertia request.

The output has the ordinary analytical format. The existing rational checker
replays it before any file is opened for writing. See MODULAR-PENCIL.md.
"""
import argparse
from fractions import Fraction
import json
from math import lcm
from pathlib import Path
import time

import analysis_cli as api
import spectral


# Distinct 30-bit primes, all larger than the maximum interpolation degree.
PRIMES = (
    1073741789, 1073741783, 1073741741, 1073741723,
    1073741719, 1073741717, 1073741689, 1073741671,
    1073741663, 1073741651, 1073741621, 1073741567,
    1073741561, 1073741527, 1073741503, 1073741477,
)
MAX_SCALE_BITS = 30 * len(PRIMES)


def _characteristic(matrix, inverses, prime):
    """Faddeev-LeVerrier in F_p. Matrix size and all divisors are below p."""
    n = len(matrix)
    values = [1]
    power = [row[:] for row in matrix]
    for k in range(1, n + 1):
        value = -sum(power[i][i] for i in range(n)) * inverses[k] % prime
        values.append(value)
        if k != n:
            for i in range(n):
                power[i][i] += value
            columns = list(zip(*power))
            power = [[sum(x*y for x, y in zip(row, col)) % prime
                      for col in columns] for row in matrix]
    return values


def _interpolate(values, inverses, prime):
    """Newton differences on 0,1,..., with all trailing zeros retained."""
    newton = []
    for j in range(len(values)):
        newton.append(values[0])
        if len(values) > 1:
            inv = inverses[j + 1]
            values = [(b-a) * inv % prime for a, b in zip(values, values[1:])]
    coefficients = [newton.pop()]
    for j in reversed(range(len(newton))):
        # Multiply by (t-j), then add the next Newton coefficient.
        old = coefficients
        coefficients = [(newton[j] - j*old[0]) % prime]
        coefficients.extend((a - j*b) % prime for a, b in zip(old, old[1:]))
        coefficients.append(old[-1])
    return coefficients


def _residues(coeff, prime):
    n, degree = len(coeff[0]), len(coeff) - 1
    inverses = [0] + [pow(k, -1, prime) for k in range(1, max(n, n*degree)+1)]
    reduced = [[[x % prime for x in row] for row in matrix] for matrix in coeff]
    values = []
    for t in range(n * degree + 1):
        matrix = reduced[-1]
        for constant in reversed(reduced[:-1]):
            matrix = [[(x*t + y) % prime for x, y in zip(row, other)]
                      for row, other in zip(matrix, constant)]
        values.append(_characteristic(matrix, inverses, prime))
    return [_interpolate(row[:k*degree+1], inverses, prime)
            for k, row in enumerate(zip(*values))]


def _modular_rows(coeff, max_primes, stats):
    """Lift D^k*c_k in Z only if the product proves unique reconstruction."""
    n = len(coeff[0])
    scale = 1
    for matrix in coeff:
        for row in matrix:
            for x in row:
                scale = lcm(scale, x.denominator)
                if scale.bit_length() > MAX_SCALE_BITS:
                    stats["fallback"] = "denominator-budget"
                    return None
    scaled = [[[x.numerator * (scale // x.denominator) for x in row]
               for row in matrix] for matrix in coeff]
    height = max(sum(abs(matrix[i][j]) for matrix in scaled) for i in range(n) for j in range(n))
    # Coefficient row k is a sum of binomial(n,k) principal minors. Each
    # determinant has k! products of polynomials of l1 norm at most height.
    bound = 1
    for i in range(1, n+1):
        bound *= i * max(1, height)
    stats["bound_bits"] = bound.bit_length()
    product = 1
    selected = []
    for prime in PRIMES[:max_primes]:
        if scale % prime == 0:
            stats["skipped_primes"].append(prime)
            continue
        selected.append(prime)
        product *= prime
        if product > 2 * bound:
            break
    if product <= 2 * bound:
        stats["fallback"] = "prime-budget"
        return None

    stats["used_primes"] = selected
    modulus = 1
    rows = [[0] * (1 + k*(len(coeff)-1)) for k in range(n+1)]
    for prime in selected:
        inv = pow(modulus, -1, prime)
        for row, observed in zip(rows, _residues(scaled, prime), strict=True):
            for j, (x, y) in enumerate(zip(row, observed, strict=True)):
                row[j] = x + modulus * ((y-x) * inv % prime)
        modulus *= prime
    return [spectral._trim([Fraction(x if x <= modulus//2 else x-modulus, scale**k)
                            for x in row]) for k, row in enumerate(rows)]


def construct_checked(goal, max_primes=len(PRIMES)):
    """Return ordinary evidence and a replay report with separate route data."""
    if type(max_primes) is not int or not 1 <= max_primes <= len(PRIMES):
        raise ValueError("invalid prime budget")
    if type(goal) is not dict or goal.get("kind") != "spectral-inertia":
        raise ValueError("expected one spectral-inertia goal")
    target, _ = api._prepare_request(goal)
    lo, hi, coeff = spectral._pencil(goal)
    stats = {"used_primes": [], "skipped_primes": [], "max_primes": max_primes}
    rows = _modular_rows(coeff, max_primes, stats)
    if rows is None:
        stats["method"] = "rational"
        rows = spectral._propose_rows(coeff)
    else:
        stats["method"] = "modular"
    certificate = spectral._inertia_receipt(goal, lo, hi, rows)
    evidence = {"format": api.FORMAT, "target": target, "proofs": {target: certificate}}
    report = api.replay(goal, evidence)
    return evidence, {**report, "proposal": stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goal", type=Path)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--max-primes", type=int, default=len(PRIMES))
    parser.add_argument("--compare", action="store_true", help="also construct and replay the default proof")
    args = parser.parse_args()
    try:
        goal = api.read(args.goal, api.GOAL_BYTES)
        start = time.process_time_ns()
        evidence, report = construct_checked(goal, args.max_primes)
        if args.compare:
            split = time.process_time_ns()
            reference = api.construct(goal)
            api.replay(goal, reference)
            end = time.process_time_ns()
            if api.wire(reference) != api.wire(evidence):
                raise ValueError("different proof from default rational proposer")
            report["comparison"] = {"same_proof": True, "candidate_cpu_ns": split-start,
                                    "default_cpu_ns": end-split}
        with args.proof.open("xb") as out:
            out.write(api.wire(evidence))
    except (ValueError, ArithmeticError, TypeError, RecursionError, OSError) as exc:
        print(json.dumps(api.failure_report(exc, proposing=True)))
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
