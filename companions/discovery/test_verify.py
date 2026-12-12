"""Verify exact identities, boundary cases and rejected candidate certificates."""

import copy
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import verify as checker


def envelope(problem, cert):
    return {"problem_sha256": checker.problem_digest(problem), "certificate": cert}


def observable(rows, rhs, target, operators=None, word=None):
    return {"kind": "observable", "dimension": len(target), "rows": rows, "rhs": rhs,
            "target": target, "operators": operators or [], "word": word or []}


class DotTests(unittest.TestCase):
    def test_exact_integer_and_mixed_accumulation(self):
        for a, b in [
                ([], []),
                ([0, -7, 9], [3, 5, 6]),
                ([2, "1/3", -5, 0], [3, "7/4", 2, "2/5"]),
                (["1/7", 8, "2/7"], [2, -1, -1])]:
            left, right = list(map(Fraction, a)), list(map(Fraction, b))
            expected = sum((x * y for x, y in zip(left, right, strict=True)), Fraction())
            actual = checker.dot(left, right)
            self.assertIs(type(actual), Fraction)
            self.assertEqual(actual, expected)
        with self.assertRaises(ValueError):
            checker.dot([Fraction(0)], [])

    def test_cancellation_cannot_hide_oversize_product_or_partial_sum(self):
        with patch.object(checker, "MAX_BITS", 3):
            for a, b in [([-7, 4], [1, 2]), ([7, 1, -1], [1, 1, 1])]:
                with self.assertRaises(checker.VerificationCapacity):
                    checker.dot(map(Fraction, a), map(Fraction, b))

    def test_meter_counts_zero_terms_and_partial_failures(self):
        from strategy.common import Budget, BudgetStop

        left, right = list(map(Fraction, [3, 0, "1/2"])), list(map(Fraction, [2, 5, -1]))
        for cap in range(7):
            meter = Budget(cap)
            if cap < 6:
                with self.assertRaises(BudgetStop):
                    checker.dot(left, right, meter)
            else:
                self.assertEqual(checker.dot(left, right, meter), Fraction(11, 2))
            self.assertEqual(meter.work, cap)
            self.assertEqual(meter.counts["mul"], (cap + 1) // 2)
            self.assertEqual(meter.counts["add"], cap // 2)
            self.assertEqual(meter.peak_bits, 0 if not cap else 4 if cap == 6 else 3)


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.problem = observable([["1", "0"], ["0", "2"]], ["3", "10"], ["1", "0"],
                                  [[["0", "1"], ["0", "0"]], [["0", "0"], ["1", "0"]]],
                                  [0, 1])
        self.cert = {"kind": "forced", "point": ["3", "5"], "lambda": ["1", "0"],
                     "value": "3"}

    def test_forced_keeps_word_order(self):
        self.assertEqual(checker.verify(self.problem, envelope(self.problem, self.cert))["kind"],
                         "forced")
        reverse = {**self.problem, "word": [1, 0]}
        with self.assertRaisesRegex(checker.VerificationError, "effective target"):
            checker.verify(reverse, envelope(reverse, self.cert))

    def test_original_target_digest_binds_even_redundant_change(self):
        modified = {**self.problem, "rhs": ["3", "12"]}
        with self.assertRaisesRegex(checker.VerificationError, "different original problem"):
            checker.verify(modified, envelope(self.problem, self.cert))

    def test_verifier_rejects_weakened_or_incorrect_conclusion(self):
        for field, altered in [("value", "0"), ("lambda", ["0", "0"]), ("point", ["3", "0"]),
                               ("kind", "unresolved")]:
            with self.subTest(field=field):
                with self.assertRaises(checker.VerificationError):
                    checker.verify(self.problem, envelope(self.problem, {**self.cert, field: altered}))

    def test_ambiguity_depends_on_actual_target(self):
        problem = observable([["2", "-1"]], ["5"], ["0", "1"])
        cert = {"kind": "ambiguous", "point": ["3", "1"], "direction": ["1", "2"]}
        self.assertEqual(checker.verify(problem, envelope(problem, cert))["kind"], "ambiguous")
        fixed = {**problem, "target": ["2", "-1"]}
        with self.assertRaisesRegex(checker.VerificationError, "fixed"):
            checker.verify(fixed, envelope(fixed, cert))
        with self.assertRaisesRegex(checker.VerificationError, "changes an observation"):
            checker.verify(problem, envelope(problem, {**cert, "direction": ["1", "1"]}))

    def test_inconsistent_needs_a_left_vector_with_nonzero_contradiction(self):
        problem = observable([["1"], ["2"]], ["0", "1"], ["1"])
        cert = {"kind": "inconsistent", "left": ["2", "-1"]}
        self.assertEqual(checker.verify(problem, envelope(problem, cert))["kind"], "inconsistent")
        with self.assertRaisesRegex(checker.VerificationError, "annihilate"):
            checker.verify(problem, envelope(problem, {**cert, "left": ["1", "0"]}))
        feasible = {**problem, "rhs": ["0", "0"]}
        with self.assertRaisesRegex(checker.VerificationError, "contradict"):
            checker.verify(feasible, envelope(feasible, cert))

    def test_empty_observations(self):
        problem = observable([], [], ["0"])
        cert = {"kind": "forced", "point": ["2/3"], "lambda": [], "value": "0"}
        self.assertEqual(checker.verify(problem, envelope(problem, cert))["kind"], "forced")
        problem = observable([], [], ["1"])
        cert = {"kind": "ambiguous", "point": ["2/3"], "direction": ["-1/4"]}
        self.assertEqual(checker.verify(problem, envelope(problem, cert))["kind"], "ambiguous")

    def test_capacity_is_distinct_from_a_mathematical_rejection(self):
        problem = observable([["257"]], ["1"], ["1"])
        cert = {"kind": "forced", "point": ["1/257"], "lambda": ["1/257"], "value": "1/257"}
        cert_package = envelope(problem, cert)
        self.assertEqual(checker.verify(problem, cert_package)["kind"], "forced")
        with patch.object(checker, "MAX_BITS", 8):
            with self.assertRaises(checker.VerificationCapacity):
                checker.verify(problem, cert_package)

    def test_exact_input_domain(self):
        for value in (True, 1, "1.0", "0/1", "2/2", "0/2", "-0", "1/-2", "١"):
            with self.subTest(value=value):
                modified = {**self.problem, "rhs": [value, "10"]}
                with self.assertRaises(checker.VerificationError):
                    checker.verify(modified, envelope(modified, self.cert))
        modified = {**self.problem, "word": [True]}
        with self.assertRaisesRegex(checker.VerificationError, "word index"):
            checker.verify(modified, envelope(modified, self.cert))


class QuotientTests(unittest.TestCase):
    def setUp(self):
        self.problem = {"kind": "quotient", "dimension": 3,
                        "operators": [[["0", "1", "1"], ["0", "2", "2"], ["0", "0", "0"]],
                                      [["3", "0", "0"], ["0", "0", "0"], ["0", "1", "1"]]],
                        "outputs": [["1", "0", "0"], ["2", "0", "0"]]}
        self.cert = {"kind": "quotient", "basis": [["1", "0", "0"], ["0", "1", "1"]],
                     "actions": [[["0", "1"], ["0", "2"]], [["3", "0"], ["0", "1"]]],
                     "output_map": [["1", "0"], ["2", "0"]],
                     "origins": [["output", 0], ["step", 0, 0]]}

    def test_certified_minimal_quotient(self):
        self.assertEqual(checker.verify(self.problem, envelope(self.problem, self.cert))["kind"],
                         "quotient")

    def test_closed_independent_span_alone_cannot_prove_minimality(self):
        problem = {"kind": "quotient", "dimension": 2, "operators": [],
                   "outputs": [["1", "0"]]}
        cert = {"kind": "quotient", "basis": [["1", "0"], ["0", "1"]],
                "actions": [], "output_map": [["1", "0"]],
                "origins": [["output", 0], ["output", 0]]}
        with self.assertRaisesRegex(checker.VerificationError, "origin"):
            checker.verify(problem, envelope(problem, cert))

    def test_bad_actions_origins_lifts_and_dependency(self):
        mutations = [("actions", (0, 0, 1), "0", "intertwining"),
                     ("origins", (1, 1), 1, "parent"),
                     ("origins", (1, 2), 1, "origin"),
                     ("output_map", (1, 0), "0", "original output"),
                     ("basis", (1,), ["2", "0", "0"], "dependent")]
        for field, path, value, reason in mutations:
            with self.subTest(field=field, path=path):
                bad = copy.deepcopy(self.cert)
                item = bad[field]
                for position in path[:-1]:
                    item = item[position]
                item[path[-1]] = value
                with self.assertRaisesRegex(checker.VerificationError, reason):
                    checker.verify(self.problem, envelope(self.problem, bad))

    def test_zero_dimensional_quotient(self):
        problem = {**self.problem, "outputs": [["0", "0", "0"]]}
        cert = {"kind": "quotient", "basis": [], "origins": [], "actions": [[], []],
                "output_map": [[]]}
        self.assertEqual(checker.verify(problem, envelope(problem, cert))["kind"], "quotient")
        with self.assertRaisesRegex(checker.VerificationError, "original output"):
            checker.verify(self.problem, envelope(self.problem, {**cert, "output_map": [[], []]}))


class WireTests(unittest.TestCase):
    def test_duplicate_keys_float_and_bounded_reads(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "wire"
            for body in (b'{"a":1,"a":2}', b'{"a":1.0}', b'{"a":NaN}', b'\xff', b'{'):
                with self.subTest(body=body):
                    path.write_bytes(body)
                    with self.assertRaises(checker.VerificationError):
                        checker.read_json(path, 64)
            path.write_bytes(b' ' * 65)
            with self.assertRaises(checker.VerificationCapacity):
                checker.read_json(path, 64)
            path.write_text(json.dumps({"a": 0}), encoding="utf-8")
            self.assertEqual(checker.read_json(path, 64), {"a": 0})


if __name__ == "__main__":
    unittest.main()
