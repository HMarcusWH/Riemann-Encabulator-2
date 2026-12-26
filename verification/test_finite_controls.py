"""Actual finite R5/R6/R8 relations at the pinned BS commit."""

import sys
import unittest
from copy import deepcopy
from importlib.util import find_spec
from itertools import product
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1] / "qa/integration/beilinson-soule/relations"
    ),
)
import finite_controls as f


class FiniteControls(unittest.TestCase):
    def test_paired_families(self):
        fixed = f.fixed_centre()
        self.assertEqual(
            (fixed["normalized"], fixed["formal"], fixed["valid"]), (64, 256, 24)
        )
        self.assertEqual(
            (fixed["triangles"], fixed["lifted_triangles"], fixed["pairing"]),
            (14, 2317, 8),
        )
        reduced = f.unrestricted()
        self.assertNotEqual(fixed["scope"], reduced["scope"])
        self.assertEqual(reduced["reduced"], {"3/t": 4, "-3/t": 4})
        with self.assertRaisesRegex(ValueError, "allowed family"):
            f.fixed_centre(family=f.UNRESTRICTED)
        with self.assertRaisesRegex(ValueError, "allowed family"):
            f.unrestricted(family=f.FIXED)
        with self.assertRaisesRegex(ValueError, "signed term"):
            f.unrestricted(terms=f.monomials()[:-1])
        G = f.Group((4,))
        filtered = filter(G.valid, product([(i,) for i in range(4)], repeat=4))
        with self.assertRaisesRegex(ValueError, "coverage"):
            f.fixed_centre(filtered)

    def test_torus_labels(self):
        self.assertEqual(f.integral_label(0, 1), (0, 1))
        self.assertEqual(f.integral_label(-3, 1), (-1, 0))
        self.assertEqual(f.integral_label(3, 1), (1, 0))
        for a, b in [(0, 1), (-3, 1), (3, 1), (0, 7), (0, -1)]:
            for c, d in [(0, 1), (3, 1), (-3, 1), (7, 0)]:
                self.assertEqual(
                    f.integral_label(a * c + 2 * b * d, a * d + b * c),
                    f.Group((0, 2)).add(f.integral_label(a, b), f.integral_label(c, d)),
                )
        with self.assertRaises(ValueError):
            f.integral_label(0, 0)

    @unittest.skipUnless(
        find_spec("flint"), "optional polynomial cross-replay needs python-flint"
    )
    def test_unrestricted_polynomial_ledger(self):
        self.assertEqual(f.cross_check_ledger()["degrees"].count(2), 1)

    def test_false_moment(self):
        G = f.Group((0, 0))
        q = ((0, 0), (1, 0), (0, 1), (0, 1))
        col = f.directed(G, q)
        self.assertTrue(G.valid(q))
        self.assertEqual(f.boundary(col), {})
        self.assertEqual(f.counterexample(col), (0, 0, 0, 0, 48))
        col[next(iter(col))] *= -1
        self.assertTrue(f.boundary(col))
        with self.assertRaisesRegex(ValueError, "coefficients"):
            f.counterexample(col)

    def test_wedge(self):
        self.assertEqual(f.wedge(), (544, 1533, 4))

    def test_inversion(self):
        for p in (3, 5, 7, 11, 13):
            n = p + 1
            g, e = f.inversion(n)
            self.assertEqual(f.maps.symmetry(g, e)["dimension"], (p - 1) // 2)
            self.assertEqual(
                set(range(n)) - {i for _, i, _ in e["projection"]["entries"]},
                {0, n // 2},
            )
            bad = deepcopy(g)
            bad["rows"].pop(n // 2)
            with self.assertRaises(ValueError):
                f.maps.symmetry(bad, e)
            bad = deepcopy(e)
            bad["section"]["entries"][0][-1] = "-1"
            with self.assertRaises(ValueError):
                f.maps.symmetry(g, bad)

    def test_actual_ranks(self):
        # Edges, kernel, admissible tuples, rank over Q of admissible relations.
        rows = {
            (1,): (0, 0, 0, 0),
            (2,): (2, 0, 0, 0),
            (3,): (6, 1, 0, 0),
            (4,): (16, 5, 24, 5),
            (2, 2): (18, 6, 24, 6),
            (5,): (30, 12, 120, 12),
            (6,): (54, 26, 360, 26),
            (8,): (128, 75, 1680, 75),
            (2, 2, 2): (140, 84, 1680, 84),
            (3, 3): (180, 112, 3024, 112),
        }
        self.assertEqual(tuple(rows), f.CASES)
        for group, expected in rows.items():
            with self.subTest(group=group):
                self.assertEqual(f.direct_ranks(group), expected)
        with self.assertRaisesRegex(ValueError, "outside"):
            f.direct_ranks((128,))
