"""Portable replay, exact proposal fallbacks, and composed checks for issue 52."""
from copy import deepcopy
from fractions import Fraction
from itertools import combinations
import json
import os
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from encabulator_mcp import laws, linear, registry
from encabulator_mcp.failures import Code, ToolFailure


class PortableReplay(unittest.TestCase):
    def test_missing_native_and_rejections(self):
        args = linear.EXAMPLES["linear_check"]
        self.assertEqual(registry.backend_for("linear_check"), "base")
        with patch.dict(os.environ, ENCABULATOR_NATIVE=""):
            result = linear.linear_check(**args)
            self.assertEqual((result["checker"], result["replay"]["rank"]), ("python", 1))
            forged = deepcopy(args)
            forged["certificate"]["certificate"]["rank"] = True
            with self.assertRaises(ToolFailure) as err:
                linear.linear_check(**forged)
            self.assertEqual(err.exception.code, Code.REJECTED)
        for code in (Code.REJECTED, Code.LIMIT, Code.TIMEOUT, Code.FAILED):
            with patch.object(linear, "native", side_effect=ToolFailure(code, "stop")), self.assertRaises(ToolFailure) as err:
                linear.linear_check(**args)
            self.assertEqual(err.exception.code, code)

    def test_exactness_and_aliases(self):
        c = linear._checker()
        M = {"rows": 1, "columns": 2, "entries": [[0, 0, 1]]}
        S = {"rows": 2, "columns": 1, "entries": [[1, 0, 1]]}
        certificate = {"format": c.CERTIFICATE_FORMAT, "kind": "exactness",
                       "M_sha256": c.Matrix(M).digest(), "S_sha256": c.Matrix(S).digest(),
                       "certificate": {"r": 1, "M": {"prime": 5, "rows": [0], "columns": [0]},
                                       "S": {"prime": 5, "rows": [1], "columns": [0]}}}
        with patch.dict(os.environ, ENCABULATOR_NATIVE=""):
            self.assertEqual(linear.linear_check(certificate, M=M, S=S)["replay"]["gap"], 0)
            for args in ({"M": M, "S": S, "old_columns": []}, {"J": M, "S": S}, {"matrix": M, "S": S}):
                with self.assertRaises(ToolFailure) as error:
                    linear.linear_check(certificate, **args)
                self.assertEqual(error.exception.code, Code.INVALID)
            certificate["certificate"]["S"]["rows"] = [0]
            with self.assertRaises(ToolFailure):
                linear.linear_check(certificate, M=M, S=S)

    def test_no_shadow_operands_or_duplicate_sparse_values(self):
        args = linear.EXAMPLES["linear_check"]
        with self.assertRaises(ToolFailure):
            linear.linear_check(**args, J=args["matrix"])
        example = linear.EXAMPLES["linear_support"]
        cert = linear.linear_support(**example, detail=True)["certificate"]
        with self.assertRaises(ToolFailure):
            linear.linear_check(cert, **example, rhs=[])
        for entries in ([[1, 2], [1, 1], [2, 1]], [[0, 0], [1, 1], [2, 1]], [[2, 1], [1, 1]]):
            bad = dict(example, target={"length": 3, "entries": entries})
            with self.assertRaises(ToolFailure):
                linear.linear_check(cert, **bad)
            with self.assertRaises(ToolFailure):
                linear.linear_support(**bad)

    def test_integral_transforms_do_not_truncate(self):
        c = linear._checker()
        M = c.Matrix({"rows": 1, "columns": 1, "entries": [[0, 0, 1]]})
        body = dict.fromkeys(("u", "u_inverse", "v", "v_inverse"), [["1"]])
        self.assertEqual(c.check_smith(M, dict(body, invariants=["1"])), {"rank": 1})
        for d in (["3/2"], ["1", "2"]):
            with self.assertRaises(c.Rejected):
                c.check_smith(M, dict(body, invariants=d))
        with self.assertRaises(c.Rejected):
            c.check_smith(M, dict(body, u=[[1, 1]], invariants=["1"]))

    def test_eligible_order(self):
        c = linear._checker()
        # Independent dense reference, including noncontiguous coordinates.
        live = [0, 2, 4, 5, 6, 8, 10, 11]
        for mask in range(1 << len(live)):
            z = {j: (mask >> i) & 1 for i, j in enumerate(live)}
            for size in range(1, len(live) + 2):
                wanted = [s for s in combinations(live, size) if any(z[j] for j in s)]
                self.assertEqual(list(c.eligible_subsets(live, z, size)), wanted)
        # No all-quiet level can hide a hit or require a combinatorial scan.
        self.assertEqual(list(c.eligible_subsets(list(range(10000)), [0] * 10000, 6)), [])

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "native round trip")
    def test_native_round_trips(self):
        for kind in ("rank", "kernel", "solve", "gap", "smith", "lll", "reduce",
                     "affine_support", "block_quotient"):
            name = "linear_" + kind
            args = dict(linear.EXAMPLES[name])
            args.pop("detail", None)
            native = getattr(linear, name)(detail=True, **args)
            with self.subTest(kind=kind), patch.dict(os.environ, ENCABULATOR_NATIVE=""):
                replay = linear.linear_check(native["certificate"], **args)
                self.assertEqual(replay["replay"], native["replay"])
                self.assertEqual(replay["certificate_sha256"], native["certificate_sha256"])


class RationalLP(unittest.TestCase):
    def test_sparse_admission_is_opt_in_and_independent(self):
        n = 180
        args = {"objective": ["1"] * n, "rhs": ["0"] * n,
                "constraints": {"rows": n, "columns": n, "entries": [[i, i, "1"] for i in range(n)]}}
        goal = {"format": "encabulator/sparse-linear-goal-v1", "statement": {
            "type": "linearProgramOptimal", "problem": args, "point": ["0"] * n, "value": "0"}}
        policy = {"format": "encabulator/sparse-linear-policy-v1", "allowedTypes": ["linearProgramOptimal"]}
        opt = dict(sparse=True, detail=True, sparse_goal=goal, sparse_policy=policy)
        with patch.object(linear, "_dense", side_effect=AssertionError("unexpected densification")), \
                patch.object(linear, "_highs", side_effect=AssertionError("zero pair suffices")):
            normal = linear.linear_program(**args, detail=True)
            self.assertNotIn("sparse_proof", normal)
            prepared = linear.linear_program(**args, sparse=True, detail=True)["sparse_proof"]
            self.assertEqual((prepared["status"], prepared["established"]), ("prepared", False))
            checked = linear.linear_program(**args, **opt)
            self.assertEqual(normal["proof"], checked["proof"])
            self.assertEqual(checked["proof"]["admission"]["status"], "rejected")
            self.assertEqual((checked["status"], checked["value"]), ("optimal", "0"))
            proof = checked["sparse_proof"]
            self.assertEqual((proof["status"], proof["established"]), ("established", True))
            self.assertEqual(proof["receipt"]["proofSha256"], prepared["proofSha256"])
            call = dict(proof=proof["document"], goal=goal, policy=policy)
            size = linear.limits.call_bytes("verify_sparse_linear", call)
            self.assertEqual(proof["replay_call_bytes"], size)
            self.assertEqual(prepared["minimum_replay_call_bytes"], size)
            for limit in (size, size - 1):
                with patch.object(linear.limits, "REQUEST_LIMIT", limit):
                    proof = linear.linear_program(**args, **opt)["sparse_proof"]
                    self.assertTrue(proof["established"])
                    self.assertEqual("document" in proof, limit == size)
                    if limit < size:
                        self.assertEqual(proof["delivery"]["reason"], "request_limit")
            stale = dict(goal, statement=dict(goal["statement"], value="1"))
            for supplied in (dict(opt, sparse_goal=stale), dict(opt, sparse_policy=dict(policy, allowedTypes=[]))):
                result = linear.linear_program(**args, **supplied)
                self.assertEqual(result["status"], "optimal")
                self.assertEqual(result["sparse_proof"]["status"], "rejected")
                self.assertFalse(result["sparse_proof"]["established"])
            for bad in (dict(opt, sparse=False), dict(opt, sparse_goal=None), dict(opt, sparse_policy=None)):
                with self.assertRaises(ToolFailure):
                    linear.linear_program(**args, **bad)

    @staticmethod
    def _infeasible():
        args = {"objective": ["1"], "rhs": ["-1"],
                "constraints": {"rows": 1, "columns": 1, "entries": [[0, 0, "1"]]}}
        goal = {"format": "encabulator/sparse-linear-goal-v1",
                "statement": {"type": "linearProgramInfeasible", "problem": args}}
        policy = {"format": "encabulator/sparse-linear-policy-v1", "allowedTypes": ["linearProgramInfeasible"]}
        return dict(args, detail=True, sparse=True, sparse_goal=goal, sparse_policy=policy)

    def test_infeasibility_evidence_is_replayed(self):
        from encabulator_mcp.research_linear import verify_sparse_linear
        args = self._infeasible()
        with patch.object(linear, "_highs", side_effect=ToolFailure(Code.UNAVAILABLE, "absent")):
            checked = linear.linear_program(**args)
        self.assertEqual(checked["status"], "infeasible")
        self.assertTrue(checked["proof"]["established"])
        self.assertTrue(checked["sparse_proof"]["established"])
        certificate = checked["certificate"]
        replay = dict(matrix=args["constraints"], rhs=args["rhs"], objective=args["objective"])
        self.assertEqual(linear.linear_check(certificate, **replay)["replay"], checked["replay"])
        for mutation in ({"dual": []}, {"dual": [[0, "-1"]]}, {"dual": [[0, "1"], [0, "1"]]},
                         {"kind": "optimal"}, {"primal": []}, {"ray": []}, {"value": "0"}):
            forged = dict(certificate, certificate=dict(certificate["certificate"], **mutation))
            with self.subTest(change=mutation), self.assertRaises(ToolFailure):
                linear.linear_check(forged, **replay)
        for key in ("rhs_sha256", "matrix_sha256", "objective_sha256"):
            with self.assertRaises(ToolFailure):
                linear.linear_check(dict(certificate, **{key: "0" * 64}), **replay)
        with self.assertRaises(ToolFailure):
            linear.linear_check(dict(certificate, status="optimal"), **replay)
        doc = checked["sparse_proof"]["document"]
        for mutation in ({"dual": ["-1"]}, {"dual": ["0"]}, {"primal": []}, {"kind": "optimal"}):
            forged = dict(doc, witness=dict(doc["witness"], **mutation))
            with self.assertRaises(ToolFailure):
                verify_sparse_linear(forged, args["sparse_goal"], args["sparse_policy"])

    def test_admission_survives_offline_export(self):
        from encabulator_mcp import linear_export
        request = {"tool": "linear_program", "arguments": self._infeasible()}
        with TemporaryDirectory() as root, patch.object(linear, "_highs", return_value=None):
            out, manifest = linear_export.export_request(request, Path(root) / "bundle")
            self.assertEqual(manifest["checks"][-1]["replay"]["status"], "established")
            self.assertTrue(linear_export.verify_offline(out)["checked"])
            self.assertEqual(json.loads((out / "goal.json").read_bytes()), request["arguments"]["sparse_goal"])
            with self.assertRaises(linear_export.ExportFailed):
                linear_export.export_request(request, Path(root) / "bad", sparse_goal=b"{}", sparse_policy=b"{}")
            args = request["arguments"]["sparse_goal"]["statement"]["problem"]
            dense = linear_export.export_request(dict(request, arguments=args), Path(root) / "dense")
            self.assertTrue(linear_export.verify_offline(dense[0])["checked"])
            for bundle, meta in ((out, manifest), dense):
                path = bundle / "proof.json"
                doc = json.loads(path.read_bytes())
                witness = doc["witness"] if "witness" in doc else doc["steps"][1]["witness"]
                witness["dual"] = ["-1"]
                forged = linear._load_oracle().canonical(doc)
                path.write_bytes(forged)
                meta["files"]["proof.json"] = {"bytes": len(forged), "sha256": linear_export.sha256(forged)}
                (bundle / "manifest.json").write_bytes(linear_export.canonical_json(meta))
                with self.assertRaisesRegex(linear_export.ExportFailed, "differs from the checked LP"):
                    linear_export.verify_offline(bundle)

    def test_statuses_without_highs(self):
        self.assertEqual(registry.backend_for("linear_program"), "base")
        cases = [
            ("optimal", ["1/3", 1], ["-1/2", "1/2"], [[0, 0, -1], [0, 1, -1], [1, 0, 1], [1, 1, 1]]),
            ("unbounded", [1, -2], [1], [[0, 0, 1], [0, 1, -1]]),
            ("infeasible", [-1], [2, 3], [[0, 0, 1], [1, 0, 1]]),
            ("infeasible", [], [-1], []), ("unbounded", [-1], [], []), ("optimal", [], [], []),
        ]
        for status, cost, rhs, entries in cases:
            matrix = {"rows": len(rhs), "columns": len(cost), "entries": entries}
            with self.subTest(status=status), patch.object(linear, "_highs", side_effect=ToolFailure(Code.UNAVAILABLE, "absent")):
                out = linear.linear_program(cost, matrix, rhs, detail=True)
                self.assertEqual(out["status"], status)
                replay = linear.linear_check(out["certificate"], matrix=matrix, objective=cost, rhs=rhs)
                self.assertEqual(replay["replay"], out["replay"])
                self.assertEqual(out["route"], "rational_simplex" if rhs and cost else "empty_shape")
        with patch.object(linear, "_highs", return_value=None):
            self.assertEqual(linear.linear_program(**linear.EXAMPLES["linear_program"])["value"], "1")
            with self.assertRaises(ToolFailure):
                linear.linear_program([1]*25, {"rows": 1, "columns": 25, "entries": []}, [1])

    def test_generated_lp_certificates(self):
        rng = Random(72)
        def q():
            return str(Fraction(rng.randrange(-12, 13), rng.randrange(1, 15)))
        statuses = set()
        for _ in range(100):
            h, n = rng.randrange(1, 8), rng.randrange(1, 10)
            entries = [[i,j,v] for i in range(h) for j in range(n) if (v := q()) != "0" and rng.random() < 0.8]
            c, m, (cost, b) = linear._read({"rows": h, "columns": n, "entries": entries},
                                          ([q() for _ in range(n)], "columns"), ([q() for _ in range(h)], "rows"))
            result = linear._rational_lp(c, m, cost, b)
            statuses.add(c.check_lp(m, cost, b, result)["status"])
        self.assertEqual(statuses, {"optimal", "unbounded", "infeasible"})


class Composition(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "native affine proposer")
    def test_affine_continuation_reuses_reduction(self):
        for free in (0, 1):
            # The first two columns fit. A cheaper solution uses only column 2 and a possible free lift.
            entries = [[0, 0, 1], [0, 2, 1], [0, 3, 1], [0, 4, 1], [1, 1, 1], [1, 2, 1]]
            if free:
                entries.append([2, 5, 1])
            args = {"matrix": {"rows": 3, "columns": 5 + free, "entries": entries},
                    "rhs": [1, 1, free], "charged_columns": list(range(5))}
            result = linear.linear_affine_support(**args, through_cost=2, detail=True)
            self.assertEqual(result["status"], "feasible")
            cont = result["continuation"]
            self.assertEqual((cont["status"], cont["replay"]["upper_bound"]), ("optimal", 1))
            proof = cont["evidence"]
            self.assertEqual(proof["reduction"] is not None, bool(free))
            again = linear.linear_check(result["certificate"], **args, continuation=proof)
            self.assertEqual(again["continuation"]["replay"], cont["replay"])
            forged = deepcopy(proof)
            forged["exclusion"]["matrix_sha256"] = "0"*64
            with self.assertRaises(ToolFailure):
                linear.linear_check(result["certificate"], **args, continuation=forged)

    def test_law_disagreement_is_terminal(self):
        args = laws.EXAMPLES["law_min_support"]
        with patch.object(laws, "native", return_value={"status": "rejected"}):
            with self.assertRaises(ToolFailure) as error:
                laws.law_min_support(**args)
            self.assertEqual(error.exception.code, Code.REJECTED)
        with patch.object(laws, "native", side_effect=ToolFailure(Code.CAPACITY, "overflow")):
            result = laws.law_min_support(**args)
            self.assertEqual(result["orbit_check"]["status"], "open")
            self.assertTrue(result["verified"])
        with patch.object(laws, "native") as native:
            laws.law_min_support(**args, scope="all_states")
            native.assert_not_called()


if __name__ == "__main__":
    unittest.main()
