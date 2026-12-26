"""Noncommuting finite-model queries, independent replay and counterexamples."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "companions/discovery/operator_words.py"
EXAMPLE = SCRIPT.parent / "examples/operator-words.json"
spec = importlib.util.spec_from_file_location("_operator_words", SCRIPT)
producer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(producer)
check = producer.replay.check


class OperatorWords(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(EXAMPLE.read_bytes())

    def test_order_and_tie(self):
        e = producer.propose(self.p)
        self.assertEqual(e["chosen"]["score"], ["1/2", [0, 1], "forward"])
        self.assertEqual(e["predictions"][0]["values"], ["1", "0"])
        self.p["menu"][0]["cost"] = "1/3"
        with self.assertRaises(ValueError):
            check(self.p, e)
        e["problem_sha256"] = producer.c.digest(self.p)
        with self.assertRaises(ValueError):
            check(self.p, e)
        e = producer.propose(self.p)
        self.assertEqual(e["predictions"][0]["values"], ["0", "1"])
        self.p["menu"] = self.p["menu"][2:]
        self.assertEqual(producer.propose(self.p)["status"], "indistinguishable_on_menu")

    def test_forgery(self):
        e = producer.propose(self.p)
        for attack in (lambda x: x.update(scope="all words"),
                       lambda x: x["chosen"]["score"].__setitem__(1, [False, 1]),
                       lambda x: x["predictions"][0].update(values=["0", "1"]),
                       lambda x: x.update(predictions=x["predictions"][:1], evaluated=x["evaluated"][:1])):
            altered = deepcopy(e)
            attack(altered)
            with self.assertRaises(ValueError):
                check(self.p, altered)

    def test_minimax_and_budget(self):
        self.p["candidates"] = [
            {"id": str(i), "output": ["1"], "initial": ["1"], "operators": [[[str(i)]]]}
            for i in (-2, -1, 1, 2)]
        self.p["menu"] = [{"id": "even", "word": [0, 0], "cost": "0"}, {"id": "odd", "word": [0]}]
        self.assertEqual(producer.propose(self.p)["chosen"]["score"], [1, "1", [0], "odd"])
        self.assertEqual(producer.propose(self.p, work=0)["status"], "open")
        partial = producer.propose(self.p, work=4)
        self.assertEqual(partial["status"], "best_known")
        partial.update(status="optimal")
        with self.assertRaises(ValueError):
            check(self.p, partial)

    def test_observe(self):
        p = producer.observe(self.p, [0, 1], "1")
        self.assertEqual(producer.propose(p)["status"], "single_survivor")
        p = producer.observe(self.p, [0, 1], "3")
        self.assertEqual(p["observations"], [[[], "1"], [[0, 1], "3"]])
        e = producer.propose(p)
        self.assertEqual(e["status"], "no_survivor")
        self.assertEqual(e["unexplained"], [[[0, 1], "3"]])
        with self.assertRaises(ValueError):
            producer.observe(p, [0, 1], "1")

    def test_refusals(self):
        for bad in ({"word": [True]}, {"word": [-1]}, {"word": [2]}, {"word": [1]},
                    {"word": [1]*129}, {"id": "one"}, {"cost": "2/2"}, {"cost": "-1"}):
            p = deepcopy(self.p)
            p["menu"][0].update(bad)
            with self.assertRaises(ValueError):
                producer.propose(p)
        self.p["candidates"][0]["operators"].pop()
        with self.assertRaises(ValueError):
            producer.propose(self.p)

    def test_replay_cli(self):
        with tempfile.TemporaryDirectory() as work:
            e = Path(work) / "e.json"
            subprocess.check_call([sys.executable, "-IB", SCRIPT, "propose", EXAMPLE, "--out", e])
            result = subprocess.check_output([sys.executable, "-IB", ROOT / "verification/check_operator_words.py",
                                              EXAMPLE, e])
            self.assertTrue(json.loads(result)["checked"])
