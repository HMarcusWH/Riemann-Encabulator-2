"""Positive and adversarial unit controls for the exact reducing-block route."""
from copy import deepcopy
from fractions import Fraction as Q
import unittest

from . import blocks, blocks_verify
from .common import Budget, BudgetStop


def encode(matrix):
    return [[str(v) for v in row] for row in matrix]


def problem(operators, metric=None):
    n = len(operators[0]) if operators else len(metric)
    return {"kind": "block_decomposition", "dimension": n,
            "operators": [encode(a) for a in operators],
            "metric": encode(metric if metric is not None
                             else [[int(i == j) for j in range(n)] for i in range(n)])}


def product(a, b):
    return [[sum(x * y for x, y in zip(row, col, strict=True))
             for col in zip(*b, strict=True)] for row in a]


def split_family():
    # Orthogonal exact conjugation hides both blocks in all coordinates.
    v = [1, 2, 3, 5]
    reflector = [[Q(i == j) - Q(2 * v[i] * v[j], sum(x * x for x in v))
                  for j in range(4)] for i in range(4)]
    diagonal = [[(1, 3, 7, 11)[i] if i == j else 0 for j in range(4)]
                for i in range(4)]
    edges = [[4, 2, 0, 0], [2, 6, 0, 0], [0, 0, 17, -3], [0, 0, -3, 23]]
    return problem([product(product(reflector, a), reflector) for a in [diagonal, edges]])


class BlockTests(unittest.TestCase):
    def checked(self, raw):
        budget = Budget()
        cert = blocks.propose(raw, budget)
        answer = blocks_verify.verify(raw, cert)
        return cert, answer, budget

    def test_discovers_hidden_noncommuting_sectors(self):
        raw = split_family()
        self.assertTrue(all(any(Q(a[i][j]) for a in raw["operators"])
                            for i in range(4) for j in range(4)))
        self.assertNotEqual(product(*[[list(map(Q, row)) for row in a]
                                      for a in raw["operators"]]),
                            product(*[[list(map(Q, row)) for row in a]
                                      for a in reversed(raw["operators"])]))
        cert, details, budget = self.checked(raw)
        self.assertEqual(cert["sizes"], [2, 2])
        self.assertTrue(details["proper_reduction"])
        self.assertTrue(details["closed"])
        self.assertGreater(budget.work, 0)
        self.assertEqual(details["irreducible_leaves"], [0, 1])

    def test_real_split_can_have_rational_obstruction(self):
        raw = problem([[[0, 1], [2, 0]]], [[2, 0], [0, 1]])
        cert, details, _ = self.checked(raw)
        self.assertEqual(cert["sizes"], [2])
        self.assertEqual(cert["leaf_dispositions"][0]["kind"], "irreducible_extension")
        self.assertTrue(details["metric_orthogonally_irreducible_over_Q"])
        bad = deepcopy(cert)
        bad["leaf_dispositions"][0]["prime"] = 7
        with self.assertRaises(ValueError):
            blocks_verify.verify(raw, bad)

    def test_metric_transformed_by_congruence(self):
        raw = problem([[[2, 1], [0, 3]]], [[1, -1], [-1, 3]])
        _, details, _ = self.checked(raw)
        self.assertEqual(details["sizes"], [1, 1])
        self.assertTrue(details["closed"])
        # Oblique coordinate eigenlines are not necessarily orthogonal
        # under an unrelated metric.
        other = problem([[[2, 1], [0, 3]]])
        _, details, _ = self.checked(other)
        self.assertTrue(details["metric_orthogonally_irreducible_over_Q"])

    def test_pure_coordinate_engine_witness(self):
        raw = problem([[[2, 0], [0, 3]]])
        cert = {"basis": [["0", "1"], ["1", "0"]],
                "inverse": [["0", "1"], ["1", "0"]], "sizes": [1, 1],
                "reduced": [[["3", "0"], ["0", "2"]]], "leaf_dispositions": []}
        details = blocks_verify.verify(raw, cert)
        self.assertTrue(details["proper_reduction"])
        self.assertFalse(details["closed"])

    def test_kronecker_recovers_non_linear_rational_factors(self):
        # (x^2-2)(x^2-3) has no rational root.
        original = list(map(Q, [6, 0, -5, 0, 1]))
        left, right = blocks.proper_factor(original, Budget())
        self.assertEqual(len(left), 3)
        self.assertEqual(len(right), 3)
        self.assertEqual(blocks.poly_multiply(left, right, Budget()), original)
        projector = blocks.bezout_projector(left, right, Budget())
        self.assertEqual(blocks.poly_divmod(projector, left, Budget())[1], [Q(1)])
        self.assertEqual(blocks.poly_divmod(projector, right, Budget())[1], [])

    def test_bad_metric_bad_reconstruction_and_fake_leaf_reject(self):
        raw = split_family()
        cert, _, _ = self.checked(raw)
        mutations = []
        bad = deepcopy(cert)
        bad["inverse"][0][0] = "99"
        mutations.append(bad)
        bad = deepcopy(cert)
        bad["reduced"][0][0][2] = "1"
        mutations.append(bad)
        bad = deepcopy(cert)
        bad["reduced"][0][0][0] = "99"
        mutations.append(bad)
        bad = deepcopy(cert)
        bad["sizes"] = [4]
        bad["leaf_dispositions"] = [{"kind": "scalar_commutant"}]
        mutations.append(bad)
        for bad in mutations:
            with self.assertRaises(ValueError):
                blocks_verify.verify(raw, bad)
        invalid = problem([[[1, 0], [0, 2]]], [[1, 2], [2, 1]])
        with self.assertRaises(ValueError):
            blocks.propose(invalid, Budget())
        with self.assertRaises(ValueError):
            blocks_verify.verify(invalid, cert)

    def test_capacity_is_an_open_route(self):
        with self.assertRaises(BudgetStop):
            blocks.propose(split_family(), Budget(max_work=0))

    def test_replay_caps_see_larger_evidence_than_input(self):
        raw = problem([[[1]]])
        giant = str(1 << 100)
        cert = {"basis": [[giant]], "inverse": [["1/" + giant]], "sizes": [1],
                "reduced": raw["operators"], "leaf_dispositions": [{"kind": "scalar_commutant"}]}
        self.assertEqual(blocks_verify.verify(raw, cert)["verify_peak_bits"], 201)
        with self.assertRaises(blocks_verify.BlockCheckCapacity):
            blocks_verify.verify(raw, cert, max_bits=8)
        with self.assertRaises(blocks_verify.BlockCheckCapacity):
            blocks_verify.verify(raw, cert, max_bits=128)
        with self.assertRaises(blocks_verify.BlockCheckCapacity):
            blocks_verify.verify(raw, cert, max_work=0)

    def test_open_claim_does_not_close_terminal_goal(self):
        raw = problem([[[1, 1], [1, 2]]])
        identity = [["1", "0"], ["0", "1"]]
        cert = {"basis": identity, "inverse": identity, "sizes": [2],
                "reduced": raw["operators"], "leaf_dispositions": [{"kind": "open"}]}
        answer = blocks_verify.verify(raw, cert)
        self.assertFalse(answer["metric_orthogonally_irreducible_over_Q"])
        self.assertFalse(answer["closed"])

    def test_empty_family_accepts_orthogonal_sectors(self):
        raw = problem([], [[2, 1, 0], [1, 3, 1], [0, 1, 3]])
        cert, details, _ = self.checked(raw)
        self.assertEqual(cert["sizes"], [1, 1, 1])
        self.assertTrue(details["closed"])


if __name__ == "__main__":
    unittest.main()
