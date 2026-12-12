"""Independent routing boundary regressions on small exact mathematical data."""
import copy
from pathlib import Path
import random
import unittest

from .check import ReplayCache, admit, check_envelope, envelope
from .common import Budget, BudgetStop, read
from .engine import solve


def term(coef, *exp):
    return {"coef": str(coef), "exp": list(exp)}


def field():
    return [[term(1,0,2,0)], [term(1,0,1,0)], [term(1,0,0,2)]]


def tangent(h):
    return {"kind":"tangent_observable","dimension":3,"vector_field":field(), "target": h,
            "points":[["0","2","3"]], "word":[0]*12,"rows":[["0","1","0"]],"rhs":["5"]}


class StrategyTests(unittest.TestCase):
    def run_solve(self, problem, mode="auto", cap=2_000_000, known=None):
        result = solve(problem, mode, cap, 12_288, known)
        self.assertEqual(result["status"], "verified", result)
        self.assertEqual(admit(problem,result["evidence"])["result"],result["result"])
        return result

    def test_tight_budget_linear_route_and_failed_replay(self):
        n = 12
        matrix = [[20 if i == j else -int(abs(i - j) == 1)
                   for j in range(n)] for i in range(n)]
        problem = {"kind": "linear_solve", "dimension": n,
                   "matrix": [[str(x) for x in row] for row in matrix],
                   "rhs": [str(sum(row)) for row in matrix]}
        result = self.run_solve(problem, cap=2000)
        self.assertEqual(result["result"]["solution"], ["1"] * n)
        meter = Budget(800, 12_288)
        with self.assertRaises(BudgetStop):
            check_envelope(problem, result["evidence"], meter, 0)
        self.assertEqual(meter.work, 800)
        self.assertGreater(meter.peak_bits, 0)

        before = meter.metrics()
        with self.assertRaises(BudgetStop):
            check_envelope(problem, result["evidence"], meter, 0)
        self.assertEqual(meter.metrics(), before)
        width_limited = Budget(5000, 4)
        with self.assertRaises(BudgetStop):
            check_envelope(problem, result["evidence"], width_limited, 0)
        self.assertGreaterEqual(width_limited.peak_bits, 5)
        altered = copy.deepcopy(result["evidence"])
        altered["proof"]["certificate"]["solution"][0] = "2"
        replay = Budget(5000)
        with self.assertRaises(ValueError):
            check_envelope(problem, altered, replay, 0)
        self.assertGreater(replay.work, 0)
        charged = replay.work
        self.assertEqual(check_envelope(problem, result["evidence"], replay, 0), result["result"])
        self.assertGreater(replay.work, charged)

    def test_subtree_cache_matches_logical_work_and_rejects_mutations(self):
        p = {"kind": "linear_solve", "dimension": 1, "matrix": [["2"]], "rhs": ["6"]}
        result = self.run_solve(p)
        e = result["evidence"]
        meter = Budget(1000)
        cache = ReplayCache(meter)
        self.assertEqual(check_envelope(p, e, meter, 1, cache=cache), result["result"])
        cost = meter.work
        self.assertGreater(cost, 0)
        self.assertEqual(check_envelope(p, e, meter, 1, cache=cache), result["result"])
        self.assertEqual((meter.work, cache.saved_work, cache.hits), (cost * 2, cost, 1))
        with self.assertRaises(ValueError):
            check_envelope({**p, "rhs": ["9"]}, e, meter, 1, cache=cache)
        bad = copy.deepcopy(e)
        bad["proof"]["certificate"]["solution"] = ["0"]
        with self.assertRaises(ValueError):
            check_envelope(p, bad, meter, 1, cache=cache)
        with self.assertRaises(ValueError):
            check_envelope(p, e, meter, 5, cache=cache)

    def test_derivative_bridge(self):
        p = tangent(["1","0","0"])
        evidence = self.run_solve(p, "compose")
        self.assertEqual(evidence["evidence"]["proof"]["rule"],"tangent_quotient")
        self.assertEqual(evidence["result"]["value"],"20")
        self.assertEqual(self.run_solve(p,"classical")["result"],evidence["result"])
        wrong = copy.deepcopy(evidence["evidence"])
        wrong["proof"]["certificate"]["seed_weights"] = ["0","0"]
        with self.assertRaises(ValueError):
            admit(p,wrong)

    def test_reuse_for_different_output_and_reject_outside_span(self):
        old = {"kind":"polynomial","dimension":3,"vector_field":field(),"outputs":[["1","0","0"]]}
        known = {"problem":old,"evidence":self.run_solve(old)["evidence"]}
        ans = self.run_solve(tangent(["0","1","0"]), known=known)
        self.assertEqual(ans["result"]["value"],"5")
        self.assertTrue(any(x["route"]=="reuse_quotient" and x["status"]=="verified"
                            for x in ans["trace"]))
        other = self.run_solve(tangent(["0","0","1"]), known=known)
        self.assertEqual(other["result"]["kind"],"ambiguous")
        self.assertTrue(any(x["route"]=="reuse_quotient" and x["status"]=="rejected"
                            for x in other["trace"]))

    def test_typed_no_split_and_width_cap(self):
        p = {"kind":"block_decomposition","dimension":1,"operators":[[["1"]]],"metric":[["1"]]}
        cert = {"basis":[[str(2**100)]],"inverse":[[f"1/{2**100}"]],"sizes":[1],
                "reduced":[[["1"]]],"leaf_dispositions":[{"kind":"scalar_commutant"}]}
        e = envelope(p,{"rule":"block_projector","certificate":cert})
        with self.assertRaises(BudgetStop):
            admit(p,e,Budget(1_000,8))
        cert["leaf_dispositions"] = []
        with self.assertRaises(ValueError):
            admit(p,envelope(p,{"rule":"block_projector","certificate":cert}))

    def test_conventional_reserve(self):
        rng = random.Random(100)
        n = 12
        a = [[rng.randrange(-5,6) + (100 if i == j else 0) for j in range(n)] for i in range(n)]
        aux = [[str(rng.randrange(-5,6)) for j in range(n)] for i in range(n)]
        p = {"kind":"linear_solve","dimension":n,"matrix":[list(map(str,row)) for row in a],
             "rhs":[str(sum(row)) for row in a],"operators":[aux]}
        ans = self.run_solve(p,cap=100_000)
        self.assertEqual(ans["result"]["solution"],["1"]*n)
        self.assertTrue(any(x["status"] == "open" and x["route"] == "commutant_sector_solves" for x in ans["trace"]))
        self.assertEqual(solve(p,"auto",1,12_288)["status"],"open")

    def test_standalone_admission_includes_shape_and_replays_each_child(self):
        def boundary(goal, run):
            cost = run["metrics"]["fresh_admission_work"]
            receipt = admit(goal, run["evidence"], Budget(cost))
            self.assertEqual(receipt["metrics"]["work"], cost)
            self.assertEqual(receipt["metrics"]["peak_bits"], run["metrics"]["fresh_admission_peak_bits"])
            with self.assertRaises(BudgetStop):
                admit(goal, run["evidence"], Budget(cost - 1))

        folder = Path(__file__).with_name("examples")
        for stem, aggregate, fresh in [("output-quotient", 107, 110), ("derivative-word", 41, 44),
                                       ("reused-output", 41, 44)]:
            p = read(folder / (stem + ".json"))
            run = self.run_solve(p)
            self.assertEqual((run["metrics"]["verified_work"], run["metrics"]["fresh_admission_work"]),
                             (aggregate, fresh))
            boundary(p, run)
        source = read(folder / "output-quotient.json")
        known = {"problem": source, "evidence": self.run_solve(source)["evidence"]}
        boundary(p, self.run_solve(p, known=known))
        # Equal children exercise the local replay cache. Fresh admission
        # includes their logical charges, even when physical replay is saved.
        p = {"kind": "linear_solve", "dimension": 3, "rhs": ["1"] * 3,
             "matrix": [[str(int(i == j)) for j in range(3)] for i in range(3)]}
        run = self.run_solve(p, "compose")
        self.assertGreater(run["metrics"]["verification_cache_hits"], 0)
        self.assertGreater(run["metrics"]["verified_work"], run["metrics"]["fresh_admission_work"])
        boundary(p, run)

    def test_derivative_powers_are_local_to_surviving_terms(self):
        p = {"kind": "tangent_observable", "dimension": 2, "vector_field": [[term(1, 2, 0)], []],
             "points": [["1", "32"]], "word": [0], "target": ["1", "0"],
             "rows": [["1", "0"]], "rhs": ["1"]}
        for mode in ("auto", "direct"):
            run = solve(p, mode, 20, 6)
            self.assertEqual(run["result"], {"kind": "forced", "value": "2"})
            self.assertEqual(run["metrics"]["fresh_admission_work"], 13)
            self.assertLessEqual(run["metrics"]["work"], 20)
            needed = {**p, "vector_field": [[term(1, 0, 3)], []]}
            self.assertEqual(solve(needed, mode, 500, 6)["status"], "open")

    def test_sparse_screen_and_fallback(self):
        n = 24
        a = [[str((i + 1) * int(i == j)) for j in range(n)] for i in range(n)]
        p = {"kind": "linear_solve", "dimension": n, "matrix": a,
             "rhs": list(map(str, range(1, n + 1)))}
        for cap in (1200, 46305, 46306):
            run = self.run_solve(p, cap=cap)
            self.assertEqual(run["metrics"]["work"], 1175)
            self.assertEqual(run["metrics"]["fresh_admission_work"], 96)
            self.assertEqual(run["evidence"]["proof"]["rule"], "dense")
            self.assertEqual(run["result"]["solution"], ["1"] * n)
        a.reverse()
        p["rhs"].reverse()
        self.assertEqual(self.run_solve(p, cap=1200)["result"]["solution"], ["1"] * n)
        a[0][-1] = "0"
        self.assertEqual(self.run_solve(p, cap=1200)["result"]["kind"], "inconsistent")
        p["rhs"][0] = "0"
        self.assertEqual(self.run_solve(p, cap=1200)["result"]["kind"], "nonunique")
        a[0][-1], a[0][0], p["rhs"][0] = "1", "1", "2"
        self.assertEqual(self.run_solve(p)["result"]["solution"], ["1"] * n)

    def test_coordinate_product_uses_metric_and_replays_the_whole_field(self):
        from .test_product import wire
        for n in (12, 13, 16, 24):
            p = wire([{tuple(2 * int(i == j) for j in range(n)): 1} for i in range(n)], n)
            run = self.run_solve(p)
            self.assertEqual(run["result"]["sizes"], [1] * n)
            self.assertGreater(run["metrics"]["fresh_admission_work"], 0)
            if n == 12:
                self.assertEqual(run["metrics"]["work"], 2707)
        p = wire([{(2, 0): 1}, {(0, 2): 1}], 2)
        run = self.run_solve(p)
        p["metric"] = [["2", "1"], ["1", "2"]]
        self.assertFalse(self.run_solve(p)["result"]["product_verified"])
        wrong = envelope(p, run["evidence"]["proof"])
        with self.assertRaises(ValueError):
            admit(p, wrong)

    def test_statement_binding(self):
        p = tangent(["1","0","0"])
        e = self.run_solve(p)["evidence"]
        p["word"] = []
        with self.assertRaises(ValueError):
            admit(p,e)


if __name__ == "__main__":
    unittest.main()
