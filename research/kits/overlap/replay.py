"""Reproduce the geometry, the weighted Stern transform and the archived panel."""
from argparse import ArgumentParser
from fractions import Fraction
from itertools import combinations_with_replacement, product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geometry as g
import panel
from panel import require


def dynamics(count):
    row = {0}
    for _ in range(count):
        yield row
        row = {x-1 for x in row} ^ {x+1 for x in row}


def geometry(rows):
    for n, row in enumerate(rows):
        require(row == set(g.sites([n])), "incorrect sites")
        for x in row:
            require(g.decode(g.gray(x)) == x, "signed inverse")
    checks = 0
    for limit, depth in ((128, 2), (64, 3), (24, 4)):
        for ns in combinations_with_replacement(range(limit), depth):
            actual = set.intersection(*(rows[t] for t in ns))
            require(actual == set(g.sites(ns)) and g.size(ns) == len(actual), "intersection")
            pairwise = all(not (a ^ b) & ~(2*(a | b))
                           for i, a in enumerate(ns) for b in ns[i+1:])
            require(bool(actual) == pairwise, "pair obstruction")
            checks += 1
    for case in ([], [-1], [True], [2.0]):
        try:
            g.size(case)
        except ValueError:
            continue
        raise ValueError("invalid input accepted")
    print(f"Rule 90: {checks} pair, triple and four-row intersections checked by direct XOR")


def multipliers():
    records = 0
    for m in range(3, 512, 2):
        full = g.full_time(m)
        require(g.size([full, m*full]) == g.size([full]), "full overlap")
        d = m.bit_length()
        empty = (1 << d) - 1
        require(not g.size([empty, m*empty]), "empty overlap")
        h = d - m.bit_count()
        if not h:
            for n in range(4096):
                separated = all(not n & (n >> j) for j in range(1, d))
                require(g.size([n, m*n]) == separated * (1 << n.bit_count()), "gap criterion")
            continue
        base = g.prefix_witness(m)
        width = (base*m).bit_length()
        for k in (1, 2, 3):
            n = base * sum(1 << (i*width) for i in range(k))
            require(g.size([n, m*n]) << (h*k) == g.size([n]), "witness power")
        distances = g.spectrum(m)
        require(all(entry is not None for entry in distances), "losses not cofinite")
        require(1 + max(loss for loss, _ in distances) - h <= (m-1)*h, "conductor")
        for r, (loss, n) in enumerate(distances):
            require(n > 0 and loss % h == r and g.size([n, m*n]) << loss == g.size([n]),
                    "bad residue witness")
        if m in (21, 85):
            expected = {21: [0, 3], 85: [0, 4, 5]}[m]
            require([e[0] for e in distances] == expected, "gap spectrum")
        # Independent bounded check of the predicted exclusions.
        for n in range(1, 1025):
            z = g.size([n, m*n])
            if z:
                loss = n.bit_count() - (z.bit_length()-1)
                entry = distances[loss % h]
                require(entry is not None and entry[0] <= loss, "excluded attainable loss")
        records += 1
    require(records == 247, "missing multipliers")
    checked = 0
    for step in range(2, 15):
        for length in range(2, 12):
            block = (1 << step) - 1
            width = step * length
            m = ((1 << width) - 1) // block
            for j in range(1, step):
                word = (1 << width) - (1 << (width-j)) + (1 << (step-j)) - 1 - block
                require(word % (2*block) == 0 and word.bit_count() == width-step,
                        "wrapped predecessor")
            x = block
            for j in range(step-1):
                require(x >> j & 3 == 3, "free shift")
                x += block << j
            require(not x & 1, "paid shift")
            x += block
            require(not (x >> (step-1)) & 1, "second paid shift")
            require(x + (block << (step-1)) == (1 << (2*step)) - 1, "filled block")
            if m <= 30000:
                minima = [entry[0] for entry in g.spectrum(m)]
                modulus = len(minima)
                expected = [0] + [i if i >= length-1 else i + modulus
                                  for i in range(1, modulus)]
                require(minima == expected, "geometric multiplier spectrum")
                checked += 1
    require(checked == 27, "geometric comparison count")
    print("130 geometric multiplier constructions, 27 exact spectra checked")
    for m in range(2, 66, 2):
        require(all(g.size([n, n*m]) == 0 for n in range(1, 129)), "even multiplier")
    print("247 non-Mersenne spectra through 511, 741 prefix witnesses and 510 extremes checked")


def totals(k, z, count):
    matrix = g.transfer(k, z)
    col = [1] * (k+1)
    for _ in range(count):
        yield col[0]
        col = [sum(a*b for a, b in zip(row, col, strict=True)) for row in matrix]


def det(a):
    rows = [list(map(Fraction, row)) for row in a]
    value = Fraction(1)
    for j in range(len(rows)):
        i = next((i for i in range(j, len(rows)) if rows[i][j]), None)
        if i is None:
            return 0
        if i != j:
            rows[i], rows[j] = rows[j], rows[i]
            value *= -1
        pivot = rows[j][j]
        value *= pivot
        for i in range(j+1, len(rows)):
            q = rows[i][j] / pivot
            for t in range(j+1, len(rows)):
                rows[i][t] -= q * rows[j][t]
    return value


def hankel(seq, n):
    return det([seq[i:i+n] for i in range(n)])


def stern(rows):
    # Build Stanley's triangle independently by inserting adjacent sums.
    a = [1]
    moments = {k: [] for k in range(1, 13)}
    for _ in range(12):
        for k in moments:
            moments[k].append(sum(x**k for x in a))
        b = [0] * (2*len(a)+1)
        for i, x in enumerate(a):
            for j in range(3):
                b[2*i+j] += x
        a = b
    cases = 0
    for k in moments:
        f = list(totals(k, 2, 36))
        require(f[:12] == moments[k], "Stern coefficient moment")
        order = None
        for z in (-2, -1, 0, 1, 2, 3, 4):
            q = list(totals(k, z, 36))
            edges = [[j for j, x in enumerate(row) for _ in range(x)]
                     for row in g.transfer(k, z)] if z >= 1 else None
            if edges:
                law = panel.law(edges, [1]*(k+1))
                if order is None:
                    order = len(law)
                require(len(law) == order, "minimal order changed")
                for t in range(len(q)-order):
                    require(q[t+order] == sum(x*y for x, y in zip(law, q[t:t+order])),
                            "recurrence failed")
            for d, value in enumerate(q):
                conv = sum(q[d-i] * (f[i] - (f[i-1] if i else 0)) for i in range(d+1))
                require(z*value - (z-2)*conv == 2*f[d], "Stern transform")
                if k == 3 and d >= 2:
                    require(value == (5+z)*q[d-1]+(2*z-4)*q[d-2], "triple recurrence")
                if k <= 4 and d <= 4:
                    total = 0
                    for ns in product(range(1 << d), repeat=k):
                        count = len(set.intersection(*(rows[t] for t in ns)))
                        if count:
                            total += z**(count.bit_length()-1)
                    require(total == value, "tuple enumeration")
            for n in range(1, 9):
                require(hankel(q, n) == Fraction(z, 2)**(n-1)*hankel(f, n),
                        "Hankel determinant")
            cases += 1
    print(f"{cases} weighted Stern series, 36 coefficients each, 672 determinant checks")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--discover", action="store_true", help="repeat all large searches and simulations")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--rows", nargs="+", type=int, help="query a nonempty family of times")
    group.add_argument("--multiplier", type=int, help="loss spectrum of an odd non-Mersenne m")
    args = parser.parse_args()
    if args.rows:
        n = g.size(args.rows)
        print("common sites", n, sorted(g.sites(args.rows)) if n <= 256 else "(list suppressed)")
    elif args.multiplier is not None:
        m = args.multiplier
        if not 3 <= m <= 4095 or m % 2 == 0 or not m & (m+1):
            parser.error("choose an odd non-Mersenne integer from 3 to 4095")
        entries = g.spectrum(m)
        print("loss modulus", len(entries), "minima", [x[0] if x else None for x in entries])
    else:
        rows = list(dynamics(128))
        geometry(rows)
        multipliers()
        stern(rows)
        panel.replay(args.discover)


if __name__ == "__main__":
    main()
