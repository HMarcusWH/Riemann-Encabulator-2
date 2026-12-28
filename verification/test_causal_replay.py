"""Producer-free controls for causal certificates. Run with python -IB."""
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest

spec = spec_from_file_location("check_ic", Path(__file__).with_name("check_ic.py"))
ic = module_from_spec(spec)
spec.loader.exec_module(ic)


def series(*bands):
    return [[[str(x) for x in row] for row in b] for b in bands]


def subject(cell, *bands, assembly="direct_sum"):
    return dict(kind="causal_complex", objective="strong", cells=[cell],
                assembly=assembly, bands=series(*bands))


class CausalReplay(unittest.TestCase):
    def test_nonleading_block(self):
        # A = [[2,3],[3,4]] (I+z E12). The two unchosen axes retain their order.
        q = subject([0, 4, 4],
                    [[0, 2, 0, 0], [2, 0, 3, 0], [0, 0, 0, 6], [3, 0, 4, 0]],
                    [[0]*4, [0, 0, 2, 0], [0]*4, [0, 0, 3, 0]])
        w = dict(selected=dict(rows=[1, 3], columns=[0, 2]), det=["-1"],
                 adj=series([[4, -3], [-3, 2]], [[3, -2], [0, 0]]),
                 numerator=series([[-2, 0], [0, -6]]))
        self.assertEqual(ic.causal(q, w)["convergence"]["torsion"], ["2", "6"])
        self.assertRaises(ValueError, ic.causal, q, dict(w, selected=None))

    def test_determinant_tail(self):
        # det A = -1+z^12 despite no change through the last input band.
        bands = [[[2, 3], [3, 4]]] + [[[0, 0], [0, 0]]]*5 + [[[3, 2], [4, 3]]]
        self.assertIsNone(ic.automatic_pivot(bands, 2, 2, True))
        self.assertEqual(ic.automatic_pivot(bands, 2, 2, False), dict(rows=[0, 1], columns=[0, 1]))
        # A later unit minor is valid algebraically but violates the selection rule.
        q = subject([0, 3, 3], [[2, 3, 3], [3, 4, 4], [3, 4, 4]])
        w = dict(selected=dict(rows=[0, 1], columns=[0, 1]), det=["-1"],
                 adj=series([[4, -3], [-3, 2]]), numerator=series([[0]]))
        self.assertTrue(ic.causal(q, w)["compression"])
        for rows in ([0, 2], [False, 1]):
            self.assertRaises(ValueError, ic.causal, q, dict(w, selected=dict(rows=rows, columns=[0, 1])))

    def test_reversible_shears(self):
        # F = (I+z E12) diag(2,6) (I+2z² E21), N = (z-1)F.
        q = subject([1, 2, 2], [[-1, 0, 0], [0, 2, 0], [0, 0, 6]],
                    [[1, 0, 0], [0, 0, 6], [0, 0, 0]], [[0]*3, [0]*3, [0, 12, 0]],
                    [[0]*3, [0, 12, 0], [0]*3], assembly="product")
        row, col = ["row", 0, 1, 1, "-1"], ["column", 0, 1, 2, "-2"]
        w = dict(det=["-1", "1"], adj=series([[1]]), shears=[row, col],
                 numerator=series([[-2, 0], [0, -6]], [[2, -6], [0, 6]], [[0, 6], [-12, 0]],
                                  [[-12, 0], [12, 0]], [[12, 0], [0, 0]]))
        original = deepcopy(w)
        claim = ic.causal(q, w)
        self.assertTrue(claim["convergence"]["strong"])
        self.assertEqual(claim["convergence"]["smith"], ["2", "6"])
        self.assertEqual(w, original)
        # Equivalent noncanonical operation sequences need no search oracle.
        self.assertEqual(ic.causal(q, dict(w, shears=[col, row])), claim)
        for k, values in enumerate((("rows",), (False, 1, -1), (2, True), (0, True, 43),
                                    (0, "-01", "0", str(2**64)))):
            for value in values:
                step = row[:]
                step[k] = value
                self.assertRaises(ValueError, ic.causal, q, dict(w, shears=[step, col]))
        over_degree = [row, col, ["row", 0, 1, 42, "1"], ["row", 0, 1, 42, "-1"]]
        for steps in (None, [], [row], [col]*17, over_degree):
            self.assertRaises(ValueError, ic.causal, q, dict(w, shears=steps))
        self.assertRaises(ValueError, ic.causal, dict(q, assembly="direct_sum"), w)

    def test_intermediate_shear_limits(self):
        # A legal degree-42 change and its inverse leave a rectangular
        # numerator unchanged. A temporary overflow still invalidates replay.
        pair = [["column", 1, 0, 42, str(t)] for t in (2, -2)]
        n = [[[2**510, 0]]]
        self.assertEqual(ic.apply_shears(pair*8, deepcopy(n), 2, 1), n)
        self.assertRaisesRegex(ValueError, "coefficient", ic.apply_shears, pair, [[[2**511, 0]]], 2, 1)
        self.assertRaisesRegex(ValueError, "unused", ic.apply_shears, pair, [[[0, 1]]], 2, 1)
        q = subject([1, 2, 1], [[1, 0, 0], [0, 1, 0]])
        w = dict(det=["1"], adj=series([[1]]), numerator=series([[1, 0]]), shears=pair)
        self.assertRaisesRegex(ValueError, "unexpected shears", ic.causal, q, w)

    def test_projection_scope(self):
        q = subject([1, 1, 1], [[1, 1], [1, 1]], [[-1, 0], [-1, 2]])
        projection = dict(correction=series([[-1]]), residual=series([[0]], [[2]]))
        w = dict(det=["1", "-1"], adj=series([[1]]), numerator=series([[0]], [[2]], [[-2]]),
                 projection=projection)
        claim = ic.causal(q, w)
        self.assertFalse(claim["compression"])
        self.assertIsNone(claim["convergence"])
        self.assertEqual(claim["pivot_obstruction"], "infinite_inverse")
        self.assertEqual(claim["obstruction"], "incomplete_target")
        self.assertEqual(claim["projected_target"]["torsion"], ["2"])
        self.assertRaises(ValueError, ic.causal, dict(q, assembly="completion"), w)
        self.assertRaises(ValueError, ic.causal, dict(q, objective="compression"), w)
        self.assertRaises(ValueError, ic.causal, q, dict(w, shears=None))
        for bad in (None, dict(projection, extra=[]), dict(projection, correction=series([[-1]], [[0]])),
                    dict(projection, residual=series([[0]], [[3]]))):
            self.assertRaises(ValueError, ic.causal, q, dict(w, projection=bad))
        # The zero map from the zero group still has a repeated free cokernel.
        q = subject([1, 0, 1], [[1], [1]], [[-1], [-1]])
        empty = series([[]])
        w.update(numerator=empty, projection=dict(projection, residual=empty))
        self.assertEqual(ic.causal(q, w)["projected_target"]["cokernel_free"], 1)

    def test_no_projection_from_prefix_or_kernel(self):
        # C+HA = z². Checking only the two input lags would miss this failure.
        q = subject([1, 1, 1], [[1, 0], [1, 2]], [[-1, 0], [0, 0]])
        w = dict(det=["1", "-1"], adj=series([[1]]), numerator=series([[2]], [[-2]]),
                 projection=dict(correction=series([[-1]], [[-1]]), residual=series([[2]])))
        self.assertRaisesRegex(ValueError, "projection identity", ic.causal, q, w)
        # S = z [1,0] has both a free head and a repeated kernel, but its
        # repeated cokernel vanishes. Neither feature proves an obstruction.
        q = subject([1, 2, 1], [[1, 0, 0], [0, 0, 0]], [[-1, 0, 0], [0, 1, 0]])
        w.update(numerator=series([[0, 0]], [[1, 0]], [[-1, 0]]),
                 projection=dict(correction=series([[0]]), residual=series([[0, 0]], [[1, 0]])))
        self.assertRaisesRegex(ValueError, "cokernel obstruction", ic.causal, q, w)


if __name__ == "__main__":
    unittest.main()
