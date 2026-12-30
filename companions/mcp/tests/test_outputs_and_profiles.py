"""Typed output schemas and server-start profiles (issue #52, U7).

Success, partial success, an obligation left open, omission, a missing backend and
malformed responses are each checked against the advertised schema with Draft 2020-12
validation. Profiles are checked through Service.dispatch, which both transports use.
"""
import asyncio
import copy
import json
import os
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from encabulator_mcp import outputs
from encabulator_mcp.backends import available, configure
from encabulator_mcp.failures import Code, ToolFailure
from encabulator_mcp.registry import backend_for, PROFILES, TOOLS, advertised, catalogue, example
from encabulator_mcp.service import _availability, PROMPTS, RPCError, Service, prompts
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
        cls.specifications = catalogue() | catalogue("solver-composition")
        cls.validators = {name: Draft202012Validator(spec["outputSchema"]) for name, spec in cls.specifications.items()}

    def valid(self, name, value):
        errors = sorted(self.validators[name].iter_errors(value), key=str)
        self.assertEqual(errors, [], f"{name}: {errors[:1]}")

    def invalid(self, name, value):
        self.assertFalse(self.validators[name].is_valid(value), f"{name} accepted {json.dumps(value)[:200]}")

    def test_both_factorization_modes_and_unchecked_claims(self):
        name = "polynomial_factor"
        path = Path(__file__).resolve().parents[3] / "qa/integration/polynomial/replies.json"
        replies = json.loads(path.read_bytes())["replies"]
        for op, key in (("factor", "irreducible"), ("squarefree", "squarefree")):
            saved = next(x for x in replies if x["operation"] == op)
            full = dict(saved, verified=True, proposer="python-flint", checked=["product"])
            self.valid(name, full)
            self.invalid(name, dict(full, operation="squarefree" if op == "factor" else "factor"))
            missing = copy.deepcopy(full)
            del missing["factors"][0]["certificate"]
            self.invalid(name, missing)
            missing["factors"][0][key] = "unchecked"
            missing["complete"] = False
            self.valid(name, missing)
            if op == "squarefree":
                del missing["coprimeCertificates"]
                self.invalid(name, missing)
                missing["coprime"] = "unchecked"
                self.valid(name, missing)
                self.invalid(name, dict(full, coprime="unchecked"))
            else:
                self.invalid(name, dict(full, coprime="certified"))
            if available()[backend_for(name)]:
                live = run(name, {"polynomial": "(x-1)^2*(x+3)^3", "mode": key})
                self.assertEqual(live["operation"], op)
                self.valid(name, live)

    def test_every_schema_is_well_formed(self):
        for name, spec in self.specifications.items():
            Draft202012Validator.check_schema(spec["outputSchema"])
            self.assertEqual(spec["outputSchema"]["type"], "object", name)
        self.assertEqual(set(outputs.SCHEMAS), set(self.specifications))
        self.assertEqual(len(outputs.SCHEMAS), 160)

    def test_examples_and_actual_success(self):
        readiness = _availability("full") | _availability("solver-composition")
        for name in sorted(outputs.SCHEMAS):
            with self.subTest(tool=name):
                arguments = example(name)
                try:
                    value = run(name, arguments)
                except ToolFailure as failure:
                    # Optional suite readiness is conservative. A particular
                    # archive may run even if a different study needs Linux.
                    self.assertFalse(readiness[backend_for(name)], (name, failure))
                    self.assertEqual(failure.code, Code.UNAVAILABLE)
                    self.valid(name, failure.result(name, arguments)["structuredContent"])
                    continue
                self.valid(name, value)
                self.invalid(name, {})
                for field in ("status", "scope", "verified", "checked", "evidence", "kernel_checked",
                              "proofSha256", "certificate_sha256"):
                    if field in value:
                        self.invalid(name, dict(value, **{field: 3.125}))
                self.assertTrue(any(not self.validators[name].is_valid(dict(value, **{field: 3.125}))
                                    for field in value), f"No typed success fields for {name}")
        self.valid("linear_program", run("linear_program", dict(example("linear_program"), detail=True)))
        infeasible = {"objective": ["1"], "rhs": ["-1"], "constraints": {"rows": 1, "columns": 1, "entries": [[0, 0, "1"]]}}
        self.valid("linear_program", run("linear_program", infeasible))
        hit = run("linear_exclude", {"matrix": example("linear_support")["matrix"], "target": [0, 1, 1], "through_size": 6})
        self.assertEqual(hit["status"], "hit")
        self.valid("linear_exclude", hit)

    def test_case_proposal_outcomes_through_service(self):
        checkout = Path(__file__).resolve().parents[3]
        examples = checkout / "companions/discovery/examples"
        service = Service("analysis")
        cases = {
            "gain_exclusion": (examples / "gain-exclusion.json", {"final_price": ["0"]}),
            "simultaneous_lifts": (examples / "simultaneous-lifts.json", {
                "thresholds": ["14", "1"], "cells": [[["1", "0"], ["0", "1"]]] * 13}),
            "flag_descent": (checkout / "qa/integration/beilinson-soule/flag-descent/joint.goal.json", {
                "columns": [], "target": [["A", str(i), 1] for i in range(1025)]}),
            "recurrence_route": (examples / "recurrence-route.json", {
                "scope": "samples", "samples": ["1", "0", "3", "0", "2", "2", "5", "7"]}),
        }
        for adapter, (path, changes) in cases.items():
            goal = json.loads(path.read_bytes())
            altered = {**goal, **changes}
            if adapter == "recurrence_route":
                del altered["model"], altered["stored"]
            for problem, status in ((goal, "checked"), (altered, "open")):
                with self.subTest(adapter=adapter, status=status):
                    response = dispatch(service, "tools/call", {
                        "name": "case_propose", "arguments": {"adapter": adapter, "goal": problem}})
                    self.assertFalse(response["isError"], response)
                    value = response["structuredContent"]
                    self.assertEqual(value["status"], status)
                    self.valid("case_propose", value)
                    self.invalid("case_propose", dict(value, checked=not value["checked"]))
                    if status == "open":
                        for bad in ({"route": {}}, {"adapter": "graph_periods"}, {"evidence": {}}):
                            self.invalid("case_propose", dict(value, **bad))

    def test_offline_proposal_and_objective_status(self):
        from encabulator_mcp import case_proposals
        with patch.object(case_proposals.limits, "DETAIL_LIMIT", 0):
            proposal = case_proposals.case_propose(**example("case_propose"))
        self.assertEqual(proposal["delivery"]["status"], "offline")
        self.valid("case_propose", proposal)
        self.invalid("case_propose", dict(proposal, evidence={}))
        del proposal["delivery"]["request_sha256"]
        self.invalid("case_propose", proposal)
        replay = run("case_replay", example("case_replay"))
        self.valid("case_replay", replay)
        self.assertFalse(replay["objectives"]["complete"])
        del replay["objectives"]["complete"]
        self.invalid("case_replay", replay)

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
        for code in Code:
            for name in outputs.SCHEMAS:
                data = ToolFailure(code, "x").result(name, example(name))["structuredContent"]
                data = json.loads(json.dumps(data))
                self.valid(name, data)
                self.invalid(name, dict(data, tool="wrong_tool"))
                self.invalid(name, dict(data, mathematical_status="established"))
                self.invalid(name, dict(data, recovery={}))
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

    def test_full_is_the_stable_default_and_opt_in_tools_are_separate(self):
        names = advertised()
        self.assertEqual(len(names), 157)
        self.assertEqual(set(TOOLS) - set(names), {"composition_plan", "composition_solve", "linked_review"})
        self.assertEqual(set(advertised("solver-composition")), set(advertised("solver")) | (set(TOOLS) - set(names)))
        listed = dispatch(Service(), "tools/list", {})["tools"]
        self.assertEqual([t["name"] for t in listed], names)

    def test_current_guides_match_advertised_inventory(self):
        checkout = Path(__file__).resolve().parents[3]
        guide = (checkout / "companions/mcp/README.md").read_text(encoding="utf-8")
        root = (checkout / "README.md").read_text(encoding="utf-8")
        for profile in PROFILES:
            names = advertised(profile)
            base = sum(backend_for(name) == "base" for name in names)
            prompt_list = ", ".join(f"`{key}`" for key in sorted(prompts(profile, names)))
            self.assertIn(f"| `{profile}` | {len(names)} | {base} | {prompt_list} |", guide)
            if profile == "full":
                self.assertIn(f"{len(names)} tools listed. {len(names)} self-tests passed.", guide)
                self.assertIn(f"{base} tools with Python alone", guide)
                self.assertIn(f"**{len(names)} tools**", root)
                self.assertIn(f"{base}-tool Python base", root)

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
            self.assertEqual(catalog["native_configured"], catalog["backends"]["native"])
            self.assertEqual(catalog["verifier_configured"], catalog["backends"]["ENCABULATOR_VERIFIER"])
            self.assertEqual(catalog["profile"]["base"], sum(backend_for(n) == "base" for n in names))
            self.assertEqual(catalog["profile"]["available"], len(catalog["available_tools"]))
            self.assertEqual(catalog["profile"]["prompts"], sorted(service.prompts))
            listed = {entry["name"] for group in catalog["groups"].values() for entry in group}
            self.assertEqual(listed, set(names))
            self.assertTrue(all(route["source"] in names and route["tool"] in names
                                for route in catalog["fallback_routes"]))
            status = dispatch(service, "tools/call", {"name": "engine_status", "arguments": {}})
            self.assertFalse(status["isError"], status)
            for key in ("profile", "available_tools", "unavailable", "ready", "groups", "fallback_routes"):
                self.assertEqual(status["structuredContent"][key], catalog[key], (profile, key))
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

    def test_profile_is_server_owned_and_probes_forced_provider(self):
        service = Service("linear")
        with patch.dict(os.environ, ENCABULATOR_WORKER_PROFILE="full", ENCABULATOR_POLYNOMIAL_PROPOSER="invalid"):
            result = dispatch(service, "tools/call", {"name": "engine_status"})
            self.assertFalse(result["isError"], result)
            status = result["structuredContent"]
            self.assertEqual(status["profile"]["name"], "linear")
            self.assertFalse(status["backends"]["SymPy or python-flint"])
            refused = dispatch(service, "tools/call", {"name": "engine_status", "arguments": {"profile": "full"}})
            self.assertTrue(refused["isError"])
            self.assertEqual(refused["structuredContent"]["code"], Code.INVALID)

    def test_prompt_calls_are_advertised_and_have_runnable_examples(self):
        for profile in PROFILES:
            service = Service(profile)
            listed = dispatch(service, "prompts/list", {})["prompts"]
            names = {prompt["name"] for prompt in listed}
            self.assertIn("first_calculation", names)
            for name in set(PROMPTS) - names:
                with self.assertRaises(RPCError):
                    dispatch(service, "prompts/get", {"name": name})
            calls = set()
            for name in names:
                prompt = dispatch(service, "prompts/get", {"name": name})
                message = prompt["messages"][0]["content"]["text"]
                tools = set(re.findall(r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b", message))
                self.assertTrue(tools, (profile, message))
                self.assertLessEqual(tools, set(service.names), (profile, message))
                if profile == "full":
                    self.assertEqual(tools, PROMPTS[name][0])
                calls.update(tools)
            status = _availability(profile)
            for tool in sorted(calls):
                with self.subTest(profile=profile, tool=tool):
                    arguments = json.loads(dispatch(service, "resources/read", {
                        "uri": f"encabulator://examples/{tool}"})["contents"][0]["text"])
                    result = dispatch(service, "tools/call", {"name": tool, "arguments": arguments})
                    if not status[backend_for(tool)]:
                        self.assertTrue(result["isError"], result)
                        self.assertEqual(result["structuredContent"]["code"], Code.UNAVAILABLE)
                    else:
                        self.assertFalse(result["isError"], result)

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
