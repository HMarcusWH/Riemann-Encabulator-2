#!/usr/bin/env python3
"""Independent exact matrix oracle for finite signed two-window exchanges."""

from argparse import ArgumentParser
from fractions import Fraction
from pathlib import Path


FIXTURE = Path(__file__).parent.parent / "tests/fixtures/s02_exchange.tsv"
LEDGER_FIXTURE = FIXTURE.with_name("s02_old_late.tsv")
G = [[3, 1], [1, 2]]
W = [[2, 1], [1, 2]]
WEIGHTS = [Fraction(-3, 2), Fraction(2, 3)]
CONSTANTS = [12, 11]


def transpose(matrix):
    return list(zip(*matrix))


def matmul(left, right):
    return [[dot(row, column) for column in transpose(right)] for row in left]


def dot(x, y):
    return sum(a * b for a, b in zip(x, y))


def matvec(matrix, vector):
    return [dot(row, vector) for row in matrix]


def add(left, right):
    return [[a + b for a, b in zip(row, other)] for row, other in zip(left, right)]


def scaled(factor, matrix):
    return [[factor * x for x in row] for row in matrix]


def pair(a, b):
    c = add(matmul(transpose(a), matmul(W, a)), matmul(transpose(b), matmul(W, b)))
    h = add(matmul(transpose(a), matmul(W, b)), matmul(transpose(b), matmul(W, a)))
    return c, h


def inverse_2x2(matrix):
    a, b = matrix[0]
    c, d = matrix[1]
    determinant = a*d-b*c
    return scaled(Fraction(1, determinant), [[d, -b], [-c, a]])


def vector(values):
    return ",".join(map(str, values))


def flat(matrix):
    return vector(value for row in matrix for value in row)


def cases():
    for phase in range(32):
        def matrix(salt):
            v = [Fraction(((phase+1)*(i+1) + salt*i*i + salt)%5-2, 3) for i in range(4)]
            return [v[:2],v[2:]]
        a, b, d, e = [matrix(v) for v in [1,2,3,4]]
        u = [Fraction(phase%5-2, 2), Fraction(phase%7-3, 3)]
        v = [Fraction(phase%3-1, 4), Fraction(phase%9-4, 2)]
        c1,h1 = pair(a,b)
        c2,h2 = pair(d,e)
        for c, constant in zip([c1,c2], CONSTANTS):
            p = add(scaled(constant,G),scaled(-1,c))
            if p[0][0] <= 0 or p[0][0]*p[1][1] <= p[0][1]**2:
                raise RuntimeError("reference global matrix is not positive definite")
        x,y = matvec(a,u),matvec(b,u)
        plus = [i+j for i,j in zip(x,y)]
        minus = [i-j for i,j in zip(x,y)]
        p = dot(plus,matvec(W,plus))/2
        q = dot(minus,matvec(W,minus))/2
        h1u = matvec(h1,u)
        signed = dot(v,h1u)
        metric_inverse = inverse_2x2(G)
        action = matvec(metric_inverse,h1u)
        norm = dot(action,matvec(G,action))
        eu = dot(u,matvec(c1,u))
        ev = dot(v,matvec(c1,v))
        c = add(scaled(abs(WEIGHTS[0]),c1),scaled(abs(WEIGHTS[1]),c2))
        h = add(scaled(WEIGHTS[0],h1),scaled(WEIGHTS[1],h2))
        combined = matvec(metric_inverse,matvec(h,u))
        combined_norm = dot(combined,matvec(G,combined))
        yield [flat(a),flat(b),flat(d),flat(e),vector(u),vector(v),p,q,eu,ev,signed,
               vector(action),norm,dot(u,matvec(c,u)),dot(v,matvec(c,v)),dot(v,matvec(h,u)),
               vector(combined),combined_norm]


def old_late_record():
    threshold = Fraction(1)
    terms = [(Fraction(0), Fraction(2), Fraction(2)),
             (Fraction(1), Fraction(3), Fraction(1))]
    old = sum(weight for coordinate, weight, _ in terms if coordinate < threshold)
    late = sum(weight for coordinate, weight, _ in terms if coordinate >= threshold)
    actual = sum(weight * constant for _, weight, constant in terms)
    return "\t".join(map(str, (old, late, old + late, actual, 2 * old + late))) + "\n"


def run(write=False):
    generated="".join("\t".join(map(str,case))+"\n" for case in cases())
    ledger = old_late_record()
    if write:
        FIXTURE.write_text(generated,encoding="ascii")
        LEDGER_FIXTURE.write_text(ledger, encoding="ascii")
    elif (generated != FIXTURE.read_text(encoding="ascii")
          or ledger != LEDGER_FIXTURE.read_text(encoding="ascii")):
        raise SystemExit("S02 matrix or ledger controls differ from the committed fixture")
    for i, _ in enumerate(generated.splitlines()):
        print(f"REFERENCE_CASE REF-S02-{i:03d}: PASS")
    print("REFERENCE_CASE REF-S02-OLD-LATE: PASS")
    print(f"S02 exact controls: {len(generated.splitlines()) + 1}")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the committed fixture")
    run(parser.parse_args().write)


if __name__ == "__main__":
    main()
