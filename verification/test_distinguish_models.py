"""Next-observation choice between candidate models (issue #52, U6b).

    python3 -IB -m unittest discover -s verification -p test_distinguish_models.py

The committed fixtures replay with the independent checker alone, and every committed
mutation is refused. The specification's expected outputs are asserted directly.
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
FIXTURES = ROOT / "qa" / "integration" / "research-capabilities" / "observations"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load("check_distinguish_models", "verification/check_distinguish_models.py")
MANIFEST = json.loads((FIXTURES / "manifest.json").read_bytes())
NAMES = {c["name"]: c for c in MANIFEST["cases"]}


def read(entry):
    return json.loads((FIXTURES / entry["problem"]).read_bytes()), json.loads((FIXTURES / entry["evidence"]).read_bytes())


class Fixtures(unittest.TestCase):
    def test_cases_replay(self):
        for case in MANIFEST["cases"]:
            problem, evidence = read(case)
            self.assertEqual(check.digest(problem), case["problem_sha256"], case["name"])
            result = check.check(problem, evidence)
            for key, value in case["expect"].items():
                self.assertEqual(result[key], value, f"{case['name']}: {key}")

    def test_mutations_are_refused(self):
        for case in MANIFEST["refused"]:
            problem, evidence = read(case)
            with self.assertRaises(check.Rejected, msg=case["name"]) as caught:
                check.check(problem, evidence)
            if case["reason"]:
                self.assertIn(case["reason"], str(caught.exception), case["name"])

    def test_specification_outputs(self):
        problem, evidence = read(NAMES["pilot"])
        rows = {row["query"]: row["values"] for row in evidence["predictions"]}
        self.assertEqual((rows["q2"], rows["q4"], rows["q5"]), (["0", "0"], ["0", "0"], ["1", "4"]))
        self.assertEqual(check.check(problem, evidence)["chosen"], "q5")
        problem, evidence = read(NAMES["seven-terms"])
        self.assertEqual(evidence["predictions"], [{"query": "next", "values": ["1860", "2091"]}])
        self.assertEqual(evidence["basis"], "conditional_on_candidate_law")
        result = check.check(*read(NAMES["minimax"]))
        self.assertEqual((result["chosen"], result["partition"]), ("i1", [["m-2"], ["m-1"], ["m1"], ["m2"]]))
        self.assertEqual(result["basis"], "supplied_model")
        result = check.check(*read(NAMES["pilot-observed-3-at-5"]))
        self.assertEqual((result["status"], result["eliminated"]), ("no_survivor", ["a", "b"]))
        # Index 3 separates at 1 versus 2, but costs 7, so q5 at cost 2 wins.
        pred = check.Predictor(check.read_problem(problem)[1], check.read_problem(problem)[0], 8)
        self.assertEqual((pred.at("sparse", 7), pred.at("dense", 7)), (1860, 2091))

    def test_observe_keeps_other_observations(self):
        proposer = load("distinguish_models", "companions/discovery/distinguish_models.py")
        problem, _ = read(NAMES["pilot"])
        once = proposer.observe(problem, 5, 4)
        twice = proposer.observe(once, 3, 2)
        self.assertEqual(twice["observations"], [[3, "2"], [5, "4"]])
        self.assertEqual(twice["prefix"], problem["prefix"])
        with self.assertRaisesRegex(ValueError, "already observed"):  # the proposer loads its own checker copy
            proposer.observe(twice, 5, 1)

    def test_cli(self):
        case = NAMES["pilot"]
        run = subprocess.run([sys.executable, "-IB", str(ROOT / "verification" / "check_distinguish_models.py"),
                              str(FIXTURES / case["problem"]), str(FIXTURES / case["evidence"])],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "e.json"
            run = subprocess.run([sys.executable, "-IB", str(ROOT / "companions" / "discovery" / "distinguish_models.py"),
                                  "propose", str(FIXTURES / case["problem"]), "--out", str(out)],
                                 capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(out.read_bytes(), (FIXTURES / case["evidence"]).read_bytes())


class Inputs(unittest.TestCase):
    def test_refused_inputs(self):
        problem, _ = read(NAMES["pilot"])
        bad = [dict(problem, candidates=problem["candidates"][:1]),
               dict(problem, candidates=[problem["candidates"][0], dict(problem["candidates"][1], id="a")]),
               dict(problem, candidates=[problem["candidates"][0],
                                         {"id": "m", "model": {"matrix": [["1"]], "output": ["1"], "initial": ["1"]}}]),
               dict(problem, menu=[{"id": "q", "index": 4096, "cost": "1"}]),
               dict(problem, menu=[{"id": "q", "index": 2, "cost": "-1"}]),
               dict(problem, menu=problem["menu"] + [{"id": "q9", "index": 2, "cost": "1"}]),
               dict(problem, prefix=["0"]),
               dict(problem, observations=[[1, "1"]])]
        for doc in bad:
            with self.assertRaises(check.Rejected):
                check.read_problem(copy.deepcopy(doc))


if __name__ == "__main__":
    unittest.main()
