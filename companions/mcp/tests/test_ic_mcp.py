"""Follow the installed model guides, then replay without any native executable."""
from contextlib import ExitStack
from copy import deepcopy
import os
from pathlib import Path
import runpy
import unittest

from encabulator_mcp.failures import Code

fixtures = runpy.run_path(str(Path(__file__).with_name("test_schur_mcp.py")))
installed_server, subject, reseal = (fixtures[name] for name in ("installed_server", "subject", "reseal"))


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires matching installed producer")
class InteractingBlocks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        cls.producer = staticmethod(stack.enter_context(installed_server(True)))
        cls.reviewer = staticmethod(stack.enter_context(installed_server(False)))

    def call(self, server, name, args, error=None):
        rpc = server("tools/call", {"name": name, "arguments": args})
        self.assertEqual(rpc["isError"], error is not None, str(rpc)[:480])
        data = rpc["structuredContent"]
        if error is not None:
            self.assertEqual(data["code"], error, str(data)[:320])
            self.assertEqual(data["mathematical_status"], "undetermined")
        return data

    def request(self, kind):
        guide = self.call(self.reviewer, "engine_status", {"guide": "composition:" + kind})
        self.assertIn("unknown", guide["interpretation"])
        args = guide["arguments"]
        self.assertIn(subject(args["request"])["objective"], guide["subject_guide"]["objectives"])
        plan = self.call(self.producer, guide["tool"], args)
        self.assertEqual(plan["missing"], [])
        self.assertEqual([x["id"] for x in plan["alternatives"][0]["slots"]], ["local", "residual", "root"])
        return args["request"]

    def checked(self, q, verdict):
        result = self.call(self.producer, "composition_solve", dict(request=q))
        self.assertEqual(result["status"], "checked")
        self.assertEqual(result["delivery"]["status"], "inline")
        args = dict(request=q, action="check", proof=result["proof"])
        receipt = self.call(self.reviewer, "composition_solve", args)
        self.assertEqual(receipt, result["verification"])
        self.assertIs(receipt["formal"], False)
        self.assertIs(receipt["objective_met"], verdict == "certified")
        self.assertEqual(receipt["conclusion"]["status"], verdict)
        changed = deepcopy(args)
        changed["proof"]["candidate"]["nodes"][-1]["evidence"]["status"] = (
            "certified" if verdict != "certified" else "unknown")
        self.call(self.reviewer, "composition_solve", changed, Code.REJECTED)
        return receipt["conclusion"], args

    def test_completion_and_sum(self):
        q = self.request("causal_complex")
        self.call(self.reviewer, "composition_solve", dict(request=q), Code.UNAVAILABLE)
        answer, args = self.checked(q, "certified")
        self.assertEqual(answer["convergence"]["torsion"], ["2"])
        self.assertTrue(answer["convergence"]["strong"])
        edited = deepcopy(args)
        edited["proof"]["candidate"]["nodes"][0]["evidence"]["det"][-1] = "2"
        reseal(edited["proof"])
        self.call(self.reviewer, "composition_solve", edited, Code.REJECTED)

        s = subject(q)
        s["assembly"] = "direct_sum"
        self.call(self.reviewer, "composition_solve", args, Code.REJECTED)
        projected, proof = self.checked(q, "obstructed")
        self.assertFalse(projected["compression"])
        self.assertIsNone(projected["convergence"])
        self.assertEqual(projected["pivot_obstruction"], "infinite_inverse")
        self.assertEqual(projected["obstruction"], "incomplete_target")
        self.assertEqual(projected["projected_target"]["torsion"], ["2"])
        proof["proof"]["candidate"]["nodes"][1]["evidence"]["projection"]["correction"][0][0][0] = "1"
        reseal(proof["proof"])
        self.call(self.reviewer, "composition_solve", proof, Code.REJECTED)
        s["bands"][1][1][0] = "0"
        self.assertEqual(self.checked(q, "unknown")[0]["obstruction"], "infinite_inverse")
        s["bands"][1][1][0] = "-1"
        s["objective"] = "compression"
        self.assertFalse(self.checked(q, "obstructed")[0]["compression"])
        # Remove the lag from both A and C. The residual is still z·2.
        s.update(objective="strong", bands=[[["1", "1"], ["1", "1"]], [["0", "0"], ["0", "2"]]])
        self.assertEqual(self.checked(q, "obstructed")[0]["obstruction"], "incomplete_target")
        s.update(assembly="product", bands=[[["1", "1"], ["1", "0"]], [["-1", "0"], ["0", "0"]]])
        unknown = self.checked(q, "unknown")[0]
        self.assertTrue(unknown["compression"])
        self.assertIsNone(unknown["convergence"])

    def test_automatic_block_and_shear_in_one_proof(self):
        q = self.request("causal_complex")
        # A has determinant -1 but no scalar unit. The residual is
        # z(I + 3z E12), so its two free head coordinates are finite.
        subject(q).update(assembly="direct_sum", cells=[[0, 4, 4]], bands=[
            [[str(v) for v in row] for row in band] for band in (
                [[2, 3, 0, 0], [3, 4, 0, 0], [0]*4, [0]*4],
                [[0]*4, [0]*4, [0, 0, 1, 0], [0, 0, 0, 1]],
                [[0]*4, [0]*4, [0, 0, 0, 3], [0]*4])])
        claim, args = self.checked(q, "certified")
        self.assertEqual(claim["selected"], dict(rows=[0, 1], columns=[0, 1]))
        self.assertEqual(claim["convergence"]["head_free"], 2)
        for node, field in ((0, "selected"), (1, "shears")):
            bad = deepcopy(args)
            del bad["proof"]["candidate"]["nodes"][node]["evidence"][field]
            reseal(bad["proof"])
            self.call(self.reviewer, "composition_solve", bad, Code.REJECTED)

    def test_integral_tower(self):
        q = self.request("integral_tower")
        self.assertEqual(self.checked(q, "certified")[0]["limit_order"], "3")
        subject(q).update(modulus="0", period=["-2"])
        answer, args = self.checked(q, "obstructed")
        self.assertFalse(answer["derived_zero"])
        nodes = args["proof"]["candidate"]["nodes"]
        nodes[1]["evidence"]["nonzero_class"]["difference"][0] = "0"
        reseal(args["proof"])
        self.call(self.reviewer, "composition_solve", args, Code.REJECTED)

    def test_quotient_and_nonsplit_extension(self):
        q = self.request("presented_map")
        self.assertEqual(self.checked(q, "certified")[0]["image_index"], "2")
        subject(q).update(source_relations=[["4"]], target_relations=[["2"]],
                          map=[["1"]], rhs=["1"], objective="section")
        answer, _ = self.checked(q, "obstructed")
        self.assertTrue(answer["surjective"])
        self.assertEqual(answer["section_status"], "nonsplit")
        subject(q)["source_relations"] = [["3"]]
        self.call(self.producer, "composition_solve", dict(request=q), Code.INVALID)

    def test_formal_recovery_does_not_weaken_the_question(self):
        q = self.request("causal_complex")
        q["objective"]["formal"] = True
        args = dict(request=q)
        self.assertIn("formal_instance", self.call(self.producer, "composition_plan", args)["missing"])
        failure = self.call(self.producer, "composition_solve", args, Code.UNAVAILABLE)
        self.assertEqual(failure["recovery"]["action"], "review_formal_scope")
        subject(q)["objective"] = "compression"
        self.assertEqual(self.call(self.producer, "composition_plan", args)["missing"], [])
        failure = self.call(self.producer, "composition_solve", args, Code.UNAVAILABLE)
        self.assertIn("--lean", failure["recovery"]["offline_route"])


if __name__ == "__main__":
    unittest.main()
