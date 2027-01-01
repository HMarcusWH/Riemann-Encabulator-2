"""Exercise the installed affine-search producer with ENCABULATOR_NATIVE set."""
from fractions import Fraction
from itertools import combinations
from random import Random
import unittest
from unittest.mock import patch

from encabulator_mcp import linear


class AffineIncidence(unittest.TestCase):
    def test_exhaustive_agreement(self):
        c = linear._checker()
        rng = Random(314590)

        def nonzero():
            return str(Fraction(rng.choice((-3, -2, -1, 1, 2, 3)), rng.randint(1, 6)))

        for case in range(500):
            with self.subTest(case=case):
                rows, cols = rng.randrange(9), rng.randrange(10)
                density = rng.random()
                entries = [[i, j, nonzero()] for i in range(rows) for j in range(cols)
                           if rng.random() < density]
                rhs = [nonzero() if rng.random() < density else "0" for _ in range(rows)]
                doc, z, _, _ = c.affine_window(dict(rows=rows, columns=cols, entries=entries), rhs, None, None)
                m, limit = c.Matrix(doc), rng.randint(1, 6)
                proof, hit = linear._affine_incidence(c, m, z, limit)
                checked = c.check(proof, matrix=doc, target=z)

                # Enumerate even zero columns and sets with singleton rows. Use
                # the independent checker's rational elimination on each set.
                columns = [{} for _ in range(cols + 1)]
                for i, j, v in m.entries:
                    columns[j][i] = v
                minimum = next((k for k in range(limit) for subset in combinations(range(cols), k)
                                if not c._outside_span(columns, subset)), limit)
                self.assertEqual(checked["excluded_through"], minimum)
                self.assertEqual(hit is not None, minimum < limit)
                if hit is not None:
                    v = c.sparse(hit, len(z))
                    self.assertTrue(v[-1])
                    self.assertFalse(any(m.apply(v)))
                    self.assertEqual(len(hit), minimum + 1)

    def test_free_column_lift(self):
        # Five charged columns suffice by combining rows 4 and 5. Only
        # the uncharged column is incident to row 6, with coefficient 2.
        n = 120
        entries = [[i, i, 1] for i in range(6)] + [[4, 6, 1], [5, 6, 1], [6, n, 2]]
        entries.extend([0, j, 1] for j in range(7, n))
        matrix = dict(rows=7, columns=n + 1, entries=sorted(entries))
        args = dict(matrix=matrix, rhs=[1] * 7, charged_columns=list(range(n)))
        result = linear.linear_affine_support(**args, detail=True, through_cost=5)
        continuation = result["continuation"]
        proof, replay = continuation["evidence"], continuation["replay"]
        self.assertIsNotNone(proof["reduction"])
        self.assertEqual(proof["exclusion"]["kind"], "affine_exclusion")
        self.assertEqual((replay["status"], replay["lower_bound"], replay["upper_bound"]), ("optimal", 5, 5))
        self.assertEqual(replay["solution"][-1], [n, "1/2"])
        with patch.object(linear, "native", side_effect=linear.ToolFailure(linear.Code.UNAVAILABLE, "absent")):
            checked = linear.linear_check(result["certificate"], **args, continuation=proof)
        self.assertEqual(checked["continuation"]["replay"], replay)

    def test_interrupted_levels_are_discarded(self):
        c = linear._checker()
        matrix = dict(rows=2, columns=40, entries=[[i, j, 1] for i in range(2) for j in range(40)])
        doc, z, _, _ = c.affine_window(matrix, [1, 2], None, None)
        for module, key, cap in ((c, "AFFINE_LEAVES", 5), (c, "AFFINE_CANDIDATES", 13),
                                 (c, "EXCLUSION_VISITS", 13), (linear, "EXCLUDE_SECONDS", 0)):
            with self.subTest(budget=key):
                with patch.object(module, key, cap):
                    proof, hit = linear._affine_incidence(c, c.Matrix(doc), z, 6)
                self.assertIsNone(hit)
                self.assertEqual(c.check(proof, matrix=doc, target=z)["excluded_through"], 1)


if __name__ == "__main__":
    unittest.main()
