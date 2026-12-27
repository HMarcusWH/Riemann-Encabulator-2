"""Checked post-reveal and fresh controls. Run with the theorem dependencies."""
from collections import Counter
import copy
import json
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lie_v2 import DATA, followup, replay, solve
from verify import check_ode


def diagonal(a, b, goal="separate"):
    return {"id": "test", "kind": "ode", "goal": goal, "u": [0, 0], "v": [3, -1],
            "f": [[[a, [1, 0]]], [[b, [0, 1]]]]}


class LieReplay(unittest.TestCase):
    def test_post_reveal(self):
        goals = {g["id"]: g for g in json.loads((DATA / "public.json").read_bytes())}
        results = followup()
        self.assertEqual(Counter(x["status"] for x in results.values()),
                         {"proved": 2, "impossible_in_class": 4})
        degrees = []
        for key, row in results.items():
            goal = goals[key]
            packet = json.loads(json.dumps(row["packet"]))
            self.assertEqual(replay(goal, packet), row["status"])
            with self.assertRaises(ValueError):
                replay(dict(goal, v=goal["u"]), packet)
            with self.assertRaises(ValueError):
                replay(goal, dict(packet, version="lie-polynomial-v1"))
            with self.assertRaises(ValueError):
                replay(goal, dict(packet, proof=dict(packet["proof"], extra=1)))
            if row["status"] == "proved":
                with self.assertRaises(ValueError):
                    check_ode(goal, packet["candidate"], packet["proof"])
                degrees.append(max(sum(e) for _, e in packet["candidate"]["terms"]))
                packet["candidate"]["terms"][0][0] = "0"
                with self.assertRaises(ValueError):
                    replay(goal, packet)
        self.assertEqual(sorted(degrees), [4, 5])

    def test_fresh_resonances_and_insufficient_budget(self):
        for a, b in ((2, -3), (3, -1), (-7, 28), (6, -9)):
            goal = diagonal(a, b)
            self.assertEqual(solve(goal)["status"], "proved")
            self.assertEqual(solve(goal, degree=3)["status"], "open")
        self.assertEqual(solve(diagonal(1, -5))["status"], "open")
        with self.assertRaises(ValueError):
            solve(diagonal(1, -5), 6)

    def test_fresh_negative_controls(self):
        for goal in (diagonal(-2, -5), diagonal(2, 5), diagonal(-2, 3, "decay")):
            result = solve(goal)
            self.assertEqual(result["status"], "impossible_in_class")
            bad = copy.deepcopy(result["packet"])
            if "weights" in bad["proof"]:
                bad["proof"]["weights"][0] *= -1
            else:
                bad["proof"]["axis"] = 0
            with self.assertRaises(ValueError):
                replay(goal, bad)
        self.assertEqual(solve(diagonal(-2, -5, "decay"))["status"], "open")
        with self.assertRaises(ValueError):
            solve(diagonal(True, -5))

    def test_stationary_coordinate(self):
        for terms in ([], [[2, [1]], [-2, [1]]]):
            goal = dict(diagonal(1, 1), f=[terms], u=[0], v=[1])
            self.assertEqual(solve(goal)["status"], "proved")
            self.assertEqual(solve(dict(goal, v=[0]))["status"], "open")

    def test_fresh_coupled_fields(self):
        for k in (3, 5, 11):
            field = [[[k, [0, 1]]], [[-k, [1, 0]]]]
            goal = dict(diagonal(1, 1), f=field)
            self.assertEqual(solve(dict(goal, goal="decay"))["status"], "impossible_in_class")
            self.assertEqual(solve(goal)["status"], "proved")
            field[1].append([-2*k, [3, 0]])
            self.assertEqual(solve(goal, degree=3)["status"], "open")
            self.assertEqual(solve(goal)["status"], "proved")


if __name__ == "__main__":
    unittest.main()
