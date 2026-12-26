"""Joint cancellation across pencils and the formal trace library (issue #52, B10).

Standard library only. Covers the generic H = I2, G = [1, 1] example of the issue with its
mutations, small random cross-checks against a direct stacked solve, and the two formal
trace checks on free labels (triangle_projection, singleton_common_mark). The geometric
premises of DESCENT and SINGLETON stay open obligations and are asserted open here.

    python3 -IB -m unittest discover -s verification -p 'test_bs10_11_descent.py' -v
"""
from pathlib import Path
import random
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_relative_image as cr  # noqa: E402

H = {"c1": {("p1", "r"): 1}, "c2": {("p2", "r"): 1}}  # H = I2: two cells, each with its own pencil row
G = {("p1", "r"): {"face": 1}, ("p2", "r"): {"face": 1}}  # G = [1, 1]: both rows are one canonical face
X = {"c1": 1, "c2": -1}


class Generic(unittest.TestCase):
    def test_joint_cycle_and_extra_direction(self):
        r = cr.joint_cancellation(H, G, X)
        self.assertEqual((r["status"], r["extra_directions"]), ("joint_cancellation_only", 1))
        self.assertEqual(r["GHx"], {})
        self.assertEqual(r["Hx"], {("p1", "r"): 1, ("p2", "r"): -1})

    def test_residual_persists_without_changes(self):
        self.assertEqual(cr.joint_cancellation(H, G, X, D=[])["status"], "local_residual_persists")

    def test_removable_with_x_as_a_change(self):
        r = cr.joint_cancellation(H, G, X, D=[dict(X)])
        self.assertEqual(r["status"], "separately_cancelling_representative")
        self.assertEqual(r["representative"], {})

    def test_flipped_identification_sign(self):
        flipped = dict(G)
        flipped[("p2", "r")] = {"face": -1}
        r = cr.joint_cancellation(H, flipped, X)
        self.assertEqual((r["status"], r["first_nonzero"]), ("failed_cycle", "face"))

    def test_same_unsigned_label_without_identification_stays_separate(self):
        r = cr.joint_cancellation(H, {}, X)
        self.assertEqual(r["status"], "failed_cycle")
        self.assertEqual(len(r["GHx"]), 2)

    def test_change_that_is_not_a_boundary(self):
        with self.assertRaisesRegex(cr.Rejected, "not a boundary"):
            cr.joint_cancellation(H, G, X, D=[{"c1": 1}])

    def test_fixed_pencil_case(self):
        self.assertEqual(cr.joint_cancellation(H, G, {})["status"], "fixed_pencil_eligible")

    def test_random_cross_check_with_stacked_solve(self):
        rng = random.Random(52)
        for _ in range(40):
            cells, rows = [f"c{i}" for i in range(4)], [("p", i) for i in range(4)]
            Hr = {c: {r: rng.randint(-1, 1) for r in rows if rng.random() < 0.5} for c in cells}
            Hr = {c: {r: v for r, v in col.items() if v} for c, col in Hr.items()}
            Gr = {r: {"f": 1} for r in rows}
            x = {c: rng.randint(-2, 2) for c in cells}
            x = {c: v for c, v in x.items() if v}
            changes = [{c: rng.randint(-1, 1) for c in cells} for _ in range(2)]
            changes = [ch for ch in changes if not cr._apply(cr._compose(Gr, Hr), ch)]
            result = cr.joint_cancellation(Hr, Gr, x, D=changes)
            if result["status"] in ("separately_cancelling_representative", "local_residual_persists"):
                solvable = cr._solve([cr._apply(Hr, ch) for ch in changes], cr._apply(Hr, x)) is not None
                self.assertEqual(result["status"] == "separately_cancelling_representative", solvable)


class Traces(unittest.TestCase):
    def test_triangle_projection(self):
        r = cr.check_triangle()
        self.assertEqual((r["orderings"], r["projection_factor"]), (36, 4))
        self.assertGreater(r["blocks"], 0)

    def test_singleton_common_mark(self):
        r = cr.check_singleton()
        self.assertEqual(r["five_deletions"], "cancel")

    def test_overlapping_pair_is_not_a_pencil(self):
        a, b, c, d, _, w = (cr.Label(int(i == j) for i in range(6)) for j in range(6))
        cp = cr._free_pencils()
        with self.assertRaises(cp.Rejected):
            cp.lift(tuple(sorted((a, b, c))), tuple(sorted((a, d, b + c - d))), w)

    def test_mutated_formula_fails(self):
        original = cr.triangle_formula

        def wrong(F, G):
            out = original(F, G)
            if out:
                key = sorted(out, key=repr)[0]
                out[key] += 1
            return out
        cr.triangle_formula = wrong
        try:
            with self.assertRaises(cr.Rejected):
                cr.check_triangle()
        finally:
            cr.triangle_formula = original

    def test_reused_fresh_point_is_refused(self):
        with self.assertRaises(cr.Rejected):
            cr.singleton((1, 2, 3, 3), 8)

    def test_geometric_premises_stay_open(self):
        self.assertTrue(all(o["status"] == "open" for o in cr.OPEN_OBLIGATIONS))
        self.assertIn("general_cross_pencil_cancellation", {o["rule"] for o in cr.OPEN_OBLIGATIONS})


if __name__ == "__main__":
    unittest.main()
