"""Exact shape, non-discovery and proof mutation tests for displacement routes."""

import copy
from fractions import Fraction
from random import Random
import unittest

from .common import Budget, BudgetStop
from .displacement import discover, execute, propose, fraction_free, dixon
from .displacement_verify import VerificationCapacity, verify


def system(a, solution):
    return {
        "kind": "linear_solve", "dimension": len(a),
        "matrix": [list(map(str, row)) for row in a],
        "rhs": [str(sum(q * x for q, x in zip(row, solution))) for row in a],
    }


def toeplitz(n, d):
    return [[d[i - j + n - 1] for j in range(n)] for i in range(n)]


def cauchy(rows, columns, alpha, beta):
    return [[Fraction(u * v, x - y) for y, v in zip(columns, beta)] for x, u in zip(rows, alpha)]


class DisplacementTests(unittest.TestCase):
    def assert_solution(self, p, cert, x):
        report = verify(p, cert)
        self.assertTrue(report["unique"])
        self.assertEqual(report["solution"], list(map(str, x)))

    def test_scaled_cauchy_from_raw_permuted_unlabelled_input(self):
        a = cauchy([31, 19, 43, 13], [-5, -31, -8, -11], [3, -1, 4, 7], [5, 2, -3, 1])
        x = [Fraction(2, 7), -3, 1, 0]
        p = system(a, x)
        discovery = Budget()
        chart = discover(p, discovery, "scaled-cauchy")
        runtime = Budget()
        cert = execute(p, chart, runtime)
        self.assert_solution(p, cert, x)
        self.assertGreater(discovery.work, 0)
        self.assertGreater(runtime.work, 0)
        for key in ("row_nodes", "column_nodes", "row_weights", "column_weights", "solution"):
            mutant = copy.deepcopy(cert)
            mutant[key][0] = str(Fraction(mutant[key][0]) + 1)
            with self.assertRaises(ValueError):
                verify(p, mutant)

    def test_exact_cauchy_condition_rejects_late_failure(self):
        a = cauchy([13, 19, 31, 43], [-31, -11, -8, -5], [3, -1, 4, 7], [5, 2, -3, 1])
        a[-1][-1] += Fraction(1, 1709)
        with self.assertRaisesRegex(ValueError, "exceeds rank two"):
            propose(system(a, [1] * 4), Budget(), "scaled-cauchy")

    def test_rank_two_is_not_enough_when_axes_repeat(self):
        a = cauchy([11, 11, 17], [-2, -3, -5], [1, 2, 3], [4, 5, 6])
        with self.assertRaisesRegex(ValueError, "axes repeat"):
            discover(system(a, [2, 3, 4]), Budget(), "scaled-cauchy")

    def test_nonsymmetric_levinson_and_reversed_hankel(self):
        a = toeplitz(6, [-7, 4, 3, 6, 9, 24, 2, 3, -2, 7, 1])
        x = [4, -5, -4, 9, 3, 2]
        for transformed, family in ((a, "toeplitz"), ([r[::-1] for r in a], "hankel")):
            p = system(transformed, x)
            receipt = propose(p, Budget(), family)
            self.assert_solution(p, receipt, x)
            for key, index in (("u", (0, 0)), ("v", (1, 5))):
                bad = copy.deepcopy(receipt)
                i, j = index
                bad[key][i][j] = str(Fraction(bad[key][i][j]) + 1)
                with self.assertRaisesRegex(ValueError, "identity"):
                    verify(p, bad)

    def test_one_sided_signed_and_reversed_systems(self):
        rng = Random(343)
        for n in (3, 5, 9, 16, 24):
            x = [Fraction(rng.randrange(-17, 18), i+2) for i in range(n)]
            for edge in (-1, 0, 1):
                d = [Fraction(0)] * (2*n - 1)
                d[n-1] = Fraction(-3, 2)
                if edge:
                    d[n-1+edge] = Fraction(2, 5)
                a = toeplitz(n, d)
                for rows, family in ((a, "toeplitz"), ([r[::-1] for r in a], "hankel")):
                    p = system(rows, x)
                    cert = propose(p, Budget(), family)
                    self.assert_solution(p, cert, x)
                    cost = verify(p, cert)["work"]
                    tracked = []
                    with self.assertRaises(VerificationCapacity):
                        verify(p, cert, max_work=cost-1, track=tracked.append)
                    self.assertEqual(tracked[0]()[0], cost-1)
                    cert["solution"][0] = str(x[0]+1)
                    with self.assertRaisesRegex(ValueError, "original equations"):
                        verify(p, cert)

    def test_narrow_bit_limit_keeps_levinson_fallback(self):
        a = toeplitz(6, [0, 0, 0, 0, 1, -2, 0, 0, 0, 0, 0])
        x = [Fraction(-1, 2**k) for k in range(6, 0, -1)]
        p = system(a, x)
        fast, narrow = Budget(), Budget(max_bits=8)
        cert = propose(p, fast, "toeplitz")
        self.assertEqual(cert, propose(p, narrow, "toeplitz"))
        self.assertLess(fast.work, narrow.work)
        self.assert_solution(p, cert, x)

    def test_hidden_rows_and_columns_recovered_without_order(self):
        n = 7
        pristine = toeplitz(n, [-19, -17, -13, -11, 7, 3, 70, 5, -4, 15, 20, 6, 8])
        rows = [4, 3, 1, 5, 0, 2, 6]
        cols = [5, 0, 4, 1, 6, 2, 3]
        a = [[pristine[i][j] for j in cols] for i in rows]
        x = [2, -4, 5, 9, 2, -8, 1]
        p = system(a, x)
        cert = propose(p, Budget(), "permuted-toeplitz")
        self.assert_solution(p, cert, x)
        bad = copy.deepcopy(cert)
        bad["row_order"][0] = bad["row_order"][1]
        with self.assertRaisesRegex(ValueError, "coordinate order"):
            verify(p, bad)

    def test_levinson_pivot_failure_can_have_unique_solution(self):
        a = [[0, 5], [3, 0]]
        x = [2, -7]
        p = system(a, x)
        chart = discover(p, Budget(), "toeplitz")
        with self.assertRaisesRegex(ValueError, "zero leading pivot"):
            execute(p, chart, Budget())
        for control in (fraction_free, dixon):
            self.assert_solution(p, control(p, Budget()), x)

    def test_verified_input_rhs_binding_and_composite_modulus(self):
        p = system([[3, 5], [-2, 7]], [4, 9])
        certified = fraction_free(p, Budget())
        mutant = copy.deepcopy(p)
        mutant["rhs"][0] = "0"
        with self.assertRaisesRegex(ValueError, "original equations"):
            verify(mutant, certified)
        certified["uniqueness"] = {"kind": "prime", "prime": 9}
        with self.assertRaisesRegex(ValueError, "prime"):
            verify(p, certified)

    def test_dixon_bad_prime_and_genuine_rational_reconstruction(self):
        a = [[65521, 0, 0], [1, 2, 0], [Fraction(1, 7), 3, 11]]
        x = [Fraction(911, 13), Fraction(-8127, 5321), Fraction(2, 79)]
        p = system(a, x)
        cert = dixon(p, Budget())
        self.assertNotEqual(cert["uniqueness"]["prime"], 65521)
        self.assert_solution(p, cert, x)
        with self.assertRaisesRegex(ValueError, "digit limit"):
            dixon(p, Budget(), max_digits=1)

    def test_exact_controls_agree_on_small_pivoting_fractional_systems(self):
        rng = Random(48561)
        for n in range(2, 6):
            for _ in range(8):
                a = [[Fraction(rng.randrange(-7, 8), rng.randrange(1, 7))
                      for j in range(n)] for i in range(n)]
                for i in range(n):
                    a[i][i] += 25
                a[0], a[1] = a[1], a[0]
                x = [Fraction(rng.randrange(-221, 222), rng.randrange(1, 47)) for i in range(n)]
                p = system(a, x)
                for control in (fraction_free, dixon):
                    self.assert_solution(p, control(p, Budget()), x)

    def test_budget_is_unresolved(self):
        p = system([[1, 2], [4, 5]], [3, 6])
        with self.assertRaises(BudgetStop):
            discover(p, Budget(max_work=1), "scaled-cauchy")

    def test_verifier_budget_covers_evidence_that_disappears_in_a_product(self):
        p = system([[1]], [3])
        cert = propose(p, Budget(), "toeplitz")
        cert["u"] = [[str(1 << 84)], ["-1"]]
        cert["v"] = [["0"], ["1"]]
        self.assertEqual(verify(p, cert)["peak_bits"], 85)
        with self.assertRaisesRegex(VerificationCapacity, "rational width"):
            verify(p, cert, max_bits=64)
        with self.assertRaisesRegex(VerificationCapacity, "operation limit"):
            verify(p, cert, max_work=0)

    def test_negative_and_noncanonical(self):
        p = system([[3, 43, 5], [8, 9, 7], [15, 21, 4]], [3, 4, 5])
        with self.assertRaises(ValueError):
            propose(p, Budget())
        p["matrix"][0][0] = "3/1"
        with self.assertRaisesRegex(ValueError, "noncanonical"):
            fraction_free(p, Budget())
