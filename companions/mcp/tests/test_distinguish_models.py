"""MCP adapter for choosing the next distinguishing observation (issue #52, U6b)."""

import json
import unittest

from encabulator_mcp import discovery
from encabulator_mcp.failures import ToolFailure


class DistinguishModels(unittest.TestCase):
    def test_example_chooses_q5(self):
        result = discovery.distinguish_models(**discovery.EXAMPLES["distinguish_models"])
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual((result["status"], result["replay"]["chosen"]), ("optimal", "q5"))
        self.assertEqual(result["replay"]["basis"], "conditional_on_candidate_law")

    def test_observation_reopens_the_model_class(self):
        args = dict(discovery.EXAMPLES["distinguish_models"], observations=[[5, "3"]])
        result = discovery.distinguish_models(**args)
        self.assertEqual((result["status"], result["replay"]["unexplained"]), ("no_survivor", [[5, "3"]]))

    def test_minimax_over_models(self):
        candidates = [{"id": f"m{a}", "model": {"matrix": [[str(a)]], "output": ["1"], "initial": ["1"]}}
                      for a in (-2, -1, 1, 2)]
        menu = [{"id": "i1", "index": 1, "cost": "5"}, {"id": "i2", "index": 2, "cost": "1"}]
        result = discovery.distinguish_models(prefix=["1"], candidates=candidates, menu=menu, detail=True)
        self.assertEqual(result["replay"]["chosen"], "i1")
        self.assertEqual(result["evidence"]["basis"], "supplied_model")

    def test_missing_seed_is_refused(self):
        args = dict(discovery.EXAMPLES["distinguish_models"], prefix=["0"])
        with self.assertRaisesRegex(ToolFailure, "seed"):
            discovery.distinguish_models(**args)


if __name__ == "__main__":
    unittest.main()
