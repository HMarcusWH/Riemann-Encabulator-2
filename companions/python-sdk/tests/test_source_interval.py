import hashlib
import unittest
from fractions import Fraction

from encabulator_proof import (
    SourceIntegralLimits,
    VerificationStatus,
    canonical_bytes,
    verify_polynomial_source_integral,
)


SOURCE = {
    "format": "riemann-encabulator/polynomial-source-v1",
    "coordinate": "normalized-cell-ascending-power",
    "knots": ["-1", "1", "4", "5"],
    "polynomials": [["1", "0", "3"], ["2", "-4"], ["-3"]],
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def replay(table=SOURCE, *, window=(0, Fraction(9, 2)), enclosure=(0, 2), **changes):
    source = canonical_bytes(table)
    args = {"source_sha256": digest(source), "window": window, "enclosure": enclosure}
    args.update(changes)
    return verify_polynomial_source_integral(source, **args)


class SourceIntegralTests(unittest.TestCase):
    def test_exact_clipped_integral_with_closed_bound(self):
        # The clipped first cell contributes 11/4, the middle cell zero,
        # and the last half cell -3/2.
        expected = Fraction(5, 4)
        result = replay(enclosure=(expected, expected))
        self.assertIs(result.status, VerificationStatus.ESTABLISHED)
        self.assertEqual(result.evidence.integral, expected)
        self.assertEqual(result.evidence.window, (0, Fraction(9, 2)))
        self.assertEqual(result.evidence.enclosure, (expected, expected))
        self.assertEqual(result.evidence.source_sha256, digest(canonical_bytes(SOURCE)))
        self.assertGreater(result.evidence.work, 0)
        self.assertEqual(replay(window=(4, 5), enclosure=(-4, -3)).evidence.integral, -3)
        self.assertEqual(replay(window=(1, 1), enclosure=(0, 0)).evidence.integral, 0)

    def test_forged_bytes_cannot_reuse_the_original_pin(self):
        pin = digest(canonical_bytes(SOURCE))
        altered = {**SOURCE, "polynomials": [["0"], [], []]}
        result = replay(altered, source_sha256=pin, enclosure=(0, 0))
        self.assertIs(result.status, VerificationStatus.REJECTED)
        self.assertEqual(result.phase, "source")
        self.assertIsNone(result.evidence)
        self.assertIs(replay(source_sha256=pin.upper()).status, VerificationStatus.INVALID_INPUT)

    def test_inward_enclosure_and_uncovered_windows_are_rejected(self):
        for enclosure in ((0, 1), (Fraction(3, 2), 2)):
            with self.subTest(enclosure=enclosure):
                result = replay(enclosure=enclosure)
                self.assertIs(result.status, VerificationStatus.REJECTED)
                self.assertEqual(result.phase, "integral")
                self.assertIsNone(result.evidence)
        for window in ((-2, 4), (0, 6), (0, Fraction(51, 10))):
            with self.subTest(window=window):
                result = replay(window=window, enclosure=(-99, 99))
                self.assertIs(result.status, VerificationStatus.REJECTED)
                self.assertEqual(result.phase, "goal")

    def test_pinned_malformed_and_unsupported_bytes_do_not_pass(self):
        for table in (
            {**SOURCE, "polynomials": [["0"]]},
            {**SOURCE, "knots": ["-1", "1", "1", "5"]},
            {**SOURCE, "polynomials": [["2/4"], [], []]},
            {**SOURCE, "polynomials": [[1], [], []]},
            {**SOURCE, "polynomials": [["1/0"], [], []]},
        ):
            with self.subTest(table=table):
                self.assertIs(replay(table).status, VerificationStatus.INVALID_INPUT)
        self.assertIs(
            replay({**SOURCE, "coordinate": "physical-x"}).status, VerificationStatus.UNSUPPORTED
        )
        noncanonical = canonical_bytes(SOURCE) + b"\n"
        result = verify_polynomial_source_integral(
            noncanonical, source_sha256=digest(noncanonical), window=(0, 1), enclosure=(-9, 9)
        )
        self.assertIs(result.status, VerificationStatus.INVALID_INPUT)

    def test_closed_interval_goal_rejects_reversal_and_floats(self):
        for keyword, supplied in (
            ("window", (2, 1)),
            ("window", (0.5, 1)),
            ("enclosure", (0, float("inf"))),
            ("enclosure", (True, 1)),
        ):
            with self.subTest(keyword=keyword, supplied=supplied):
                result = replay(**{keyword: supplied})
                self.assertIs(result.status, VerificationStatus.INVALID_INPUT)
                self.assertEqual(result.phase, "goal")

    def test_source_and_integral_limits_have_no_established_result(self):
        table = {**SOURCE, "polynomials": [["1/7", "1/5"], [], []]}
        completed = replay(window=(0, 1), enclosure=(0, 4))
        completed_work = completed.evidence.work
        cases = (
            (SOURCE, SourceIntegralLimits(max_cells=2), "source"),
            (SOURCE, SourceIntegralLimits(max_degree=1), "source"),
            ({**SOURCE, "polynomials": [["11"], [], []]},
             SourceIntegralLimits(max_input_digits=1), "source"),
            (SOURCE, SourceIntegralLimits(max_work=0), "source"),
            (SOURCE, SourceIntegralLimits(max_work=completed_work - 1), "integral"),
            (table, SourceIntegralLimits(max_component_bits=3), "integral"),
        )
        for data, limits, phase in cases:
            with self.subTest(limits=limits):
                result = replay(data, limits=limits, window=(0, 1), enclosure=(0, 4))
                self.assertIs(result.status, VerificationStatus.RESOURCE_LIMIT)
                self.assertEqual(result.phase, phase)
                self.assertIsNone(result.evidence)
