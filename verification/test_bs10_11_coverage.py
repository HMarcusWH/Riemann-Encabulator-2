"""Relative image coverage of complete finite windows (issue #52, B9).

Standard library only and offline. The generic rule runs on the mandatory 3-coordinate
example and its mutations; the Beilinson-Soule window all_sums_interval_v1 is replayed
for n = 5 and 6 on every run and for n = 7 and 8 with RE2_BS_FULL=1.

    python3 -IB -m unittest discover -s verification -p 'test_bs10_11_coverage.py' -v
"""
from fractions import Fraction
import json
import os
from pathlib import Path
import random
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_relative_image as cr  # noqa: E402

FIXTURES = HERE / "fixtures" / "bs10_11" / "coverage"
FULL = os.environ.get("RE2_BS_FULL") == "1"
TABLE = {5: (50, 47, 38, 21, 24, 3, 0), 6: (120, 104, 190, 89, 105, 16, 0),
         7: (245, 195, 630, 259, 309, 50, 0), 8: (448, 328, 1643, 605, 725, 120, 0)}


def row(r):
    return (r["inside"], r["rank_W"], r["pencils"], r["rank_out"], r["rank_A"], r["covered"], r["missing"])


def dense_rank(columns, rows):
    """Independent oracle. Eliminate dense rows over Q in the given column order."""
    m = [[Fraction(col.get(r, 0)) for col in columns] for r in rows]
    pivot = 0
    for j in range(len(columns)):
        k = next((i for i in range(pivot, len(m)) if m[i][j]), None)
        if k is None:
            continue
        m[k], m[pivot] = m[pivot], m[k]
        for i in range(pivot + 1, len(m)):
            ratio = m[i][j] / m[pivot][j]
            m[i] = [x - ratio * y for x, y in zip(m[i], m[pivot])]
        pivot += 1
    return pivot


class Generic(unittest.TestCase):
    """I = {a, b}, E = [1, -1, -1] on (a, b, o), columns (1, 0, 1) and (0, 1, -1)."""

    E = {"a": {"r": 1}, "b": {"r": -1}, "o": {"r": -1}}
    columns = [{"a": 1, "o": 1}, {"b": 1, "o": -1}]

    def test_sum_covers_the_wanted_direction(self):
        r = cr.coverage(["a", "b"], self.columns, self.E)
        self.assertEqual((r["wanted"], r["rank_A"], r["rank_out"], r["covered"], r["missing"]), (1, 2, 1, 1, 0))

    def test_one_column_covers_nothing(self):
        r = cr.coverage(["a", "b"], self.columns[:1], self.E)
        self.assertEqual((r["covered"], r["missing"]), (0, 1))

    def test_cropping_first_overcounts(self):
        cropped = [{k: v for k, v in c.items() if k != "o"} for c in self.columns[:1]]
        # Cropping the outside row first leaves a column outside ker E, which must not count.
        with self.assertRaisesRegex(cr.Rejected, "outside the kernel"):
            cr.coverage(["a", "b"], cropped, self.E)

    def test_flipped_last_sign(self):
        E = dict(self.E, o={"r": 1})
        with self.assertRaisesRegex(cr.Rejected, r"first nonzero row \['r'\]"):
            cr.coverage(["a", "b"], self.columns, E)

    def test_deleted_outside_row(self):
        with self.assertRaises(cr.Rejected):
            cr.coverage(["a", "b"], [{"a": 1}, {"b": 1}], self.E)

    def test_rank_collision_without_containment(self):
        # Same ranks as the good case, but the second column leaves ker E.
        with self.assertRaisesRegex(cr.Rejected, "column 1"):
            cr.coverage(["a", "b"], [self.columns[0], {"b": 1, "o": 1}], self.E)

    def test_undefined_next_map(self):
        with self.assertRaisesRegex(cr.Rejected, "undefined"):
            cr.coverage(["a", "b"], [{"a": 1, "x": 1}], self.E)

    def test_empty_shapes(self):
        r = cr.coverage([], [], {})
        self.assertEqual((r["wanted"], r["covered"], r["missing"]), (0, 0, 0))
        r = cr.coverage(["a"], [], {"a": {}})
        self.assertEqual((r["wanted"], r["covered"], r["missing"]), (1, 0, 1))

    def test_case_file(self):
        doc = {"format": "encabulator/relative-image-case-v1", "inside": ["a", "b"], "columns": self.columns,
               "next": self.E}
        self.assertEqual(cr.coverage(*cr.read_case(doc))["missing"], 0)
        doc["columns"] = [{"a": 0}]
        with self.assertRaises(cr.Rejected):
            cr.read_case(doc)

    def test_exact_rational_pivots_and_containment(self):
        # A tiny nonzero minor must survive denominator clearing and cancellation.
        n = 1 << 257
        columns = [{"a": 1, "b": "1/3"}, {"a": 3, "b": f"{n + 1}/{n}"}]
        self.assertEqual(cr.rank(columns), 2)
        with self.assertRaisesRegex(cr.Rejected, "column 1"):
            cr.coverage(["a"], columns, {"a": {"e": 1}, "b": {"e": -3}})

    def test_partition_ranks_match_two_independent_dense_eliminations(self):
        rng = random.Random(5209)
        for case in range(160):
            labels = list(range(rng.randrange(9)))
            inner = rng.sample(labels, rng.randrange(len(labels) + 1))
            outside = set(labels) - set(inner)
            columns = [{r: Fraction(rng.randrange(-7, 8), rng.randrange(1, 10))
                        for r in labels if rng.randrange(3)} for _ in range(rng.randrange(10))]
            if columns:
                # Insert an exact dependency, including a possible zero column.
                columns.append({r: str(x * Fraction(-5, 11)) for r, x in rng.choice(columns).items()})
            saved = [dict(col) for col in columns]
            full = dense_rank(columns, labels)
            restricted = dense_rank(columns, outside)
            with self.subTest(case=case):
                result = cr.coverage(inner, columns, {r: {} for r in labels})
                self.assertEqual((result["rank_A"], result["rank_out"]), (full, restricted))
                self.assertEqual(result["covered"], full - restricted)
                self.assertEqual(cr.rank(reversed(columns)), full)
                self.assertEqual(columns, saved)


class Windows(unittest.TestCase):
    def test_small_windows(self):
        for n in (5, 6):
            with self.subTest(n=n):
                self.assertEqual(row(cr.check_window(n)), TABLE[n])

    def test_stored_bundles(self):
        for n in (5, 6):
            with self.subTest(n=n):
                folder = FIXTURES / f"window-{n}"
                r = cr.check_window(n, folder)
                self.assertEqual(row(r), TABLE[n])
                self.assertEqual(r["certificates"], {"W": TABLE[n][1], "A": TABLE[n][4], "A_out": TABLE[n][3]})
                summary = json.loads((folder / "summary.json").read_bytes())
                self.assertEqual(row(summary), TABLE[n])

    def test_permuted_rank_basis_is_rejected(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(FIXTURES / "window-5", tmp / "w")
            shutil.copy(tmp / "w" / "A_out.json", tmp / "w" / "A.json")  # a rank proof for another matrix
            with self.assertRaises(cr.Rejected):
                cr.check_window(5, tmp / "w")
        finally:
            shutil.rmtree(tmp)

    def test_wedge_signs(self):
        block = (0, ((-3, 3), (-2, 2), (-1, 1)))
        w = cr.wedge(block)
        self.assertEqual(len(w), 8)
        self.assertEqual(w[(-3, -2, -1)], 1)

    @unittest.skipUnless(FULL, "RE2_BS_FULL=1 replays n = 7 and 8")
    def test_large_windows(self):
        for n in (7, 8):
            with self.subTest(n=n):
                self.assertEqual(row(cr.check_window(n)), TABLE[n])


if __name__ == "__main__":
    unittest.main()
