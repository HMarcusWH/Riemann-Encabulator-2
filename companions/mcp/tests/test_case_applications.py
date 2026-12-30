"""Portable replay controls across application boundaries."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from encabulator_mcp import case_proposals, composition, registry, research_math, shtuka, studies, workflow_search

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "companions/discovery/examples"


def load(path):
    return json.loads(path.read_bytes())


def invoke(family, request):
    reply = subprocess.check_output([os.environ["ENCABULATOR_NATIVE"]],
                                    input=json.dumps(["solver/2" if family=="solver" else family, "solve", request]).encode())
    return json.loads(reply)["ok"]


def solver(goal, scope, claim):
    objective = dict(scope=scope, conclusion=claim, allowed_assumptions=[])
    answer = invoke("solver", dict(goal=goal, mode="auto", objective=objective,
                                  limits=dict(construct_work=1000000, replay_work=100000,
                                              max_bits=4096, max_attempts=1)))
    return answer["evidence"], objective


def trace_module():
    return research_math._engine().load_module(
        "_trace_application", registry.ROOT / "companions/discovery/trace_recurrence.py")


class Portable(unittest.TestCase):
    def test_exact_lookup_and_review_without_producer(self):
        registry.modules()
        with patch.dict(os.environ, {"ENCABULATOR_NATIVE": ""}):
            operations = shtuka.describe()["operations"]
            self.assertGreaterEqual(len(operations), 37)
            for name, spec in operations.items():
                with self.subTest(operation=name):
                    row, = workflow_search.search("solver", name)["candidates"]
                    self.assertEqual(row["guide"], "shtuka:" + name)
                    self.assertEqual(row["status"], "checker_only")
                    self.assertEqual(row["example"], spec["example"])
                    self.assertEqual(row["arguments"], dict(action="catalogue", operation=name))
                    registry.model("shtuka").model_validate(row["example"], strict=True)
            for alias, op in workflow_search.SHTUKA_TASKS.items():
                self.assertEqual(workflow_search.rank(alias), ["shtuka:" + op])
            self.assertEqual(workflow_search.rank("weather for weighted jets"), [])
            self.assertFalse(any(x.startswith("shtuka:") for x in workflow_search.rank("jet")))
            self.assertEqual(workflow_search.search("formal", "weighted jets")["candidates"][0]["status"],
                             "reconnect")

    def test_review_never_starts_a_producer(self):
        registry.modules()
        with patch.object(shtuka, "producer_available", side_effect=AssertionError("producer probe")):
            for query in ("independent absolute shtuka review", "review jets_lift", "check schur_pages"):
                row, = workflow_search.search("solver", query)["candidates"]
                self.assertEqual(row["status"], "checker_only")
                self.assertTrue(row["actions"]["check"])

    def test_trace_scopes_memory_and_exact_target(self):
        trace = trace_module()
        goal = load(EXAMPLES / "trace-recurrence.json")
        identity = dict(goal, scope="given_initial_state", initial=[["1","0"],["0","1"]])
        proof, _ = trace.propose(identity)
        self.assertEqual(trace.judge.check_trace(identity, proof)["law"]["taps"], ["-1", "1"])
        bank = trace.remember(identity, proof)
        target = dict(goal, memory=bank)
        answer = case_proposals.case_propose("trace_recurrence", target)
        self.assertTrue(answer["route"]["memory_hit"])
        self.assertEqual(answer["conclusion"]["law"]["taps"], ["-1", "0", "1"])
        # A law which works only for the identity start must fail on the full model.
        wrong = deepcopy(answer["evidence"])
        wrong["recurrence"]["law"]["taps"] = ["-1", "1"]
        with self.assertRaisesRegex(ValueError, "model replay failed"):
            trace.judge.check_trace(target, wrong)
        with self.assertRaisesRegex(ValueError, "stale"):
            trace.propose(dict(target, probe=1))
        bad = deepcopy(target)
        bad["memory"]["evidence"]["recurrence"]["law"]["taps"] = ["0", "1"]
        with self.assertRaises(ValueError):
            trace.propose(bad)
        self.assertIsNone(trace.propose(dict(goal, degree_cap=1))[0])
        universal, _ = trace.propose(goal)
        second = dict(identity, memory=trace.remember(goal, universal))
        fresh, route = trace.propose(second)
        self.assertFalse(route["memory_hit"])
        self.assertEqual(trace.judge.check_trace(second, fresh)["law"]["taps"], ["-1", "1"])

    def test_trace_parent_identity(self):
        rc = research_math._engine()
        goal = load(EXAMPLES / "trace-recurrence.json")
        question = dict(operation="trace_transport", data=goal["action"])
        parent = dict(id="action", adapter="shtuka", goal=question, evidence=goal["transport"])
        edge = dict(id="action", conclusion="shtuka", transformation="observe", role="inference",
                    rule="trace_action_v1")
        goal["parent_digests"] = [
            dict(id="action", goal_sha256=sha256(rc.canonical(question)).hexdigest(),
                 evidence_sha256=sha256(rc.canonical(goal["transport"])).hexdigest())]
        proof, _ = trace_module().propose(goal)
        child = dict(id="law", adapter="trace_recurrence", goal=goal, evidence=proof,
                     parents=[edge], expected_parents=[edge], objective=dict(
                         scope="all_states", conclusion=dict(minimal=True), allowed_assumptions=[]))
        good = research_math.case_replay([child, parent], requested=["law"])
        self.assertTrue(good["objectives"]["complete"], good)
        # Rebuild a valid model proof but bind its incoming edge to a different parent.
        goal["parent_digests"][0]["evidence_sha256"] = "0"*64
        child["evidence"], _ = trace_module().propose(goal)
        bad = research_math.case_replay([child, parent], requested=["law"])
        self.assertFalse(bad["objectives"]["complete"])
        self.assertIn("different ordered", bad["nodes"][-1]["first_failure"])

    def test_study_scope(self):
        with patch.dict(os.environ, {"ENCABULATOR_SOURCE": str(ROOT)}):
            metadata = studies.replay_study("autonomous")["study"]
            self.assertEqual((metadata["original_cases"], metadata["strict_successes"],
                              metadata["possible_reductions"], metadata["original_order_disagreements"]),
                             (72, 46, 61, 17))
            self.assertEqual(metadata["execution"], "recorded_replay")
            self.assertFalse(metadata["new_holdout"] or metadata["general_gain_established"])
            self.assertIn("shtuka", studies.readable_collections())
            self.assertEqual(len(studies._KITS), 7)


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "native producer")
class CrossChecks(unittest.TestCase):
    def test_taylor_bands_are_the_checked_parent(self):
        rc = research_math._engine()
        source = shtuka.describe("jets_lift")["operations"]["jets_lift"]["example"]["data"]
        goal = dict(operation="jets_lift", data=source)
        lift = invoke("shtuka", goal)
        parent = dict(id="lift", adapter="shtuka", goal=goal, evidence=lift)
        edge = dict(id="lift", conclusion="shtuka", role="inference",
                    transformation="profile", rule="shtuka_lift_v1")
        profile = dict(operation="bands_profile", data=dict(bands=lift["result"]["bands"]))
        observed = invoke("shtuka", profile)
        profile["parent_digests"] = [
            dict(id="lift", goal_sha256=sha256(rc.canonical(goal)).hexdigest(),
                 evidence_sha256=sha256(rc.canonical(lift)).hexdigest())]
        child = dict(id="profile", adapter="shtuka", goal=profile, evidence=observed,
                     parents=[edge], expected_parents=[edge], objective=dict(
                         scope="finite_shtuka", conclusion=dict(weight="9"), allowed_assumptions=[]))
        outcome = research_math.case_replay([parent, child], requested=["profile"])
        self.assertTrue(outcome["objectives"]["complete"])
        # A second independently valid profile has no implication from this lift.
        different = dict(operation="bands_profile", data=shtuka.describe("bands_profile")[
            "operations"]["bands_profile"]["example"]["data"])
        child["evidence"] = invoke("shtuka", different)
        child["goal"] = dict(different, parent_digests=profile["parent_digests"])
        refused = research_math.case_replay([parent, child], requested=["profile"])
        self.assertEqual(refused["nodes"][-1]["inference"], "unproved")
        self.assertIn("different lifted bands",refused["nodes"][-1]["first_failure"])

    def test_application_operands_and_metrics(self):
        for op in ("compressed_tower", "select_candidates"):
            raw = deepcopy(shtuka.describe(op)["operations"][op]["example"]["data"])
            goal = dict(operation=op, data=raw)
            ev = invoke("shtuka", goal)
            claim = dict(operation=op)
            objective = dict(scope="finite_shtuka", conclusion=claim, allowed_assumptions=[])
            node = dict(id="app", adapter="shtuka", goal=goal, evidence=ev, objective=objective)
            good = research_math.case_replay([node])
            self.assertTrue(good["objectives"]["complete"])
            if op == "compressed_tower":
                self.assertIn("theorem_8_2", good["source_obligations"]["app"])
                altered = deepcopy(node)
                altered["goal"]["data"]["block"] += 1
                self.assertFalse(research_math.case_replay([altered])["replayed"])
                raw["source"]["rhs"][0] = "1"
                self.assertFalse(research_math.case_replay([node])["replayed"])
            else:
                claim["metric"] = ev["result"]["metric"]
                self.assertTrue(research_math.case_replay([node])["objectives"]["complete"])
                claim["metric"] = "different_metric"
                self.assertFalse(research_math.case_replay([node])["objectives"]["complete"])

    def test_word_order_and_rational_rescaling(self):
        trace = trace_module()
        base = load(EXAMPLES / "trace-recurrence.json")
        for generators, product, expected in (
                ([[["1","0"],["1","1"]], [["0","1"],["1","0"]]], [["0","1"],["1","1"]], None),
                ([[["2","0"],["0","1"]]], [["2","0"],["0","1"]], ["-2", "1"])):
            action = dict(base["action"], conjugator=product, source=[[["0","1"],["0","0"]]])
            transport = invoke("shtuka", dict(operation="trace_transport", data=action))
            g = dict(base, action=action, transport=transport,
                     generators=generators, word=list(range(len(generators))))
            proof, _ = trace.propose(g)
            checked = trace.judge.check_trace(g, proof)
            if expected:
                self.assertEqual(checked["law"]["taps"], expected)
                self.assertEqual(checked["operator_scale"], "2")
            else:
                with self.assertRaisesRegex(ValueError, "generator order"):
                    trace.propose(dict(g, word=[1, 0]))

    def test_local_claims_show_conditions_and_deny_promotion(self):
        for path, adapter, scope, claim, field, label in (
                ("homological/boardman_whole", "convergence_strong", "tower_diagnostic",
                 {"translated_strong": True}, "source_obligations", "theorem_8_2"),
                ("zeta/gain_contradiction", "witness_compare", "conditional_comparison",
                 {"bounds_incompatible": True}, "external_hypotheses", "fixed_field_data")):
            goal = load(ROOT / "companions/solver/examples" / (path + ".json"))
            evidence, objective = solver(goal, scope, claim)
            node = dict(id="local", adapter=adapter, goal=goal, evidence=evidence, objective=objective)
            answer = research_math.case_replay([node])
            self.assertTrue(answer["objectives"]["complete"])
            self.assertIn(label, answer[field]["local"])
            facts = answer["nodes"][0]["dependency_provenance"]
            self.assertTrue(all(item["node"] == "local" for item in facts))
            if field == "external_hypotheses":
                self.assertEqual(len(facts), 4)
                objective["allowed_hypotheses"] = []
            else:
                objective["allowed_source_obligations"] = []
            self.assertFalse(research_math.case_replay([node])["objectives"]["complete"])
            objective["conclusion"]["unconditional"] = True
            self.assertFalse(research_math.case_replay([node])["objectives"]["complete"])

    def test_finite_literal_full_overlap_and_mutations(self):
        graph = composition._graphs()
        args = load(EXAMPLES / "compare-literal-energy.json")
        for level in range(2, 6):
            lo, hi = level**2, level**3
            goal = dict(args["goal"], level=level)
            ev, _ = solver(goal, "finite_dyadic_window", dict(level=level))
            params = dict(args, goal=goal, evidence=ev, level=level, window=[lo,hi])
            plan = dict(format=graph.GRAPH, target="comparison", nodes=[
                dict(id="literal", goal=dict(kind="literal-ramp-energy",lower=lo, upper=hi)),
                dict(id="comparison", rule="compare-literal-energy", parents=["literal"], parameters=params)])
            evidence, _ = graph.construct(plan)
            conclusion = graph.verify(plan, evidence)["conclusion"]
            self.assertTrue(conclusion["contained"])
            self.assertEqual(len(conclusion["source_obligations"]), 3)
        for key, value in (("source", "different"), ("level", 4), ("window", [4,8]), ("quantity","energy")):
            altered = deepcopy(plan)
            altered["nodes"][1]["parameters"][key] = value
            with self.assertRaises(ValueError):
                graph.construct(altered)
        row = params["evidence"]["result"]["conclusion"]
        row["diagonal"], row["energy"] = row["energy"], row["diagonal"]
        with self.assertRaises(ValueError):
            graph.construct(plan)
