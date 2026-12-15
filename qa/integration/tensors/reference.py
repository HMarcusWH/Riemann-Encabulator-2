"""Independent exact controls for placed costs, six-point forms and equality labels."""
from fractions import Fraction as Q
from math import isqrt


def check(ok):
    if not ok:
        raise ArithmeticError("placement reference mismatch")


def boundary(vertices):
    twice = 0
    for (x, y), (a, b) in zip(vertices, vertices[1:]+vertices[:1], strict=True):
        n = (x-a)**2+(y-b)**2
        check(isqrt(n)**2 == n)
        twice += isqrt(n)
    return Q(twice, 2)


def six_points(u):
    # Build the scalar slack from eight edges and two demands. Test its
    # entire rational form, including its nontrivial nullspace.
    s = 2/(3-u*u)
    matrix = [[Q(0)]*6 for _ in range(6)]
    for i, j, k, l in ((0, 2, 4, 5), (1, 2, 5, 4)):
        for a, b, weight in ((i, j, s*(1-u)), (i, k, s*u), (j, k, 1-s*u*(1-u)), (3, l, 1)):
            for x, sign in ((a, 1), (b, -1)):
                matrix[x][a] += sign*weight
                matrix[x][b] -= sign*weight
    for i, j, demand in ((0, 1, Q(1, 3)), (2, 3, 1)):
        matrix[i][i] -= demand
        matrix[j][j] -= demand
        matrix[i][j] += demand
        matrix[j][i] += demand
    if u == Q(2, 5):
        v = [88, -62, 15, 5, 20, 0]
        check(all(sum(a*b for a, b in zip(row, v, strict=True)) == 0 for row in matrix))
    rank = 0
    for i in range(6):
        pivot = matrix[i][i]
        check(pivot >= 0)
        if not pivot:
            check(not any(matrix[i][i:]))
            continue
        rank += 1
        for j in range(i+1, 6):
            for k in range(i+1, 6):
                matrix[j][k] -= matrix[j][i]*matrix[i][k]/pivot
    return rank


if __name__ == "__main__":
    check(2*boundary([(0, 0), (3, 0)]) == 6)
    check(2*boundary([(0, 0), (3, 0), (0, 4)]) == 12)
    # Equality covector on two symbols has the identity minor and two diagonal terms.
    check(all(sum((i == t)*(t == j) for t in range(2)) == (i == j)
              for i in range(2) for j in range(2)))
    ranks = [six_points(u) for u in (Q(2, 5), Q(71, 180))]
    check(ranks == [3, 3])
    print("segment=6 triangle=12 six_point_ranks=3,3")
