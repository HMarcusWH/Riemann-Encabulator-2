"""Receipt interpretation is optional and cannot supply proof material."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from encabulator_mcp import guidance, linear, readings, registry, research_math, service, solver_composition
from encabulator_mcp.failures import Code, ToolFailure

try:
    from jsonschema import Draft202012Validator
except ImportError:
    Draft202012Validator = None


SOLVE = "composition_solve"
PROFILE = "solver-composition"
SAMPLE = Path(__file__).resolve().parents[2] / "solver/fixtures/examples/02-same-witness.json"


def review(kind):
    return deepcopy(guidance.lookup(PROFILE, "review:" + kind)["arguments"])


class Readings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry.modules()
        cls.available = service._availability(PROFILE)
        if Draft202012Validator:
            schema = readings.Reading.model_json_schema()
            Draft202012Validator.check_schema(schema)
            cls.validator = Draft202012Validator(schema)

    def read(self, tool, args, result=None, **options):
        if result is None:
            result = registry.TOOLS[tool](**args)
        before = readings.raw([args, result])
        doc = readings.present(tool, args, result, **options)
        self.assertEqual(readings.raw([args, result]), before)
        self.assertEqual(doc["references"]["result_sha256"], readings.digest(result))
        self.assertFalse(doc["automatic_retry"])
        readings.Reading.model_validate(doc)
        if Draft202012Validator:
            self.validator.validate(doc)
        return doc

    def test_examples_all_readers(self):
        for tool in readings.FIELDS:
            with self.subTest(tool=tool):
                if not self.available[registry.backend_for(tool)]:
                    self.skipTest("optional runtime absent")
                args = deepcopy(registry.example(tool))
                if tool.startswith("linear_") and tool != "linear_check":
                    args["detail"] = True
                result = registry.TOOLS[tool](**args)
                doc = self.read(tool, args, result)
                self.assertEqual(doc["evidence"], {
                    "composition_plan": "absent", "goal_plan": "absent", "fit_recurrence": "proposed",
                    "psd_budget": "calculation",
                }.get(tool, "independently_replayed"))
                if "status" in result:
                    with self.assertRaises(ValueError):
                        readings.present(tool, args, dict(result, status="unchecked"))

    def test_scoped_graph_from_isolated_worker(self):
        import asyncio
        from encabulator_mcp.worker import execute

        tool = "check_analysis_graph"
        args = dict(registry.example(tool), scope=True)
        result = asyncio.run(execute(tool, args))
        for view in ("concise", "full", "reference"):
            self.assertEqual(self.read(tool, args, result, view=view)["evidence"], "independently_replayed")
        rule = next(iter(result["scope"]["rules"]))
        for path in (("scope", "environment_sha256"), ("scope", "rules", rule, "checker_sha256"),
                     ("scope", "evidence_sha256"), ("claim_sha256",)):
            altered = deepcopy(result)
            target = altered
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = "0" * 64
            with self.subTest(path=path), self.assertRaises(ValueError):
                readings.present(tool, args, altered)

    def test_read_guides_and_operand_matrix(self):
        for profile in registry.PROFILES:
            for name in registry.advertised(profile):
                guide = guidance.lookup(profile, "read:" + name)
                self.assertEqual(guide["tool"], name)
                self.assertEqual(guide["offline_reader"], name in readings.FIELDS)
        with self.assertRaises(ToolFailure):
            guidance.lookup("full", "read:" + SOLVE)
        guide = guidance.lookup(PROFILE, "read:" + SOLVE)
        self.assertIn("verification.conclusion", guide["read"])
        self.assertIn("image_member", guide["next_action"])
        routes = guidance.lookup("linear", "read:linear_check")["operands_by_kind"]
        case = research_math._engine().LinearCertificate.INPUTS
        self.assertEqual(set(routes), set(linear._REPLAY_INPUTS))
        self.assertEqual({k for k, v in routes.items() if v["linear_certificate"]}, set(case))
        for kind, row in routes.items():
            self.assertEqual((set(row["required"]), set(row["optional"])), linear._REPLAY_INPUTS[kind])
            if kind in case:
                renames = {"gap": ["J", "S"], "exactness": ["M", "S"],
                           "reduce": ["S", "T"], "block_quotient": ["J", "S", "blocks"]}
                self.assertEqual(row["linear_certificate"]["inputs"], renames.get(kind, list(case[kind])))
        self.assertIsNone(routes["kernel"]["linear_certificate"])
        self.assertIsNone(routes["lp"]["linear_certificate"])
        self.assertEqual(routes["affine_support"]["linear_certificate"]["options"], ["charged_columns"])

    def test_false_membership_four_objectives(self):
        sample = json.loads(SAMPLE.read_bytes())
        goal_args = sample["solve_call"]["params"]["arguments"]
        doc = self.read("goal_solve", goal_args, sample["expected_solve"])
        self.assertIs(doc["answer"], False)
        self.assertTrue(doc["objective"]["met"])
        for desired, met in ((None, False), ({"decided": True}, True),
                             ({"member": True}, False), ({"member": False}, True)):
            args = deepcopy(sample["replay_call"]["params"]["arguments"])
            node = args["nodes"][0]
            if desired is None:
                del node["objective"]
            else:
                node["objective"]["conclusion"] = desired
            doc = self.read("case_replay", args)
            self.assertEqual(doc["evidence"], "independently_replayed")
            self.assertEqual(doc["answer_to"], "member")
            self.assertIs(doc["claim"]["member"], False)
            self.assertIs(doc["answer"], False)
            self.assertIs(doc["objective"]["met"], met)
        node["expected_goal_sha256"] = "0" * 64
        doc = self.read("case_replay", args)
        self.assertEqual(doc["evidence"], "rejected")
        self.assertIsNone(doc["answer"])

    def test_failures_have_no_mathematical_verdict(self):
        for code in Code:
            args = registry.example(SOLVE)
            packet = ToolFailure(code, "blocked").result(SOLVE, args)
            result = json.loads(json.dumps(packet["structuredContent"]))
            doc = self.read(SOLVE, args, result)
            self.assertEqual(doc["execution"], "failed")
            self.assertEqual(doc["evidence"], "rejected" if code == Code.REJECTED else "absent")
            self.assertIsNone(doc["answer"])
            self.assertIsNone(doc["objective"]["met"])
            self.assertTrue(doc["recovery"]["check"])
            with self.assertRaises(ValueError):
                readings.present(SOLVE, args, dict(result, code="unknown"))

    def test_check_only_dependency_loss_is_scoped(self):
        read_bytes = Path.read_bytes
        args_by_kind = {kind: review(kind) for kind in ("rational_panels", "parametric")}
        with patch.object(solver_composition, "native", side_effect=AssertionError("producer called")), \
                patch.object(solver_composition, "COORDINATOR", Path("/missing/composition.py")):
            for kind, args in args_by_kind.items():
                checked = solver_composition.composition_solve(**args)
                for missing in ("check_composition_shear.py", "check_linear.py"):
                    def reduced(path):
                        if path.name == missing:
                            raise FileNotFoundError(missing)
                        return read_bytes(path)
                    with self.subTest(kind=kind, missing=missing), patch.object(Path, "read_bytes", reduced):
                        ready = kind == "rational_panels" and missing == "check_composition_shear.py"
                        capabilities = service.capabilities(PROFILE, [SOLVE], subject=kind, action="check")
                        self.assertEqual(capabilities["tools"][SOLVE]["actions"], dict(solve=False, check=ready))
                        doc = self.read(SOLVE, args, checked)
                        if ready:
                            self.assertEqual(solver_composition.composition_solve(**args), checked)
                            self.assertEqual(doc["evidence"], "independently_replayed")
                        else:
                            with self.assertRaises(ToolFailure) as failure:
                                solver_composition.composition_solve(**args)
                            self.assertEqual(failure.exception.code, Code.UNAVAILABLE)
                            result = failure.exception.result(SOLVE, args)["structuredContent"]
                            self.assertEqual(self.read(SOLVE, args, result)["recovery"]["requires"],
                                             "composition checker")
                            self.assertEqual(doc["execution"], "blocked")
                            self.assertEqual(doc["next_action"], "restore_checker")
                            self.assertIsNone(doc["objective"]["met"])
                            self.assertIsNone(doc["claim"])

    def test_kernel_check_never_implies_a_case_bridge(self):
        args = deepcopy(registry.example("linear_check"))
        with patch.object(linear, "native", side_effect=ToolFailure(Code.UNAVAILABLE, "no native")):
            checked = self.read("linear_check", args)
        self.assertEqual(checked["claim"]["kind"], "kernel")
        self.assertEqual(checked["evidence"], "independently_replayed")
        goal = dict(kind="kernel", inputs=[args["matrix"]])
        node = dict(id="kernel", adapter="linear_certificate", goal=goal, evidence=args["certificate"])
        doc = self.read("case_replay", {"nodes": [node]})
        self.assertEqual(doc["evidence"], "rejected")
        self.assertIsNone(doc["claim"])

    def test_polarity_proposal_obstruction_and_inconclusive_bound(self):
        fit = self.read("fit_recurrence", registry.example("fit_recurrence"))
        self.assertEqual((fit["scope"], fit["evidence"]), ("sample_only", "proposed"))
        self.assertIsNone(fit["answer"])
        false = self.read("check_recurrence", dict(registry.example("check_recurrence"), coefficients=["1"]))
        self.assertEqual(false["evidence"], "independently_replayed")
        self.assertIs(false["answer"], False)
        obstruction = self.read("signed_comb", registry.example("signed_comb"))
        self.assertIs(obstruction["answer"], False)
        self.assertEqual(obstruction["answer_to"], "feasible")
        for gamma, sufficient in (("2", True), ("1", False)):
            bound = self.read("psd_budget", dict(registry.example("psd_budget"), gamma=gamma))
            self.assertTrue(bound["assumptions"])
            self.assertTrue(bound["open_obligations"])
            self.assertIs(bound["answer"], sufficient)
            self.assertEqual(bound["answer_to"], "sufficient")
        rejected = self.read("verify_proof", dict(registry.example("verify_proof"), policy="filter"))
        self.assertEqual(rejected["evidence"], "rejected")
        self.assertIsNone(rejected["answer"])

    def test_check_bound_to_parents_scope_and_proof(self):
        args = review("rational_panels")
        with patch.object(solver_composition, "_supports_native", side_effect=AssertionError):
            result = registry.TOOLS[SOLVE](**args)
            checked = self.read(SOLVE, args, result)
            self.assertEqual(checked["references"]["evidence_location"], "arguments")
            for change in ("missing", "parent", "proof", "scope", "assumption", "result"):
                altered, response = deepcopy(args), deepcopy(result)
                if change == "missing":
                    del altered["proof"]
                elif change == "parent":
                    altered["proof"]["candidate"]["nodes"][-1]["parents"].pop()
                elif change == "proof":
                    altered["proof"] = checked
                elif change == "scope":
                    response["scope"] = "all"
                elif change == "assumption":
                    response["assumptions"] = ["unlicensed"]
                else:
                    response = checked
                with self.assertRaises(ValueError, msg=change):
                    readings.present(SOLVE, altered, response)
        schur = self.read(SOLVE, review("integral_schur"))
        self.assertTrue(schur["objective"]["met"])
        self.assertGreater(schur["claim"]["cancelled"], 0)
        self.assertEqual(schur["answer_to"], "image_member")
        self.assertIs(schur["answer"], False)

    def test_inline_solve_and_replay_offline_delivery_and_formal_open(self):
        if not self.available["composition producer"]:
            self.skipTest("needs a native composition producer")
        args = dict(deepcopy(registry.example(SOLVE)), include_transport=True)
        result = registry.TOOLS[SOLVE](**args)
        doc = self.read(SOLVE, args, result)
        self.assertEqual(doc["references"]["evidence_location"], "result")
        replay = self.read(SOLVE, dict(request=args["request"], proof=result["proof"], action="check"))
        self.assertEqual(doc["claim"], replay["claim"])
        self.assertEqual(doc["references"]["evidence_sha256"], replay["references"]["evidence_sha256"])
        with self.assertRaises(ValueError):
            readings.present(SOLVE, args, dict(result, proof=None))
        args["request"]["limits"]["max_request_bytes"] = 1260
        receipt = registry.TOOLS[SOLVE](**args)
        doc = self.read(SOLVE, args, receipt)
        self.assertEqual(doc["delivery"], "offline")
        self.assertEqual(doc["evidence"], "reported_only")
        self.assertEqual(doc["references"]["reported_offline_sha256"], receipt["proof_sha256"])
        self.assertIsNone(doc["answer"])
        req = review("integral_schur")["request"]
        req["objective"]["formal"] = True
        coordinator = solver_composition._load(solver_composition.COORDINATOR)
        opened = coordinator.solve(req, solver_composition._leaf)
        doc = self.read(SOLVE, {"request": req}, opened)
        self.assertEqual(doc["formal"], "incomplete")
        self.assertEqual(doc["open_obligations"], ["formal_checker"])
        self.assertIsNone(doc["answer"])

    def test_linear_detail_gap_and_missing_proof(self):
        if not self.available["native"]:
            self.skipTest("needs native linear construction")
        args = deepcopy(registry.example("linear_gap"))
        summary = registry.TOOLS["linear_gap"](**args)
        self.assertEqual(self.read("linear_gap", args, summary)["evidence"], "reported_only")
        args["detail"] = True
        with self.assertRaises(ValueError):
            readings.present("linear_gap", args, summary)
        gap = self.read("linear_gap", args)
        self.assertGreater(gap["claim"]["gap"], 0)
        self.assertEqual(gap["answer_to"], "zero_gap")
        self.assertIs(gap["answer"], False)
        self.assertIs(self.read("linear_solve", dict(registry.example("linear_solve"), detail=True))["answer"], False)

    def test_three_views_and_cli(self):
        tool = "verify_proof"
        args = deepcopy(registry.example(tool))
        result = registry.TOOLS[tool](**args)
        full = self.read(tool, args, result, view="full")
        self.assertEqual(full["original"], dict(arguments=args, result=result))
        ref = self.read(tool, args, result, view="reference")
        self.assertEqual(full["references"], ref["references"])
        self.assertIsNone(ref["original"])
        self.assertIsNone(ref["claim"])
        with self.assertRaises(ValueError):
            readings.present(tool, dict(args, proof=ref), result)
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / (key + ".json") for key in ("args", "result")]
            for path, obj in zip(paths, (args, result), strict=True):
                path.write_bytes(readings.raw(obj))
            cmd = [sys.executable, "-B", "-m", "encabulator_mcp.readings", "--tool", tool, "--arguments",
                   str(paths[0]), "--result", str(paths[1]), "--view", "reference"]
            self.assertEqual(json.loads(subprocess.check_output(cmd)), ref)
            paths[1].write_bytes(b'{"a":1,"a":2}')
            with self.assertRaises(ValueError):
                readings.read(paths[1])


if __name__ == "__main__":
    unittest.main()
