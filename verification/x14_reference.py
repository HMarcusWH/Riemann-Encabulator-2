#!/usr/bin/env python3
"""Independent exact controls for the filtered half aperture and structured minors."""

from argparse import ArgumentParser
from fractions import Fraction
from itertools import permutations
from pathlib import Path


FIXTURE = Path(__file__).parent.parent / "tests/fixtures/x14_structured.tsv"


def vector(values):
    return ",".join(map(str, values)) or "-"


def determinant(matrix):
    """Use the permutation formula, independent of production elimination."""
    n = len(matrix)
    result = Fraction(0)
    for permutation in permutations(range(n)):
        inversions = sum(a > b for i, a in enumerate(permutation) for b in permutation[i+1:])
        term = Fraction((-1)**inversions)
        for row, column in enumerate(permutation):
            term *= matrix[row][column]
        result += term
    return result


def convolution(left, right):
    output = {}
    for i, x in left.items():
        for j, y in right.items():
            output[i+j] = output.get(i+j, 0) + x*y
    return output


def filtered(m, s, odd):
    polynomial = {0: 1}
    for _ in range(s):
        polynomial = convolution(polynomial, {-1: -1, 0: 2, 1: -1})
    if odd:
        polynomial = convolution(polynomial, {-1: -1, 1: 1})
    columns = [polynomial] + [convolution(polynomial, {-j: 1, j: 1}) for j in range(1, m+1)]
    k = m+s+odd
    grid = range(-k, k+1)
    basis = [column.get(n, 0) for n in grid for column in columns]
    gram = [[sum((1 if n % 2 == 0 else -1) * a.get(n,0) * b.get(n,0) for n in grid)
             for b in columns] for a in columns]
    minors = [determinant([row[:j] for row in gram[:j]]) for j in range(m+2)]
    positive = sum(a*b > 0 for a,b in zip(minors,minors[1:]))
    negative = sum(a*b < 0 for a,b in zip(minors,minors[1:]))
    return basis, [v for row in gram for v in row], positive, negative


def jacobi(matrix):
    d = len(matrix)
    minors = [determinant([row[:k] for row in matrix[:k]]) for k in range(d+1)]
    columns = [[(0 if i>k else (-1)**(i+k)*determinant([
        [matrix[r][c] for c in range(k+1) if c!=i] for r in range(k)
    ])) for i in range(d)] for k in range(d)]
    energies = [a*b for a,b in zip(minors,minors[1:])]
    return minors, energies, [column[i] for i in range(d) for column in columns], sum(e>0 for e in energies), sum(e<0 for e in energies)


def cases():
    for m in range(5):
        for odd in (False, True):
            for s in range(0 if odd else 1, 4):
                b,g,p,n = filtered(m,s,odd)
                yield ["filter",m,s,"odd" if odd else "even",vector(b),vector(g),p,n]
    for columns, weights, r in [
        ([],[],0), ([[1,0,2],[0,1,3]],[1,-1],3),
        ([[1,2],[2,-1],[-1,3]],[2,-3,1],2),
        ([[1,0],[0,1],[Fraction(1,3),Fraction(1,2)],[1,-1]],[1,2,-1,0],2),
        ([[Fraction(1,5),Fraction(1,7)],[2,1],[0,2]],[3,Fraction(-7,5),5],2),
    ]:
        gram = [[sum(w*row[i]*row[j] for w,row in zip(weights,columns)) for j in range(r)] for i in range(r)]
        yield ["cb",len(columns),r,vector(v for row in columns for v in row),vector(weights),determinant(gram)]
    for matrix in (
        [], [[2]], [[1,1],[1,2]], [[2,1,1],[1,-1,0],[1,0,3]],
        [[Fraction(2,3),1,-2],[1,2,1],[-2,1,Fraction(1,4)]],
    ):
        det,energy,columns,p,n = jacobi(matrix)
        yield ["jacobi",len(matrix),vector(v for row in matrix for v in row),vector(det),vector(energy),vector(columns),p,n]
    for k in range(6):
        for phase in range(4):
            grid = range(-k,k+1)
            u = [Fraction((i+phase)**3%7-3,3+abs(i)) if i else Fraction(0) for i in grid]
            u[k] = -sum(u)
            norms = [sum((value*i**power)**2 for value,i in zip(u,grid)) for power in (0,1)]
            yield ["poincare",vector(u),*norms]


def run(write=False):
    generated="".join("\t".join(map(str,case))+"\n" for case in cases())
    if write:
        FIXTURE.write_text(generated,encoding="ascii")
    elif generated != FIXTURE.read_text(encoding="ascii"):
        raise SystemExit("X14 structured cases differ from the committed fixture")
    for i, _ in enumerate(generated.splitlines()):
        print(f"REFERENCE_CASE REF-X14-{i:03d}: PASS")
    print(f"X14 exact controls: {len(generated.splitlines())}")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the committed fixture")
    run(parser.parse_args().write)


if __name__ == "__main__":
    main()
