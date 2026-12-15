"""Existing completions, route reserves and independently metered retained evidence."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import strategy_study as study
from . import engine, research_budget
from .common import Budget, BudgetStop, digest, read
from .test_commuting_words import example

HERE = Path(__file__).resolve().parents[1]
QA = HERE.parents[1] / "qa"


class BudgetTests(unittest.TestCase):
    def test_sentinel(self):
        frozen = json.loads((QA/"integration/strategies/protected.json").read_bytes())
        self.assertEqual(frozen["corpus"], study.CORPUS)
        self.assertEqual(frozen["searchWork"], study.CAP)
        rows = []
        for c in study.archived_cases():
            goal = c["problem"]
            expected = c["routes"][0]["evidence"]["certificate"]["value"]
            rows.append({"case": c["case_id"], "family": c["family"],
                         **{p: study.strategy(goal, expected, p, study.CAP) for p in study.POLICIES}})
        self.assertEqual(study.gate(rows), {"qualified":12, "quotient-auto":18,
                                            "quotient-ordered":18, "quotient-growth":18})
        for p in study.POLICIES:
            self.assertEqual([r["case"] for r in rows if r[p]["status"] == "verified"],
                             frozen["completed"][p])

    def test_exact_total_and_one_below(self):
        for p, policy in [(example(), "research"), (read(QA/"integration/filter/tie.json"), "qualified"),
                          (read(HERE/"examples/observable-word.json"), "quotient-auto")]:
            def run(cap):
                return engine.solve(p, "auto", 100000, 4096, policy=policy, max_total_work=cap)
            metrics = run(None)["metrics"]
            cost = metrics["aggregate_work"]
            self.assertEqual(cost, metrics["work"] + metrics["verified_work"] + metrics["auxiliary_work"])
            self.assertEqual(run(cost)["status"], "verified")
            refused = run(cost-1)
            self.assertEqual(refused["status"], "open")
            self.assertLessEqual(refused["metrics"]["aggregate_work"], cost-1)
            self.assertNotIn("evidence", refused)

    def test_reserved_attempt_and_failed_speculation(self):
        g = example()
        g["operators"][1] = [["1","0"],["1","1"]]
        for tries in (1, 2):
            run = engine.solve(g, "auto", 100000, 4096, max_attempts=tries)
            self.assertEqual(run["status"], "verified")
            self.assertEqual(run["metrics"]["attempts"], tries)
            self.assertEqual(run["trace"][-1]["route"], "ordered_words")
            if tries > 1:
                self.assertGreater(run["metrics"]["work"], direct)
            else:
                direct = run["metrics"]["work"]
        # The final attempt cannot be used by a child of a speculative parent.
        linear = {"kind":"linear_solve", "dimension":3, "rhs":["1"]*3,
                  "matrix":[[str(int(i == j)) for j in range(3)] for i in range(3)]}
        a = engine.solve(linear, "auto", 20000, 256, max_attempts=1)
        self.assertEqual(a["status"], "verified")
        self.assertEqual(a["metrics"]["attempts"], 1)

    def test_old_knowledge_and_replay_cache(self):
        p = read(HERE/"examples/observable-word.json")
        a = engine.solve(p,"auto",600,4096,policy="quotient-auto")
        known = engine.quotient_knowledge(p,a["auxiliary"])
        b = engine.solve(p,"auto",600,4096,policy="quotient-auto",knowledge=known)
        self.assertEqual(b["result"], a["result"])
        self.assertGreater(b["metrics"]["auxiliary_work"],0)
        meter = Budget(100000)
        search = engine.Search(meter)
        goal = example()
        e, r = search.visit(goal)
        self.assertEqual(search.visit(goal), (e, r))
        self.assertEqual(search.trace[-1]["route"], "memoized")

    def test_reuse_identity_and_recomputed_bad_proof(self):
        g = example()
        out = engine.solve(g, "auto", 200000, 4096)
        k = research_budget.knowledge(g, out["evidence"], "qualified")
        for name in ("schema", "method", "source", "convention", "checker", "policy",
                     "evidenceSha256", "assumptions", "problem"):
            corrupt = dict(k, **{name:"different"})
            with self.assertRaises(ValueError):
                research_budget.retained(g, corrupt, "qualified", Budget(100))
        with self.assertRaises(ValueError):
            research_budget.retained(g, k, "research", Budget(100))
        bad = deepcopy(k)
        bad["evidence"]["proof"]["certificate"]["value"] = ["0","0"]
        bad["evidenceSha256"] = digest(bad["evidence"])
        run = engine.solve(g, "auto", 200000, 4096, knowledge=bad)
        self.assertEqual(run["result"], out["result"])
        self.assertTrue(any(x["status"]=="rejected" and x["route"]=="research_replay"
                            for x in run["trace"]))
        self.assertGreater(run["metrics"]["verified_work"], run["metrics"]["fresh_admission_work"])


if __name__ == "__main__":
    unittest.main()
