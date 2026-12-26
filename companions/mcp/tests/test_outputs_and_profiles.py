"""Typed output schemas and server-start profiles (issue #52, U7).

Success, partial success, an obligation left open, omission, a missing backend and
malformed responses are each checked against the advertised schema with Draft 2020-12
validation. Profiles are checked through Service.dispatch, which both transports use.
"""
import asyncio
import copy
import json
import unittest

from encabulator_mcp import outputs
from encabulator_mcp.backends import available, configure
from encabulator_mcp.failures import Code, ToolFailure
from encabulator_mcp.registry import backend_for, PROFILES, TOOLS, advertised, catalogue, example
from encabulator_mcp.service import RPCError, Service
from encabulator_mcp.worker import execute

try:
    from jsonschema import Draft202012Validator
except ImportError:  # the base installation has no jsonschema
    Draft202012Validator = None


def run(name, arguments):
    return asyncio.run(execute(name, arguments))


def dispatch(service, method, params):
    return asyncio.run(service.dispatch(method, params))


@unittest.skipIf(Draft202012Validator is None, "needs jsonschema")
class OutputSchemas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        configure()
        cls.native = available()["native"]
        cls.validators = {name: Draft202012Validator(spec["outputSchema"]) for name, spec in catalogue().items()}

    def valid(self, name, value):
        errors = sorted(self.validators[name].iter_errors(value), key=str)
        self.assertEqual(errors, [], f"{name}: {errors[:1]}")

    def invalid(self, name, value):
        self.assertFalse(self.validators[name].is_valid(value), f"{name} accepted {json.dumps(value)[:200]}")

    def test_every_schema_is_well_formed(self):
        for name, spec in catalogue().items():
            Draft202012Validator.check_schema(spec["outputSchema"])
            self.assertEqual(spec["outputSchema"]["type"], "object", name)
        self.assertEqual(set(outputs.SCHEMAS), {
            "linear_exclude", "linear_program", "linear_support", "native_orbit", "linear_exactness",
            "case_propose", "case_replay", "case_adapters", "verify_sparse_linear"})

    def test_examples_and_actual_success(self):
        for name in outputs.SCHEMAS:
            if backend_for(name) == "native" and not self.native:
                with self.assertRaises(ToolFailure) as missing:
                    run(name, example(name))
                self.assertEqual(missing.exception.code, Code.UNAVAILABLE)
                self.valid(name, missing.exception.result(name, example(name))["structuredContent"])
            else:
                self.valid(name, run(name, example(name)))
        self.valid("linear_program", run("linear_program", dict(example("linear_program"), detail=True)))
        infeasible = {"objective": ["1"], "rhs": ["-1"], "constraints": {"rows": 1, "columns": 1, "entries": [[0, 0, "1"]]}}
        self.valid("linear_program", run("linear_program", infeasible))
        hit = run("linear_exclude", {"matrix": example("linear_support")["matrix"], "target": [0, 1, 1], "through_size": 6})
        self.assertEqual(hit["status"], "hit")
        self.valid("linear_exclude", hit)

    def test_partial_success_and_open_obligations(self):
        from encabulator_mcp.linear import _exclude_core
        entries = sorted([[i, i, 1] for i in range(27)] + [[i, 27, 1] for i in range(4)])
        matrix = {"rows": 27, "columns": 28, "entries": entries}
        stopped = _exclude_core(matrix, [1] * 28, 5, False, work=1000)[1]
        self.assertEqual(stopped["status"], "open")
        self.valid("linear_exclude", stopped)
        if self.native:
            both = str(((1 << 31) - 1) * ((1 << 32) - 5))
            open_minimum = run("native_orbit", {"model": {"matrix": [["1"]], "output": [both], "initial": [str(2**127 - 1)]},
                                                "taps": ["-1", "1"], "detail": True})
            self.assertEqual((open_minimum["status"], open_minimum["minimality"]), ("verified", "open"))
            self.assertNotIn("minimal", open_minimum)
            self.valid("native_orbit", open_minimum)
            rejected = run("native_orbit", dict(example("native_orbit"), taps=["5", "-6", "1"], detail=True))
            self.valid("native_orbit", rejected)
        # An exact LP result whose proof admission failed is a partial success, reported beside it.
        program = run("linear_program", example("linear_program"))
        program["proof"].update(established=False, admission={"status": "rejected", "reason": "wire size"})
        self.valid("linear_program", program)

    def test_omission(self):
        entries = sorted([[i, i, 1] for i in range(27)] + [[i, 27, 1] for i in range(4)])
        out = run("linear_support", {"matrix": {"rows": 27, "columns": 28, "entries": entries}, "target": [1] * 28,
                                     "max_size": 5, "detail": True})
        self.assertNotIn("certificate", out)
        self.assertEqual(out["delivery"]["status"], "offline")
        self.valid("linear_support", out)

    def test_failures_and_a_missing_backend(self):
        for code in (Code.UNAVAILABLE, Code.LIMIT, Code.REJECTED, Code.INVALID):
            data = ToolFailure(code, "x").result("linear_program", {})["structuredContent"]
            data = json.loads(json.dumps(data))
            for name in outputs.SCHEMAS:
                self.valid(name, data)
        data = json.loads(json.dumps(ToolFailure(Code.UNAVAILABLE, "x").result("linear_program", {})["structuredContent"]))
        data["code"] = "SOMETHING_ELSE"
        self.invalid("linear_program", data)

    def test_malformed_responses_are_refused(self):
        support = run("linear_support", example("linear_support"))
        program = run("linear_program", example("linear_program"))
        orbit = (run("native_orbit", example("native_orbit")) if self.native else
                 {"scope": "given_initial_state", "taps": ["-2", "1"], "status": "verified", "minimal": True})
        self.valid("native_orbit", orbit)
        exclusion = run("linear_exclude", example("linear_exclude"))
        cases = [("linear_support", support, {"verified": False}), ("linear_support", support, {"support": []}),
                 ("linear_support", support, {"weights": [[0, "1.5"]]}), ("linear_support", support, {"matrix_sha256": "x"}),
                 ("linear_program", program, {"status": "maybe"}), ("linear_program", program, {"value": 1}),
                 ("native_orbit", orbit, {"taps": [6, -5, 1]}), ("native_orbit", orbit, {"scope": "all_initial_states"}),
                 ("linear_exclude", exclusion, {"status": "hit"}), ("linear_exclude", exclusion, {"status": "open"}),
                 ("linear_exclude", exclusion, {"through_size": 7})]
        for name, base, change in cases:
            with self.subTest(name=name, change=change):
                self.invalid(name, {**copy.deepcopy(base), **change})
        no_minimal = {k: v for k, v in orbit.items() if k != "minimal"}
        self.invalid("native_orbit", no_minimal)
        no_value = {k: v for k, v in program.items() if k != "value"}
        self.invalid("linear_program", no_value)


class Profiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        configure()

    def test_full_is_the_default_and_every_tool(self):
        self.assertEqual(advertised(), sorted(TOOLS))
        listed = dispatch(Service(), "tools/list", {})["tools"]
        self.assertEqual([t["name"] for t in listed], sorted(TOOLS))

    def test_profiles_filter_tools_resources_and_calls_consistently(self):
        for profile in PROFILES:
            service = Service(profile)
            names = [t["name"] for t in dispatch(service, "tools/list", {})["tools"]]
            self.assertEqual(names, advertised(profile))
            self.assertIn("engine_status", names)
            completion = dispatch(service, "completion/complete", {
                "ref": {"type": "ref/resource", "uri": "encabulator://examples/{name}"},
                "argument": {"name": "name", "value": ""}})["completion"]
            self.assertEqual(completion["total"], len(names))
            catalog = json.loads(dispatch(service, "resources/read", {"uri": "encabulator://catalog"})["contents"][0]["text"])
            self.assertEqual(catalog["profile"]["advertised"], len(names))
            self.assertEqual(catalog["profile"]["implemented"], len(TOOLS))
            listed = {entry["name"] for group in catalog["groups"].values() for entry in group}
            self.assertEqual(listed, set(names))
            self.assertTrue(all(route["source"] in names for route in catalog["fallback_routes"]))
            summary = json.loads(dispatch(service, "resources/read", {"uri": "encabulator://capabilities"})["contents"][0]["text"])
            self.assertEqual(sorted(summary["tools"]), names)
            for name in names:
                dispatch(service, "resources/read", {"uri": f"encabulator://examples/{name}"})
            outside = sorted(set(TOOLS) - set(names))
            for name in outside[:3]:
                with self.assertRaises(RPCError) as caught:
                    dispatch(service, "tools/call", {"name": name, "arguments": example(name)})
                self.assertEqual(caught.exception.error["data"]["implemented"], True)
                with self.assertRaises(RPCError):
                    dispatch(service, "resources/read", {"uri": f"encabulator://examples/{name}"})

    def test_each_profile_keeps_its_checker(self):
        checkers = {"linear": "linear_check", "laws": "check_recurrence", "analysis": "verify_analysis",
                    "formal": "verify_proof"}
        for profile, checker in checkers.items():
            self.assertIn(checker, advertised(profile))
        summary = json.loads(dispatch(Service("linear"), "resources/read",
                                      {"uri": "encabulator://capabilities"})["contents"][0]["text"])
        self.assertIsNotNone(summary["tools"]["linear_exclude"]["offline_route"])
        self.assertTrue(summary["tools"]["linear_program"]["typed_output"])
        for name in ("linear_exactness", "case_replay", "case_propose", "linear_check", "verify_sparse_linear"):
            self.assertIsNotNone(summary["tools"][name]["offline_route"])

    def test_unknown_profile(self):
        with self.assertRaises(ValueError):
            Service("everything")


if __name__ == "__main__":
    unittest.main()
