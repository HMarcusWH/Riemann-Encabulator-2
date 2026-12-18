"""Finite core calls through the same JSON bridge as the MCP worker."""
import json
import os
import subprocess
import unittest

from encabulator_mcp import core_ops as core, registry


def example(name):
    args = registry.model(name).model_validate(core.EXAMPLES[name]).model_dump()
    return registry.TOOLS[name](**args)


class CoreSchemas(unittest.TestCase):
    def test_examples_and_bounds(self):
        for name, args in core.EXAMPLES.items():
            with self.subTest(name=name):
                registry.model(name).model_validate(args)
                self.assertEqual(core.OPTIONAL[name], "native")
        for name, args in (
            ("core_linear", {"matrix": [[True]]}),
            ("core_linear", {"matrix": [[2**53]]}),
            ("core_linear", {"matrix": [[1] * 25]}),
            ("core_moment_jet", {"coefficients": [1], "moment_order": 25}),
            ("core_integral", {"weight": {"knots": [0, 1], "cells": [[1]], "extra": 0}}),
            ("core_cookbook", {"recipe": "../README.md"}),
            ("core_cookbook", {"source": "fn main() {}"}),
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                registry.model(name).model_validate({**core.EXAMPLES[name], **args})


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires built native engine")
class FiniteCore(unittest.TestCase):
    def test_native_request_budget(self):
        body = json.dumps(["core_ops", "linear", {"matrix": [[1]]}]).encode()
        limit = 256 * 1024
        for size in (limit, limit + 1):
            output = subprocess.check_output(
                [os.environ["ENCABULATOR_NATIVE"]], input=body.ljust(size), timeout=18,
            )
            reply = json.loads(output)
            if size == limit:
                self.assertEqual(reply["ok"]["rank"], 1)
            else:
                self.assertEqual(reply, {"error": "Request exceeds 256 KiB"})

    def test_every_example(self):
        for name in core.EXAMPLES:
            with self.subTest(name=name):
                result = example(name)
                self.assertIsInstance(result, dict)
                self.assertTrue(result.get("verified", True))

    def test_compiled_cookbook(self):
        recipes = core.core_cookbook()["recipes"]
        self.assertEqual(len(recipes), 65)
        self.assertEqual(len({entry["recipe"] for entry in recipes}), len(recipes))
        for entry in recipes:
            with self.subTest(recipe=entry["recipe"]):
                result = core.core_cookbook(entry["recipe"])
                self.assertTrue(result["verified"])
                self.assertEqual(result["stdout"], result["expected"])
                self.assertIn("fn main()", result["source"])
        self.assertEqual(example("core_cookbook")["stdout"], "5/6\n")
        for invalid in ("unknown-recipe", "../README.md"):
            with self.assertRaises(ValueError):
                core.core_cookbook(invalid)

    def test_linear_certificates(self):
        matrix = [[0, 1, 1], [0, 2, 2]]
        answer = core.core_linear(matrix, [3, 6])
        self.assertEqual(answer["rank"], 1)
        self.assertEqual(answer["kernel"], [["1", "0"], ["0", "-1"], ["0", "1"]])
        self.assertTrue(core.core_rank_check(matrix, **answer["certificate"])["verified"])
        forged = dict(answer["certificate"], coefficients=["0", "2"])
        self.assertFalse(core.core_rank_check(matrix, **forged)["verified"])
        for rhs, kind in (([3, 6], "solution"), ([3, 7], "obstruction")):
            witness = core.core_linear(matrix, rhs)[kind]
            self.assertTrue(core.core_witness_check(matrix, kind, witness, rhs)["verified"])
            self.assertFalse(core.core_witness_check(matrix, kind, [0] * len(witness), rhs)["verified"])
        for m, r in (([[0, 0]], 0), ([[1, 2], [2, 5]], 2)):
            result = core.core_linear(m)
            self.assertEqual(result["rank"], r)
            self.assertTrue(core.core_rank_check(m, **result["certificate"])["verified"])

    def test_schur_branches(self):
        matrix = [[2, 0], [0, 0]]
        for k, case, energy in ((0, "regular", "-8"), (2, "resonant", "-16")):
            w = core.core_schur(matrix, [4, k], 0)
            self.assertEqual((w["case"], w["energy"]), (case, energy))
            full = [[2, 0, 4], [0, 0, k], [4, k, 0]]
            self.assertTrue(core.core_witness_check(full, "negative", w["witness"])["verified"])
            self.assertFalse(core.core_witness_check(full, "negative", [1, 0, 0])["verified"])
        self.assertNotIn("witness", core.core_schur(matrix, [4, 0], 8))

    def test_signed_forms_and_trees(self):
        self.assertEqual(example("core_gram")["energy"], "-16")
        self.assertFalse(core.core_gram([1], [2])["strict_negative"])
        gram = example("core_weighted_gram")
        self.assertEqual((gram["ordered_minors"], gram["energy"]), ("-2", "3/4"))
        self.assertEqual(example("core_tree")["indices"], [0])
        path = core.core_tree(**core.EXAMPLES["core_tree"], delay=1)
        self.assertEqual((path["kind"], path["indices"], path["value"]), ("high_path", [0, 2], "3"))

    def test_polynomials_and_jets(self):
        self.assertEqual(example("core_hermite")["coefficients"], ["1", "2", "3"])
        self.assertEqual(example("core_laplace")["determinant"], "1/16")
        self.assertEqual(core.core_laplace([1], [2], "derivative")["gram"][1][0], "-1/4")
        self.assertEqual(example("core_moments")["projected_moments"], ["0", "0", "0", "-6"])
        self.assertEqual(example("core_moment_jet"), {"order": 9, "ordinary": "1152", "taylor": "1/315"})
        self.assertEqual(example("core_integral")["integral"], "1/6")
        mesh = {"knots": [0, "1/2", 1], "cells": [[1], [2]]}
        signed = {"knots": [0, 1], "cells": [[-1]]}
        left = core.EXAMPLES["core_integral"]["left"]
        self.assertEqual(core.core_integral(left, mesh, signed)["integral"], "-7/8")
        self.assertEqual(example("core_kernel_energy")["energy"], "-12")
        changed = dict(core.EXAMPLES["core_kernel_energy"], kernel=[[-1, 5], [5, 0]])
        self.assertFalse(core.core_kernel_energy(**changed)["verified"])
        self.assertEqual(core.core_kernel_energy(**dict(changed, delta=1))["error_budget"], "4")

    def test_series_and_polynomials(self):
        coefficients = example("core_polynomial")["coefficients"]
        self.assertEqual(coefficients, ["1", "-2", "3"])
        self.assertEqual(core.core_polynomial("evaluate", coefficients, point=2, order=2),
                         {"degree": 2, "value": "9", "derivative": "6"})
        self.assertEqual(core.core_polynomial("differentiate", coefficients)["coefficients"], ["-2", "6"])
        self.assertEqual(core.core_polynomial("add", [1], [-1]), {"degree": None, "coefficients": ["0"]})
        self.assertEqual(core.core_polynomial("multiply", [1, 1], [1, -1])["coefficients"], ["1", "0", "-1"])
        self.assertEqual(example("core_laguerre")["scaled_norm_squared"], "1/8")
        self.assertEqual(example("core_laurent")["known_below"], 0)
        series = {"lower": 0, "coefficients": [1, -1], "exact": True}
        self.assertEqual(core.core_laurent("invert", series, 4)["coefficients"], ["1"] * 4)
        self.assertEqual(core.core_laurent("add", series, 2, series)["coefficients"], ["2", "-2"])
        self.assertTrue(core.core_laurent("subtract", series, 2, series)["exact"])

    def test_sparse_keys_and_measures(self):
        self.assertEqual(example("core_sparse_frequency"), {"duplicate": [0, 2], "product": [[3, 1]]})
        self.assertEqual(core.core_sparse_frequency([[], [[3, -1]], [[3, 1]]]),
                         {"duplicate": None, "product": []})
        for keys in ([[[4, 1]]], [[[3, 1], [2, -1]]], [[[2, 0]]]):
            with self.assertRaises(ValueError):
                core.core_sparse_frequency(keys)
        self.assertEqual(example("core_atoms")["atoms"], [["1", "3"], ["2", "-4"]])
        self.assertEqual(example("core_pick")["gram"][0][1], "4/3")
        self.assertEqual(example("core_jensen")["budget"], "20")
        self.assertEqual(core.core_jensen([1, 1], [-2, 1], 2, "negative_part")["first_moment"], "2")

    def test_laurent_output_is_reusable_without_losing_precision(self):
        def run(**args):
            params = registry.model("core_laurent").model_validate(args, strict=True)
            return core.core_laurent(**params.model_dump())

        one_minus_x = {"lower": 0, "coefficients": [1, -1], "exact": True}
        inverse = run(operation="invert", left=one_minus_x, cutoff=4)
        product = run(operation="multiply", left=inverse, right=one_minus_x, cutoff=4)
        self.assertEqual(product, {"coefficients": ["1", "0", "0", "0"], "lower": 0,
                                   "known_below": 4, "exact": False})
        with self.assertRaises(ValueError):
            run(operation="multiply", left=inverse, right=one_minus_x, cutoff=5)
        zero = run(operation="subtract", left=one_minus_x, right=one_minus_x, cutoff=2)
        self.assertIsNone(zero["known_below"])
        self.assertTrue(run(operation="add", left=zero, right=one_minus_x, cutoff=2)["exact"])
        for forged in (dict(inverse, known_below=5), dict(inverse, known_below=None),
                       dict(inverse, exact=True), dict(zero, known_below=2)):
            with self.subTest(forged=forged), self.assertRaisesRegex(ValueError, "known_below"):
                run(operation="add", left=forged, right=one_minus_x, cutoff=2)

    def test_frequency_product_preserves_cancellations_and_duplicate_order(self):
        # Empty and unequal length keys, odd-sized partitions and cancellation
        # across the two halves of the product.
        keys = [[], [[2, 1]], [[3, 5]], [[2, 1]], [], [[2, -2], [3, -5]], [[65521, 1]]]
        self.assertEqual(core.core_sparse_frequency(keys),
                         {"product": [[65521, 1]], "duplicate": [1, 3]})
        self.assertEqual(core.core_sparse_frequency([[]] * 64),
                         {"product": [], "duplicate": [0, 1]})
        primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53,
                  59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131]
        dense = [[p, 1_000_000] for p in primes]
        self.assertEqual(core.core_sparse_frequency([dense] * 64),
                         {"product": [[p, 64_000_000] for p in primes], "duplicate": [0, 1]})

    def test_arithmetic(self):
        inverse = example("core_dirichlet")["inverse"]
        terms = example("core_hyperbola")
        self.assertEqual(inverse, list(map(str, terms["mu"])))
        self.assertEqual((terms["u"], terms["e"], terms["t"]), ("0", "2", "4"))
        convolution = core.core_dirichlet([1, 2, 0, -1], [1] * 4, [1, -1, 2, "1/2"])
        self.assertEqual(convolution, {"convolution": ["1", "3", "1", "2"], "weighted_sum": "1"})

    def test_metrics_and_pencils(self):
        inertia = example("core_inertia")
        self.assertEqual((inertia["positive"], inertia["negative"], inertia["zero"]), (1, 1, 0))
        self.assertEqual(inertia["block_diagonal"], [["0", "1"], ["1", "0"]])
        self.assertEqual(example("core_characteristic")["coefficients"], ["-2", "-5", "1"])
        self.assertEqual(core.core_characteristic([[-6]], [-3, 0], [[2]])["coefficients"], ["-6", "-2"])
        identity = [[1, 0], [0, 1]]
        tied = core.core_eigenvalue(identity, identity, 2, 0, 2)
        self.assertEqual((tied["lower"], tied["upper"], tied["tie"]), ("1", "1", [1, 2]))
        self.assertEqual(example("core_eigenvalue")["lower"], "-3")
        self.assertEqual(example("core_shift")["leakage_squared"], "0")
        leakage = core.core_shift(identity, [[1], [0]], [[1, 0]], 0, 0)
        self.assertFalse(leakage["verified"])
        self.assertEqual(leakage["leakage_squared"], "1")
        self.assertEqual(example("core_residual")["step"], "1/4")
        self.assertFalse(core.core_residual(**core.EXAMPLES["core_residual"], step=1)["verified"])
        stationary = core.core_residual([[2], [0]], [[1]], identity, [0, 3])
        self.assertTrue(stationary["stationary"])
        self.assertEqual(stationary["residual"], ["0", "3"])

    def test_reject_invalid_native_requests(self):
        for name, change in (
            ("core_linear", {"matrix": [[1], [1, 2]]}),
            ("core_linear", {"matrix": [["2/4"]]}),
            ("core_linear", {"matrix": [["9" * 40]]}),
            ("core_linear", {"matrix": [[1] * 25]}),
            ("core_polynomial", {"values": [0, 0, 1]}),
            ("core_laguerre", {"delta": 0}),
            ("core_laurent", {"cutoff": 1}),
            ("core_pick", {"samples": [2]}),
            ("core_atoms", {"masses": [1]}),
            ("core_jensen", {"samples": [-1, 1]}),
            ("core_schur", {"matrix": [[2, 0], [1, 2]]}),
            ("core_tree", {"nodes": [[0, 1, 1], [1]]}),
            ("core_tree", {"nodes": [[0, "1", 2], [1], [1]]}),
            ("core_laplace", {"nodes": [1, 2], "multiplicities": [16, 16]}),
            ("core_hermite", {"nodes": [0, 0]}),
            ("core_moments", {"coefficients": [0, 1, 2, 3]}),
            ("core_moments", {"count": 0}),
            ("core_kernel_energy", {"kernel": None}),
            ("core_moment_jet", {"coefficients": [1, 2, 3]}),
            ("core_dirichlet", {"left": [0]}),
            ("core_eigenvalue", {"metric": [[0]]}),
            ("core_eigenvalue", {"lower": 0, "upper": 2}),
            ("core_characteristic", {"points": [0, 0, 1]}),
        ):
            with self.subTest(name=name, change=change), self.assertRaises(ValueError):
                registry.TOOLS[name](**{**core.EXAMPLES[name], **change})
