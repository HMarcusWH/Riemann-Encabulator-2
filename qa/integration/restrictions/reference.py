"""Independent linear and paired-slot controls over exact rationals."""
from fractions import Fraction as Q
from itertools import product


def check(ok):
    if not ok:
        raise ArithmeticError("restriction reference mismatch")


if __name__ == "__main__":
    # All integral rows in a small box. Dependence with (1,1) agrees
    # with zero on every sampled point of the complete rational kernel.
    for a, b in product(range(-4, 5), repeat=2):
        check((a == b) == all(a*i-b*i == 0 for i in range(-4, 5)))
    check([a-b for a, b in ((2, 2), (1, -1))] == [0, 2])
    d = Q(-1, 2)
    check((d, d+d/2) == (Q(-1, 2), Q(-3, 4)))
    check(min(Q(0), d+Q(1, 2), Q(1), d+Q(1, 2)) == 0)
    check(min(Q(0), (2+3*d)/2) == 0)
    check(8 == 2**3 and 9 % 3**2 == 0 and 9 % 3**3 != 0)
    print("kernel_cases=81 paired=0,0 isolated=-1/2,-3/4")
