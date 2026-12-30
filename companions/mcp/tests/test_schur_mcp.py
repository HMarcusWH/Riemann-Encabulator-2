"""Exercise the installed integral composition producer and a native-free reviewer."""

from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import unittest

from encabulator_mcp.failures import Code

# Reuse the isolated stdio fixture under both unittest discovery and python -IB.
installed_server = runpy.run_path(str(Path(__file__).with_name("test_solver_composition.py")))[
    "installed_server"
]


def digest(obj):
    wire = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
    return sha256(wire.encode()).hexdigest()


def reseal(proof):
    """Force the checker past stale parent digests after an evidence mutation."""
    pins = {}
    for node in proof["candidate"]["nodes"]:
        for edge in node["parents"]:
            edge["receipt_sha256"] = pins[edge["id"]]
        pins[node["id"]] = digest(node)


def subject(q):
    return q["objects"][q["subject"]]


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires matching installed producer")
class IntegralCompression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stack = ExitStack()
        cls.addClassCleanup(stack.close)
        cls.producer = staticmethod(stack.enter_context(installed_server(True)))
        cls.reviewer = staticmethod(stack.enter_context(installed_server(False)))
        catalog = cls.reviewer("resources/read", {"uri": "encabulator://composition/v1"})
        inventory = json.loads(catalog["contents"][0]["text"])
        cls.example = inventory["examples"]["integral_schur"]

    def call(self, server, request, *, name="composition_solve", proof=None, error=None):
        args = {"request": request}
        if proof is not None:
            args.update(action="check", proof=proof)
        result = server("tools/call", {"name": name, "arguments": args})
        self.assertEqual(result["isError"], error is not None, str(result)[:500])
        packet = result["structuredContent"]
        if error is not None:
            self.assertEqual(packet["code"], error, str(packet)[:500])
            self.assertEqual(packet["mathematical_status"], "undetermined")
        return packet

    def checked(self, q):
        result = self.call(self.producer, q)
        self.assertEqual(result["status"], "checked")
        self.assertEqual(result["delivery"]["status"], "inline")
        receipt = self.call(self.reviewer, q, proof=result["proof"])
        self.assertEqual(receipt, result["verification"])
        self.assertEqual(receipt["objective_met"], result["objective_met"])
        self.assertFalse(receipt["formal"])
        self.assertEqual(receipt["scope"], "integral_filtered_complex")
        self.assertEqual(receipt["request_sha256"], digest(q))
        return result

    def test_installed_example_and_nonmember(self):
        plan = self.call(self.producer, self.example, name="composition_plan")
        self.assertNotIn("objective_met", plan)
        self.assertEqual(plan["missing"], [])
        self.assertEqual(
            plan["alternatives"][0]["slots"],
            [
                dict(id="response", method="integral_response_v1", parents=[]),
                dict(id="contraction", method="filtered_contraction_v1", parents=["response"]),
                dict(id="root", method="indexed_transport_v1", parents=["response", "contraction"]),
            ],
        )
        self.call(self.reviewer, self.example, error=Code.UNAVAILABLE)
        answer = self.checked(self.example)
        self.assertTrue(answer["objective_met"])
        root = answer["verification"]["conclusion"]
        self.assertEqual(root["cancelled"], 1)
        self.assertIs(root["image_member"], False)
        self.assertEqual(root["smith_diagonal"], ["1", "2"])
        self.assertEqual(root["transport"], ["exact_couple", "pages", "RE_infinity", "W"])
        self.assertEqual(
            root["reduced"],
            dict(
                weights=[[0], [1]],
                differentials=[[["2"]]],
                index=dict(linear=[[1], [1]], absolute=[[0], [1]], assembly="direct_sum"),
            ),
        )

    def test_integral_torsion_survives_without_strict_compression(self):
        q = deepcopy(self.example)
        subject(q).update(weights=[[0], [0]], index=None, pivot=None, differentials=[[["2"]]], rhs=["4"])
        result = self.checked(q)
        self.assertFalse(result["objective_met"])
        c = result["verification"]["conclusion"]
        self.assertIs(c["image_member"], True)
        self.assertEqual(c["cancelled"], 0)
        self.assertEqual(c["reduced"]["differentials"], [[["2"]]])
        self.assertEqual(
            result["proof"]["candidate"]["nodes"][0]["evidence"]["response"], {"solution": ["2"]}
        )
        # A rational half is not an integral lift. Likewise a unit can fail to
        # retract when its inverse would lower the filtration.
        subject(q)["rhs"] = ["1"]
        self.assertIs(self.checked(q)["verification"]["conclusion"]["image_member"], False)
        subject(q).update(weights=[[0], [1]], differentials=[[["1"]]], rhs=None)
        result = self.checked(q)
        self.assertFalse(result["objective_met"])
        self.assertIsNone(result["verification"]["conclusion"]["image_member"])

    def test_assembly_and_original_question_binding(self):
        proof = self.checked(self.example)["proof"]
        for assembly in ("product", "completion"):
            with self.subTest(assembly=assembly):
                q = deepcopy(self.example)
                subject(q)["index"]["assembly"] = assembly
                self.call(self.reviewer, q, proof=proof, error=Code.REJECTED)
                receipt = self.checked(q)["verification"]
                self.assertEqual(receipt["conclusion"]["reduced"]["index"]["assembly"], assembly)
        q = deepcopy(self.example)
        subject(q)["rhs"] = ["3", "5"]
        self.call(self.reviewer, q, proof=proof, error=Code.REJECTED)
        self.assertIs(self.checked(q)["verification"]["conclusion"]["image_member"], True)

    def test_resealed_changes_and_inference_edges(self):
        original = self.checked(self.example)["proof"]
        # Change one mathematical premise at a time, then recompute every
        # dependent hash. No rejection should depend on stale hashes alone.
        for path, replacement in (
            ((0, "response", "modulus"), "3"),
            ((0, "response"), {"solution": ["0", "0"]}),
            ((0, "smith", "diagonal", 1), "1"),
            ((1, "homotopy", 0, 0, 1), "1"),
            ((1, "blocks", 0, "weight"), 1),
            ((1, "projection", 1, 0, 0), "0"),
            ((1, "reduced", "differentials", 0, 0, 0), "1"),
            ((1, "unchecked_transfer"), True),
            ((2, "direction"), "surjection"),
            ((2, "image_member"), True),
            ((2, "transport"), ["exact_couple", "pages"]),
            ((2, "reduced", "index", "absolute", 1, 0), 0),
        ):
            with self.subTest(path=path):
                bad = deepcopy(original)
                target = bad["candidate"]["nodes"][path[0]]["evidence"]
                for key in path[1:-1]:
                    target = target[key]
                target[path[-1]] = replacement
                reseal(bad)
                self.call(self.reviewer, self.example, proof=bad, error=Code.REJECTED)
        for attack in ("swap", "omit", "hint", "repeat"):
            with self.subTest(attack=attack):
                bad = deepcopy(original)
                edges = bad["candidate"]["nodes"][-1]["parents"]
                if attack == "swap":
                    edges.reverse()
                elif attack == "omit":
                    edges.pop()
                elif attack == "hint":
                    edges[0]["role"] = "hint"
                else:
                    edges[1] = deepcopy(edges[0])
                self.call(self.reviewer, self.example, proof=bad, error=Code.REJECTED)

    def test_admission_limits_and_unproved_scope(self):
        # Planning checks domain admission independently of the MCP work ceiling.
        for rank in (33, 128, 129):
            q = deepcopy(self.example)
            subject(q).update(
                weights=[[0] * rank, [0]], index=None, pivot=None, differentials=[[["1"] * rank]], rhs=None
            )
            with self.subTest(rank=rank):
                if rank == 129:
                    self.call(self.producer, q, name="composition_plan", error=Code.INVALID)
                else:
                    plan = self.call(self.producer, q, name="composition_plan")
                    self.assertEqual(plan["missing"], [])
        for problem in ("extra", "assembly", "crossing", "basis", "scope", "quantifiers"):
            q = deepcopy(self.example)
            s = subject(q)
            if problem == "extra":
                s["predicted_cokernel"] = "trivial"
            elif problem == "assembly":
                s["index"]["assembly"] = "infinite_correction_series"
            elif problem == "crossing":
                # Valid at index zero but eventually reversed on the negative ray.
                s["index"]["linear"][1][1] = 3
            elif problem == "basis":
                s["pivot"] = dict(rows=[0, 0], columns=[0, 1])
            elif problem == "scope":
                q["objective"]["scope"] = "unrestricted_convergence"
            elif problem == "quantifiers":
                q["objective"]["quantifiers"].pop()
            with self.subTest(problem=problem):
                self.call(self.producer, q, name="composition_plan", error=Code.INVALID)
        for key, limit in (("max_nodes", 2), ("max_attempts", 1), ("construct_work", 1)):
            q = deepcopy(self.example)
            q["limits"][key] = limit
            with self.subTest(key=key):
                result = self.call(self.producer, q)
                self.assertEqual(result["status"], "open")
                self.assertFalse(result["objective_met"])
                self.assertIsNone(result["proof"])
                self.assertTrue(result["missing"])
        q = deepcopy(self.example)
        q["policy"]["allowed_operations"].remove("indexed_transport_v1")
        self.assertIn("indexed_transport_v1", self.call(self.producer, q)["missing"])
        q = deepcopy(self.example)
        q["objective"]["formal"] = True
        self.assertIn("--lean", self.call(self.producer, q, error=Code.UNAVAILABLE)["message"])


if __name__ == "__main__":
    unittest.main()
