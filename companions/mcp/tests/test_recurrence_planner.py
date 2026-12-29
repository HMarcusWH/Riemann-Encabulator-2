"""Checked transfer, direct recovery and handoff controls."""

import asyncio
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
from copy import deepcopy
import hashlib
import json
import os
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from encabulator_mcp import laws, limits, recurrence_planner as planner, registry, research_math
from encabulator_mcp.failures import Code, ToolFailure
from encabulator_mcp.service import Service

TOOL = "native_plan_recurrence"
BATCH = "native_plan_recurrence_batch"
ARGS = planner.EXAMPLES[TOOL]
MODEL = ARGS["target"]
SOURCE = ARGS["source"]


def run(**kwargs):
    args = registry.model(TOOL).model_validate(dict(ARGS, **kwargs), strict=True).model_dump()
    return planner.native_plan_recurrence(**args)


def batch(**kwargs):
    args = registry.model(BATCH).model_validate(dict(planner.EXAMPLES[BATCH], **kwargs), strict=True).model_dump()
    return planner.native_plan_recurrence_batch(**args)


def rehash(handoff):
    doc = {k: v for k, v in handoff.items() if k != "sha256"}
    handoff["sha256"] = hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Schema(unittest.TestCase):
    def test_strict_scope_and_bounds(self):
        registry.model(TOOL).model_validate(ARGS, strict=True)
        for override in ({"scope": "all_states"}, {"degree_cap": -1}, {"count": 129}, {"fit_budget": True},
                         {"source": dict(SOURCE, transform="untrusted")}, {"fit_budget": 0}):
            with self.subTest(override=override), self.assertRaises(ValidationError):
                run(**override)

    def test_batch_is_bounded_and_one_scope_only(self):
        for override in ({"scope": "all_states"}, {"targets": []}, {"targets": [MODEL]*65},
                         {"targets": [dict(MODEL, initial=None)]}, {"routing": "unknown"}, {"fit_budget": True}):
            with self.subTest(override=override), self.assertRaises(ValidationError):
                batch(**override)
        large = dict(matrix=[["0"]*64 for _ in range(64)], initial=["1"]*64, output=["0"]*64)
        with self.assertRaises(ToolFailure) as failure:
            batch(targets=[large]*5)
        self.assertEqual(failure.exception.code, Code.LIMIT)
        with patch.object(planner, "_admit") as admission, self.assertRaises(ToolFailure):
            batch(targets=[MODEL, dict(MODEL, output=["0"])])
        admission.assert_not_called()

    def test_triangular_necessary_condition(self):
        self.assertTrue(planner._possible_factor([[2, 1], [0, 3]], ["6", "-5", "1"]))
        self.assertFalse(planner._possible_factor([[2, 0], [1, 3]], ["4", "-4", "1"]))
        self.assertTrue(planner._possible_factor([[2, 1], [0, 2]], ["4", "-4", "1"]))
        self.assertTrue(planner._possible_factor([[0, 1], [6, 1]], ["-3", "1"]))


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "native executable required")
class PlannedTransfer(unittest.TestCase):
    def test_auto_reserves_direct_and_keeps_short_prefix_transfers(self):
        self.assertEqual(run(routing="transfer_first")["route"], "filter")
        direct = run()
        self.assertEqual((direct["selection"], direct["route"]), ("full_direct_scan", "hankel"))
        self.assertEqual(direct["attempts"], run(source=None)["attempts"])
        support = run(source=dict(SOURCE, transform="support"), routing="auto")
        self.assertEqual(support["work"]["support_screens"], 0)
        short = run(count=3, fit_budget=4, compare=True, routing="auto")
        self.assertEqual((short["route"], short["comparison"]["outcome"]), ("filter", "planner_only"))
        with patch.object(laws, "native_conjecture", return_value={"status": "open"}):
            fallback = run(routing="auto")
        self.assertEqual([a["route"] for a in fallback["attempts"]], ["hankel", "filter"])
        self.assertEqual(fallback["taps"], direct["taps"])

    def test_same_goal_retry_and_explicit_change_of_degree_cap(self):
        short = run(count=2, fit_budget=1, degree_cap=2, routing="auto")
        self.assertEqual(short["retry"], dict(degree_cap=2, count=4, fit_budget=3))
        self.assertNotIn("retry_wider", short)
        self.assertTrue(run(**short["retry"])["checked"])
        smaller = run(count=2, fit_budget=1, degree_cap=1)
        self.assertEqual(smaller["goal"]["degree_cap"], 1)
        self.assertEqual(smaller["retry"], dict(degree_cap=1, count=2, fit_budget=2))
        self.assertFalse(run(**smaller["retry"])["checked"])
        self.assertEqual(smaller["retry_wider"], short["retry"])
        self.assertIn("different goal", smaller["next"])
        self.assertTrue(run(**smaller["retry_wider"])["checked"])
        wide = dict(matrix=[["10000000000"]], output=["1"], initial=["1"])
        overflow = run(target=wide, source=None, count=128)
        self.assertIn("case_propose", overflow["next"])
        self.assertEqual(overflow["retry"]["count"], 2)
        self.assertTrue(run(target=wide, source=None, **overflow["retry"])["checked"])

    def test_batch_admits_once_replays_every_target_and_counts_controls(self):
        single = dict(MODEL, initial=["0", "1"])
        with patch.object(laws, "native_law_bank", wraps=laws.native_law_bank) as bank, \
                patch.object(planner, "_node", wraps=planner._node) as replay:
            answer = batch(targets=[MODEL, single, MODEL])
            bank.assert_called_once()
            self.assertEqual(replay.call_count, 4)  # three planner answers and one direct solution
            other = batch(targets=[MODEL], handoff=answer["handoff"], source=None)
            self.assertEqual(bank.call_count, 2)
        self.assertEqual(other["work"]["source_checks"], 1)
        self.assertEqual((answer["target_count"], answer["verified_count"]), (3, 3))
        self.assertEqual(answer["work"]["source_checks"], 1)
        self.assertEqual(answer["work"]["portable_checks"], 3)
        self.assertEqual(answer["comparison_work"]["source_checks"], 0)
        self.assertEqual(answer["comparison_work"]["portable_checks"], 1)
        self.assertEqual(answer["work"]["fit_budget"], answer["comparison_work"]["fit_budget"])
        for target, row in zip([MODEL, single, MODEL], answer["results"], strict=True):
            self.assertEqual(row["goal"]["model"], target)
            self.assertNotIn("handoff", row)
            self.assertEqual(row["work"]["source_checks"], 0)
            self.assertTrue(research_math.case_replay([row["node"]])["objectives"]["complete"])
        self.assertEqual(answer["results"][0], answer["results"][2])
        self.assertEqual(answer["results"][1]["taps"], ["-3", "1"])
        self.assertEqual(answer["handoff"]["misses"][0]["target"], single)
        self.assertTrue(other["results"][0]["checked"])

    def test_batch_misses_do_not_influence_siblings_and_oldest_are_trimmed(self):
        targets = [dict(MODEL, initial=["0", str(i)]) for i in range(1, 11)]
        targets.append(targets[-1])
        answer = batch(targets=targets, routing="transfer_first", compare=False)
        self.assertEqual(answer["results"][-1], answer["results"][-2])
        self.assertEqual([row["target"] for row in answer["handoff"]["misses"]], targets[2:-1])
        self.assertNotIn("comparison_work", answer)
        replay = batch(targets=targets[-1:], source=None, handoff=answer["handoff"])
        self.assertEqual(replay["results"][0]["selection"], "prior_miss_on_same_input")

    def test_batch_rejects_bad_source_snapshot_and_candidate_even_in_auto(self):
        handoff = run()["handoff"]
        forged = dict(handoff, snapshot="00")
        rehash(forged)
        for override in ({"source": None, "handoff": forged}, {"handoff": handoff},
                         {"source": dict(SOURCE, taps=["-3", "1"])},
                         {"source": None, "handoff": dict(handoff, sha256="0"*64)}):
            with self.subTest(override=override), patch.object(planner, "_solve") as solve:
                with self.assertRaises(ToolFailure):
                    batch(count=8, **override)
                solve.assert_not_called()
        bad = dict(taps=["-2", "1"], minimal=True, status="verified")
        with patch.object(laws, "native_transfer", return_value=bad), self.assertRaises(ToolFailure) as error:
            batch()
        self.assertEqual(error.exception.code, Code.REJECTED)

    def test_batch_open_and_upper_bound_counts(self):
        with patch.object(laws, "native_conjecture", side_effect=ToolFailure(Code.CAPACITY, "capacity")):
            answer = batch(count=3, source=None, compare=False)
        self.assertFalse(answer["work"]["counts_exact"])
        self.assertEqual(answer["work"]["portable_fits"], 2)
        self.assertEqual(answer["work"]["source_checks"], 0)
        self.assertEqual(answer["verified_count"], 1)
        self.assertNotIn("handoff", answer)
        self.assertNotIn("node", answer["results"][0])
        self.assertEqual(answer["results"][1]["route"], "rational")
        self.assertEqual(answer["work"]["systems"] + answer["work"]["remaining"], 8)
        with patch.object(limits, "RESULT_LIMIT", 1), self.assertRaises(ToolFailure) as failure:
            batch()
        self.assertEqual(failure.exception.code, Code.LIMIT)

    def test_short_prefix_changes_the_next_solve_and_replays(self):
        planned, direct = run(count=3, fit_budget=4), run(count=3, fit_budget=4, source=None)
        self.assertEqual((direct["status"], planned["route"]), ("open", "filter"))
        self.assertEqual(planned["taps"], ["6", "-5", "1"])
        self.assertEqual(planned["work"]["systems"], 2)
        replay = research_math.case_replay([planned["node"]])
        self.assertTrue(replay["objectives"]["complete"])
        self.assertTrue(replay["nodes"][0]["objective"]["minimal"])
        changed = deepcopy(planned["node"])
        changed["goal"]["model"]["initial"] = ["0", "1"]
        self.assertFalse(research_math.case_replay([changed])["objectives"]["complete"])

    def test_paired_ablation_keeps_the_same_budget(self):
        for count, outcome in ((2, "both_open"), (3, "planner_only"), (8, "both")):
            answer = run(count=count, fit_budget=5, compare=True)
            self.assertEqual(answer["comparison"]["outcome"], outcome)
            direct = answer["comparison"]["direct"]
            self.assertEqual(answer["work"]["fit_budget"], direct["work"]["fit_budget"])
            self.assertEqual(direct["work"], run(count=count, fit_budget=5, source=None)["work"])
            self.assertNotIn("comparison", direct)

    def test_insufficient_information_is_open(self):
        answer = run(count=2)
        self.assertEqual([a["outcome"] for a in answer["attempts"]], ["open", "open"])
        self.assertNotIn("node", answer)
        self.assertFalse(answer["checked"])
        self.assertIn("count", answer["next"])
        self.assertEqual(answer["handoff"]["misses"][0]["target"], MODEL)

    def test_protect_direct_budget(self):
        for budget in range(1, 7):
            a, b = run(fit_budget=budget), run(fit_budget=budget, source=None)
            self.assertEqual(a.get("taps"), b.get("taps"))
            self.assertEqual(a["work"]["systems"] + a["work"]["remaining"], budget)
            self.assertGreaterEqual(a["work"]["remaining"], 0)
            if budget < 5:
                self.assertEqual(a["selection"], "reserve_direct_budget")
                self.assertEqual(a["attempts"], b["attempts"])

    def test_skip_incompatible_or_recover_from_failed_transfer(self):
        tri = run(target=dict(MODEL, matrix=[["3", "0"], ["0", "5"]]))
        self.assertEqual(tri["selection"], "filter_cannot_divide_characteristic_polynomial")
        self.assertEqual((tri["route"], tri["taps"]), ("hankel", ["15", "-8", "1"]))
        target = dict(matrix=[["0", "1"], ["1", "2"]], initial=["1", "2"], output=["1", "0"])
        recovered = run(routing="transfer_first", target=target)
        self.assertEqual([a["outcome"] for a in recovered["attempts"]], ["open", "verified"])
        self.assertEqual(recovered["taps"], ["-1", "-2", "1"])
        rejected = run(target=target, count=2)
        self.assertEqual([a["outcome"] for a in rejected["attempts"]], ["rejected", "rejected"])
        self.assertEqual(rejected["status"], "open")

    def test_nonminimal_law_and_history_on_the_exact_input(self):
        one_mode = dict(MODEL, initial=["0", "1"])
        a = run(routing="transfer_first", target=one_mode)
        self.assertEqual(a["attempts"][0]["outcome"], "nonminimal")
        self.assertEqual(a["taps"], ["-3", "1"])
        saved = json.loads(json.dumps(a["handoff"]))
        repeat = run(routing="transfer_first", source=None, handoff=saved, target=one_mode)
        self.assertEqual(repeat["selection"], "prior_miss_on_same_input")
        self.assertEqual(len(repeat["attempts"]), 1)
        self.assertEqual(repeat["taps"], a["taps"])
        self.assertEqual(run(routing="transfer_first", source=None, handoff=saved)["route"], "filter")
        self.assertEqual(run(routing="transfer_first", source=None, handoff=saved, target=one_mode, count=9)["selection"], "compatible_filter")
        self.assertEqual(run(routing="transfer_first", source=None, handoff=saved, target=one_mode, degree_cap=3)["selection"], "compatible_filter")

    def test_history_can_reorder_but_cannot_exclude(self):
        saved = run()["handoff"]
        saved["misses"].append(dict(target=MODEL, outcome="open", degree_cap=2, count=3))
        rehash(saved)
        recovered = run(source=None, handoff=saved, count=3)
        self.assertEqual([a["route"] for a in recovered["attempts"]], ["hankel", "filter"])
        self.assertEqual(recovered["status"], "verified")

    def test_exact_handoff_limit_includes_the_digest(self):
        saved = run()["handoff"]
        for count in range(4, 10):
            target = dict(matrix=[["1000"] * 64 for _ in range(64)], output=["0"] * 64, initial=["0"] * 64)
            saved["misses"].append(dict(target=target, outcome="nonminimal", degree_cap=2, count=count))
        # Fill the history to the documented byte boundary with bounded integers.
        limit = 180 * 1024
        spare = limit - len(limits.encode(saved))
        for miss in saved["misses"]:
            for row in miss["target"]["matrix"]:
                extra = min(spare, 32)
                row[0] += "0" * extra
                spare -= extra
        rehash(saved)
        self.assertEqual(len(limits.encode(saved)), limit)
        self.assertEqual(run(source=None, handoff=saved)["handoff"], saved)
        saved["misses"][0]["target"]["matrix"][0][1] += "0"
        rehash(saved)
        self.assertEqual(len(limits.encode(saved)), limit + 1)
        trimmed = run(source=None, handoff=saved)["handoff"]
        self.assertEqual(trimmed["misses"], saved["misses"][1:])
        self.assertLessEqual(len(limits.encode(trimmed)), limit)
        self.assertEqual(run(source=None, handoff=trimmed)["handoff"], trimmed)

    def test_forged_method_or_changed_source_never_admitted(self):
        saved = run()["handoff"]
        with self.assertRaises(ToolFailure):
            run(handoff=saved)
        altered = deepcopy(saved)
        altered["source"]["model"]["initial"] = ["2"]
        with self.assertRaises(ToolFailure):
            run(handoff=altered, source=None)
        for key in ("snapshot", "source", "applicability"):
            altered = deepcopy(saved)
            if key == "source":
                altered["source"]["model"]["matrix"] = [["3"]]
            else:
                altered[key] = "00" if key == "snapshot" else "refittable_support"
            rehash(altered)
            with self.subTest(key=key), self.assertRaises(ToolFailure) as failure:
                run(handoff=altered, source=None)
            self.assertEqual(failure.exception.code, Code.REJECTED)
        with self.assertRaises(ValidationError):
            run(handoff=dict(saved, scope="all_states"), source=None)
        with self.assertRaises(ToolFailure):
            run(source=dict(SOURCE, taps=["6", "-5", "1"]))

    def test_overflow_gets_one_independent_portable_fit(self):
        wide = dict(matrix=[["10000000000"]], output=["1"], initial=["1"])
        result = run(target=wide, source=None)
        self.assertEqual(result["route"], "rational")
        self.assertEqual(result["taps"], ["-10000000000", "1"])
        self.assertEqual(result["work"]["portable_fits"], 1)
        self.assertTrue(research_math.case_replay([result["node"]])["objectives"]["complete"])
        self.assertEqual(run(target=wide, source=None, degree_cap=0)["status"], "open")
        self.assertEqual(run(target=wide, source=None, fit_budget=1)["status"], "open")
        self.assertEqual(run(target=wide, source=None, count=128)["status"], "open")

    def test_overflow_reuses_only_the_search_prefix(self):
        wide = dict(matrix=[["10000000000"]], output=["1"], initial=["1"])
        law = planner._checker().law
        with patch.object(law, "moments", wraps=law.moments) as moments:
            answer = run(target=wide, source=None, count=8, compare=True)
        self.assertEqual(answer["comparison"]["outcome"], "both")
        # One prefix per arm despite the capacity exit. The two independent
        # model replays still compute their own dimension + cap windows.
        counts = [call.args[-1] for call in moments.call_args_list]
        self.assertEqual(counts.count(8), 2)
        self.assertGreaterEqual(counts.count(3), 2)
        self.assertEqual(answer["work"]["samples_requested"], 16)

    def test_two_state_orbits_against_trace_and_determinant(self):
        # For a two-state orbit with first sample 1, the leading 2x2
        # determinant distinguishes degree one from the full characteristic law.
        for a in range(-2, 3):
            for d in range(-2, 3):
                model = dict(matrix=[[str(a), "1"], ["1", str(d)]], initial=["1", "1"], output=["1", "0"])
                u1, u2 = a + 1, a * (a + 1) + 1 + d
                taps = [str(-u1), "1"] if u2 == u1*u1 else [str(a*d - 1), str(-a-d), "1"]
                result = run(target=model, count=4, compare=True)
                with self.subTest(a=a, d=d):
                    self.assertEqual(result["comparison"]["outcome"], "both")
                    self.assertEqual(result["taps"], taps)
                    self.assertEqual(result["comparison"]["direct"]["taps"], taps)

    def test_support_screen_on_fresh_targets(self):
        # The source records only the even powers. Test different spectra,
        # cancellations, changed initial states and deliberately short prefixes.
        def model(a, b, x):
            return dict(matrix=[[str(a), "0"], ["0", str(b)]], output=["1", "1"], initial=["1", str(x)])

        source = dict(id="even", model=model(2, -2, 1), taps=["-4", "0", "1"], transform="support")
        for a in range(3, 8):
            for b, x, selection in [(-a, 2, "compatible_support"), (a+1, 1, "independent_support"),
                                    (-a, -1, "compatible_support")]:
                target = model(a, b, x)
                result = run(routing="transfer_first", source=source, target=target, compare=True)
                self.assertEqual(result["comparison"]["outcome"], "both")
                self.assertEqual(result["selection"], selection)
                self.assertEqual(result["work"]["support_screens"], 1)
                self.assertEqual(result["taps"], [str(a*b), str(-a-b), "1"])
                if selection == "independent_support":
                    self.assertEqual([r["route"] for r in result["attempts"]], ["hankel"])
        # If the first sample vanishes, one row does not imply a lower-degree law.
        short = run(routing="transfer_first", source=source, target=model(3, -3, -1), count=3)
        self.assertEqual(short["selection"], "compatible_support")
        zero = run(routing="transfer_first", source=source, target=model(3, 3, -1))
        self.assertEqual(zero["selection"], "lower_degree_dependence")
        self.assertEqual(zero["taps"], ["1"])

    def test_move_planner_answer_and_reuse_method_on_changed_question(self):
        target = dict(matrix=[["2", "0"], ["0", "3"]], initial=["1", "1"], output=["1", "1"])
        question = dict(format="encabulator/recurrence-route-problem-v1", scope="given_initial_state",
                        model=target, degree_cap=2)
        rc = research_math._engine()
        wanted = dict(adapter="recurrence_route", goal_sha256=rc.sha256(rc.canonical(question)),
                      allowed_assumptions=[], objective=dict(scope="given_initial_state",
                      allowed_assumptions=[], conclusion={"status": "verified", "minimal": True}))
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            expected = folder / "expected.json"
            expected.write_bytes(rc.canonical(dict(format=rc.EXPECTED, requested=["orbit"], nodes={"orbit": wanted})))
            request = folder / "result.json"
            request.write_bytes(rc.canonical(run(target=target, count=3, fit_budget=4)))
            case = folder / "case"
            self.assertTrue(rc.handoff(request, expected, case, "first")["objectives"]["complete"])
            request.unlink()
            moved = folder / "reviewer"
            case.rename(moved)
            check = rc.check_case(moved, expected)
            self.assertTrue(check["objectives"]["complete"])
            # No native process or previous author is needed to extract the hint.
            saved = folder / "saved.json"
            with redirect_stdout(StringIO()):
                self.assertEqual(rc.main(["method", "--case", str(moved), "--id", "orbit",
                                          "--out", str(saved)]), 0)
            method = json.loads(saved.read_bytes())
            altered = dict(target, initial=["0", "1"])
            second = run(target=altered, handoff=method, source=None, routing="transfer_first")
            self.assertEqual(second["taps"], ["-3", "1"])
            self.assertEqual(second["handoff"]["misses"][0]["outcome"], "nonminimal")
            self.assertTrue(research_math.case_replay([second["node"]])["objectives"]["complete"])
            third = run(target=altered, handoff=second["handoff"], source=None)
            self.assertEqual(third["selection"], "prior_miss_on_same_input")
            obj = moved / "objects" / check["nodes"][0]["method_hint_sha256"]
            obj.write_bytes(b"{}")
            with self.assertRaises(rc.CaseError):
                rc.check_case(moved, expected)

    def test_archived_two_step_transfer(self):
        source = None
        for generation, key, method in [("07", "9816f2782ce5ba026f3d4dcc", "filter"),
                                        ("08", "9cdeeeb393ddcdd0a48b70b8", "support"),
                                        ("final", "4439d495135cd7110e23d0fb", None)]:
            models, refs, _, _ = laws._generation(generation, key)
            if source:
                answer = run(routing="transfer_first", source=source, target=models[key], degree_cap=16, count=32, fit_budget=32)
                self.assertEqual(answer["route"], source["transform"])
                self.assertEqual(answer["taps"], refs[key])
                self.assertTrue(research_math.case_replay([answer["node"]])["objectives"]["complete"])
            if method:
                source = dict(id=key, model=models[key], taps=answer["taps"] if source else refs[key],
                              transform=method)

    def test_service_schema_and_case_replay(self):
        service = Service("laws")

        def call(name, args):
            reply = asyncio.run(service.dispatch("tools/call", {"name": name, "arguments": args}))
            self.assertFalse(reply["isError"], reply)
            return reply["structuredContent"]

        paired = call(BATCH, planner.EXAMPLES[BATCH])
        self.assertEqual(paired["verified_count"], 2)
        verified = call(TOOL, ARGS)
        self.assertTrue(call("case_replay", {"nodes": [verified["node"]]})["objectives"]["complete"])
        opened = call(TOOL, dict(ARGS, source=None, handoff=verified["handoff"], count=2))
        self.assertEqual(opened["status"], "open")
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            return
        batch_validator = Draft202012Validator(registry.catalogue()[BATCH]["outputSchema"])
        batch_validator.validate(paired)
        self.assertFalse(batch_validator.is_valid(dict(paired, results=[])))
        self.assertFalse(batch_validator.is_valid(dict(paired, results=[dict(verified, checked=False)])))
        validator = Draft202012Validator(registry.catalogue()[TOOL]["outputSchema"])
        validator.validate(opened)
        validator.validate(verified)
        self.assertFalse(validator.is_valid(dict(opened, checked=True)))
        self.assertFalse(validator.is_valid(dict(opened, node=verified["node"])))
        self.assertFalse(validator.is_valid(dict(verified, minimal=False)))


if __name__ == "__main__":
    unittest.main()
