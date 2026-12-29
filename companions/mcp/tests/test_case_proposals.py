"""Round-trip the registered proposals with the installed replay adapters."""
import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest
from typing import get_args

from encabulator_mcp import case_proposals, limits, registry, research_math, worker
from encabulator_mcp.failures import Code, ToolFailure

CHECKOUT = Path(__file__).resolve().parents[3]
BS = CHECKOUT / "qa/integration/beilinson-soule"
DISCOVERY = CHECKOUT / "companions/discovery/examples"
CASES = CHECKOUT / "qa/integration/research-capabilities"
NATIVE = {"support_enlargement", "cubical_lift"}


def read(path):
    return json.loads(path.read_bytes())


def fixtures():
    """Only the goals come from the checkout. Load pilot constructors from the runtime under test."""
    rc = research_math._engine()

    def module(key):
        return rc.load_module("_test_" + key, registry.ROOT / "companions/discovery" / (key + ".py"))

    path = module("induction")
    campaign = read(BS / "trace/campaign22.json")
    joint = next(node for node in read(CASES / "cases/plans/bs10-11.json")["nodes"] if node["id"] == "joint")
    goals = {
        "gain_exclusion": read(DISCOVERY / "gain-exclusion.json"),
        "simultaneous_lifts": read(DISCOVERY / "simultaneous-lifts.json"),
        "flag_descent": read(BS / "flag-descent/joint.goal.json"),
        "trace_recurrence": read(DISCOVERY / "trace-recurrence.json"),
        "recurrence_route": read(DISCOVERY / "recurrence-route.json"),
        "operator_words": read(DISCOVERY / "operator-words.json"),
        "law_min_support": read(CASES / "laws/problems/pilot-cap3.json"),
        "distinguish_models": read(CASES / "observations/problems/pilot.json"),
        "graph_chain_translate": module("graph_chain").pilot(3),
        "prime_transfer": module("prime_transfer").pilot(4, quadratic=True),
        "disjoint_translate_rank": read(CASES / "cases/inputs/translate.goal.json"),
        "integer_sum_window": read(BS / "integer-window/L1000000-R1000000-full.goal.json"),
        "graph_periods": read(BS / "graph-periods/af5-small-control.goal.json"),
        "signed_cubical_trace": {"problem": read(BS / "cubical/pilot-first.problem.json")},
        "laurent_product": read(BS / "laurent/D.goal.json"),
        "joint_face_cancellation": joint["goal"],
        "descent_witness": read(BS / "descent/defect4-prepend.witness.json"),
        "support_enlargement": campaign["goal"],
        "cubical_lift": read(BS / "cubical-lift/goal.json"),
        "reduction_obligations": path.GOAL,
    }
    out = {k: {"adapter": k, "goal": v} for k, v in goals.items()}
    out["reduction_obligations"].update(seeds=path.seeds(4), source_revision=campaign["pin"])
    return out


def call(name, **args):
    registry.modules()
    valid = registry.model(name).model_validate(args, strict=True)
    return registry.TOOLS[name](**valid.model_dump())


# Pin actual conclusions independently of the proposal. Each value names a required
# subset of fields in the replayed result. The expected premises are tested separately.
EXPECTED = {
    "gain_exclusion": {"status": "gain_separated", "first_scale": 7, "gain_at_least": "6"},
    "simultaneous_lifts": {"status": "common_lift", "choices": [1, 1]},
    "flag_descent": {"status": "filled", "upper_rows": 1, "support": 2},
    "trace_recurrence": {"minimal": True, "law": {"taps": ["-1", "0", "1"]}},
    "recurrence_route": {"status": "verified", "law": {"taps": ["-2", "1"]}},
    "operator_words": {"chosen": "forward", "score": ["1/2", [0, 1], "forward"]},
    "law_min_support": {"status": "optimal", "subsets_checked": 7},
    "distinguish_models": {"chosen": "q5", "basis": "conditional_on_candidate_law"},
    "graph_chain_translate": {"r_n": 0, "inputs": 2, "conclusion": "matrix_only"},
    "prime_transfer": {"r_n": 0, "inputs": 1, "conclusion": "matrix_only"},
    "disjoint_translate_rank": {"r_n": 0, "conclusion": "conditional"},
    "integer_sum_window": {"value": "156248250007124987500008", "comparison": "formula-only"},
    "graph_periods": {"descent": True, "target_zero": False, "image_dimension": 1},
    "signed_cubical_trace": {"type": "cubical-reduced", "collected_support": 2},
    "laurent_product": {"type": "laurent-expand", "terms": 153},
    "joint_face_cancellation": {"status": "joint_cancellation_only", "extra_directions": 1},
    "descent_witness": {"rule": "defect4_prepend", "status": "reduced", "max_output_defect": 3},
    "support_enlargement": {"last_completed": 1, "checked": True},
    "cubical_lift": {"status": "reduced", "BS_zero": True},
    "reduction_obligations": {"finite_checked": [0, 1, 2, 3], "kernel_general_closed": False},
}
PREMISES = {
    "gain_exclusion": 1, "flag_descent": 1,
    "graph_chain_translate": 4, "prime_transfer": 4, "disjoint_translate_rank": 1,
    "integer_sum_window": 1, "signed_cubical_trace": 2, "descent_witness": 3, "cubical_lift": 2,
    "reduction_obligations": 9,
}


class Proposals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = fixtures()

    def test_inventory(self):
        names = set(get_args(case_proposals.Adapter))
        self.assertEqual(set(self.inputs), names)
        self.assertEqual(set(EXPECTED), names)
        catalog = call("case_adapters")["adapters"]
        self.assertEqual({row["adapter"] for row in catalog if row["generator"] == "case_propose"}, names)

    def verify(self, name):
        args = deepcopy(self.inputs[name])
        goal = deepcopy(args["goal"])
        proposal = call("case_propose", **args)
        self.assertEqual((proposal["status"], proposal["checked"]), ("checked", True))
        self.assertEqual(proposal["delivery"]["status"], "inline")
        self.assertEqual(goal, args["goal"])
        premises = proposal["assumptions"]
        self.assertEqual(len(premises), PREMISES.get(name, 0))
        node = dict(id="proposal", adapter=name, goal=goal, evidence=proposal["evidence"], allowed_assumptions=premises)
        self.assertEqual(proposal["delivery"]["replay_bytes"],
                         limits.call_bytes("case_replay", dict(nodes=[node], requested=None, max_work=100_000)))
        node["expected_conclusion"] = EXPECTED[name]
        result = call("case_replay", nodes=[node])
        self.assertTrue(result["replayed"], result["nodes"])
        self.assertEqual(result["conditional" if premises else "established"], ["proposal"])
        row = result["nodes"][0]
        self.assertEqual(row["conclusion"], proposal["conclusion"])
        self.assertEqual(row["outstanding"], sorted(set(premises)))
        if premises:
            refused = call("case_replay", nodes=[dict(node, allowed_assumptions=premises[1:])])
            self.assertEqual(refused["unresolved"], ["proposal"])
            self.assertIn("assumptions not allowed", refused["nodes"][0]["first_failure"])
        return row["conclusion"]

    def test_portable(self):
        for name in sorted(set(self.inputs) - NATIVE):
            with self.subTest(adapter=name):
                self.verify(name)

    def test_native(self):
        for name in sorted(NATIVE):
            with self.subTest(adapter=name):
                if not os.environ.get("ENCABULATOR_NATIVE"):
                    with self.assertRaises(ToolFailure) as error:
                        call("case_propose", **self.inputs[name])
                    self.assertEqual(error.exception.code, Code.UNAVAILABLE)
                    continue
                result = self.verify(name)
                stages = result.get("r2", result)["stages"]
                self.assertEqual([s["residual_dimension"] for s in stages], [1, 0])
                self.assertEqual(stages[1]["stale_duals"], [0])

    def test_open_recurrence_has_no_certificate(self):
        goal = dict(format=self.inputs["recurrence_route"]["goal"]["format"], scope="samples",
                    degree_cap=2, samples=["1", "0", "3", "0", "2", "2", "5", "7"])
        report = call("case_propose", adapter="recurrence_route", goal=goal)
        self.assertEqual((report["status"], report["checked"]), ("open", False))
        self.assertNotIn("evidence", report)
        self.assertNotIn("conclusion", report)

    def test_search_limit_and_negative_lift_are_distinct(self):
        goal = dict(format="encabulator/simultaneous-lifts-v1", thresholds=["1", "1"],
                    cells=[[["0", "1"], ["1", "0"]]])
        negative = call("case_propose", adapter="simultaneous_lifts", goal=goal)
        self.assertEqual(negative["conclusion"]["status"], "no_common_lift")
        goal.update(cells=goal["cells"] * 13, thresholds=["14", "1"])
        report = call("case_propose", adapter="simultaneous_lifts", goal=goal)
        self.assertEqual(report["status"], "open")
        self.assertNotIn("evidence", report)
        untied = dict(self.inputs["gain_exclusion"]["goal"], final_price=["0", "6"])
        self.assertEqual(call("case_propose", adapter="gain_exclusion", goal=untied)["status"], "open")
        intervals = read(DISCOVERY / "interval-lifts.json")
        band = call("case_propose", adapter="simultaneous_lifts", goal=intervals)
        self.assertEqual(band["conclusion"]["coverage"], "closed_band")

    def test_large_valid_flag_problem_stays_open(self):
        goal = dict(self.inputs["flag_descent"]["goal"], columns=[],
                    target=[["A", str(i), 1] for i in range(1025)])
        report = call("case_propose", adapter="flag_descent", goal=goal)
        self.assertEqual((report["status"], report["checked"]), ("open", False))
        self.assertNotIn("evidence", report)

    def test_incomplete_translate_dictionary_remains_inconclusive(self):
        args = deepcopy(self.inputs["graph_chain_translate"])
        args["goal"]["dictionary"] = []
        answer = call("case_propose", **args)
        conclusion = answer["conclusion"]
        self.assertEqual((conclusion["r_n"], conclusion["conclusion"]), (2, "inconclusive"))
        self.assertEqual(len(answer["assumptions"]), 4)
        node = dict(args, id="partial", evidence=answer["evidence"], allowed_assumptions=answer["assumptions"])
        self.assertEqual(call("case_replay", nodes=[node])["conditional"], ["partial"])
        node["expected_conclusion"] = {"r_n": 0}
        self.assertEqual(call("case_replay", nodes=[node])["unresolved"], ["partial"])

    def test_wrong_seed_or_mode_cannot_change_the_goal(self):
        bad_seed = deepcopy(self.inputs["reduction_obligations"])
        bad_seed["seeds"][1]["proof"]["steps"] = []
        bad_mode = deepcopy(self.inputs["disjoint_translate_rank"])
        bad_mode["goal"]["mode"] = "chain_pilot"
        for args in (bad_seed, bad_mode, dict(self.inputs["operator_words"], seeds=[])):
            with self.subTest(adapter=args["adapter"]):
                with self.assertRaises(ToolFailure) as error:
                    call("case_propose", **args)
                self.assertIn(error.exception.code, {Code.INVALID, Code.REJECTED})

    def test_worker_rechecks_an_independent_goal(self):
        args = deepcopy(self.inputs["operator_words"])
        report = asyncio.run(worker.execute("case_propose", args))
        node = dict(args, id="words", evidence=report["evidence"])
        ok = asyncio.run(worker.execute("case_replay", {"nodes": [node]}))
        self.assertEqual(ok["established"], ["words"])
        node["goal"]["menu"][0]["cost"] = "1/3"
        stale = asyncio.run(worker.execute("case_replay", {"nodes": [node]}))
        self.assertEqual(stale["unresolved"], ["words"])


if __name__ == "__main__":
    unittest.main()
