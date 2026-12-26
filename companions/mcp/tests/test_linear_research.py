"""Verify the same exactness maps and sparse statements through MCP and independent replay."""
from copy import deepcopy
import os
import unittest
from unittest.mock import patch

from encabulator_mcp import linear, research_linear as rl
from encabulator_mcp.failures import Code, ToolFailure


class ResearchLinear(unittest.TestCase):
    def test_sparse_policy_and_goal(self):
        args = deepcopy(rl.EXAMPLES["verify_sparse_linear"])
        self.assertEqual(rl.verify_sparse_linear(**args)["status"], "established")
        args["goal"] = deepcopy(args["goal"])
        args["goal"]["statement"]["system"]["variables"] = 3
        with self.assertRaises(ToolFailure) as changed:
            rl.verify_sparse_linear(**args)
        self.assertEqual(changed.exception.code, Code.REJECTED)
        args = deepcopy(rl.EXAMPLES["verify_sparse_linear"])
        args["policy"]["allowedTypes"] = []
        with self.assertRaises(ToolFailure):
            rl.verify_sparse_linear(**args)

    def test_exactness_routes(self):
        args = deepcopy(rl.EXAMPLES["linear_exactness"])
        with patch.dict(os.environ, ENCABULATOR_NATIVE=""):
            with self.assertRaises(ToolFailure) as error:
                rl.linear_exactness(**args)
            self.assertEqual(error.exception.code, Code.UNAVAILABLE)
        if os.environ.get("ENCABULATOR_NATIVE"):
            for gap in (0, 1):
                if gap:
                    args["S"]["entries"] = []
                out = rl.linear_exactness(**args, detail=True)
                self.assertEqual(out["exact"], not gap)
                self.assertEqual(out["kind"], "gap" if gap else "exactness")
                operands = {"J" if gap else "M": args["M"], "S": args["S"]}
                for binary in (os.environ["ENCABULATOR_NATIVE"], ""):
                    with patch.dict(os.environ, ENCABULATOR_NATIVE=binary):
                        replay = linear.linear_check(out["certificate"], **operands)
                        self.assertEqual(replay["replay"]["gap"], gap)
            args["S"]["entries"] = [[0, 0, 1]]
            with self.assertRaises(ToolFailure) as invalid:
                rl.linear_exactness(**args)
            self.assertEqual(invalid.exception.code, Code.INVALID)

    def test_rejection_does_not_retry(self):
        for code in (Code.REJECTED, Code.TIMEOUT, Code.CAPACITY, Code.LIMIT, Code.FAILED):
            with patch.object(linear, "_call", side_effect=ToolFailure(code, "stop")) as native:
                with self.assertRaises(ToolFailure):
                    rl.linear_exactness(**rl.EXAMPLES["linear_exactness"])
                self.assertEqual(native.call_count, 1)
