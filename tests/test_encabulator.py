"""Unit tests for the transparent Encabulator attribution boundary."""

from fractions import Fraction
import gc
from pathlib import Path
import sys
import tracemalloc
from types import SimpleNamespace
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from key_recovery import encabulator as encabulator_module  # noqa: E402
from key_recovery.encabulator import (  # noqa: E402
    CertificateError,
    EncabulatorAdapter,
    replay_enumeration_certificate,
    replay_linear_certificate,
    recover_encabulator,
    verify_encabulator_certificate,
)
from key_recovery.ciphers import generate_challenge, public_key_matches  # noqa: E402


class FakeLimit(ArithmeticError):
    pass


class FakeWork:
    def __init__(self, max_work, max_bits):
        self.max_work = max_work
        self.max_bits = max_bits
        self.operations = 0
        self.peak_bits = 0

    def charge(self, *values):
        self.operations += 1
        if self.operations > self.max_work:
            raise FakeLimit("rational operation budget")
        for value in values:
            value = Fraction(value)
            self.peak_bits = max(self.peak_bits, value.numerator.bit_length(),
                                 value.denominator.bit_length())


def fake_observe_inputs(data, work):
    def walk(value):
        if isinstance(value, Fraction):
            work.charge(value)
        elif isinstance(value, list):
            for item in value:
                walk(item)
    for value in data.values():
        walk(value)


class FakeObservationFactor:
    """Small independent RREF double with the PR-20 public surface."""

    def __init__(self, rows, rhs, n, work, trace, *, pivot="first"):
        if pivot != "first":
            raise ValueError("test double supports first pivot")
        self.work, self.trace, self.n = work, trace, n
        self.m = len(rows)
        self.table = [list(row) + [value] for row, value in zip(rows, rhs, strict=True)]
        self.transform = [[Fraction(int(i == j)) for j in range(self.m)]
                          for i in range(self.m)]
        self.pivots = []
        for column in range(n):
            pivot = next((i for i in range(len(self.pivots), self.m)
                          if self.table[i][column]), None)
            if pivot is None:
                continue
            row_id = len(self.pivots)
            self.table[row_id], self.table[pivot] = self.table[pivot], self.table[row_id]
            self.transform[row_id], self.transform[pivot] = (
                self.transform[pivot], self.transform[row_id])
            divisor = self.table[row_id][column]
            self.table[row_id] = [self._div(v, divisor) for v in self.table[row_id]]
            self.transform[row_id] = [self._div(v, divisor) for v in self.transform[row_id]]
            for other in range(self.m):
                if other == row_id or not self.table[other][column]:
                    continue
                scale = self.table[other][column]
                self.table[other] = [self._sub(v, self._mul(scale, p))
                                     for v, p in zip(self.table[other], self.table[row_id], strict=True)]
                self.transform[other] = [self._sub(v, self._mul(scale, p))
                                         for v, p in zip(self.transform[other],
                                                         self.transform[row_id], strict=True)]
            self.pivots.append(column)
        self.obstruction = next((i for i in range(len(self.pivots), self.m)
                                 if self.table[i][n]), None)
        self.point = [Fraction(0)] * n
        for row_id, column in enumerate(self.pivots):
            self.point[column] = self.table[row_id][n]

    def _mul(self, a, b):
        value = a * b
        self.work.charge(value)
        return value

    def _sub(self, a, b):
        value = a - b
        self.work.charge(value)
        return value

    def _div(self, a, b):
        value = a / b
        self.work.charge(value)
        return value

    def observe(self, target):
        if self.obstruction is not None:
            return {"kind": "inconsistent", "left": self.transform[self.obstruction]}
        weights = [target[column] for column in self.pivots] + [Fraction(0)] * (
            self.m - len(self.pivots))
        residual = list(target)
        for row_id, column in enumerate(self.pivots):
            residual = [a - target[column] * b
                        for a, b in zip(residual, self.table[row_id][:self.n], strict=True)]
        free = next((i for i, value in enumerate(residual) if value), None)
        if free is not None:
            direction = [Fraction(0)] * self.n
            direction[free] = 1
            for row_id, column in enumerate(self.pivots):
                direction[column] = -self.table[row_id][free]
            return {"kind": "ambiguous", "point": self.point, "direction": direction}
        lam = [sum(weights[i] * self.transform[i][j] for i in range(self.m))
               for j in range(self.m)]
        value = sum(lam[i] * self.table_original_rhs[i] for i in range(self.m)) \
            if hasattr(self, "table_original_rhs") else sum(target[i] * self.point[i]
                                                            for i in range(self.n))
        return {"kind": "forced", "point": self.point, "lambda": lam, "value": value}


def fake_factor(rows, rhs, n, work, trace, *, pivot="first"):
    factor = FakeObservationFactor(rows, rhs, n, work, trace, pivot=pivot)
    factor.table_original_rhs = list(rhs)
    return factor


FAKE = SimpleNamespace(Work=FakeWork, ObservationFactor=fake_factor,
                       observe_inputs=fake_observe_inputs, LimitReached=FakeLimit)


class EncabulatorAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = EncabulatorAdapter(module=FAKE)

    def test_exact_unique_certificate_and_independent_replay(self):
        result = self.adapter.solve_exact_linear([[1, 2], [3, 4]], [5, 11])
        self.assertEqual(result["status"], "recovered")
        self.assertEqual(result["solution"], ["1", "2"])
        self.assertTrue(result["encabulator_math_used"])
        self.assertGreater(result["metrics"]["constructor_operations"], 0)
        self.assertGreater(result["metrics"]["replay_operations"], 0)
        self.assertEqual(result["replay"]["status"], "recovered")

    def test_changed_solution_is_rejected(self):
        result = self.adapter.solve_exact_linear([[1, 0], [0, 1]], [2, 3])
        envelope = result["certificate"]
        envelope["certificate"]["solution"][0] = "99"
        public = {"kind": "exact-linear-key-recovery", "dimension": 2,
                  "rows": [["1", "0"], ["0", "1"]], "rhs": ["2", "3"]}
        with self.assertRaises(CertificateError):
            replay_linear_certificate(public, envelope)

    def test_ambiguity_and_inconsistency_are_not_recovery(self):
        ambiguous = self.adapter.solve_exact_linear([[1, 1]], [2])
        inconsistent = self.adapter.solve_exact_linear([[1], [1]], [1, 2])
        self.assertEqual(ambiguous["status"], "ambiguous")
        self.assertEqual(ambiguous["replay"]["status"], "ambiguous")
        self.assertEqual(inconsistent["status"], "inconsistent")
        self.assertEqual(inconsistent["replay"]["status"], "inconsistent")

    def test_modular_lift_recovers_bounded_solution(self):
        result = self.adapter.solve_modular_linear(
            [[1, 0], [0, 1]], [2, 3], 5, bounds=[(0, 4), (0, 4)])
        self.assertEqual(result["status"], "recovered")
        self.assertEqual(result["solution"], [2, 3])
        self.assertEqual(result["metrics"]["preprocessing_branches"], 1)
        self.assertTrue(result["encabulator_math_used"])

    def test_modular_lift_preserves_open_exact_branch(self):
        result = self.adapter.solve_modular_linear(
            [[1]], [1], 26, max_work=0
        )
        self.assertEqual(result["status"], "open")
        self.assertIsNone(result["solution"])
        self.assertEqual(result["metrics"]["preprocessing_branches"], 1)
        self.assertEqual(result["metrics"]["exact_branches_solved"], 1)
        self.assertEqual(result["metrics"]["exact_branches_open"], 1)

    def test_modular_ambiguous_exact_lift_is_open_not_not_found(self):
        result = self.adapter.solve_modular_linear([[1, 1]], [1], 26)
        self.assertEqual(result["status"], "open")
        self.assertIsNone(result["solution"])
        self.assertGreater(result["metrics"]["exact_branches_ambiguous"], 0)
        self.assertGreater(result["metrics"]["exact_branches_unresolved"], 0)

    def test_modular_box_collapsing_ambiguous_lift_remains_conservatively_open(self):
        result = self.adapter.solve_modular_linear(
            [[1, 1]], [0], 26, bounds=[(0, 0), (0, 0)]
        )
        self.assertEqual(result["status"], "open")
        self.assertIsNone(result["solution"])
        self.assertGreater(result["metrics"]["exact_branches_ambiguous"], 0)

    def test_nested_memory_probe_preserves_enclosing_high_water_mark(self):
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        tracemalloc.start()
        try:
            payload = bytearray(512 * 1024)
            _current, before_peak = tracemalloc.get_traced_memory()
            del payload
            gc.collect()
            with encabulator_module._MemoryProbe() as probe:
                pass
            _current, after_peak = tracemalloc.get_traced_memory()
            self.assertFalse(probe.owned)
            self.assertGreaterEqual(after_peak, before_peak)
            self.assertGreaterEqual(probe.peak, before_peak)
        finally:
            tracemalloc.stop()

    def test_nonlinear_fallback_never_claims_encabulator_solver(self):
        public = {"cipher": "sdes", "pairs": [[1, 7]]}
        result = self.adapter.bounded_enumeration(
            range(16), lambda key: key in (3, 11), public_problem=public)
        self.assertEqual(result["status"], "ambiguous")
        self.assertFalse(result["encabulator_math_used"])
        self.assertIn("nonlinear fallback", result["method"])
        replay = replay_enumeration_certificate(public, result, lambda key: key in (3, 11))
        self.assertEqual(replay["checked_candidates"], 2)

    def test_work_exhaustion_is_open_and_has_no_certificate(self):
        result = self.adapter.solve_exact_linear([[1, 2], [3, 4]], [5, 11], max_work=1)
        self.assertEqual(result["status"], "open")
        self.assertNotIn("certificate", result)
        self.assertTrue(result["encabulator_math_used"])


class RunnerBridgeTests(unittest.TestCase):
    def test_all_six_generated_families_recover_and_replay(self):
        for family in ("hill", "vigenere", "substitution", "sdes", "rsa", "spn"):
            with self.subTest(family=family):
                public, _secret = generate_challenge(
                    family=family, seed=f"bridge-{family}", difficulty="easy",
                    control="structured")
                result = recover_encabulator(public)
                self.assertEqual(result["status"], "recovered")
                self.assertTrue(public_key_matches(public, result["candidate"]))
                checked = verify_encabulator_certificate(
                    public, result["candidate"], result["certificate"])
                self.assertTrue(checked["valid"])
                self.assertEqual(
                    result["encabulator_math_used"],
                    family in ("hill", "vigenere", "substitution"))
                self.assertGreater(result["metrics"]["operations"], 0)

    def test_toy_family_aliases_use_the_same_bounded_fallback(self):
        for original, alias in (("rsa", "toy_rsa"), ("spn", "toy_spn")):
            public, _secret = generate_challenge(
                family=original, seed=f"alias-{original}", difficulty="easy",
                control="random")
            public["family"] = alias
            result = recover_encabulator(public)
            self.assertEqual(result["status"], "recovered")
            self.assertFalse(result["encabulator_math_used"])
            self.assertTrue(verify_encabulator_certificate(
                public, result["candidate"], result["certificate"])["valid"])

    def test_toy_rsa_fallback_enumerates_the_declared_domain(self):
        public, _secret = generate_challenge(
            "toy_rsa", "rsa-domain", "hard", "random")
        result = recover_encabulator(public)
        self.assertEqual(result["status"], "recovered")
        self.assertEqual(result["metrics"]["candidate_tests"],
                         public["keyspace_size"])
        self.assertFalse(result["encabulator_math_used"])

    def test_bridge_rejects_candidate_digest_tampering(self):
        public, _secret = generate_challenge(
            family="vigenere", seed="tamper", difficulty="easy", control="random")
        result = recover_encabulator(public)
        wrong = {"key": [0] * public["key_length"]}
        with self.assertRaises(CertificateError):
            verify_encabulator_certificate(public, wrong, result["certificate"])


if __name__ == "__main__":
    unittest.main()
