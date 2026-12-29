"""Cross-check profile results independently of the Rust constructors."""

from fractions import Fraction
from itertools import product
from math import gcd
import os
import unittest
from unittest.mock import patch

from encabulator_mcp import profiles as p, registry


def call(name, **overrides):
    args = {**p.EXAMPLES[name], **overrides}
    params = registry.model(name).model_validate(args, strict=True)
    return registry.TOOLS[name](**params.model_dump())


def matrix_product(a, b):
    return [[sum(int(x) * int(y) for x, y in zip(row, col, strict=True))
             for col in zip(*b, strict=True)] for row in a]


class ProfileSchemas(unittest.TestCase):
    def test_returned_vectors_must_satisfy_original_rows(self):
        solved = {"verified": True, "solve": {"status": "solved", "solution": ["2"]}}
        for modulus in (None, 6):
            with patch.object(p, "native", return_value=solved), self.assertRaisesRegex(
                ValueError, "original equations"
            ):
                p.lattice_smith([[2]], [2], modulus)
        # A primitive projection alone does not establish membership in the kernel.
        with patch.object(p, "native", return_value={"primitive": ["1", "0"]}), self.assertRaisesRegex(
            ValueError, "original equations"
        ):
            p.lattice_module([[1, 1]], 6, [0])

    def test_examples(self):
        names = {name for name, tool in registry.TOOLS.items() if tool.__module__ == p.__name__}
        self.assertEqual(names, set(p.EXAMPLES))
        for name, args in p.EXAMPLES.items():
            with self.subTest(name=name):
                self.assertEqual(p.OPTIONAL[name], "native")
                model = registry.model(name)
                model.model_validate(args, strict=True)
                self.assertFalse(model.model_json_schema()["additionalProperties"])

    def test_reject_inexact_and_excess_input(self):
        for name, changes in [
            ("complex_arithmetic", {"left": [1.5, 0]}),
            ("arbitrary_arithmetic", {"right": 2**53}),
            ("arbitrary_ratio", {"samples": [1, True]}),
            ("arbitrary_arithmetic", {"left": "1/0"}),
            ("finite_sphere", {"dimension": 129}),
            ("lattice_smith", {"matrix": [[1] * 13]}),
            ("multivariate_polynomial", {"point": [0] * 5}),
            ("validated_interval", {"steps": 0}),
        ]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                registry.model(name).model_validate({**p.EXAMPLES[name], **changes}, strict=True)


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "set ENCABULATOR_NATIVE for native tests")
class ProfileResults(unittest.TestCase):
    def test_laplace_basis_scaling(self):
        nodes = [{"frequency": [1, 1], "multiplicity": 3}]
        ordinary = p.complex_laplace(nodes)
        normalized = p.complex_laplace(nodes, "factorial")
        # Third basis function scales by 1/2, in both the row and the column.
        self.assertEqual(ordinary["gram"][2][2], ["3/4", "0"])
        self.assertEqual(normalized["gram"][2][2], ["3/16", "0"])
        self.assertEqual(ordinary["determinant"], "1/128")
        self.assertEqual(normalized["determinant"], "1/512")

    def test_spectral_forms_and_poles(self):
        laplace = call("complex_laplace")
        self.assertTrue(laplace["verified"])
        self.assertEqual(laplace["determinant"], "1/16")
        pick = call("complex_pick")
        self.assertEqual(pick["gram"], [[["-1", "0"]]])
        self.assertEqual(pick["negative"], 1)
        poles = call("complex_poles")
        self.assertEqual(poles["coefficients"], [["1", "0"], ["-1", "0"]] * 2)
        term = p.EXAMPLES["complex_poles"]["terms"][0]
        canceled = p.complex_poles([term, {**term, "coefficient": [-1, 0]}], [0, 0])
        self.assertEqual(canceled["grouped"], [])

    def test_extra_validated_profiles(self):
        self.assertEqual(call("validated_rectangle")["enclosure"], [["2", "2"], ["0", "0"]])
        self.assertEqual(p.validated_rectangle("sqrt", [[-1, -1], [0, 0]])["status"], "inconclusive")
        integral = call("validated_integral")
        self.assertEqual(integral["mass"], "1")
        lower, upper = [Fraction(x) + Fraction(y) for x, y in zip(integral["window"], integral["right_tail"])]
        self.assertLessEqual(lower, 1)
        self.assertGreaterEqual(upper, 1)
        dyn = call("validated_dynamics")
        self.assertEqual(dyn["lipschitz"], "1/2")
        self.assertTrue(dyn["invariant"] and dyn["trajectory_verified"])
        self.assertFalse(call("validated_dynamics", trajectory=[[[0, 0]]])["trajectory_verified"])

    def test_box_inclusion_and_trajectory_are_distinct(self):
        identity = [{"coefficient": 1, "exponents": [1]}]
        result = p.validated_dynamics([identity], [[0, 1]])
        self.assertTrue(result["invariant"])
        self.assertIsNone(result["lipschitz"])
        # x - x² maps [0,1] into [0,1/4], but interval evaluation loses dependence.
        poly = identity + [{"coefficient": -1, "exponents": [2]}]
        wide = p.validated_dynamics([poly], [[0, 1]], [[[-1, 1]]])
        self.assertEqual(wide["image"], [["-1", "1"]])
        self.assertFalse(wide["invariant"])
        self.assertIsNone(wide["lipschitz"])
        self.assertTrue(wide["trajectory_verified"])

    def test_sparse_operations_and_multiplicity(self):
        poly = p.multivariate_polynomial([1], [[1, 0]], [3, 5], operation="multiply",
            right=[{"exponents": [1, 0], "coefficient": 1}], substitution=[[1, 1], [0, 1]])
        self.assertEqual(poly["coefficients"], ["1", "2", "1"])
        self.assertEqual(poly["value"], "64")
        self.assertEqual([x["value"] for x in poly["partials"]], ["16", "16"])
        self.assertEqual(call("multivariate_roots")["quotient"], ["1"])
        self.assertFalse(call("multivariate_roots", roots=[2])["verified"])
        self.assertEqual(call("multivariate_weight"), {"weight": "18", "modulus": "27"})

    def test_large_numbers_and_ratio(self):
        self.assertEqual(call("arbitrary_arithmetic")["value"], f"{2**100}/3")
        wide = "9" * 500
        self.assertEqual(p.arbitrary_arithmetic("multiply", wide, wide)["value"], str(int(wide)**2))
        self.assertEqual(p.arbitrary_arithmetic("gcd", 84, 36)["value"], "12")
        division = p.arbitrary_arithmetic("div_rem", -7, 3)
        self.assertEqual((division["quotient"], division["remainder"]), ("-3", "2"))
        self.assertEqual(p.arbitrary_arithmetic("compare", "-1/4", 0)["value"], -1)
        law = call("arbitrary_ratio")
        self.assertEqual((law["status"], law["next"]), ("candidate", "720"))
        self.assertEqual(law["numerator"], ["1", "1"])
        self.assertEqual(call("arbitrary_ratio", samples=[0, 1])["status"], "no_match")

    def test_ratio_search_scope(self):
        self.assertEqual(p.arbitrary_ratio([2, 1])["next"], "1/2")
        self.assertEqual(p.arbitrary_ratio([1, 0, 0])["next"], "0")
        # The three ratios equal 1/(3-n), whose normalized denominator
        # has a negative linear coefficient and falls outside this search.
        self.assertEqual(p.arbitrary_ratio([6, 2, 1, 1])["status"], "no_match")

    def test_finite_profiles(self):
        self.assertEqual(call("finite_threshold")["determinant"], 1)
        self.assertEqual(p.finite_threshold([1], [1])["determinant"], 0)
        self.assertEqual(p.finite_threshold([], [])["determinant"], 1)
        self.assertEqual(call("finite_mobius")["cells"], [0, 0, 0, 1, -1, 1, 1, 1])
        sphere = call("finite_sphere")
        self.assertEqual((sphere["cardinality"], sphere["squared_norm"]), ("3", 1))
        self.assertTrue(sphere["verified"])
        digits = {tuple(call("finite_sphere", rank=i)["digits"]) for i in range(3)}
        self.assertEqual(digits, {d for d in product(range(2), repeat=3) if sum(d) == 1})

    def test_gaussian_pairs(self):
        self.assertEqual(call("complex_arithmetic")["value"], ["0", "1"])
        self.assertEqual(p.complex_arithmetic("norm_squared", ["1/2", "1/3"])["value"], "13/36")
        self.assertEqual(p.complex_arithmetic("conjugate", [0, "-1/3"])["value"], ["0", "1/3"])
        self.assertTrue(call("complex_gram")["verified"])
        result = p.complex_gram([[[1, 0], [0, 1]]])
        self.assertEqual(result["adjoint"], [[["1", "0"]], [["0", "-1"]]])
        self.assertEqual(result["gram"], [[["1", "0"], ["0", "1"]], [["0", "-1"], ["1", "0"]]])
        self.assertEqual(result["gram_realification"][0], ["1", "0", "0", "-1"])

    def test_sparse_and_residue(self):
        poly = call("multivariate_polynomial")
        self.assertEqual(poly["value"], "29")
        self.assertEqual([x["value"] for x in poly["partials"]], ["8", "2"])
        for n in range(1, 5):
            answer = p.multivariate_polynomial(["1/2"], [[1]*n], [2]*n)
            self.assertEqual(answer["value"], str(2**(n-1)))
            self.assertEqual(len(answer["partials"]), n)
        self.assertIsNone(p.multivariate_polynomial([], [], [1])["degree"])
        self.assertEqual(call("multivariate_residue")["coefficients"], ["1", "5"])
        self.assertEqual(p.multivariate_residue("add", [2, 1], [4, 5], 6)["coefficients"], [])

    def test_exact_complex_linear_algebra(self):
        solved = call("complex_solve")
        self.assertTrue(solved["verified"])
        self.assertEqual(solved["solution"], [["1", "-1"]])
        rejected = p.complex_solve([[[1, 0]], [[0, 0]]], [[1, 0], [0, 1]])
        self.assertEqual(rejected["status"], "incompatible")
        self.assertEqual(rejected["witness"][0], ["0", "0"])
        self.assertNotEqual(rejected["witness"][1], ["0", "0"])
        inertia = call("complex_inertia")
        self.assertEqual([inertia[key] for key in ("positive", "negative", "zero")], [1, 1, 0])
        self.assertTrue(inertia["verified"])
        self.assertEqual(p.complex_inertia([[[0, 0]]])["zero"], 1)

    def test_complex_shared_factor(self):
        for singular in [False, True]:
            matrix = [[[0, 1], [1, 0]], [[0, 0], [0, int(not singular)]]]
            for count in [1, 16, 64]:
                targets = [[[j, 2 - j], [0, j % 2]] for j in range(count)]
                ans = call("complex_solve", matrix=matrix, rhs=None, rhs_batch=targets)
                self.assertTrue(ans["verified"])
                self.assertEqual(len(ans["results"]), count)
                for j, result in enumerate(ans["results"]):
                    self.assertTrue(result["verified"])
                    if singular and j % 2:
                        self.assertEqual(result["status"], "incompatible")
                        self.assertEqual(result["witness"][0], ["0", "0"])
                        self.assertNotEqual(result["witness"][1], ["0", "0"])
                    else:
                        x, y = [complex(*map(int, v)) for v in result["solution"]]
                        self.assertEqual(1j * x + y, complex(*targets[j][0]))
                        self.assertEqual((not singular) * 1j * y, complex(*targets[j][1]))

    def test_interval_enclosures(self):
        lo, hi = map(Fraction, call("validated_interval")["enclosure"])
        self.assertLess(lo**2, 2)
        self.assertGreater(hi**2, 2)
        self.assertLess(hi - lo, Fraction(1, 1000))
        for op, x, y in [("ln", 1, 0), ("exp", 0, 1), ("sin", 0, 0), ("cos", 0, 1),
                         ("square", -3, 9), ("reciprocal", 2, Fraction(1, 2))]:
            lower, upper = map(Fraction, p.validated_interval(op, [x, x])["enclosure"])
            self.assertLessEqual(lower, y)
            self.assertGreaterEqual(upper, y)
        self.assertEqual(call("validated_system")["coordinates"], [["3/2", "2"]])
        self.assertEqual(call("validated_system", preconditioner=[[0]])["status"], "inconclusive")
        proof = call("validated_positive_definite")
        self.assertEqual(proof, {"status": "certified", "squared_error_bound": "1/8"})
        failed = call("validated_positive_definite", lower_triangle=[[2, 2], [-1, 1], [2, 2]])
        self.assertEqual(failed["status"], "inconclusive")

    def test_normal_forms_and_integral_systems(self):
        a = p.EXAMPLES["lattice_hermite"]["matrix"]
        h = call("lattice_hermite")
        self.assertTrue(h["verified"])
        hc = h["certificate"]
        self.assertEqual(matrix_product(hc["left"], a), [[2, 0], [0, 4]])
        self.assertEqual(matrix_product(hc["left_inverse"], hc["form"]), a)
        smith = p.lattice_smith(a, [2, 6])
        cert = smith["certificate"]
        diag = matrix_product(matrix_product(cert["left"], a), cert["right"])
        self.assertEqual(diag, [[2, 0], [0, 4]])
        self.assertEqual(smith["kernel_basis"], [[], []])
        self.assertEqual(smith["solve"]["solution"], ["1", "0"])
        self.assertTrue(smith["solve"]["verified"])
        basis = p.lattice_smith([[2, 4]])["kernel_basis"]
        self.assertEqual(matrix_product([[2, 4]], basis), [[0]])
        self.assertEqual(gcd(*[int(row[0]) for row in basis]), 1)
        for modulus in [None, 6]:
            obstruction = p.lattice_smith([[2]], [1], modulus)["solve"]
            self.assertEqual(obstruction["status"], "incompatible")
            self.assertTrue(obstruction["verified"])
            self.assertEqual(obstruction["divisor"], "2")

    def test_smith_solution_at_full_modulus(self):
        # The direct row product 2 * 2^127 exceeds even unsigned 128 bits.
        modulus = str(2**128 - 1)
        solved = p.lattice_smith([[2]], [1], modulus)["solve"]
        self.assertTrue(solved["verified"])
        self.assertEqual(solved["solution"], [str(2**127)])
        self.assertEqual(p.lattice_smith([[3]], [1], modulus)["solve"]["status"], "incompatible")

    def test_independent_lattice_replay(self):
        for name in ("lattice_smith", "lattice_hermite", "lattice_homology"):
            with self.subTest(name=name):
                original = call(name)
                certificate = original["certificate"]
                self.assertEqual(call(name, certificate=certificate), original)
                transform = certificate["incoming"] if name == "lattice_homology" else certificate
                entry = int(transform["left"][0][0])
                transform["left"][0][0] = str(entry + 1)
                self.assertEqual(call(name, certificate=certificate), {"verified": False})

    def test_modular_family_against_exhaustive_enumeration(self):
        result = call("lattice_smith")
        v = result["certificate"]["right"]
        choices = []
        for coordinate in result["solve"]["smith_coordinates"]:
            r, step, count = [int(coordinate[key]) for key in ("residue", "step", "count")]
            choices.append([r + step * k for k in range(count)])
        actual = set()
        for x, y in product(*choices):
            vector = matrix_product(v, [[x], [y]])
            actual.add(tuple(row[0] % 6 for row in vector))
        expected = {(x, y) for x, y in product(range(6), repeat=2) if (2*x + 4*y) % 6 == 2}
        self.assertEqual(actual, expected)
        self.assertIn(tuple(map(int, result["solve"]["solution"])), actual)

    def test_homology_and_module(self):
        h = call("lattice_homology")
        self.assertEqual((h["cycle_rank"], h["boundary_rank"], h["free_rank"]), (2, 1, 1))
        self.assertEqual(h["torsion"], ["6"])
        module = call("lattice_module")
        self.assertTrue(module["row_soundness"])
        self.assertEqual(module["indices"], ["6"])
        for column in module["columns"] + [module["primitive"]]:
            self.assertEqual(sum(map(int, column)) % 6, 0)
        self.assertEqual(gcd(6, int(module["primitive"][0])), 1)
        self.assertIsNone(p.lattice_module([[1]], 6, [0])["primitive"])

    def test_profile_rejections(self):
        for name, overrides in [
            ("arbitrary_arithmetic", {"bits": 8}),
            ("arbitrary_arithmetic", {"operation": "divide", "right": 0}),
            ("finite_threshold", {"x": [1, 2]}),
            ("finite_mobius", {"height": 9}),
            ("finite_sphere", {"rank": 3}),
            ("finite_sphere", {"modulus": 63}),
            ("complex_arithmetic", {"right": [0, 0]}),
            ("complex_gram", {"matrix": [[[1, 0]], [[0, 0], [1, 1]]]}),
            ("complex_inertia", {"matrix": [[[1, 1]]]}),
            ("complex_laplace", {"nodes": [{"frequency": [0, 1], "multiplicity": 1}]}),
            ("complex_poles", {"center": [0, 0]}),
            ("complex_pick", {"samples": [[0, 0]]}),
            ("validated_integral", {"rate": -1}),
            ("validated_dynamics", {"domain": [[1, 2], [1, 2]]}),
            ("validated_rectangle", {"right": None}),
            ("multivariate_weight", {"prime": 4}),
            ("multivariate_roots", {"multiplicity": 0}),
            ("complex_solve", {"rhs": [[0, 0], [1, 1]]}),
            ("complex_solve", {"rhs": None}),
            ("complex_solve", {"rhs_batch": [[[1, 0]]]}),
            ("complex_solve", {"rhs": None, "rhs_batch": []}),
            ("complex_solve", {"rhs": None, "rhs_batch": [[[1, 0]]] * 65}),
            ("complex_solve", {"rhs": None, "rhs_batch": [[[1, 0], [1, 1]]]}),
            ("multivariate_polynomial", {"exponents": [[0, 0], [0, 0], [1, 1]]}),
            ("multivariate_residue", {"left": [6]}),
            ("validated_interval", {"interval": [-1, 1]}),
            ("validated_system", {"weights": [0]}),
            ("validated_positive_definite", {"shift": 0}),
            ("lattice_hermite", {"matrix": [[1], [2, 3]]}),
            ("lattice_smith", {"rhs": None}),
            ("lattice_homology", {"incoming": [[1], [0], [0]]}),
            ("lattice_module", {"projection": [2]}),
        ]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                call(name, **overrides)
