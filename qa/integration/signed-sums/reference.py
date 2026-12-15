"""Regenerate the four Gaussian grids and two distant-prime cases, offline."""
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from math import comb, factorial, isqrt, lcm
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'companions/discovery/analysis'))
from signed_sums import enclose_sum, gaussian_weights, separated_pairs


def polynomial(order, k):
    terms = [Q(0)] * (order + 2*k + 3)
    for j in range(k + 1):
        for r, multiplicity in ((order+j, 3), (order+j+1, 1)):
            prefactor = Q(multiplicity * comb(k, j) * factorial(r-1),
                          (2 << k) * factorial(r+k))
            for power in range(r):
                terms[k+2+power] += prefactor * comb(r+k, r-power-1) * Q(
                    (-2)**power, factorial(power))
    denominator = lcm(*(c.denominator for c in terms))
    return denominator, [int(c*denominator) for c in reversed(terms)]


def ceil_ratio(x, y):
    return -((-x)//y)


def prime_rows(n, scale):
    cutoff = 4096**n
    coefficients = [polynomial(n+i, 3*n.bit_length()) for i in range(3)]
    composite = bytearray(cutoff)
    for i in range(2, isqrt(cutoff)+1):
        if not composite[i]:
            composite[i*i::i] = bytes([1]) * ((cutoff-1)//i-i+1)
    # Decimal.ln is correctly rounded. For p < 2^24, scaling by 10^30
    # at 40 digits leaves error strictly below one grid unit.
    with localcontext() as ctx:
        ctx.prec = 40
        for p in range(2, cutoff):
            if composite[p]:
                continue
            mid = int((Decimal(p).ln()*scale).to_integral_value())
            root = isqrt(p*scale*scale)
            intervals = []
            for den, coeff in coefficients:
                lo = hi = 0
                for c in coeff:
                    lo = c*scale + lo*(mid-1 if lo >= 0 else mid+1)//scale
                    hi = c*scale + ceil_ratio(hi*(mid+1 if hi >= 0 else mid-1), scale)
                intervals.append((lo*scale//(den*p*(root+(lo >= 0))),
                                  ceil_ratio(hi*scale, den*p*(root+(hi < 0)))))
            yield p, intervals


def distant(n, rows, pairs, floor):
    scale = 10**30
    result = separated_pairs(prime_rows(n, scale), n*n, scale=scale)
    if not ((result["rows"], result["pairs"]) == (rows, pairs)):
        raise ArithmeticError("strictly separated pair count differs")
    if not (floor < result["lower"] <= result["upper"] < floor+1):
        raise ArithmeticError("wrong determinant enclosure")
    print("prime", n, rows, pairs, float(result["lower"]), flush=True)


def signal(h):
    x = h*h
    mu = [0, 1] + [0]*(x-1)
    for i in range(1, x+1):
        for j in range(2*i, x+1, i):
            mu[j] -= mu[i]
    return sum(mu[d]*(8*(((9*x-1)//8)//d-(x-1)//d)-x//d)
               for d in range(h+1, x+1))


def grid(m):
    # Correctly rounded logs and roots, followed by fewer than ten
    # arithmetic operations on values of magnitude < 10^5, with every
    # divisor >= 1. Leave 40 guard digits before outward rounding.
    scale = 10**150
    with localcontext() as ctx:
        ctx.prec = 190
        log2 = Decimal(2).ln()
        width = m*log2/16
        decay = m*m*log2/(2*(m+Decimal(m).sqrt()))
        def enclose(x):
            mid = int((scale*x).to_integral_value())
            return Q(mid-1, scale), Q(mid+1, scale)

        knots = []
        values = []
        h = 2
        while h**16 < 2**m:
            knots.append(enclose(2*Decimal(h).ln()/width-1))
            values.append(Q(signal(h), 8))
            h += 1
        knots.append((1, 1))
        den = 1 << (3*m)
        weights, radii = gaussian_weights(knots, enclose(decay), bits=3*m)
        if not (all(r == Q(1, den) for r in radii)):
            raise ArithmeticError("unexpected rounding radius")
        result = enclose_sum(weights, values, radii=radii)
        if not (result["finite"][1] < 0):
            raise ArithmeticError("Gaussian upper is not negative")
        print("Gaussian", m, float(result["center"]), flush=True)
        return result["rounding"] * den*8


if __name__ == "__main__":
    if not ([grid(m) for m in (64, 65, 96, 97)] == [273, 328, 3603, 4112]):
        raise ArithmeticError("Gaussian rounding charges differ")
    distant(1, 564, 158765, -2)
    distant(2, 1077871, 580902223141, -20)
