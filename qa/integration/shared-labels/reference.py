"""Direct index enumeration without tensor or graph algorithms."""
from fractions import Fraction as Q
from itertools import combinations, product


def check(ok):
    if not ok:
        raise ArithmeticError("shared-label reference mismatch")


def project(broken):
    out = [[0]*4 for _ in range(4)]
    for signs, shift in product(product((-1, 1), repeat=4), range(4)):
        for i, j in product(range(4), repeat=2):
            out[(i+shift) % 4][(j+shift) % 4] += (4*i+j)*signs[i]*signs[j]*(-1 if broken and j == 1 else 1)
    expected = 5 if broken else Q(15, 2)
    for i, j in product(range(4), repeat=2):
        check(Q(out[i][j], 64) == expected*(i == j))


if __name__ == "__main__":
    project(False)
    project(True)
    yes = 0
    for x in product((-1, 0, 1), repeat=4):
        unchanged = all(x[2*i+j]*x[2*k+l] == x[2*k+j]*x[2*i+l] for i, j, k, l in product(range(2), repeat=4))
        check(unchanged == (x[0]*x[3] == x[1]*x[2]))
        yes += unchanged
    check(yes == 33)
    eligible = list(combinations(range(4), 2))
    hits = 0
    for count in range(3):
        for active in combinations(eligible, count):
            check(any(len(set(slots)) == count for slots in product(*active)))
            hits += 1
    check(hits == 22)
    print("means=15/2,5 swap=33/81 assignments=22")
