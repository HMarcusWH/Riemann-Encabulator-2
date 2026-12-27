"""Opt-in strategy qualification, evidence binding and charged failures."""
from copy import deepcopy
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import discover
import study_span
import strategy_study as study
from campaign_cases import generate
from strategy import check, engine
from strategy.common import Budget, digest


def observable(**fields):
    p = dict(kind="observable", dimension=2,
             operators=[[["1", "0"], ["0", "2"]], [["2", "0"], ["0", "1"]]],
             rows=[["2", "0"], ["1", "0"]], rhs=["6", "3"], word=[0, 1] * 4,
             target=["1", "0"])
    return {**p, **fields}


class StudyTests(unittest.TestCase):
    def assert_replay(self, goal, run):
        self.assertEqual(run["status"], "verified", run)
        receipt = check.admit(goal, run["evidence"])
        self.assertEqual(receipt["result"], run["result"])
        self.assertEqual(receipt["metrics"]["work"], run["metrics"]["fresh_admission_work"])
        if "auxiliary" in run:
            source = discover.quotient_goal(goal)
            replay = check.admit(source, run["auxiliary"])
            self.assertEqual(replay["metrics"]["work"], run["metrics"]["auxiliary_work"])
        self.assertEqual(run["metrics"]["work"],
                         sum(s["operations"] for s in run["stages"] if s["meter"] == "search"))

    def test_original_sentinel_and_gate(self):
        rows = []
        for case in study.archived_cases():
            goal = case["problem"]
            expected = case["routes"][0]["evidence"]["certificate"]["value"]
            row = dict(case=case["case_id"], family=case["family"])
            for p in study.POLICIES:
                row[p] = study.strategy(goal, expected, p, study.CAP)
            rows.append(row)
        self.assertEqual(study.gate(rows), {"qualified": 12, "quotient-auto": 18,
                                            "quotient-ordered": 18, "quotient-growth": 18})
        with self.assertRaises(ValueError):
            study.gate(rows[:-1])
        next(r for r in rows if r["family"] == "dense_long")["quotient-auto"]["status"] = "open"
        with self.assertRaises(ValueError):
            study.gate(rows)

    def test_span_boundary_and_admission_limits(self):
        goal, expected = generate((0, 2, True, 12, 32, "original"))
        for policy in ("qualified", "quotient-auto"):
            self.assertEqual(engine.solve(goal, "auto", 600, 4096, policy=policy)["status"], "open")
        self.assertNotIn("quotient-span", study.POLICIES)
        run = study_span.trial(goal, expected, 600, "quotient-span")
        self.assert_replay(goal, run)
        self.assertIn("auxiliary", run)
        price, = [s for s in run["stages"] if s["step"] == "reserve_direct"]
        self.assertTrue(price["probe"])
        self.assertGreater(price["direct_bound"], price["remaining"])
        self.assertLessEqual(price["initial_span_work"], price["remaining"])
        metrics = run["metrics"]
        self.assertEqual(metrics["aggregate_work"],
                         metrics["work"] + metrics["verified_work"] + metrics["auxiliary_work"])
        for work, total, status in (
                (metrics["work"], metrics["aggregate_work"], "verified"),
                (metrics["work"] - 1, None, "open"),
                (600, metrics["aggregate_work"] - 1, "open")):
            result = engine.solve(goal, "auto", work, 4096, policy="quotient-span",
                                  max_total_work=total)
            self.assertEqual(result["status"], status)
            self.assertLessEqual(result["metrics"]["work"], work)
            if total is not None:
                self.assertLessEqual(result["metrics"]["aggregate_work"], total)
            if status == "open":
                self.assertFalse({"result", "evidence", "auxiliary"} & result.keys())
                self.assertEqual(result["budget_estimate"]["first_span_lower"], price["initial_span_work"])
                self.assertEqual(result["budget_estimate"]["direct_actions_upper"], price["direct_bound"])

    def test_span_respects_direct_selection_and_density(self):
        for length, rank, dense, mode, cap in (
                (11, 2, True, "auto", 600), (13, 2, True, "auto", 600),
                (12, 3, True, "auto", 600), (12, 2, False, "auto", 300),
                (12, 2, True, "auto", 100000), (12, 2, True, "direct", 600)):
            goal, _ = generate((1, rank, dense, length, 128, "reversed"))
            before, after = [engine.solve(goal, mode, cap, 4096, policy=p) for p in study_span.POLICIES]
            for key in ("status", "reason", "evidence", "auxiliary"):
                self.assertEqual(before.get(key), after.get(key))
            self.assertEqual(before["metrics"]["work"], after["metrics"]["work"])

    def test_span_reserves_first_row_normalization_and_every_initial_image(self):
        goal, expected, _ = next(study_span.cancellation())
        # Two contributing rows, four columns and two operators give
        # 32 operations. Normalization needs five more, scheduling one.
        for cap in (37, 38):
            run = study_span.trial(goal, expected, cap, "quotient-span")
            self.assert_replay(goal, run)
            price, = [s for s in run["stages"] if s["step"] == "reserve_direct"]
            self.assertEqual(price["initial_span_work"], 37)
            self.assertEqual(price["probe"], cap == 38)
            self.assertEqual("auxiliary" in run, cap == 38)
        result = study_span.compare(study_span.cancellation())
        self.assertEqual((result["cases"], result["losses"]), (497, 0))
        for counts in result["totals"].values():
            self.assertEqual(counts["verified"], 497)

    def test_span_cli_replays_the_primary_and_reuses_only_checked_knowledge(self):
        goal, expected = generate((0, 2, True, 12, 32, "original"))
        cli = Path(__file__).with_name("strategy_cli.py")
        with TemporaryDirectory() as work:
            source, proof, entry = (Path(work) / name for name in ("goal", "primary", "knowledge"))
            source.write_text(json.dumps(goal), encoding="utf-8")
            command = [sys.executable, "-B", cli, source, "--max-work", "600"]
            self.assertEqual(json.loads(subprocess.check_output(command))["status"], "open")
            report = json.loads(subprocess.check_output([
                *command, "--policy", "quotient-span", "--write-evidence", proof,
                "--write-knowledge", entry]))
            self.assertEqual(report["result"]["value"], expected)
            self.assertEqual(check.admit(goal, json.loads(proof.read_bytes()))["result"], report["result"])
            cache = json.loads(entry.read_bytes())
            cached = engine.solve(goal, "auto", 600, 4096, policy="quotient-span", knowledge=cache)
            self.assert_replay(goal, cached)
            self.assertTrue(any(s["step"] == "restore_quotient" for s in cached["stages"]))
            cache["key"] = "0" * 64
            stale = engine.solve(goal, "auto", 600, 4096, policy="quotient-span", knowledge=cache)
            self.assertEqual(stale["status"], "open")
            self.assertFalse({"result", "evidence", "auxiliary"} & stale.keys())

    def test_order_and_dual_transport(self):
        for p in engine.OBSERVABLE_POLICIES:
            for outcome, target, rhs in (("forced", ["1", "1"], ["6", "3", "7"]),
                                         ("ambiguous", ["0", "1"], ["6", "3", "9"]),
                                         ("inconsistent", ["1", "0"], ["6", "4", "7"])):
                rows = [["2", "0"], ["1", "0"], ["0", "1"]]
                if outcome == "ambiguous":
                    rows[-1] = ["3", "0"]
                for order in permutations(range(3)):
                    goal = observable(rows=[rows[i] for i in order], rhs=[rhs[i] for i in order],
                                      target=target, word=[])
                    before = digest(goal)
                    run = engine.solve(goal, "auto", 500, 60, policy=p)
                    self.assert_replay(goal, run)
                    self.assertEqual(digest(goal), before)
                    self.assertEqual(run["result"]["kind"], outcome)
                    self.assertFalse(any("word" in s["step"] for s in run["stages"]))
                    pivots = next(s["pivot_ids"] for s in run["stages"] if "pivot_ids" in s)
                    self.assertTrue(all(i in order for i in pivots))
                    if outcome == "forced":
                        self.assertEqual(run["result"]["value"], "10")
                    if outcome != "ambiguous":
                        proof = deepcopy(run["evidence"])
                        name = "left" if outcome == "inconsistent" else "lambda"
                        weights = proof["proof"]["certificate"][name]
                        weights[:] = weights[1:] + weights[:1]
                        with self.assertRaises(ValueError):
                            check.admit(goal, proof)

    def test_contradiction_precedes_even_an_explicit_reuse(self):
        p = observable(rhs=["6", "4"], word=[1] * 128)
        for policy in engine.OBSERVABLE_POLICIES:
            r = engine.solve(p, "auto", 60, 4, knowledge={"invalid": True}, policy=policy)
            self.assert_replay(p, r)
            self.assertEqual(r["result"]["kind"], "inconsistent")
            self.assertFalse(any(s["step"] == "review_reuse" for s in r["stages"]))

    def test_full_rank_fallback_reserve_and_typed_stop(self):
        p = observable(operators=[[["0", "1"], ["1", "0"]]], word=[0] * 8)
        r = engine.solve(p, "auto", 200, 80, policy="quotient-auto")
        self.assert_replay(p, r)
        self.assertNotIn("auxiliary", r)
        self.assertTrue(any("full dimension" in s.get("reason", "") for s in r["stages"]))
        self.assertGreater(next(s["operations"] for s in r["stages"] if s["step"] == "close_output_span"), 0)
        limited = engine.solve(p, "auto", 60, 80, policy="quotient-auto")
        self.assert_replay(p, limited)
        fallback = next(s for s in limited["stages"] if s["step"] == "fallback_to_direct")
        self.assertGreater(fallback["reserved"], 0)
        stop = engine.solve(p, "auto", 11, 80, policy="quotient-auto")
        self.assertEqual(stop["status"], "open")
        self.assertFalse({"evidence", "auxiliary", "result"}.intersection(stop))
        self.assertEqual(stop["metrics"]["work"], 11)
        self.assertTrue(stop["metrics"]["stop_stage"])

    def test_cache_key_and_independent_replay(self):
        p = observable()
        source = discover.quotient_goal(p)
        setup = engine.solve(source, "auto", 500, 80)
        entry = engine.quotient_knowledge(p, setup["evidence"])

        def use(goal, cache, bits=80):
            return engine.solve(goal, "auto", 500, bits, knowledge=cache, policy="quotient-auto")

        for new in (observable(rhs=["2", "1"]), observable(word=[0] * 7)):
            r = use(new, entry)
            self.assert_replay(new, r)
            self.assertIn("auxiliary", r)
            self.assertFalse(any(s["step"] == "close_output_span" for s in r["stages"]))
        forged = deepcopy(entry)
        forged["evidence"]["proof"]["certificate"]["actions"][0][0][0] = "3"
        forged["sha256"] = digest(forged["evidence"])
        for goal, cache in ((p, forged), (p, {**entry, "schema": "old"}),
                            (p, {**entry, "sha256": "stale"}),
                            (observable(operators=p["operators"][::-1]), entry),
                            (observable(target=["0", "1"]), entry)):
            r = use(goal, cache)
            self.assert_replay(goal, r)
            self.assertNotIn("auxiliary", r)
            self.assertTrue(any(s["status"] == "rejected" for s in r["stages"]))
        narrower = use(p, entry, 4)
        self.assertEqual(narrower["status"], "open")
        self.assertNotIn("auxiliary", narrower)
        self.assert_replay(p, use(p, entry))


if __name__ == "__main__":
    unittest.main()
