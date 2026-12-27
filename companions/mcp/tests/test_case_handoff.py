"""One reviewer can independently replay, challenge and continue a research case."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from encabulator_mcp import composition, research_math as api
from encabulator_mcp.case_proposals import case_propose
from encabulator_mcp.registry import ROOT


rc = api._engine()
law_support = rc.load_module("_law_digest", ROOT / "verification/check_law_support.py")
MODEL = dict(matrix=[["2", "0"], ["0", "3"]], output=["1", "1"], initial=["1", "1"])
TAPS = ["6", "-5", "1"]
ROUTE = "encabulator/recurrence-route-problem-v1"


def law(nid, scope="given_initial_state", model=MODEL):
    goal = dict(format=ROUTE, scope=scope, degree_cap=2)
    if scope == "samples":
        goal["samples"] = ["2", "5", "13", "35", "97", "275"]
    else:
        goal["model"] = model
    digest = rc.sha256(rc.canonical(goal))
    evidence = dict(format="encabulator/recurrence-route-v1", scope=scope, problem_sha256=law_support.digest(goal),
                    assumptions=[], law=dict(taps=TAPS))
    objective = dict(scope=scope, conclusion=dict(status="verified", minimal=True), allowed_assumptions=[])
    return dict(id=nid, adapter="recurrence_route", goal=goal, evidence=evidence, objective=objective,
                expected_goal_sha256=digest)


def link(parent, child, rule):
    edges = [dict(id=parent["id"], conclusion=parent["adapter"], transformation="use parent",
                  role="inference", rule=rule)]
    return dict(child, parents=edges, expected_parents=deepcopy(edges))


class Handoff(unittest.TestCase):
    def test_scopes_and_minimality(self):
        sample = law("prefix", "samples")
        sample["objective"]["scope"] = "all_states"
        state = law("state", model=dict(MODEL, initial=["1", "0"]))
        result = api.case_replay([sample, state, law("full", "all_states"), law("both")])
        self.assertTrue(result["replayed"])
        self.assertEqual(result["objectives"], dict(met=["full", "both"], unmet=["prefix", "state"],
                                                   complete=False, unspecified=[]))
        prefix, inactive, *_ = result["nodes"]
        self.assertEqual(prefix["verified_scope"], "samples")
        self.assertFalse(inactive["objective"]["minimal"])
        # A verified relation and an explicit goal can disagree.
        changed = law("state", model=dict(MODEL, initial=["1", "0"]))
        changed["expected_goal_sha256"] = law("state")["expected_goal_sha256"]
        self.assertFalse(api.case_replay([changed])["replayed"])

    def test_inference_is_checked_and_independently_bound(self):
        parent = law("source", "all_states")
        child = link(parent, law("target"), "specialize_law")
        self.assertTrue(api.case_replay([parent, child])["objectives"]["complete"])
        for bad in (dict(child, parents=[]), dict(child, expected_parents=[]),
                    link(parent, law("target"), "trust_me"),
                    link(parent, law("target", model=dict(MODEL, output=["2", "1"])), "specialize_law")):
            report = api.case_replay([parent, bad], requested=["target"])
            self.assertFalse(report["objectives"]["complete"])
            row = report["nodes"][-1]
            self.assertEqual(row["status"], "own_claim_only")
            self.assertEqual(row["conclusion"]["status"], "verified")
            self.assertEqual(row["inference"], "unproved")
        unbound = deepcopy(child)
        del unbound["expected_parents"]
        self.assertFalse(api.case_replay([parent, unbound])["replayed"])

    def test_hints_and_scheduling(self):
        wrong = law("wrong")
        wrong["evidence"]["law"] = {"taps": ["-2", "1"]}
        edge = dict(id="wrong", transformation="motivation", conclusion="recurrence_route", role="hint")
        child = dict(law("orbit"), parents=[edge])
        self.assertTrue(api.case_replay([wrong, child], requested=["orbit"])["objectives"]["complete"])
        edge["role"] = "schedule"
        self.assertFalse(api.case_replay([wrong, child], requested=["orbit"])["replayed"])

    def test_gain_requires_same_model_and_an_actual_cap(self):
        goal = rc.strict_json((ROOT / "companions/discovery/examples/gain-exclusion.json").read_bytes(), "gain")

        def gain(name, goal):
            proof = case_propose("gain_exclusion", goal)
            premise = "excess-implies-cap-for-model-" + rc.sha256(rc.canonical(goal))
            return dict(id=name, adapter="gain_exclusion", goal=goal, evidence=proof["evidence"],
                        allowed_assumptions=[premise], objective=dict(scope="integer_progression",
                            conclusion={"status": "gain_separated"}, allowed_assumptions=[]))

        parent = gain("strong", goal)
        for change in ({}, {"charge": ["0", "1/4"]}, {"stride": 3}, {"family": "another"},
                       {"admissibility": [["0"]]}, {"cap": "6"}, {"epsilon": "2"}):
            weak = gain("weak", dict(dict(goal, epsilon="1/2"), **change))
            weak["allowed_assumptions"] += parent["allowed_assumptions"]
            child = link(parent, weak, "gain_tail")
            result = api.case_replay([parent, child], requested=["weak"])
            self.assertFalse(result["objectives"]["complete"])
            self.assertEqual(result["replayed"], not change, change)
            if not change:
                self.assertEqual(result["conditional"], ["weak"])
                self.assertEqual(result["nodes"][-1]["inference"], "checked")
        lift_goal = dict(format="encabulator/simultaneous-lifts-v1", cells=[[["1"]]], thresholds=["1"])
        lift = dict(id="lift", adapter="simultaneous_lifts", goal=lift_goal,
                    evidence=case_propose("simultaneous_lifts", lift_goal)["evidence"])
        bad = api.case_replay([lift, link(lift, parent, "gain_tail")])
        self.assertEqual(bad["unresolved"], ["strong"])
        self.assertIn("excess-implies-cap", bad["nodes"][-1]["outstanding"][0])

    def test_counterexample_fulfils_refutation_objective(self):
        goal = dict(format="encabulator/simultaneous-lifts-v1", cells=[[["0"]]], thresholds=["1"])
        node = dict(id="no", adapter="simultaneous_lifts", goal=goal,
                    evidence=case_propose("simultaneous_lifts", goal)["evidence"],
                    objective=dict(scope="finite_scenarios", allowed_assumptions=[],
                                   conclusion={"status": "no_common_lift"}))
        self.assertTrue(api.case_replay([node])["objectives"]["complete"])
        node["objective"]["conclusion"]["status"] = "common_lift"
        self.assertFalse(api.case_replay([node])["objectives"]["complete"])

    def test_from_saved_inline_request_to_another_reviewer(self):
        node = law("new")
        wanted = dict(adapter="recurrence_route", goal_sha256=rc.sha256(rc.canonical(node["goal"])),
                      allowed_assumptions=[], objective=dict(scope="given_initial_state",
                      allowed_assumptions=[], conclusion={"status": "verified", "minimal": True}))
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            request, expect = root / "request.json", root / "expected.json"
            request.write_bytes(rc.canonical(dict(nodes=[node])))
            expect.write_bytes(rc.canonical(dict(format=rc.EXPECTED, nodes={"new": wanted}, requested=["new"])))
            report = rc.handoff(request, expect, root / "case", "researcher-one")
            self.assertTrue(report["objectives"]["complete"])
            (root / "case").rename(root / "review")
            request.unlink()
            check = rc.check_case(root / "review", expect)
            self.assertEqual(report["objectives"], check["objectives"])
            # Inline evidence must never be treated as an offline file reference.
            request.write_bytes(rc.canonical(dict(nodes=[dict(node, evidence={"file": str(expect)})])))
            with self.assertRaises(rc.CaseError):
                rc.handoff(request, expect, root / "refused", "researcher-one")

    def test_convention_conversion_on_noncommuting_operators(self):
        ops = [[["1", "1"], ["0", "1"]], [["1", "0"], ["1", "1"]]]
        problem = dict(kind="observable", dimension=2, operators=ops, target=["1", "0"], word=[0, 1],
                       rows=[["1", "0"], ["0", "1"]], rhs=["1", "0"])
        order = composition.convert_convention("observable_word", problem["word"])
        slots = dict(kind="orderedWordSumV1", dimension=2, initial=["1", "0"], operators=ops, masks=order["values"])

        def replay(goal):
            solve = composition.search_strategy(goal)
            return composition.replay_strategy(goal, solve["evidence"])["result"]["value"]

        self.assertEqual(replay(problem), "2")
        self.assertEqual(replay(slots)[0], "2")
        self.assertEqual(replay(dict(slots, masks=[[0], [1]]))[0], "1")
        for value in (order, composition.convert_convention("monic_taps", TAPS)):
            back = composition.convert_convention(value["convention"], value["values"])
            self.assertEqual(back["values"], value["source"]["values"])
        self.assertEqual(composition.convert_convention("monic_taps", TAPS)["values"], ["-6", "5"])
        for name, value in (("chronological_slots", [[0, 1]]), ("monic_taps", ["1", "-1"]),
                            ("observable_word", [True]), ("recurrence_coefficients", ["2/4"])):
            with self.assertRaises(ValueError):
                composition.convert_convention(name, value)


if __name__ == "__main__":
    unittest.main()
