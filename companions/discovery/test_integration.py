"""Reproducible discovery integration checks with independent small exact oracles."""

from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
from itertools import combinations, permutations
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest

import discover
import verify


def determinant(matrix):
    """Leibniz formula for the small principal minors used by this test."""
    total = Fraction(0)
    n = len(matrix)
    for order in permutations(range(n)):
        term = Fraction(1)
        swaps = sum(a > b for a, b in combinations(order, 2))
        for i, j in enumerate(order):
            term *= matrix[i][j]
        total += -term if swaps % 2 else term
    return total


def oracle_rank(rows, n):
    """Use Gram principal minors, independently of discovery and verifier elimination."""
    gram = [[sum(row[i] * row[j] for row in rows) for j in range(n)] for i in range(n)]
    for k in range(min(n, len(rows)), 0, -1):
        if any(determinant([[gram[i][j] for j in idx] for i in idx])
               for idx in combinations(range(n), k)):
            return k
    return 0


def oracle_action(row, matrix):
    """Accumulate each input row coordinate's whole contribution."""
    result = [Fraction(0)] * len(row)
    for i, value in enumerate(row):
        for j, entry in enumerate(matrix[i]):
            result[j] += value * entry
    return result


def all_short_word_rows(outputs, operators, n):
    rows = list(outputs)
    frontier = list(outputs)
    for _ in range(n):
        frontier = [oracle_action(row, operator) for row in frontier for operator in operators]
        rows.extend(frontier)
    return rows


def encode(value):
    return json.loads(json.dumps(value, default=str))


class DiscoveryIntegrationTests(unittest.TestCase):
    def run_discovery(self, problem, *args):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "original.json"
            path.write_text(json.dumps(encode(problem)), encoding="utf-8")
            stdout = StringIO()
            with redirect_stdout(stdout):
                exit_code = discover.main([str(path), *args])
        report = json.loads(stdout.getvalue())
        self.assertIn("metrics", report)
        return exit_code, report

    def check_candidate(self, problem, report):
        self.assertEqual(report["status"], "candidate")
        result = verify.verify(encode(problem), report["evidence"])
        if "route_evidence" in report:
            route = report["route_evidence"]
            original_quotient = {"kind": "quotient", "dimension": problem["dimension"],
                                 "operators": problem["operators"], "outputs": [problem["target"]]}
            self.assertEqual(route["problem"], encode(original_quotient))
            verify.verify(encode(original_quotient), route["evidence"])
        return result["kind"]

    def test_seeded_multi_operator_quotients(self):
        rng = Random(0x54B3)
        observed_dimensions = set()
        for case in range(60):
            with self.subTest(case=case):
                n = rng.randint(1, 4)
                k = rng.randint(0, 3)
                r = rng.randrange(n + 1)

                def rational():
                    return Fraction(rng.randint(-2, 2), rng.randint(1, 3))

                # Construct some proper invariant row spaces, some without any
                # imposed block. Roots are still transmitted only as output rows.
                operators = [
                    [[Fraction(0) if case % 2 == 0 and i < r <= j else rational()
                      for j in range(n)] for i in range(n)]
                    for _ in range(k)]
                outputs = [[Fraction(0) if case % 2 == 0 and j >= r else rational()
                            for j in range(n)] for _ in range(rng.randrange(4))]
                problem = {"kind": "quotient", "dimension": n, "operators": operators,
                           "outputs": outputs}
                exit_code, report = self.run_discovery(problem)
                self.assertEqual(exit_code, 0)
                self.assertEqual(self.check_candidate(problem, report), "quotient")
                actual = len(report["evidence"]["certificate"]["basis"])
                expected = oracle_rank(all_short_word_rows(outputs, operators, n), n)
                self.assertEqual(actual, expected)
                observed_dimensions.add((actual, n))
        self.assertTrue(any(0 < d < n for d, n in observed_dimensions))
        self.assertTrue(any(d == n for d, n in observed_dimensions))
        self.assertTrue(any(d == 0 for d, n in observed_dimensions))

    def test_seeded_observability_on_each_route(self):
        rng = Random(0x128CD)
        observed = set()
        for case in range(48):
            with self.subTest(case=case):
                n = rng.randint(1, 4)
                k = rng.randint(0, 3)

                def rational():
                    return Fraction(rng.randint(-2, 2), rng.randint(1, 4))

                operators = [[[rational() for _ in range(n)] for _ in range(n)] for _ in range(k)]
                word = [rng.randrange(k) for _ in range(rng.choice((0, 2, 5, 15)))] if k else []
                point = [rational() for _ in range(n)]
                target = [rational() for _ in range(n)]
                effective = list(target)
                for j in word:
                    effective = oracle_action(effective, operators[j])
                rows = [[rational() for _ in range(n)] for _ in range(rng.randrange(n + 1))]
                if case % 3 == 0:
                    rows.append(effective)
                rhs = [sum(a*b for a, b in zip(row, point)) for row in rows]
                if case % 3 == 1:
                    rows.append([Fraction(0)] * n)
                    rhs.append(Fraction(3, 5))
                rank = oracle_rank(rows, n)
                augmented = [row + [value] for row, value in zip(rows, rhs)]
                if oracle_rank(augmented, n + 1) > rank:
                    expected = "inconsistent"
                elif oracle_rank(rows + [effective], n) > rank:
                    expected = "ambiguous"
                else:
                    expected = "forced"
                problem = {"kind": "observable", "dimension": n, "operators": operators, "word": word,
                           "target": target, "rows": rows, "rhs": rhs}
                for route in ("auto", "direct", "quotient"):
                    exit_code, report = self.run_discovery(problem, "--route", route)
                    self.assertEqual(exit_code, 0)
                    self.assertEqual(self.check_candidate(problem, report), expected)
                    if expected == "forced":
                        value = report["evidence"]["certificate"]["value"]
                        self.assertEqual(Fraction(value), sum(a*b for a, b in zip(effective, point)))
                    observed.add(expected)
        self.assertEqual(observed, {"forced", "ambiguous", "inconsistent"})

    def test_small_budget_returns_open_without_evidence(self):
        problem = {"kind": "quotient", "dimension": 1, "operators": [[["2"]]],
                   "outputs": [["1"]]}
        exit_code, report = self.run_discovery(problem, "--max-work", "0")
        self.assertEqual(exit_code, 0)
        self.assertEqual(report["status"], "open")
        self.assertNotIn("evidence", report)
        self.assertNotIn("route_evidence", report)

    def test_inconsistent_observations_do_not_expand_the_validated_word(self):
        problem = {"kind": "observable", "dimension": 1, "operators": [[["2"]]],
                   "word": [0] * 128, "rows": [["1"], ["1"]], "rhs": ["3", "4"],
                   "target": ["1"]}
        for route in ("auto", "direct", "quotient"):
            code, result = self.run_discovery(problem, "--route", route, "--max-work", "25")
            self.assertEqual(code, 0)
            self.assertEqual(self.check_candidate(problem, result), "inconsistent")
            self.assertNotIn("route_evidence", result)
            self.assertFalse(any(row["step"] == "evaluate_original_word" for row in result["trace"]))
        problem["word"][-1] = 1
        self.assertEqual(self.run_discovery(problem)[1]["status"], "unsupported")

    def test_numeric_output_limit_returns_open_without_evidence(self):
        problem = {"kind": "observable", "dimension": 1, "operators": [[["1" + "0" * 99]]],
                   "word": [0] * 45, "rows": [["1"]], "rhs": ["1"], "target": ["1"]}
        exit_code, report = self.run_discovery(problem, "--route", "direct")
        self.assertEqual(exit_code, 0)
        self.assertEqual(report["status"], "open")
        self.assertNotIn("evidence", report)
        self.assertIn("digits", report["reason"])

    def test_free_columns_preserve_original_certificates(self):
        rng = Random(501)
        kinds = set()
        for i in range(160):
            n, m = rng.randrange(1, 7), rng.randrange(7)
            rows = [[Fraction(rng.randrange(-2, 3)) for _ in range(n)] for _ in range(m)]
            rhs = [sum(row) for row in rows]
            h = [Fraction(rng.randrange(-3, 4), rng.randrange(1, 4)) for _ in range(n)]
            if i % 3 == 0:
                rows.append(h)
                rhs.append(sum(h))
            if i % 3 == 1:
                rows.append([Fraction(0)] * n)
                rhs.append(Fraction(1))
            p = encode(dict(kind="observable", dimension=n, operators=[], word=[],
                            rows=rows, rhs=rhs, target=h))
            old = discover.ObservationFactor(rows, rhs, n, discover.Work(100_000, 4096))
            before = old.work.operations
            original = old.observe(h)
            new = discover.ObservationFactor(rows, rhs, n, discover.Work(100_000, 4096),
                                             free_columns=True)
            after = new.work.operations
            witness = new.observe(h)
            self.assertEqual(original, witness)
            self.assertLessEqual(new.work.operations - after, old.work.operations - before)
            kinds.add(verify.verify(p, discover.pack(p, witness))["kind"])
        self.assertEqual(kinds, {"forced", "ambiguous", "inconsistent"})

    def test_integer_dot_preserves_every_intermediate_stop(self):
        def trial(left, right, cap, bits, use_ints):
            w = discover.Work(cap, bits, integer_dots=use_ints)
            try:
                result = w.dot(list(map(Fraction, left)), list(map(Fraction, right)))
                self.assertIsInstance(result, Fraction)
            except discover.LimitReached as error:
                result = str(error)
            return result, w.operations, w.peak_bits, w.peak_numerator_bits, w.peak_denominator_bits

        for left, right in [([], []), ([0, 0], ["1/2", -7]), ([8, 8], [8, -8]),
                            ([7, 7, -7, -7], [1, 1, 1, 1]), ([-5, 0, "2/7"], [2, 1, "-4/3"]),
                            (["1/2", "1/2", 1], [1, 1, -1])]:
            for cap in range(2 * len(left) + 1):
                for bits in range(1, 9):
                    self.assertEqual(trial(left, right, cap, bits, False),
                                     trial(left, right, cap, bits, True))

    def test_prepared_actions_preserve_stages_and_proofs(self):
        goal = json.loads((Path(__file__).with_name("examples") / "observable-word.json").read_bytes())
        for route in ("auto", "quotient", "direct"):
            _, base = self.run_discovery(goal, "--route", route)
            _, trial = self.run_discovery(goal, "--route", route, "--integer-dots", "--prepared-columns")
            self.assertEqual(self.check_candidate(goal, trial), "forced")
            self.assertEqual(base["evidence"], trial["evidence"])
            self.assertEqual(base.get("route_evidence"), trial.get("route_evidence"))
            for key in ("operations", "peak_numerator_bits", "peak_denominator_bits"):
                self.assertEqual(base["metrics"][key], trial["metrics"][key])
            self.assertEqual(sum(s.get("operations", 0) for s in trial["trace"]),
                             trial["metrics"]["operations"])
        self.assertEqual(discover.prepare_columns([], 3), ((), (), ()))

    def test_explicit_reuse_replays_identity_and_rejects_tampering(self):
        examples = Path(__file__).with_name("examples")
        quotient = json.loads((examples / "common-quotient.json").read_bytes())
        observation = json.loads((examples / "observable-word.json").read_bytes())
        code, quotient_result = self.run_discovery(quotient)
        self.assertEqual(code, 0)
        self.assertEqual(self.check_candidate(quotient, quotient_result), "quotient")
        with TemporaryDirectory() as temp:
            path = Path(temp) / "reviewed.json"
            evidence = quotient_result["evidence"]
            path.write_text(json.dumps(evidence), encoding="utf-8")
            code, reused = self.run_discovery(observation, "--reuse", str(path))
            self.assertEqual(code, 0)
            self.assertEqual(self.check_candidate(observation, reused), "forced")
            reviews = [row for row in reused["trace"] if row["step"] == "review_reuse"]
            self.assertEqual([row["status"] for row in reviews], ["accepted"])
            self.assertEqual(reused["evidence"]["certificate"]["value"], "5952")
            self.assertFalse(any(row["step"] == "close_output_span" for row in reused["trace"]))

            evidence["certificate"]["actions"][0][0][1] = "0"
            path.write_text(json.dumps(evidence), encoding="utf-8")
            code, fallback = self.run_discovery(observation, "--reuse", str(path))
            self.assertEqual(code, 0)
            self.assertEqual(self.check_candidate(observation, fallback), "forced")
            reviews = [row for row in fallback["trace"] if row["step"] == "review_reuse"]
            self.assertEqual([row["status"] for row in reviews], ["rejected"])
            self.assertEqual(fallback["evidence"]["certificate"]["value"], "5952")


if __name__ == "__main__":
    unittest.main()
