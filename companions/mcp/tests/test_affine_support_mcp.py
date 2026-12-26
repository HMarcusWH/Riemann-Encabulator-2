"""AF1 transport and charge binding."""

import os
import unittest
from copy import deepcopy

from encabulator_mcp import linear, registry
from encabulator_mcp.failures import ToolFailure


def call(name, **args):
    params = registry.model(name).model_validate(args, strict=True)
    return registry.TOOLS[name](**params.model_dump(exclude_unset=True))


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "native affine support")
class AffineSupportMCP(unittest.TestCase):
    def test_roundtrip(self):
        args = dict(linear.EXAMPLES["linear_affine_support"])
        result = call("linear_affine_support", **args)
        self.assertEqual(
            (result["objective"], result["method"], result["delivery"]),
            (1, "plane", "inline"),
        )
        del args["detail"]
        doc = result["certificate"]
        self.assertEqual(
            call("linear_check", certificate=doc, **args)["replay"], result["replay"]
        )
        changed = deepcopy(doc)
        changed["certificate"]["lower_bound"] = 0
        with self.assertRaises(ToolFailure):
            call("linear_check", certificate=changed, **args)
        with self.assertRaises(ToolFailure):
            call("linear_check", certificate=doc, charged_columns=[], **args)
        self.assertEqual(
            call("linear_affine_support", charged_columns=[], **args)["objective"], 0
        )
        for charges in ([1, 1], [1, 0], [3]):
            with self.assertRaises(ToolFailure):
                call("linear_affine_support", charged_columns=charges, **args)

    def test_bounded_high_nullity_continuation(self):
        for free in (False, True):
            cols = 4 + int(free)
            a = {"rows": 2, "columns": cols, "entries": [[0, i, 1] for i in range(4)]}
            charges = list(range(4))
            rhs = [1, int(free)]
            r = None
            if free:
                a["entries"].append([1, 4, 1])
                B = {"rows": 2, "columns": 1, "entries": [[1, 0, 1]]}
                T = {
                    "rows": 2,
                    "columns": 5,
                    "entries": [[0, i, 1] for i in range(5)] + [[1, 4, 1]],
                }
                r = call("linear_reduce", S=B, T=T, detail=True)["certificate"][
                    "certificate"
                ]
            cert = call(
                "linear_affine_support",
                matrix=a,
                rhs=rhs,
                charged_columns=charges,
                detail=True,
            )["certificate"]
            self.assertEqual(cert["certificate"]["status"], "feasible")
            proof, result = linear.bounded_affine_support(a, rhs, cert, 2, charges, r)
            self.assertEqual((result["status"], result["upper_bound"]), ("optimal", 1))
            proof["hit"][-1][1] = "0"
            with self.assertRaises(ValueError):
                linear._checker().check_affine_window(a, rhs, charges, proof)
