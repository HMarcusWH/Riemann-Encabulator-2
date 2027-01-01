"""Issue #84 finite checks and rejection controls.

    python3 -IBS verification/test_projective.py
"""
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


_spec = importlib.util.spec_from_file_location("check_projective", Path(__file__).with_name("check_projective.py"))
p = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(p)


class Projective(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = p.Complex(81)

    def test_signed_columns(self):
        # Canonical sparse matrix digests from the separate determinant-based
        # construction in test_check_linear_smith.py. This implementation
        # instead sends the first point to infinity before an affine change.
        for c, hashes in [
            (self.c, ("38d9bf4b594c33440aa510cbb31233110e69786153c08de47d2a0188c3be7921",
                      "749be80ad4e17469aaa34771818844ec7a68ee875a035aaa94e03a23690c68f3")),
            (p.Complex(64), ("6e6d04a06a0c3059fd414fdc490bb9a31cf6cf56062437595e2c3e541a40b797",
                             "4d261c961f9c8ca3dd2076fcdbf3e7e803a26a5dda715604e885101311961a54")),
        ]:
            for degree, expected in zip((5, 6), hashes):
                raw = json.dumps(c.matrix(degree), separators=(",", ":")).encode()
                self.assertEqual(sha256(raw).hexdigest(), expected)
        self.assertEqual(self.c.p5.reps[7], (81, 0, 1, 3, 11))
        self.assertEqual(self.c.p6.reps[210], (81, 0, 1, 3, 11, 15))
        self.assertEqual(self.c.B[541], {52: -5, 60: 1})
        self.assertIn((None, 0), self.c.p4.lookup.values())
        for w, filling in p.WITNESSES:
            self.assertEqual(p.apply(self.c.B, filling), w)
            bad = filling.copy()
            bad[541] *= -1
            with self.assertRaisesRegex(p.Rejected, "witness filling"):
                p._witness(self.c, w, bad, 8, 5)

    def test_exhaustive_bounds_and_splitting(self):
        big, even, *small = p.verify_all()
        self.assertEqual((big["B8"], even["B8"], even["B10_lower_bound"]), (5, 4, 5))
        self.assertEqual(big["projected_visits"], [1, 33, 883, 56, 0])
        self.assertEqual(big["census"], dict(cycles=16646, primitive=16631,
                         by_length=[0, 0, 0, 15, 32, 729, 1366, 14504],
                         by_filling_size=[536, 7232, 5975, 2769, 119]))
        self.assertEqual(even["census"], dict(cycles=5145, primitive=5135,
                         by_length=[0, 0, 0, 10, 0, 437, 0, 4698],
                         by_filling_size=[225, 2907, 1902, 101]))
        self.assertEqual([x["cycle_dimension"] for x in small], [1, 1, 1, 2, 3, 3, 4, 5, 6])
        self.assertEqual([x["nontrivial_subspaces"] for x in small], [0, 0, 0, 0, 0, 1, 0, 10, 286])
        self.assertEqual(len(even["marked"]), 12)
        self.assertEqual({(r["pentad"], r["label"]) for w in big["marked"] for r in w},
                         {(7, 11), (29, 14), (52, 10), (52, 13)})
        for pairs in big["marked"] + even["marked"]:
            self.assertTrue(pairs)
            for pair in pairs:
                self.assertEqual(len(pair["fixed_points"]), 4)
                self.assertTrue(all(1 <= len(roots) <= 2 for roots in pair["fixed_points"]))

    def test_census_matches_naive_box(self):
        # Repeated letters, both signs at code zero, a seam in the middle of
        # a repeated letter, and nonprimitive cycles must all be covered.
        for columns in [[{}], [{0: -2}, {0: 1}, {}],
                        [{0: 1, 1: 1}, {0: 1}, {1: -1}, {0: -2, 1: 3}]]:
            brute = set()
            for xs in product(range(-8, 9), repeat=len(columns)):
                if not 1 <= sum(map(abs, xs)) <= 8:
                    continue
                z = {i: x for i, x in enumerate(xs) if x}
                if next(iter(z.values())) > 0 and not p.apply(columns, z):
                    brute.add(tuple(z.items()))
            self.assertEqual(p.cycles8(columns), brute)

    def test_certificate_mutations(self):
        line = "7:2 11:-2 52:3 58:-1 | 78:1 79:-2 210:-2 516:-1 541:-1"
        with TemporaryDirectory() as base:
            path = Path(base) / "F81.txt"
            path.write_text(line, encoding="ascii")
            w, f = p.WITNESSES[0]
            self.assertEqual(p.read_certificates(self.c, path, 5), {tuple(w.items()): f})
            for bad, bound, error in [
                (line, 4, "exceeds"),
                (line + "\n" + line, 5, "duplicate cycle"),
                (line.replace("7:2", "7:1 7:1"), 5, "duplicate index"),
                (line.replace("541:-1", "541:1"), 5, "invalid filling"),
                (line.replace("541:-1", "542:-1"), 5, "column index"),
                (line.replace("7:2", "7:-2"), 5, "primitive"),
                (line.replace("7:2", "7:0"), 5, "nonzero"),
                (line.replace("7:2", "7:2/1"), 5, "nonzero"),
                ("52:10 60:-2 | 541:-2", 5, "primitive"),
            ]:
                path.write_text(bad, encoding="ascii")
                with self.subTest(bad=bad), self.assertRaisesRegex(p.Rejected, error):
                    p.read_certificates(self.c, path, bound)
            # One valid certificate cannot establish a census bound.
            (Path(base) / "F11.txt").write_text("", encoding="ascii")
            with self.assertRaisesRegex(p.Rejected, "coverage"):
                p.exhaustive_upper(p.Complex(11), 1, base)

    def test_shorter_fillings_and_extension_mutations(self):
        # A proposed minimum of six for either issue witness must fail
        # even when the search does not know the displayed five columns.
        for w, _ in p.WITNESSES:
            with self.assertRaisesRegex(p.Rejected, "shorter filling"):
                p.exclude_short(w, self.c.B, 5)
        # When no singleton remains, the span can still grow with further
        # columns. This pair includes an intermediate singleton-free node.
        with self.assertRaisesRegex(p.Rejected, "shorter filling"):
            p.exclude_short({0: 1, 1: 2}, [{0: 1, 1: 1}, {1: 1}], 2)
        with self.assertRaisesRegex(p.Rejected, "singleton-free"):
            p.exclude_short({0: 1}, [{0: 1}], 1, incidence_only=True)
        with self.assertRaisesRegex(p.Rejected, "outside point"):
            with patch.object(p, "_fixed_points", return_value=[]):
                p.marked_pairs(self.c, p.WITNESSES[0][0])
        with self.assertRaisesRegex(p.Rejected, "missing block matching"):
            with patch.object(p, "_fixed_points", return_value=None):
                p.marked_pairs(self.c, p.WITNESSES[0][0])
        with self.assertRaisesRegex(p.Rejected, "no isolated"):
            p.marked_pairs(self.c, {11: 1})


if __name__ == "__main__":
    unittest.main()
