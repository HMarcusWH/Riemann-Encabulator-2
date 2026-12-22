"""Certified linear algebra through the MCP layer: pilot fixtures, digests and refusals."""

from fractions import Fraction
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unittest

from encabulator_mcp import linear, registry
from encabulator_mcp.bridge import native
from encabulator_mcp.failures import Code, ToolFailure

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "qa/integration/beilinson-soule"
_SPEC = importlib.util.spec_from_file_location("check_linear", ROOT / "verification/check_linear.py")
independent = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(independent)


def call(name, **args):
    params = registry.model(name).model_validate(args, strict=True)
    return registry.TOOLS[name](**params.model_dump(exclude_unset=True))


def load(name):
    return json.loads((FIXTURES / name).read_bytes())


def dense(m):
    a = [[Fraction(0)] * m["columns"] for _ in range(m["rows"])]
    for i, j, v in m["entries"]:
        a[i][j] = Fraction(v)
    return a


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "needs the native executable")
class Linear(unittest.TestCase):
    def test_pilot_fixtures_reproduce_the_research_numbers(self):
        manifest = load("manifest.json")
        self.assertEqual(len(manifest["cases"]), 6)
        for case in manifest["cases"]:
            with self.subTest(case=case["id"]):
                J, S = load(case["J"]["file"]), load(case["S"]["file"])
                for m, meta in ((J, case["J"]), (S, case["S"])):
                    raw = (FIXTURES / meta["file"]).read_bytes().rstrip(b"\n")
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), meta["sha256"])
                old = load(case["old_columns"]["file"])
                result = call("linear_gap", J=J, S=S, old_columns=old)
                want = case["expected"]
                self.assertEqual(result["J_sha256"], case["J"]["sha256"])
                self.assertEqual(result["S_sha256"], case["S"]["sha256"])
                for key, field in (("rank_J", "rank_J"), ("kernel_J", "kernel_J"), ("rank_S", "rank_S"),
                                   ("gap", "gap"), ("inherited", "inherited"), ("new", "new")):
                    self.assertEqual(result[key], want[field], key)
                self.assertTrue(result["verified"])
                self.assertLess(len(json.dumps(result)), 2048)
                rank = call("linear_rank", matrix=J)
                self.assertEqual(rank["rank"], want["rank_J"])

    def test_detail_certificates_replay_and_bind_their_inputs(self):
        J, S = load("elliptic-d4-J.json"), load("elliptic-d4-S.json")
        old = load("elliptic-d4-old.json")
        full = call("linear_gap", J=J, S=S, old_columns=old, detail=True)
        cert = full["certificate"]
        again = call("linear_check", certificate=cert, J=J, S=S, old_columns=old)
        self.assertEqual(again["replay"], {"gap": 1, "inherited": 1, "new": 0})
        self.assertEqual(again["certificate_sha256"], full["certificate_sha256"])
        # The representative of the inherited class lies on old columns and in ker J.
        rep = cert["certificate"]["split"]["inherited"]["representatives"][0]
        self.assertTrue({i for i, _ in rep} <= set(old))
        a = dense(J)
        z = {i: Fraction(v) for i, v in rep}
        self.assertTrue(all(sum(row[i] * v for i, v in z.items()) == 0 for row in a))
        tampered = json.loads(json.dumps(cert))
        tampered["certificate"]["split"]["inherited"]["functionals"][0][0][1] = "12345"
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=tampered, J=J, S=S, old_columns=old)
        self.assertEqual(caught.exception.code, Code.REJECTED)
        other = load("elliptic-d5-J.json")
        with self.assertRaises(ToolFailure) as caught:
            call("linear_check", certificate=cert, J=other, S=S, old_columns=old)
        self.assertEqual(caught.exception.code, Code.REJECTED)

    def test_independent_python_checker_agrees(self):
        for case in load("manifest.json")["cases"]:
            with self.subTest(case=case["id"]):
                J, S = load(case["J"]["file"]), load(case["S"]["file"])
                old = load(case["old_columns"]["file"])
                full = call("linear_gap", J=J, S=S, old_columns=old, detail=True)
                cert = full["certificate"]
                self.assertEqual(independent.sha256(cert), full["certificate_sha256"])
                replay = independent.check(cert, matrix=J, second=S, old_columns=old)
                self.assertEqual(replay, full["replay"])
                for path in (("J", "rank"), ("S", "rank"), ("gap",)):
                    bad = json.loads(json.dumps(cert))
                    node = bad["certificate"]
                    for key in path[:-1]:
                        node = node[key]
                    node[path[-1]] += 1
                    with self.assertRaises(independent.Rejected):
                        independent.check(bad, matrix=J, second=S, old_columns=old)
                    with self.assertRaises(ToolFailure):
                        call("linear_check", certificate=bad, J=J, S=S, old_columns=old)
        J = load("elliptic-d4-J.json")
        for args in ({}, {"modulus": 2}):
            full = call("linear_kernel", matrix=J, detail=True, **args)
            self.assertEqual(independent.check(full["certificate"], matrix=J)["rank"], full["rank"])
        # Dense transforms of the pilot span matrices exceed the reply budget.
        S = load("encoder2-control-d3-S.json")
        self.assertIn("certificate_omitted", call("linear_smith", matrix=S, detail=True))
        example = registry.example("linear_smith")["matrix"]
        smith = call("linear_smith", matrix=example, detail=True)
        self.assertEqual(independent.check(smith["certificate"], matrix=example), {"rank": 3})
        bad = json.loads(json.dumps(smith["certificate"]))
        bad["certificate"]["invariants"] = ["2", "12", "6"]
        with self.assertRaises(independent.Rejected):
            independent.check(bad, matrix=example)

    def test_prime_fields_smith_and_solve(self):
        J = load("elliptic-d4-J.json")
        self.assertEqual(call("linear_rank", matrix=J, modulus=2)["rank"], 54)
        self.assertEqual(call("linear_rank", matrix=J, modulus=(1 << 61) - 1)["rank"], 56)
        with self.assertRaises(ToolFailure) as caught:
            call("linear_rank", matrix=J, modulus=4)
        self.assertEqual(caught.exception.code, Code.INVALID)
        smith = call("linear_smith", matrix=load("encoder2-control-d3-S.json"))
        self.assertEqual((smith["rank"], smith["torsion"]), (105, ["2"]))
        m = {"rows": 2, "columns": 2, "entries": [[0, 0, 2], [1, 1, "1/3"]]}
        solved = call("linear_solve", matrix=m, rhs={"length": 2, "entries": [[0, 1]]}, detail=True)
        self.assertEqual(solved["certificate"]["certificate"]["solution"], [[0, "1/2"]])
        with self.assertRaises(ToolFailure) as caught:
            call("linear_smith", matrix=m)
        self.assertEqual(caught.exception.code, Code.INVALID)

    def test_refusals_are_typed(self):
        for bad in ({"rows": 1, "columns": 1, "entries": [[0, 0, 0]]},
                    {"rows": 1, "columns": 1, "entries": [[0, 1, 1]]},
                    {"rows": 2, "columns": 1, "entries": [[1, 0, 1], [0, 0, 1]]},
                    {"rows": 1, "columns": 1, "entries": [[0, 0, "2/4"]]}):
            with self.subTest(bad=bad), self.assertRaises((ToolFailure, ValueError)) as caught:
                call("linear_rank", matrix=bad)
            if isinstance(caught.exception, ToolFailure):
                self.assertEqual(caught.exception.code, Code.INVALID)
        with self.assertRaises(ToolFailure) as caught:
            native("linear", "rank", {"matrix": load("elliptic-d5-J.json"), "work": 1000}, timeout=30)
        self.assertEqual(caught.exception.code, Code.LIMIT)
        nonzero = {"rows": 1, "columns": 2, "entries": [[0, 0, 1]]}
        with self.assertRaises(ToolFailure) as caught:
            call("linear_gap", J=nonzero, S={"rows": 2, "columns": 1, "entries": [[0, 0, 1]]})
        self.assertEqual(caught.exception.code, Code.INVALID)

    def test_examples_and_reply_budget(self):
        for name in linear.EXAMPLES:
            with self.subTest(name=name):
                result = call(name, **registry.example(name))
                self.assertTrue(result["verified"])
                if not registry.example(name).get("detail"):
                    self.assertLess(len(json.dumps(result)), 2048)


if __name__ == "__main__":
    unittest.main()
