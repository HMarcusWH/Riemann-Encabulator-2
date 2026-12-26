"""Acceptance and rejection tests for linear conflict evidence (issue #52, U9a).

    python3 -IB -m unittest discover -s verification -p test_linear_conflict.py

The proposer and the independent checker share no code. Each acceptance vector from the
specification is replayed, and every mutation must be refused by the checker alone.
"""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "qa" / "integration" / "research-capabilities" / "conflicts"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load("check_linear_conflict", "verification/check_linear_conflict.py")
proposer = load("linear_conflict", "companions/discovery/linear_conflict.py")

PILOT = [{"id": "x", "coefficients": [[0, 1]], "rhs": 1},
         {"id": "y", "coefficients": [[1, 1]], "rhs": 2},
         {"id": "sum", "coefficients": [[0, 1], [1, 1]], "rhs": 4},
         {"id": "z", "coefficients": [[2, 1]], "rhs": 8}]


def problem(rows=PILOT, protected=(), repair="rhs_one", columns=3):
    return {"format": check.PROBLEM, "columns": columns, "rows": copy.deepcopy(rows),
            "protected": list(protected), "repair": repair}


class Acceptance(unittest.TestCase):
    def replay(self, doc, smallest=False):
        evidence, _ = proposer.propose(doc, smallest=smallest)
        return evidence, check.check(doc, evidence)

    def test_pilot_conflict_and_deletion_points(self):
        evidence, result = self.replay(problem())
        conflict = evidence["conflict"]
        self.assertEqual(conflict["support"], ["x", "y", "sum"])
        # y = (1, 1, -1, 0), scaled so that y b = -1.
        self.assertEqual(conflict["multiplier"], [["x", "1"], ["y", "1"], ["sum", "-1"]])
        self.assertEqual(conflict["deletion_points"], {"x": ["2", "2", "8"], "y": ["1", "3", "8"], "sum": ["1", "2", "8"]})
        self.assertTrue(result["minimal"])
        self.assertEqual(result["repair"]["repairs"], [["x", "2", "unique"], ["y", "3", "unique"], ["sum", "3", "unique"]])
        self.assertEqual(result["repair"]["verdict"], "alternatives")
        self.assertEqual(result["repair"]["excluded"], ["z"])

    def test_protection_selects_or_removes_the_repair(self):
        _, result = self.replay(problem(protected=("x", "y")))
        self.assertEqual(result["repair"], {"verdict": "unique_repair", "repairs": [["sum", "3", "unique"]], "excluded": ["z"]})
        _, result = self.replay(problem(protected=("x", "y", "sum")))
        self.assertEqual(result["repair"]["verdict"], "no_allowed_repair")

    def test_second_conflict_keeps_minimality_and_finds_a_smaller_set(self):
        rows = PILOT + [{"id": "z7", "coefficients": [[2, 1]], "rhs": 7}]
        evidence, result = self.replay(problem(rows))
        self.assertEqual(result["conflict"], ["x", "y", "sum"])
        self.assertTrue(result["minimal"])
        self.assertNotIn("smallest", result)
        self.assertEqual(result["repair"]["verdict"], "no_allowed_repair")
        evidence, result = self.replay(problem(rows), smallest=True)
        self.assertEqual(result["conflict"], ["z", "z7"])
        self.assertEqual(result["smallest"], {"cardinality": 2, "subsets_checked": 5})

    def test_recurrence_repair(self):
        doc, residuals = proposer.recurrence_problem([1, 2, 9, 8, 16], 2)
        self.assertEqual(residuals, ["0", "5", "-10", "0"])
        _, result = self.replay(doc)
        self.assertEqual(result["repair"]["verdict"], "unique_repair")
        self.assertEqual(result["repair"]["repairs"], [["obs2", "4", "unique"]])

    def test_consistent_and_free(self):
        doc = problem(PILOT[:2] + [{"id": "sum", "coefficients": [[0, 1], [1, 1]], "rhs": 3}], repair="none")
        evidence, result = self.replay(doc)
        self.assertEqual(result["status"], "consistent")
        # A row whose value is not pinned by the others is free: two points force different values.
        rows = [{"id": "a", "coefficients": [[0, 1]], "rhs": 1}, {"id": "b", "coefficients": [[0, 1]], "rhs": 2},
                {"id": "c", "coefficients": [[1, 1]], "rhs": 0}]
        evidence, result = self.replay(problem(rows, columns=2))
        kinds = {loc["id"]: loc.get("uniqueness", {}).get("kind") for loc in evidence["repair"]["locations"]}
        self.assertEqual(kinds, {"a": "row_span", "b": "row_span", "c": None})

    def test_interrupted_reduction_is_not_called_minimal(self):
        # x0 = 0, x(i+1) - x(i) = 0, x30 = 1: the only conflict uses all 32 rows.
        k = 30
        rows = ([{"id": "s", "coefficients": [[0, 1]], "rhs": 0}]
                + [{"id": f"c{i}", "coefficients": [[i, -1], [i + 1, 1]], "rhs": 0} for i in range(k)]
                + [{"id": "e", "coefficients": [[k, 1]], "rhs": 1}])
        doc = problem(rows, columns=k + 1, repair="none")
        evidence, report = proposer.propose(doc, limits={"work": 100_000})
        self.assertEqual(evidence["status"], "conflict_found")
        self.assertEqual(report["interrupted"]["phase"], "deletion")
        result = check.check(doc, evidence)
        self.assertFalse(result["minimal"])
        self.assertEqual(len(result["conflict"]), k + 2)
        evidence["status"] = "inclusion_minimal"  # an interrupted pass cannot be promoted
        with self.assertRaises(check.Rejected):
            check.check(doc, evidence)


class Rejection(unittest.TestCase):
    def setUp(self):
        self.problem = problem(protected=("x", "y"))
        self.evidence, _ = proposer.propose(self.problem, smallest=True)
        check.check(self.problem, self.evidence)

    def refuse(self, mutate, problem_doc=None, message=None):
        evidence = copy.deepcopy(self.evidence)
        mutate(evidence)
        with self.assertRaises(check.Rejected) as caught:
            check.check(problem_doc or self.problem, evidence)
        if message:
            self.assertIn(message, str(caught.exception))

    def test_witness_mutations(self):
        self.refuse(lambda e: e["conflict"]["multiplier"].__setitem__(0, ["x", "2"]), message="y A is not zero")
        self.refuse(lambda e: e["conflict"]["multiplier"].append(["z", "1"]))
        self.refuse(lambda e: e["conflict"]["multiplier"].pop())

    def test_support_and_deletion_mutations(self):
        self.refuse(lambda e: e["conflict"]["support"].reverse(), message="input order")
        self.refuse(lambda e: e["conflict"]["deletion_points"].__setitem__("x", ["2", "3", "8"]), message="not feasible")
        self.refuse(lambda e: e["conflict"]["deletion_points"].pop("y"), message="inclusion-minimality")

    def test_minimality_cannot_be_claimed_for_a_redundant_set(self):
        rows = PILOT + [{"id": "z7", "coefficients": [[2, 1]], "rhs": 7}]
        doc = problem(rows, repair="none")
        evidence, _ = proposer.propose(doc)
        # Add z to the support: the multiplier no longer matches and no deletion point exists.
        evidence["conflict"]["support"] = ["x", "y", "sum", "z"]
        with self.assertRaises(check.Rejected):
            check.check(doc, evidence)

    def test_smallest_mutations(self):
        self.refuse(lambda e: e["smallest"]["points"].pop(), message="one point per subset")
        self.refuse(lambda e: e["smallest"]["points"].__setitem__(0, ["0", "0", "0"]), message="not feasible")

    def test_repair_mutations(self):
        def bump(e):
            loc = next(loc for loc in e["repair"]["locations"] if loc["status"] == "repairable")
            loc["value"] = "4"
        self.refuse(bump, message="not a_i x")
        self.refuse(lambda e: e["repair"].__setitem__("verdict", "alternatives"), message="verdict")
        self.refuse(lambda e: e["repair"]["locations"].pop(), message="every editable row")

        def wrong_lambda(e):
            loc = next(loc for loc in e["repair"]["locations"] if loc["status"] == "repairable")
            loc["uniqueness"]["lambda"] = [["x", "1"]]
        self.refuse(wrong_lambda)

        def excluded_without_witness(e):
            loc = next(loc for loc in e["repair"]["locations"] if loc["status"] == "excluded")
            loc["witness"] = [["x", "1"]]
        self.refuse(excluded_without_witness)

    def test_free_claim_needs_two_values(self):
        rows = [{"id": "a", "coefficients": [[0, 1]], "rhs": 1}, {"id": "b", "coefficients": [[0, 1], [1, 1]], "rhs": 2},
                {"id": "c", "coefficients": [[0, 1]], "rhs": 3}]
        doc = problem(rows, columns=2)
        evidence, _ = proposer.propose(doc)
        check.check(doc, evidence)
        loc = next(loc for loc in evidence["repair"]["locations"]
                   if loc["status"] == "repairable" and loc["uniqueness"]["kind"] == "row_span")
        loc["uniqueness"] = {"kind": "free", "second_point": loc["point"]}
        with self.assertRaises(check.Rejected):
            check.check(doc, evidence)

    def test_binding(self):
        self.refuse(lambda e: e.__setitem__("problem_sha256", "0" * 64), message="another problem")
        self.refuse(lambda e: e.__setitem__("assumptions", ["anything"]))
        other = problem(protected=("x",))
        with self.assertRaises(check.Rejected):
            check.check(other, self.evidence)

    def test_problem_limits(self):
        for bad in (dict(problem(), columns=0), dict(problem(), repair="lp"),
                    dict(problem(), rows=PILOT + [PILOT[0]]), dict(problem(), protected=["nobody"]),
                    dict(problem(), rows=[{"id": f"r{i}", "coefficients": [[0, 1]], "rhs": 0} for i in range(129)])):
            with self.assertRaises(check.Rejected):
                check.read_problem(bad)
        with self.assertRaises(check.Rejected):
            check.strict_load(b'{"a": 1.5}')
        with self.assertRaises(check.Rejected):
            check.strict_load(b'{"a": 1, "a": 2}')


class Fixtures(unittest.TestCase):
    def test_stored_cases_replay(self):
        manifest = json.loads((FIXTURES / "manifest.json").read_bytes())
        for case in manifest["cases"]:
            doc = json.loads((FIXTURES / case["problem"]).read_bytes())
            evidence = json.loads((FIXTURES / case["evidence"]).read_bytes())
            self.assertEqual(check.digest(doc), case["problem_sha256"], case["name"])
            result = check.check(doc, evidence)
            for key, value in case["expect"].items():
                got = result
                for part in key.split("."):
                    got = got[part]
                self.assertEqual(got, value, f"{case['name']}: {key}")

    def test_cli(self):
        case = json.loads((FIXTURES / "manifest.json").read_bytes())["cases"][0]
        run = subprocess.run([sys.executable, "-IB", str(ROOT / "verification" / "check_linear_conflict.py"),
                              str(FIXTURES / case["problem"]), str(FIXTURES / case["evidence"])],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "e.json"
            run = subprocess.run([sys.executable, "-IB", str(ROOT / "companions" / "discovery" / "linear_conflict.py"),
                                  "propose", str(FIXTURES / case["problem"]), "--out", str(out)],
                                 capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(out.read_bytes(), (FIXTURES / case["evidence"]).read_bytes())


if __name__ == "__main__":
    unittest.main()
