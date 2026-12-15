"""Finite integer and polynomial checks independent of the sparse Node operator layer."""
from itertools import product
from math import comb


def check(ok):
    if not ok:
        raise ArithmeticError("displacement reference mismatch")


def entrywise_sum(a, b):
    return [x+y for x, y in zip(a, b, strict=True)]


def scale(k, matrix):
    return [k*x for x in matrix]


def multiply(a, b):
    return [sum(a[i*2+k]*b[k*2+j] for k in range(2)) for i, j in product(range(2), repeat=2)]


def bit_test(k):
    # Independent interpolation formula from P'(x) = c x^(k-1) (1-x)^(k-1).
    c = k*comb(2*k-1, k)
    coefficients = [0]*k
    for i in range(k):
        a, rem = divmod((-1)**i*c*comb(k-1, i), k+i)
        check(rem == 0)
        coefficients.append(a)
    for endpoint in (0, 1):
        for j in range(k):
            check(sum(comb(i, j)*a*endpoint**(i-j) for i, a in enumerate(coefficients) if i >= j)
                  == int(endpoint == 1 and j == 0))
    eye, m = [1, 0, 0, 1], [1, 1, 0, 0]
    check(multiply(m, m) == m)
    inverse = [eye]
    ordered = wrong = [0]*4
    for n in range(1, 2*k):
        r = [0]*4
        for i in range(n):
            r = entrywise_sum(r, scale(comb(n, i), multiply(inverse[i], m)))
        # Signed times [2,0]. Only the top right entry reaches the high cutoff.
        fast = [0, -r[1] if n <= 2 else 0, 0, 0]
        inverse.append(fast)
        slow = scale(coefficients[n], entrywise_sum(r, fast))
        correction = scale(coefficients[n], entrywise_sum(scale(-1, eye), scale(1+(-1)**n, m)))
        ordered = entrywise_sum(ordered, entrywise_sum(slow, multiply(fast, correction)))
        wrong = entrywise_sum(wrong, entrywise_sum(slow, multiply(correction, fast)))
    check(ordered == m)
    if k == 2:
        check(entrywise_sum(wrong, scale(-1, m)) == [0, -6, 0, 0])


if __name__ == "__main__":
    for k in range(1, 6):
        bit_test(k)
    for signal, a in product(range(-6, 7), range(5)):
        q, r = divmod(signal-a, 5)
        check(signal == a+5*q+r and (a+r)//5 in (0, 1))
        check(signal != a+5*(q+1)+r)
    check(sum((2**i)*comb(8, i) for i in range(9)) == 6561)
    check(8*2*3**7 == 34992)
    print("degree_tests=5 exact_lifts=65 T33=-6E12 grouped=34992,6561")
