"""Contract checks for the analytical MCP tools against bundled implementations."""
from copy import deepcopy
from fractions import Fraction
import json
from typing import get_args
import unittest

from encabulator_mcp import analytic as m
from encabulator_mcp import registry, worker
from encabulator_mcp.failures import Code, ToolFailure


def call(name, **arguments):
    import asyncio
    return asyncio.run(worker.execute(name, arguments))


class AnalyticalTools(unittest.TestCase):
    def test_examples_are_strict_wire_calls(self):
        for name, raw in m.EXAMPLES.items():
            with self.subTest(tool=name):
                args = registry.model(name).model_validate(raw).model_dump()
                result = registry.TOOLS[name](**args)
                self.assertEqual(result, json.loads(json.dumps(result, allow_nan=False)))
        for name, modifications in (
            ("signed_comb", {"spacing_inverse": True}),
            ("trace_rank", {"use_span": "yes"}),
            ("hidden_rank", {"n": "4"}),
            ("trace_rank_bound", {"a": 3.0}),
            ("psd_budget", {"eta": "1e987654321"}),
            ("gaussian_weights", {"bits": 401}),
        ):
            with self.subTest(tool=name), self.assertRaises(ValueError):
                registry.model(name).model_validate({**m.EXAMPLES[name], **modifications})

    def test_all_supported_profiles(self):
        profiles = {goal["kind"]: goal for goal in m.analytical_examples()["goals"]}
        self.assertEqual(set(profiles), set(get_args(m.Profile)))
        self.assertEqual(set(profiles), set(m._api().PROFILES))
        for kind, goal in profiles.items():
            with self.subTest(profile=kind):
                self.assertIn(goal, m.analytical_examples(kind)["goals"])
                response = m.prove_analysis(goal)
                self.assertEqual(response["status"],
                                 "conditional" if kind == "weil-direction" else "established")
                # The complement profile labels the verified matrix claim as PSD.
                self.assertEqual(response["results"][0]["kind"],
                                 "psd" if kind == "spectral-complement" else kind)
                self.assertEqual(response, json.loads(json.dumps(response, allow_nan=False)))

    def test_batch_and_negative_controls(self):
        goal = deepcopy(m.EXAMPLES["prove_analysis"]["goal"])
        batch = {"kind": "all", "goals": [goal, goal]}
        receipt = m.prove_analysis(batch)
        replay = m.verify_analysis(batch, receipt["evidence"])
        self.assertEqual(replay["unique_goals"], 1)
        self.assertEqual(replay["requested_goals"], 2)
        self.assertEqual(replay["results"], receipt["results"])
        with self.assertRaises(ValueError):
            m.verify_analysis(goal, receipt["evidence"])
        with self.assertRaises(ValueError):
            m.verify_analysis({**goal, "F": "83"}, m.EXAMPLES["verify_analysis"]["evidence"])
        corrupted = deepcopy(receipt["evidence"])
        next(iter(corrupted["proofs"].values()))["rank"] = 0
        with self.assertRaises(ValueError):
            m.verify_analysis(batch, corrupted)
        for invalid in (
            {"kind": "all", "goals": [goal] * 33},
            {"kind": "all", "goals": [batch]},
            {"kind": "../rankbound.py"}, {**goal, "n": 4.0},
            {**goal, "F": "84/1"}, {**goal, "path": "/tmp/source"},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                m.prove_analysis(invalid)

    def test_ranks_and_signed_gaps(self):
        result = m.hidden_rank(**m.EXAMPLES["hidden_rank"])["results"][0]
        self.assertEqual(result["minimum_rank"], 999900)
        self.assertFalse(m.hidden_rank(4, 1, "3", "12", "83")["results"][0]["feasible"])
        factors = {**m.EXAMPLES["trace_rank"], "plus": [["0","0","0","9/5"], ["0","0","0","12/5"]]}
        self.assertEqual(m.trace_rank(**factors)["results"][0]["rank_lower"], 0)
        self.assertEqual(m.trace_rank(**factors, use_span=True)["results"][0]["rank_lower"], 3)
        self.assertEqual(m.trace_rank_bound("3", "9", "84", 1, "9")["rank_lower"], 3)
        self.assertEqual(m.trace_rank_bound("3", "-3", "0", 0, "1")["rank_lower"], 0)
        with self.assertRaises(ValueError):
            m.trace_rank_bound("1", "1", "1", 1, "1")
        for spacing in (4, 8):
            boundary = spacing**2 // 4
            self.assertTrue(m.signed_comb(spacing, boundary)["results"][0]["feasible"])
            self.assertFalse(m.signed_comb(spacing, boundary + 1)["results"][0]["feasible"])
            with self.assertRaises(ValueError):
                m.signed_comb(spacing, spacing - 1)

    def test_preconditions_are_invalid_input(self):
        """U3: a violated premise is the caller's error; a failed sufficient test stays inconclusive."""
        with self.assertRaises(ToolFailure) as caught:
            call("psd_budget", epsilon="1", eta="1", gamma="1/2")
        self.assertEqual(caught.exception.code, Code.INVALID)
        self.assertEqual(call("psd_budget", epsilon="1", eta="3/4", gamma="1/2")["status"], "inconclusive")

    def test_conditional_and_interval_tools(self):
        self.assertEqual(m.psd_budget("5", "3", "2")["margin"], "0")
        self.check_psd_batch()

    def check_psd_batch(self):
        """U5: one worker for 128 items, each equal to its single call; an invalid item leaves siblings alone."""
        items = [{"id": f"q{k}", "epsilon": str(Fraction(5 + k, 3)), "eta": "3/2", "gamma": str(k % 7)} for k in range(127)]
        items.insert(40, {"id": "bad", "epsilon": "1", "eta": "1", "gamma": "0"})
        out = call("psd_budget_batch", items=items)
        self.assertEqual([r["id"] for r in out["results"]], [i["id"] for i in items])
        for item, result in zip(items, out["results"]):
            if item["id"] == "bad":
                self.assertEqual(result["status"], "invalid_input")
                continue
            single = m.psd_budget(item["epsilon"], item["eta"], item["gamma"])
            self.assertEqual({k: result[k] for k in ("status", "sufficient", "margin")},
                             {k: single[k] for k in ("status", "sufficient", "margin")})
        self.assertEqual(sum(out["counts"].values()), 128)
        self.assertEqual(out["counts"]["invalid_input"], 1)
        wide = "1" + "0" * 200  # beyond the 128-bit native batch, exact here
        big = call("psd_budget_batch", items=[{"id": "w", "epsilon": wide, "eta": "3", "gamma": "2"}])
        self.assertEqual(big["results"][0]["margin"], str(2 * (int(wide) - Fraction(1, 2)) - 9))
        with self.assertRaises(ToolFailure) as caught:
            call("psd_budget_batch", items=[{"id": "x", "epsilon": "1", "eta": "0", "gamma": "0"}] * 2)
        self.assertEqual(caught.exception.code, Code.INVALID)
        with self.assertRaises(ToolFailure):
            call("psd_budget_batch", items=items + [{"id": "extra", "epsilon": "1", "eta": "0", "gamma": "0"}])
        self.assertEqual(m.psd_budget("5", "7/2", "2")["status"], "inconclusive")
        self.assertTrue(m.psd_budget("5", "4", "11")["sufficient"])
        with self.assertRaises(ValueError):
            m.psd_budget("5", "5", "1")
        bounds = m.signed_sum(**m.EXAMPLES["signed_sum"], tail="1/2")
        self.assertEqual(bounds["finite"], ["3/4", "5/4"])
        self.assertEqual(bounds["conditional_total"], ["1/4", "7/4"])
        gauss = m.gaussian_weights([["0","0"], ["1","1"]], ["0","0"])
        lo, hi = m.signed_sum(**gauss, values=["1"])["finite"]
        self.assertLessEqual(Fraction(lo), 1)
        self.assertGreaterEqual(Fraction(hi), 1)
        bracket = m.eigenvalue_bracket(**m.EXAMPLES["eigenvalue_bracket"])
        self.assertLess(Fraction(bracket["lower_exclusive"]), 1)
        self.assertGreater(Fraction(bracket["upper_exclusive"]), 1)
        bad = deepcopy(m.EXAMPLES["eigenvalue_bracket"])
        bad["enclosure"][0][1] = ["2", "1"]
        with self.assertRaises(ValueError):
            m.eigenvalue_bracket(**bad)


if __name__ == "__main__":
    unittest.main()
