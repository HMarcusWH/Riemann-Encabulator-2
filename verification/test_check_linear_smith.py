"""Reconstruct finite projective boundary examples from RE2 issue #84.

    python3 -IB verification/test_check_linear_smith.py
    python3 -IB verification/test_check_linear_smith.py --full target/release/encabulator-linear

Discovery checks F25, F64 and F81. Set ENCABULATOR_LINEAR to add native
production and both replays. The explicit full run does this for 19 d5 and
13 d6 matrices, including the 132 x 2006 case. We reconstruct the field list
and bases independently. Only the three quoted d6 certificate prefixes are
compared with the report. This does not test support over field extensions.
"""

from fractions import Fraction
import importlib.util
from itertools import combinations, permutations
import json
from math import gcd
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = Path(__file__).with_name("check_linear.py")
_SPEC = importlib.util.spec_from_file_location("check_linear", CHECKER)
linear = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(linear)

# Monic polynomial coefficients, constant term first, omitting the leading 1.
EXTENSIONS = {
    8: (2, [1, 0, 1]), 9: (3, [1, 0]), 16: (2, [1, 0, 0, 1]),
    25: (5, [2, 0]), 27: (3, [1, 0, 2]), 49: (7, [1, 0]),
    64: (2, [1, 1, 0, 0, 0, 0]), 81: (3, [2, 1, 0, 0]),
    121: (11, [1, 0]), 125: (5, [1, 0, 1]), 128: (2, [1, 0, 0, 0, 0, 0, 1]),
}
D6 = (11, 16, 17, 19, 23, 25, 27, 29, 31, 49, 64, 81, 121)
D5 = sorted((*D6, 7, 8, 9, 13, 125, 128))
REPORTED = {
    64: (40, 241, 1379, 29, "12ed428c4673"),
    81: (61, 542, 3163, 48, "65342d78e16d"),
    121: (132, 2006, 11874, 112, "bee1fb0f271e"),
}


def normalizer(q):
    """Return the map taking the ordered triple a,b,c to infinity,0,1."""
    p, f = EXTENSIONS.get(q, (q, [0]))
    d = len(f)
    digits = [[x // p**k % p for k in range(d)] for x in range(q)]

    def encode(poly):
        return sum(x % p * p**k for k, x in enumerate(poly))

    def multiply(a, b):
        poly = [0] * (2 * d - 1)
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                poly[i + j] += x * y
        for i in range(len(poly) - 1, d - 1, -1):
            for j, y in enumerate(f):
                poly[i - d + j] -= poly[i] * y
        return encode(poly[:d])

    times = [[multiply(a, b) for b in digits] for a in digits]
    # Every nonzero element must have an inverse.
    inv = [None] + [row.index(1) for row in times[1:]]
    # Determinants of homogeneous columns (x,1) and infinity=(1,0), coded q.
    det = [[encode([x - y for x, y in zip(a, b)]) for b in digits] + [p - 1]
           for a in digits] + [[1] * q + [0]]

    def normalize(a, b, c, x):
        top = times[det[x][b]][det[c][a]]
        bottom = times[det[x][a]][det[c][b]]
        return times[top][inv[bottom]]

    return normalize


def ordered(items):
    inversions = sum(x > y for i, x in enumerate(items) for y in items[i + 1:])
    return tuple(sorted(items)), (-1)**inversions


def orbits(q, k, normalize):
    """Classify oriented k-subsets. Discard orbits with an odd stabilizer."""
    codes, representatives, triples = {}, [], []
    for i, j, h in permutations(range(k), 3):
        others = [u for u in range(k) if u not in (i, j, h)]
        triples.append((i, j, h, others, ordered([i, j, h] + others)[1]))
    for rest in combinations(range(2, q), k - 3):
        if rest in codes:
            continue
        points = (q, 0, 1) + rest
        orbit, odd = {}, False
        for i, j, h, others, sign in triples:
            a, b, c = points[i], points[j], points[h]
            key, parity = ordered([normalize(a, b, c, points[u]) for u in others])
            odd |= key in orbit and orbit[key] != sign * parity
            orbit[key] = sign * parity
        index = len(representatives)
        if not odd:
            representatives.append(points)
        for key, sign in orbit.items():
            codes[key] = (index, 0 if odd else sign)
    return representatives, codes


def boundary(lower, upper, normalize):
    rows, codes = lower
    entries = []
    for j, points in enumerate(upper[0]):
        column = {}
        for h in range(len(points)):
            a, b, c, *rest = points[:h] + points[h + 1:]
            key, parity = ordered([normalize(a, b, c, x) for x in rest])
            i, sign = codes[key]
            column[i] = column.get(i, 0) + (-1)**h * parity * sign
        entries.extend([i, j, str(x)] for i, x in column.items() if x)
    return dict(format=linear.MATRIX_FORMAT, rows=len(rows), columns=len(upper[0]), entries=sorted(entries))


class Smith(unittest.TestCase):
    binary = os.environ.get("ENCABULATOR_LINEAR")
    fields = (25, 64, 81)

    def test_sparse_transform_and_inverse(self):
        # A = [D | D X]. Its column transform subtracts X and the inverse adds it.
        m, n = 40, 241
        diagonal = [1] * (m - 1) + [41]
        entries = []
        v, vi = linear.identity(n), linear.identity(n)
        for i, d in enumerate(diagonal):
            entries.append([i, i, d])
            for j in range(m, n):
                if (i + j) % 8 == 0:
                    entries.append([i, j, -d])
                    v[i][j], vi[i][j] = 1, -1
        a = linear.Matrix(dict(rows=m, columns=n, entries=entries))
        c = dict(invariants=diagonal, u=linear.identity(m), u_inverse=linear.identity(m),
                 v=[list(map(str, row)) for row in v], v_inverse=[list(map(str, row)) for row in vi])
        self.assertEqual(linear.check_smith(a, c), {"rank": m})
        for x in ("1", "0/2", "1/2", False):
            with self.subTest(x=x), self.assertRaises(linear.Rejected):
                c["v_inverse"][-1][0] = x
                linear.check_smith(a, c)

    def check_f25(self, d6):
        # Every column has nonzero first entry. The target starts (0,1), so
        # only pairs with an invertible first two rows could span it.
        z = [0, 1, 0, -1, 1, -1, -1]
        cols = [[0] * 7 for _ in range(7)]
        for i, j, x in d6["entries"]:
            cols[j][i] = int(x)
        self.assertTrue(all(c[0] for c in cols))
        solutions = []
        for i, j in combinations(range(7), 2):
            a, b = cols[i], cols[j]
            det = a[0] * b[1] - a[1] * b[0]
            if det:
                x, y = Fraction(-b[0], det), Fraction(a[0], det)
                if [x * u + y * v for u, v in zip(a, b)] == z:
                    solutions.append((i, j, x, y))
        self.assertEqual(solutions, [(3, 5, Fraction(1, 2), Fraction(-1, 2))])
        self.assertEqual(linear.Matrix(d6).apply([1, 1, 0, 1, 0, 0, 0]), z)

    def check_native(self, q, degree, matrix, rank, torsion):
        if not self.binary:
            return
        with tempfile.TemporaryDirectory() as work:
            source, cert = Path(work, "input.json"), Path(work, "smith.json")
            source.write_text(json.dumps(matrix))
            result = json.loads(subprocess.check_output([self.binary, "smith", source, "--out", cert]))
            self.assertTrue(result["checked"])
            self.assertEqual((result["rank"], result["torsion"]), (rank, torsion))
            digest = result["certificate_sha256"]
            if degree == 6 and q in REPORTED:
                self.assertEqual(digest[:12], REPORTED[q][-1])
            for cmd in ([self.binary, "check"], [sys.executable, "-IB", CHECKER]):
                replay = json.loads(subprocess.check_output([*cmd, cert, source]))
                self.assertTrue(replay["checked"])
                self.assertEqual((replay["replay"]["rank"], replay["certificate_sha256"]), (rank, digest))
            print(f"F{q} d{degree} rank={rank} torsion={torsion} certificate={digest[:12]}", flush=True)

    def test_projective_boundaries(self):
        for q in self.fields:
            with self.subTest(q=q):
                normalize = normalizer(q)
                p4, p5 = (orbits(q, k, normalize) for k in (4, 5))
                d5 = boundary(p4, p5, normalize)
                order = (q + 1) // gcd(q + 1, 12 if q % 2 else 3)
                self.check_native(q, 5, d5, d5["rows"], [str(order)] if order > 1 else [])
                if q not in D6:
                    continue
                d6 = boundary(p5, orbits(q, 6, normalize), normalize)
                rank = d6["rows"] - d5["rows"]
                if q in REPORTED:
                    self.assertEqual((d6["rows"], d6["columns"], len(d6["entries"]), rank), REPORTED[q][:4])
                if q == 25:
                    self.check_f25(d6)
                self.assertTrue(linear.product_is_zero(linear.Matrix(d5), linear.Matrix(d6)))
                self.check_native(q, 6, d6, rank, [])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--full":
        Smith.binary = sys.argv.pop()
        sys.argv.pop()
        Smith.fields = D5
    unittest.main()
