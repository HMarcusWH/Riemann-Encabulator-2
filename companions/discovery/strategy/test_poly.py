"""Exploratory unit tests for the polynomial certificate, separate from held inputs."""

import copy
import unittest

from strategy.common import Budget, BudgetStop
from strategy.poly import propose
from strategy.poly_verify import VerificationCapacity, verify


def term(coef, *exponents):
    return {"exp": list(exponents), "coef": str(coef)}


def synthetic_system():
    # x'_0 = (x1 + x2)^2, and (x1 + x2)' = (x1 + x2)^2.
    # x3 cancels only after projection. x3 itself has an unrelated cubic term.
    return {
        "kind": "polynomial",
        "dimension": 4,
        "outputs": [["1", "0", "0", "0"], ["2", "0", "0", "0"]],
        "vector_field": [
            [term(1, 0, 2, 0, 0), term(2, 0, 1, 1, 0), term(1, 0, 0, 2, 0)],
            [term(1, 0, 2, 0, 0), term(1, 0, 1, 1, 0), term(1, 0, 0, 0, 1)],
            [term(1, 0, 1, 1, 0), term(1, 0, 0, 2, 0), term(-1, 0, 0, 0, 1)],
            [term(1, 1, 0, 0, 0), term(1, 0, 0, 0, 3)],
        ],
    }


class PolynomialLumpingTests(unittest.TestCase):
    def test_exact_cancellation_constructs_rank_two(self):
        problem = synthetic_system()
        cert = propose(problem, Budget())
        self.assertEqual(cert["basis"], [["1", "0", "0", "0"], ["0", "2", "2", "0"]])
        self.assertEqual(cert["reduced"], [[term("1/4", 0, 2)], [term("1/2", 0, 2)]])
        for check in ("section", "expanded"):
            self.assertEqual(verify(problem, cert, identity=check)["rank"], 2)

    def test_equal_goal_dense_controls(self):
        problem = synthetic_system()
        candidates = [
            propose(problem, Budget(), closure=closure, reduction=order)
            for closure in ("streamed", "dense")
            for order in ("combine", "substitute")
        ]
        self.assertTrue(all(c == candidates[0] for c in candidates))

    def test_no_reduction_after_two_additional_couplings(self):
        problem = synthetic_system()
        problem["vector_field"][0].append(term(1, 0, 0, 0, 1))
        problem["vector_field"][3].append(term(1, 0, 1, 0, 0))
        self.assertEqual(verify(problem, propose(problem, Budget()))["rank"], 4)

    def test_exact_parameter_crossing_changes_minimum_dimension(self):
        for a, rank in ((0, 2), ("1/65537", 4), ("-2/9", 4)):
            problem = synthetic_system()
            problem["vector_field"][3].append(term(1, 0, 1, 0, 0))
            if a:
                problem["vector_field"][0].append(term(a, 0, 0, 0, 1))
            cert = propose(problem, Budget())
            with self.subTest(a=a):
                self.assertEqual(verify(problem, cert)["rank"], rank)

    def test_zero_rank_with_empty_and_zero_output_lists(self):
        problem = synthetic_system()
        for output in ([], [["0"] * 4]):
            problem["outputs"] = output
            cert = propose(problem, Budget())
            self.assertEqual(verify(problem, cert)["rank"], 0)
            self.assertEqual(cert["section"], [[], [], [], []])

    def test_coupled_high_degree_with_projection_changing_coordinates(self):
        # A non-coordinate projection with rational coefficients and degree 12.
        problem = {
            "kind": "polynomial", "dimension": 2, "outputs": [["1/3", "2/5"]],
            "vector_field": [[term("3/2", 0, 12)], []],
        }
        cert = propose(problem, Budget())
        self.assertEqual(verify(problem, cert)["rank"], 2)
        self.assertEqual(verify(problem, cert, identity="expanded")["rank"], 2)

    def test_section_replay_avoids_expanding_dense_cancelling_powers(self):
        n = 14
        problem = {
            "kind": "polynomial",
            "dimension": n,
            "outputs": [["1"] * n, ["0"] + ["1"] * (n - 1)],
            "vector_field": [[term(1, 9, *([0] * (n - 1)))],
                             [term(1, 8, *([0] * (n - 1)))]] + [[]] * (n - 2),
        }
        cert = propose(problem, Budget())
        self.assertEqual(verify(problem, cert, max_work=30_000)["rank"], 2)
        with self.assertRaises(VerificationCapacity):
            verify(problem, cert, identity="expanded", max_work=30_000)

    def test_rejects_bad_section_reduction_origins_and_decoder(self):
        problem = synthetic_system()
        cert = propose(problem, Budget())
        for field in ("section", "reduced", "origins", "output_map"):
            bad = copy.deepcopy(cert)
            if field == "section":
                bad[field][0][0] = "2"
            elif field == "reduced":
                bad[field][0][0]["coef"] = "1"
            elif field == "origins":
                bad[field][1][1] = 1
            else:
                bad[field][0][0] = "0"
            with self.subTest(field), self.assertRaises(ValueError):
                verify(problem, bad)

    def test_section_agreement_alone_does_not_make_a_valid_quotient(self):
        problem = synthetic_system()
        cert = propose(problem, Budget())
        # This term vanishes on the section but not on an arbitrary fibre.
        problem["vector_field"][0].append(term(1, 0, 0, 0, 1))
        for check in ("section", "expanded"):
            with self.assertRaises(ValueError):
                verify(problem, cert, identity=check)

    def test_quotient_without_minimality_evidence_is_rejected(self):
        problem = synthetic_system()
        cert = {
            "basis": [["1" if i == j else "0" for j in range(4)] for i in range(4)],
            "section": [["1" if i == j else "0" for j in range(4)] for i in range(4)],
            "output_map": problem["outputs"],
            "reduced": problem["vector_field"],
            "origins": [["output", 0], ["output", 1], ["output", 0], ["output", 1]],
        }
        with self.assertRaises(ValueError):
            verify(problem, cert)

    def test_resource_stop_and_malformed_wire_are_distinct(self):
        problem = synthetic_system()
        cert = propose(problem, Budget())
        with self.assertRaises(BudgetStop):
            propose(problem, Budget(max_work=0))
        with self.assertRaises(VerificationCapacity):
            verify(problem, cert, max_work=0)
        with self.assertRaises(VerificationCapacity):
            verify(problem, cert, max_bits=1)
        for exp in ((True, 0, 0, 0), (0, 7, 0, 6), (0, 0, -1, 0)):
            bad = copy.deepcopy(problem)
            bad["vector_field"][3] = [term(1, *exp)]
            with self.subTest(exp=exp), self.assertRaises(ValueError):
                propose(bad, Budget())
        bad = copy.deepcopy(problem)
        bad["vector_field"][0].append(bad["vector_field"][0][0])
        with self.assertRaises(ValueError):
            propose(bad, Budget())


if __name__ == "__main__":
    unittest.main()
