"""Independent pilot controls for a nonlinear product discovered from raw data."""

from copy import deepcopy
from fractions import Fraction as Q
import unittest

from . import product, product_verify
from .common import Budget


def multiply_poly(left, right):
    result = {}
    for p, a in left.items():
        for q, b in right.items():
            monomial = tuple(x + y for x, y in zip(p, q, strict=True))
            result[monomial] = result.get(monomial, Q(0)) + a * b
    return {p: a for p, a in result.items() if a}


def unit(i, n):
    return tuple(int(i == j) for j in range(n))


def wire(polynomials, n):
    return {"kind": "polynomial_blocks", "dimension": n,
            "vector_field": [[{"exp": list(e), "coef": str(a)} for e, a in row.items()]
                             for row in polynomials],
            "metric": [[str(int(i == j)) for j in range(n)] for i in range(n)]}


def independent_hidden_example():
    """Conjugate a product without importing the discoverer's polynomial code."""
    n = 4
    v = [1, 2, 3, 5]
    s = [[Q(i == j) - Q(2 * v[i] * v[j], sum(x * x for x in v))
          for j in range(n)] for i in range(n)]
    y = [{unit(j, n): row[j] for j in range(n)} for row in s]
    vector_field = []
    for i, linear_weight in enumerate([2, 1, -1, 2]):
        square_weight = [1, 1, 3, 5][i]
        field = {p: square_weight * q for p, q in multiply_poly(y[i], y[i]).items()}
        field.update({p: linear_weight * q for p, q in y[i ^ 1].items()})
        vector_field.append(field)
    raw = []
    monomials = set().union(*(row.keys() for row in vector_field))
    for weight in s:
        raw.append({p: a for p in sorted(monomials)
                    if (a := sum(weight[i] * vector_field[i].get(p, 0) for i in range(n)))})
    return wire(raw, n)


class PolynomialProductTests(unittest.TestCase):
    def checked(self, raw):
        budget = Budget()
        cert = product.propose(raw, budget)
        details = product_verify.verify(raw, cert)
        return cert, details, budget

    def test_discovers_hidden_nonlinear_product(self):
        raw = independent_hidden_example()
        cert, details, budget = self.checked(raw)
        self.assertEqual(details["sizes"], [2, 2])
        self.assertTrue(details["product_verified"])
        self.assertTrue(details["closed"])
        self.assertEqual(details["selected_coefficients"], 5)
        self.assertEqual(len(details["reconstruction"]), 4)
        self.assertEqual(len(cert["quotients"]), 2)
        self.assertGreater(budget.work, 0)

    def test_checker_rejects_modified_child_and_unselected_coupling(self):
        raw = independent_hidden_example()
        cert, _, _ = self.checked(raw)
        altered = deepcopy(cert)
        altered["quotients"][0]["reduced"][0][0]["coef"] = "953"
        with self.assertRaises(ValueError):
            product_verify.verify(raw, altered)
        changed = deepcopy(raw)
        changed["vector_field"][0].append({"coef": "6", "exp": [4, 0, 1, 0]})
        with self.assertRaises(ValueError):
            product_verify.verify(changed, cert)

    def test_zero_field_and_empty_jacobian(self):
        cert, details, _ = self.checked(wire([{}, {}], 2))
        self.assertEqual(cert["jacobian_terms"], [])
        self.assertEqual(details["sizes"], [1, 1])
        self.assertTrue(details["product_verified"])

    def test_coupled_field_certifies_no_metric_orthogonal_split(self):
        raw = wire([{(2, 0): Q(1), (0, 1): Q(1)},
                    {(0, 2): Q(1), (1, 0): Q(1)}], 2)
        cert, details, _ = self.checked(raw)
        self.assertEqual(cert["quotients"], [])
        self.assertTrue(details["metric_orthogonally_irreducible_over_Q"])
        self.assertFalse(details["product_verified"])

    def test_bad_selected_origin_rejected(self):
        raw = independent_hidden_example()
        cert, _, _ = self.checked(raw)
        cert["jacobian_terms"][-1] = [4, 0, 0, 0]
        with self.assertRaises(ValueError):
            product_verify.verify(raw, cert)

    def test_product_budget_includes_every_child(self):
        raw = independent_hidden_example()
        cert, details, _ = self.checked(raw)
        self.assertGreater(details["verify_work"], details["check_operations"])
        with self.assertRaises(ValueError):
            product_verify.verify(raw, cert, max_work=details["verify_work"] - 1)
        with self.assertRaises(ValueError):
            product_verify.verify(raw, cert, max_bits=8)

    def test_trivial_open_certificate_is_not_a_terminal_answer(self):
        raw = wire([{}, {}], 2)
        identity = [["1", "0"], ["0", "1"]]
        cert = {"jacobian_terms": [], "decomposition": {"basis": identity,
                "inverse": identity, "sizes": [2], "reduced": [],
                "leaf_dispositions": [{"kind": "open"}]}, "quotients": []}
        with self.assertRaises(ValueError):
            product_verify.verify(raw, cert)


if __name__ == "__main__":
    unittest.main()
