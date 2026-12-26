"""Issue #52 M2, B2, U9c and the W3 portion of R10."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "qa" / "integration" / "beilinson-soule" / "trace"
sys.path[:0] = [str(ROOT / "verification"), str(ROOT / "companions" / "discovery")]
import enlargement  # noqa: E402
import induction  # noqa: E402
from check_enlargement import check_sequence  # noqa: E402
from check_induction import GOAL, check_obligations  # noqa: E402
from check_pivot_trace import check_trace, doc, linear  # noqa: E402
from check_w3_trace import RULE, check_unit_rule, check_w3_trace, unit_windows  # noqa: E402


def campaign():
    return json.loads((FIXTURES / "campaign22.json").read_bytes())


def samples():
    return json.loads((FIXTURES / "w3.json").read_bytes())


class Enlargement(unittest.TestCase):
    def test_detector_and_correction(self):
        c = campaign()
        goal = c["goal"]
        stages = check_sequence(goal, c["evidence"])["stages"]
        self.assertEqual([s["residual_dimension"] for s in stages], [1,0])
        self.assertEqual(stages[1]["stale_duals"], [0])
        hits = stages[1]["obstruction_pairings"]
        self.assertTrue(hits)
        for hit in hits:
            self.assertIn(hit["relation"], goal["transitions"][0]["added_relations"])
            self.assertNotEqual(hit["pairing"], "0")
        before, after = goal["stages"]
        B, C = [linear.Matrix(s["S"]) for s in (before,after)]
        rows = goal["transitions"][0]["rows"]
        v = linear.sparse(c["detector"], C.columns)
        self.assertEqual(len(c["detector"]), 4)
        self.assertEqual(len(c["correction"]), 37)
        self.assertEqual(len(after["T"]["entries"]), 26)
        exterior = set(range(C.rows))-set(rows)
        self.assertEqual(len(exterior), 54)
        image = C.apply(v)
        self.assertFalse(any(image[i] for i in exterior))
        b = linear.Matrix(before["T"]).apply([1])
        correction = B.apply(linear.sparse(c["correction"], B.columns))
        self.assertNotEqual(correction, [0]*B.rows)
        self.assertEqual(b, [image[j]/2+c for j,c in zip(rows,correction)])
        path = FIXTURES.parent
        self.assertFalse(any(linear.Matrix(json.loads((path/"campaign22-D.json").read_bytes())).apply(v)))
        self.assertEqual(linear.dot(v, linear.vector(json.loads((path/"campaign22-z.json").read_bytes()),
                                                   C.columns)), 2)

    def test_cropped_and_corrupt(self):
        for mutation in ("duplicate", "exterior", "cut", "stale", "forged"):
            case = campaign()
            goal = case["goal"]
            evidence = case["evidence"]
            move = goal["transitions"][0]
            if mutation == "duplicate":
                move["rows"][0] = move["rows"][1]
            elif mutation == "exterior":
                outside = min(set(range(156))-set(move["rows"]))
                col = goal["stages"][1]["S"]["entries"]
                col.append([outside,move["relations"][0],"1"])
                col.sort()
            elif mutation == "cut":
                evidence["certificates"].pop()
            elif mutation == "stale":
                evidence["certificates"][1] = evidence["certificates"][0]
            else:
                evidence["certificates"][1]["certificate"]["X"]["entries"].pop()
            with self.assertRaises(ValueError):
                check_sequence(goal,evidence)

    def test_exhausted(self):
        report = enlargement.run(campaign()["goal"], "unavailable", 0)
        self.assertEqual(report["aborted"],0)
        self.assertIsNone(report["completed"])

    def test_installed_when_selected(self):
        if not os.environ.get("ENCABULATOR_LINEAR"):
            return
        binary = os.environ["ENCABULATOR_LINEAR"]
        goal = campaign()["goal"]
        report = enlargement.run(goal, binary, 10**9)
        self.assertIsNone(report["aborted"])
        self.assertEqual(report["completed"]["stages"][-1]["residual_dimension"],0)
        for case in samples()[2:4]:
            result = enlargement.run(unit_windows(case), binary, 10**9)
            self.assertEqual([s["residual_dimension"] for s in result["completed"]["stages"]],[1,0])
        prefix = enlargement.run(dict(goal, stages=goal["stages"][:1], transitions=[]), binary, 10**9)
        left = enlargement.run(goal, binary, 10**9-prefix["remaining_work"])
        self.assertEqual(left["aborted"],1)
        self.assertEqual(left["completed"]["last_completed"],0)


class Trace(unittest.TestCase):
    def test_atomic_group(self):
        goal = dict(rows=["a","b"], origins=["first","second","base"], rank=2,
                    S=doc(2,3,[(0,0,1),(1,0,1),(1,1,-1),(0,2,1)]), target=[[0,"2"]],
                    phases=["span"], order=[[0,0],[0,1]], J=None, base=2, children={},
                    max_support=3, max_denominator=1)
        proof = dict(steps=[dict(phase="span", coefficients=[[0,"2"],[1,"2"]], children=[])], base=[], children={})
        self.assertEqual(check_trace(goal,proof)["steps"],1)
        # Exact same final coefficients in two steps, but the first increases the level.
        proof["steps"] = [dict(phase="span",coefficients=[[j,"2"]],children=[]) for j in (0,1)]
        with self.assertRaisesRegex(ValueError,"step 0"):
            check_trace(goal,proof)
        proof.update(steps=[], base=[[2,"2"]])
        self.assertEqual(check_trace(goal,proof)["coefficients"],[[2,"2"]])
        with self.assertRaises(ValueError):
            check_trace(dict(goal,J=doc(1,2,[(0,0,1)])),proof)

    def test_recursive(self):
        goal = induction.path_goal(1)
        proof = induction.seeds(2)[1]["proof"]
        root = dict(goal,rank=1,children={"slice":dict(goal=goal,rows=[0,1],columns=[0],phase="tail")})
        step = dict(phase="tail",coefficients=[],children=["slice"])
        tree = dict(children={"slice":proof},steps=[step],base=[])
        self.assertEqual(check_trace(root,tree)["steps"],2)
        for changes in (dict(rank=0),dict(origins=["r3"]),dict(max_support=0)):
            with self.assertRaises(ValueError):
                check_trace(dict(root,**changes),tree)
        for refs in ([],["slice","slice"],["other"]):
            with self.assertRaises(ValueError):
                check_trace(root,dict(tree,steps=[dict(step,children=refs)]))

    def test_replay_unit_rule(self):
        for case in samples()[2:4]:
            self.assertTrue(check_unit_rule(RULE,case,100000)["checked"])
            self.assertEqual(check_unit_rule(RULE,case,0)["status"],"inconclusive")
            with self.assertRaises(ValueError):
                check_unit_rule(dict(RULE,expansion="projected"),case,100000)
            shifted = deepcopy(case)
            for e, value in shifted["goal"]["target"]:
                for X in e:
                    for a in X:
                        a[0] += 7
            for step in shifted["evidence"]["steps"]:
                for q,v in step.get("terms",[]):
                    for a in q:
                        a[0] += 7
                for child in step.get("children",[]):
                    child["slice"] += 7
            self.assertTrue(check_unit_rule(RULE,shifted,100000)["checked"])
            shifted["evidence"]["steps"][1]["terms"].pop()
            with self.assertRaises(ValueError):
                check_unit_rule(RULE,shifted,100000)

    def test_actual_groups(self):
        for case in samples():
            self.assertTrue(check_w3_trace(**case)["checked"])
        binary, _, unit, held, high, six, grouped, wedge, child, rescue = samples()
        self.assertEqual(len(six["evidence"]["steps"][0]["terms"]),6)
        for case in (unit,held,grouped):
            self.assertEqual(case["evidence"]["steps"][-1]["phase"],"slices")
            # Projected unit may already be solved. Span-zero remainder still needs its correction.
            case["evidence"]["steps"].pop()
        binary["evidence"]["steps"][0]["key"][1] += 1
        high["evidence"]["steps"][0]["terms"][0][1] = "2"
        six["evidence"]["steps"][0]["terms"].pop()
        wedge["evidence"]["steps"][0]["phase"] = "unit"
        child["evidence"]["steps"][0]["children"].clear()
        rescue["goal"]["window"] = [0,0]
        for case in (binary,unit,held,high,six,grouped,wedge,child,rescue):
            with self.assertRaises(ValueError):
                check_w3_trace(**case)


class Induction(unittest.TestCase):
    def test_source_only(self):
        evidence = induction.extract(induction.seeds(8), "a"*40)
        report = check_obligations(GOAL,evidence)
        self.assertFalse(report["kernel_general_closed"])
        self.assertEqual(report["finite_checked"], list(range(8)))
        for key,value in (("pad",0),("child","n+2"),("shifts",[0,0]),("direction","projection")):
            with self.assertRaises(ValueError):
                check_obligations(GOAL, dict(evidence,branch=dict(evidence["branch"],**{key:value})))
        for changes in (dict(bases=[0]), dict(obligations=evidence["obligations"][:-1]),
                        dict(seeds=evidence["seeds"][1:]),dict(kernel_general_closed=True)):
            with self.assertRaises(ValueError):
                check_obligations(GOAL,dict(evidence,**changes))
        with self.assertRaises(ValueError):
            induction.kernel("lean",induction.SOURCE,"different")
        with patch("induction.subprocess.check_output",return_value="Lean 4.37.1"):
            with self.assertRaisesRegex(ValueError,"environment"):
                induction.kernel("lean",induction.SOURCE,induction.STATEMENT)


if __name__ == "__main__":
    unittest.main()
