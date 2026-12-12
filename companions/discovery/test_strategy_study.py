"""Opt-in strategy qualification, evidence binding and charged failures."""
from copy import deepcopy
from itertools import permutations
import unittest

import discover
import strategy_study as study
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
