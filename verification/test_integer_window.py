"""Gaps of complete integer sum windows (issue #52, B5).

    python3 -IB -m unittest discover -s verification -p test_integer_window.py

Checks the acceptance values, the fast formula against the literal sum on all 22,927 pairs
L = 2..102, R = 0..226, the matrix route on the 96 exact windows, the completeness gate
and the stored fixtures. The 96 matrices take about five seconds.
"""
import copy
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "qa" / "integration" / "beilinson-soule" / "integer-window"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


w = load("check_integer_window", "verification/check_integer_window.py")
EXPECTED = json.loads((ROOT / "qa/integration/beilinson-soule/odd-sums/expected.json").read_bytes())["windows"]


def goal(window, sector="full", materialize=False, **change):
    doc = {"format": w.GOAL, "dictionary_digest": w.DICTIONARY_DIGEST, "rule_version": w.RULE_VERSION,
           "sector": sector, "window": window, "materialize": materialize}
    doc.update(change)
    return doc


def gaps(L, R):
    z, p = w.fast(L, R)
    return z + 2 * p, z + p


class Formula(unittest.TestCase):
    def test_acceptance_values(self):
        for v in EXPECTED["values"]:
            self.assertEqual(gaps(v["L"], v["R"]), (int(v["full"]), int(v["odd"])), v)
        big = w.evaluate(goal({"L": 1000000, "R": 1000000}))
        self.assertEqual(big["formula_value"], "156248250007124987500008")
        self.assertIsNone(big["materialized_gap"])

    def test_fast_equals_literal_on_every_pair(self):
        pairs = 0
        for L in range(2, 103):
            for R in range(0, 227):
                self.assertEqual(w.fast(L, R), w.literal(L, R), (L, R))
                pairs += 1
        self.assertEqual(pairs, EXPECTED["formula_pairs"])

    def test_edges(self):
        self.assertEqual(w.fast(2, 100), (0, 0), "negative binomial arguments give zero")
        self.assertEqual(w.fast(4, 50), w.literal(4, 50))
        self.assertTrue(all(w.fast(L, R) == (0, 0) for L in range(2, 30) for R in range(4)), "R below four")
        self.assertEqual(w.fast(5, 100), w.fast(5, 5), "saturation at large R")
        z, p = w.fast(6, 5)
        self.assertEqual((z, p), (4, 4), "the zero sum counts once in the odd gap")


class Matrices(unittest.TestCase):
    def test_ninety_six_windows(self):
        count = 0
        for L in range(3, 9):
            for R in range(2, min(2 * L, 10) + 1):
                for sector, value in zip(("full", "odd"), gaps(L, R)):
                    self.assertEqual(w.materialized(list(range(-L, L + 1)), list(range(-R, R + 1)), sector), value)
                    count += 1
        self.assertEqual(count, EXPECTED["exact_matrix_checks"])

    def test_general_route(self):
        missing = w.evaluate(goal({"points": list(range(-5, 6)), "sums": [-4, -3, -2, -1, 1, 2, 3, 4]}))
        self.assertEqual((missing["comparison"], missing["materialized_gap"], missing["formula_value"]),
                         ("general-matrix-route", "0", None))
        self.assertEqual(w.fast(5, 4), (1, 0), "the complete window has gap one")
        cyclic = w.evaluate(goal({"group": "cyclic", "modulus": 8, "points": list(range(8)), "sums": list(range(8))}))
        self.assertEqual(cyclic["materialized_gap"], "2")
        self.assertIn("torsion: the group is not Z", cyclic["route_reasons"])
        truncated = goal({"points": list(range(-5, 6)), "sums": list(range(-5, 6)),
                          "pairs": [[a, b] for a in range(-5, 6) for b in range(a + 1, 6) if (a, b) != (-5, 5)]})
        self.assertIn("the pair list is truncated", w.evaluate(truncated)["route_reasons"])

    def test_extra_relation(self):
        _, columns = w.wedges(list(range(-5, 6)), list(range(-4, 5)), False)
        kernel = nullspace(columns)
        self.assertEqual(len(kernel), 1)
        relation = goal({"points": list(range(-5, 6)), "sums": list(range(-4, 5)), "extra_relations": kernel})
        self.assertEqual(w.evaluate(relation)["materialized_gap"], "0")
        bad = copy.deepcopy(relation)
        bad["window"]["extra_relations"][0][0] += 1
        with self.assertRaises(w.Rejected):
            w.evaluate(bad)

    def test_complete_explicit_window_uses_the_formula(self):
        r = w.evaluate(goal({"points": list(range(-5, 6)), "sums": list(range(-5, 6))}, "odd", True))
        self.assertEqual((r["formula_value"], r["materialized_gap"], r["comparison"]), ("2", "2", "equal"))

    def test_sparse_far_apart_labels_do_not_expand_intervals(self):
        scale = 10 ** 28
        r = w.evaluate(goal({"points": [-scale, 0, scale], "sums": [0, scale]}))
        self.assertEqual((r["comparison"], r["materialized_gap"]), ("general-matrix-route", "0"))
        self.assertIsNone(r["formula_value"])


class Refusals(unittest.TestCase):
    def test_bad_goals(self):
        for doc, reason in (
                (goal({"L": 5, "R": 4}, dictionary_digest="0" * 64), "stale dictionary digest"),
                (goal({"L": 1, "R": 4}), "at least 2"),
                (goal({"L": 5, "R": -1}), "at least 0"),
                (goal({"L": 10 ** 31, "R": 4}), "digits"),
                (goal({"L": 5, "R": 4}, rule_version=2), "rule version"),
                (goal({"L": 50, "R": 40}, materialize=True), "too large"),
                (goal({"L": 10 ** 28, "R": 5}, materialize=True), "too large"),
                (goal({"L": 3, "R": 10 ** 28}, materialize=True), "too large"),
                (goal({"L": True, "R": 4}), "integer")):
            with self.assertRaises(w.Rejected, msg=reason) as caught:
                w.evaluate(doc)
            self.assertIn(reason, str(caught.exception))

    def test_forged_result(self):
        doc = goal({"L": 6, "R": 5})
        result = w.evaluate(doc)
        result["formula_value"] = "13"
        with self.assertRaises(w.Rejected):
            w.check(doc, result)


class Fixtures(unittest.TestCase):
    def test_replay(self):
        manifest = json.loads((FIXTURES / "manifest.json").read_bytes())
        self.assertEqual(manifest["dictionary_digest"], w.DICTIONARY_DIGEST)
        for case in manifest["cases"]:
            g = json.loads((FIXTURES / f"{case['name']}.goal.json").read_bytes())
            r = json.loads((FIXTURES / f"{case['name']}.result.json").read_bytes())
            self.assertEqual(w.check(g, r), r, case["name"])

    def test_cli_and_adapter(self):
        name = "L8-R6-odd"
        run = subprocess.run([sys.executable, "-IB", str(ROOT / "verification" / "check_integer_window.py"),
                              str(FIXTURES / f"{name}.goal.json"), str(FIXTURES / f"{name}.result.json")],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        rc = load("research_case", "companions/discovery/research_case.py")
        g = json.loads((FIXTURES / f"{name}.goal.json").read_bytes())
        adapter = rc.ADAPTERS["integer_sum_window"]
        conclusion, assumptions, _ = adapter.check(g, adapter.propose(g, {}, {}), {}, {}, {})
        self.assertEqual((conclusion["value"], conclusion["comparison"]), ("50", "equal"))
        self.assertEqual(assumptions, [w.DERIVATION])


def nullspace(columns):
    """Integer kernel vectors of the block wedge matrix, by exact elimination on Fractions."""
    n = len(columns)
    rows = sorted({i for c in columns for i in c})
    a = [[Fraction(columns[j].get(i, 0)) for j in range(n)] for i in rows]
    pivots, r = [], 0
    for col in range(n):
        piv = next((i for i in range(r, len(a)) if a[i][col]), None)
        if piv is None:
            continue
        a[r], a[piv] = a[piv], a[r]
        a[r] = [x / a[r][col] for x in a[r]]
        for i in range(len(a)):
            if i != r and a[i][col]:
                f = a[i][col]
                a[i] = [x - f * y for x, y in zip(a[i], a[r])]
        pivots.append(col)
        r += 1
    out = []
    for f in (c for c in range(n) if c not in pivots):
        z = [Fraction(0)] * n
        z[f] = Fraction(1)
        for i, pc in enumerate(pivots):
            z[pc] = -a[i][f]
        scale = 1
        for x in z:
            scale = scale * x.denominator // __import__("math").gcd(scale, x.denominator)
        out.append([int(x * scale) for x in z])
    return out


if __name__ == "__main__":
    unittest.main()
