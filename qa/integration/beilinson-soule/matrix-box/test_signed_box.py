"""Finite reproduction, reversed incidence and missing-coverage controls."""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import signed_box as box


class MatrixBoxTests(unittest.TestCase):
    def test_complete_boxes(self):
        self.assertEqual(box.sweep(2), (12, 4, 4, 5, 3, 4))
        self.assertEqual(box.sweep(3), (54, 36, 28, 131, 17, 28))

    def test_signed_columns_and_zero_images(self):
        q = Fraction(1, 3)
        boundary = {"a": {"x": q}, "b": {"x": 1}, "c": {"y": 2}, "d": {"y": 1}}
        labels = {"a": (1, -1), "b": (1, 1), "c": (1, -1), "d": None}
        self.assertEqual(box.kernel_columns(boundary, labels), [
            ({"b": 1, "a": 1}, {"x": 4 * q}),
            ({"c": 1, "a": -1}, {"y": 2, "x": -q}),
            ({"d": 1}, {"y": 1}),
        ])
        result = box.replay(boundary, labels, {"x": {}, "y": {}}, {"x": None, "y": None})
        self.assertEqual((result["wanted"], result["covered"], result["missing"]), (2, 2, 0))

    def test_reflection_and_wrong_sign(self):
        edges, squares = box.incidence(2, 1), box.incidence(2, 2)
        group = frozenset({(0,)})
        source, target = box.orbits(squares, group), box.orbits(edges, group)
        self.assertIsNone(source[(0, 1), (0, 0)])
        a, b = ((0, 1), (0, 1)), ((0, 1), (1, 0))
        self.assertEqual((source[a], source[b]), ((a, 1), (a, -1)))
        self.assertTrue(all(entry[1] == 1 for entry in target.values()))
        source[b] = (a, 1)
        with self.assertRaisesRegex(box.Rejected, "outside the kernel"):
            box.replay(squares, source, edges, target)

    def test_missing_square_and_reversed_boundary(self):
        edges, squares = box.incidence(2, 1), box.incidence(2, 2)
        squares.popitem()
        result = box.replay(squares, dict.fromkeys(squares), edges, dict.fromkeys(edges))
        self.assertEqual((result["wanted"], result["covered"], result["missing"]), (4, 3, 1))
        col = next(iter(squares.values()))
        col[next(iter(col))] *= -1
        with self.assertRaisesRegex(box.Rejected, "successive boundaries"):
            box.replay(squares, dict.fromkeys(squares), edges, dict.fromkeys(edges))

    def test_explicit_domain_and_signs(self):
        for bad in ({}, {"a": ("o", True)}, {"a": ("o", 0)}, {"a": ([], 1)}):
            with self.subTest(bad=bad), self.assertRaises(box.Rejected):
                box.kernel_columns({"a": {}}, bad)
        with self.assertRaisesRegex(box.Rejected, "unknown boundary row"):
            box.replay({"a": {"x": 1}}, {"a": None}, {}, {})
        with self.assertRaisesRegex(box.Rejected, "exact rationals"):
            box.kernel_columns({"a": {"x": 0.1}}, {"a": None})


if __name__ == "__main__":
    unittest.main()
