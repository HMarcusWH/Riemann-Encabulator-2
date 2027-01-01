"""Opt-in MCP profile tests. Run with the installed wheel and ENCABULATOR_NATIVE for stdio."""
from contextlib import contextmanager
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from encabulator_mcp import registry, service, solver_composition as cp
from encabulator_mcp.__main__ import OPT_IN_PROBES, PROBES, check_result
from encabulator_mcp.failures import Code, ToolFailure

PROFILE = "solver-composition"
SOLVE = "composition_solve"
PLAN = "composition_plan"


def sample():
    return deepcopy(registry.example(SOLVE)["request"])


def validate(name, output):
    try:
        from jsonschema import Draft202012Validator
    except ImportError:
        return
    schema = registry.specification(name)["outputSchema"]
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(output)


class Contracts(unittest.TestCase):
    def test_missing_checker_dependency_is_not_reported_ready(self):
        read = Path.read_bytes
        def partial(path):
            if path.name == "check_integral_schur.py":
                raise FileNotFoundError
            return read(path)
        with patch.object(Path, "read_bytes", partial), patch.object(cp, "native", side_effect=AssertionError):
            status = cp.readiness({"native": False, "native solver": False})
        self.assertFalse(status["composition checker"])
        self.assertFalse(status["composition producer"])

    def test_exact_opt_in(self):
        full, extra = set(registry.advertised()), set(registry.advertised(PROFILE))
        self.assertEqual(full, set(PROBES))
        self.assertEqual(len(full), 157)
        self.assertEqual(len(registry.advertised("solver")), 9)
        self.assertEqual(extra, set(registry.advertised("solver")) | {PLAN, SOLVE, "linked_review"})
        self.assertEqual(extra - full, set(OPT_IN_PROBES))
        uri = "encabulator://composition/v1"
        index = json.loads(service.read_resource(uri, PROFILE)["text"])
        self.assertEqual(set(index["contracts"]), set(index["examples"]))
        self.assertEqual(index["leaf_adapters"]["q_sparse"], "relation_member")
        self.assertEqual(index["examples"]["rational_panels"], sample())
        with self.assertRaises(service.RPCError):
            service.read_resource(uri, "solver")
        for tool in (PLAN, SOLVE):
            uri = "encabulator://examples/" + tool
            self.assertEqual(json.loads(service.read_resource(uri, PROFILE)["text"]), {"request": sample()})
            for profile in ("full", "analysis", "solver"):
                with self.assertRaises(service.RPCError) as error:
                    service.read_resource(uri, profile)
                self.assertIn(PROFILE, error.exception.error["data"]["remedy"])

    def test_disabled_capabilities_and_checker_isolation(self):
        with patch.dict(os.environ, ENCABULATOR_NATIVE=""):
            actions = service.capabilities(PROFILE)["tools"][SOLVE]["actions"]
            self.assertEqual(actions, {"solve": False, "check": True})
            with patch.object(cp, "native", side_effect=AssertionError("checker invoked producer")):
                with self.assertRaises(ToolFailure) as failure:
                    cp.composition_solve(sample(), "check", {})
                self.assertEqual(failure.exception.code, Code.REJECTED)
                with patch.object(cp, "CHECKER", Path("/missing/check_composition.py")):
                    with self.assertRaises(ToolFailure) as unavailable:
                        cp.composition_solve(sample(), "check", {})
                    self.assertEqual(unavailable.exception.code, Code.UNAVAILABLE)
                    packet = unavailable.exception.result(SOLVE, {"action": "check"})["structuredContent"]
                    self.assertEqual(packet["recovery"]["requires"], "composition checker")
                    self.assertEqual(packet["recovery"]["offline_route"], cp.OFFLINE_CHECK)
                    validate(SOLVE, packet)
        for cap in ({}, {"format": "encabulator/composition-capabilities-v1", "version": True},
                    {"format": "encabulator/composition-capabilities-v1", "version": 1},
                    {"format": "encabulator/composition-capabilities-v1", "version": 1,
                     "registry_sha256": "0"*64}):
            with patch.object(cp, "native", return_value=cap):
                self.assertFalse(cp._supports_native())

    def test_stale_worker_with_matching_registry(self):
        book = cp.describe()
        request = book["examples"]["causal_complex"]
        old = dict(format="encabulator/composition-capabilities-v1", version=1,
                   registry_sha256=book["registry_sha256"])
        with patch.object(cp, "native", return_value=old):
            self.assertFalse(cp._supports_native())
            for operation in (cp.composition_plan, cp.composition_solve):
                with self.assertRaises(ToolFailure) as failure:
                    operation(request)
                self.assertEqual(failure.exception.code, Code.UNAVAILABLE)
        with patch.object(cp, "native", return_value=dict(old, causal_evidence=cp.CAUSAL_EVIDENCE)):
            self.assertTrue(cp._supports_native())

    def test_unavailable_leaf_is_not_an_open_search(self):
        checker = cp._load(cp.CHECKER)
        request = cp.describe()["examples"]["filtered_pages"]
        subject = checker.validate(request)
        def missing(module, op, args):
            if (module, op) == ("composition", "plan"):
                return dict(format="encabulator/composition-plan-v1", status="planned",
                            request_sha256=checker.digest(request), subject_sha256=checker.digest(subject),
                            registry_sha256=checker.digest(checker.REGISTRY), missing=[],
                            alternatives=checker.options(request, subject))
            self.assertEqual((module, op), ("solver", "solve"))
            raise ToolFailure(Code.UNAVAILABLE, "disabled solver")
        with patch.object(cp, "native", side_effect=missing):
            with self.assertRaises(ToolFailure) as error:
                cp.composition_solve(request)
            self.assertEqual(error.exception.code, Code.UNAVAILABLE)

    @patch.dict(os.environ, ENCABULATOR_LEAN="")
    def test_preflight_happens_before_dispatch(self):
        with patch.object(cp, "native", side_effect=AssertionError("premature execution")):
            for field, value in (("max_nodes", 17), ("max_depth", 17), ("max_attempts", 33),
                                ("max_request_bytes", 262145), ("max_result_bytes", 524289),
                                ("max_bits", 65537), ("replay_work", 100001), ("construct_work", 10000001)):
                request = sample()
                request["limits"][field] = value
                with self.subTest(field=field), self.assertRaises(ToolFailure):
                    cp.composition_plan(request)
            for change in ({"allow_experimental": 0}, {"allow_experimental": True}, {"module": "external"}):
                request = sample()
                request["policy"].update(change)
                with self.assertRaises(ToolFailure):
                    cp.composition_plan(request)
            for index in (-1_000_001, 1_000_000):
                request = sample()
                request["objects"]["panels"]["n"] = index
                with self.assertRaises(ToolFailure) as error:
                    cp.composition_solve(request)
                self.assertEqual(error.exception.code, Code.LIMIT)
                self.assertIn(cp.OFFLINE_SOLVE, str(error.exception))
            for action, proof in (("check", None), ("solve", {})):
                with self.assertRaises(ToolFailure):
                    cp.composition_solve(sample(), action, proof)
            request = sample()
            request["objective"]["formal"] = True
            with self.assertRaises(ToolFailure) as formal:
                cp.composition_solve(request)
            self.assertEqual(formal.exception.code, Code.UNAVAILABLE)
            self.assertIn("formal_instance", str(formal.exception))
            packet = formal.exception.result(SOLVE, {"request": request})["structuredContent"]
            self.assertEqual(packet["recovery"]["action"], "review_formal_scope")
            self.assertEqual(packet["recovery"]["offline_route"], cp.OFFLINE_PLAN)
            request = cp.describe()["examples"]["integral_schur"]
            request["objective"]["formal"] = True
            with self.assertRaises(ToolFailure) as formal:
                cp.composition_solve(request)
            self.assertIn("--lean", str(formal.exception))
            packet = formal.exception.result(SOLVE, {"request": request})["structuredContent"]
            self.assertEqual(packet["recovery"]["action"], "use_offline_solver")
            self.assertIn("--lean", packet["recovery"]["offline_route"])

    def test_delivery_counts_next_request_and_backend_wrappers(self):
        request = sample()
        proof = {"labels": ["α"] * 400}
        replay = {"request": request, "action": "check", "proof": proof}
        result = dict(status="checked", objective_met=True, request_sha256=cp._digest(request),
                      proof=proof, verification={"proof_sha256": cp._digest(proof)})
        # Use fixed-width integer limits for the exact envelope boundary.
        request["limits"]["max_request_bytes"] = 9999
        n = cp.call_bytes(SOLVE, replay)
        self.assertLess(n, 10000)
        for field in ("max_request_bytes", "max_result_bytes"):
            request["limits"]["max_request_bytes"] = 9999
            size = n if field == "max_request_bytes" else cp.result_bytes(dict(result, delivery={"status": "inline"}))
            request["limits"][field] = size
            self.assertEqual(cp._deliver(request, result)["delivery"]["status"], "inline")
            request["limits"][field] = size - 1
            receipt = cp._deliver(request, result)
            self.assertEqual(receipt["delivery"]["status"], "offline")
            self.assertEqual(receipt["delivery"]["bytes"], size)
            self.assertEqual(receipt["proof_sha256"], cp._digest(proof))
            self.assertNotIn("proof", receipt)
            self.assertEqual(receipt["delivery"]["route"], cp.OFFLINE_SOLVE)
            validate(SOLVE, receipt)


@contextmanager
def installed_server(producer, *, lean=False):
    # No source checkout, inherited provider paths or caller working directory.
    env = {k: v for k, v in os.environ.items() if not k.startswith("ENCABULATOR_")}
    if lean:
        env["ENCABULATOR_LEAN"] = os.environ["ENCABULATOR_LEAN"]
    if producer:
        env["ENCABULATOR_NATIVE"] = os.environ["ENCABULATOR_NATIVE"]
    with tempfile.TemporaryDirectory() as cwd, subprocess.Popen(
            [sys.executable, "-IB", "-m", "encabulator_mcp", "--profile", PROFILE],
            cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
        counter = 0

        def rpc(method, params, notify=False):
            nonlocal counter
            counter += 1
            msg = dict(jsonrpc="2.0", method=method, params=params)
            if not notify:
                msg["id"] = counter
            process.stdin.write(json.dumps(msg).encode() + b"\n")
            process.stdin.flush()
            if not notify:
                response = json.loads(process.stdout.readline())
                if response["id"] != counter or "result" not in response:
                    raise RuntimeError(str(response)[:320])
                return response["result"]

        try:
            rpc("initialize", dict(protocolVersion="2025-11-25", capabilities={},
                                   clientInfo={"name": "composition", "version": "1"}))
            rpc("notifications/initialized", {}, True)
            yield rpc
        finally:
            process.stdin.close()
            process.wait(timeout=15)


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires matching installed producer")
class Installed(unittest.TestCase):
    def call(self, server, name, args, failure=None):
        answer = server("tools/call", {"name": name, "arguments": args})
        self.assertEqual(answer["isError"], failure is not None, str(answer)[:550])
        output = answer["structuredContent"]
        if failure is not None:
            self.assertEqual(output["code"], failure)
        validate(name, output)
        return output

    def test_installed_contracts_and_checker_dependencies(self):
        source = cp._load(Path(__file__).resolve().parents[3] / "verification/check_composition.py")
        with installed_server(True) as producer, installed_server(False) as reviewer:
            uri = "encabulator://composition/v1"
            inventory = json.loads(reviewer("resources/read", {"uri": uri})["contents"][0]["text"])
            self.assertEqual(inventory["registry_sha256"], source.digest(source.REGISTRY))
            self.assertEqual(set(inventory["examples"]), set(source.REGISTRY["contracts"]))
            for kind, request in inventory["examples"].items():
                with self.subTest(kind=kind):
                    plan = self.call(producer, PLAN, {"request": request})
                    self.assertEqual(plan["registry_sha256"], inventory["registry_sha256"])
                    self.assertEqual(plan["missing"], [])
                    for alternative in plan["alternatives"]:
                        estimate = alternative["estimate"]
                        self.assertEqual(set(estimate), {"min_attempts", "goal_bytes", "min_replay_work"})
                        self.assertTrue(all(type(n) is int and n >= 0 for n in estimate.values()))
                    if request["objective"].get("formal") or kind in ("lag_tail", "integral_moment_lift"):
                        self.call(producer, SOLVE, dict(request=request), Code.UNAVAILABLE)
                        self.assertEqual(cp._load(cp.CHECKER).checker_identity(kind), source.checker_identity(kind))
                        continue
                    if kind == "rational_panels":
                        continue  # Covered below, including open and refuted outcomes.
                    result = self.call(producer, SOLVE, dict(request=request))
                    self.assertTrue(result["objective_met"], result["missing"])
                    proof = result["proof"]
                    self.assertEqual(proof["checker_sha256"], source.checker_identity(kind))
                    replay = dict(request=request, action="check", proof=proof)
                    self.assertEqual(self.call(reviewer, SOLVE, replay), result["verification"])

    def test_conditions_and_budget_policy(self):
        from encabulator_mcp.workflows import CONDITIONS
        with installed_server(True) as producer, installed_server(False) as reviewer:
            for name in CONDITIONS:
                guide = self.call(producer, "engine_status", {"guide":"condition:"+name})
                q = guide["arguments"]["request"]
                result = self.call(producer, SOLVE, dict(request=q))
                self.assertEqual(result["status"], "checked")
                args = dict(request=q, action="check", proof=result["proof"])
                self.assertEqual(self.call(reviewer, SOLVE, args), result["verification"])
                args["proof"]["candidate"]["nodes"][-1]["evidence"] = {}
                self.call(reviewer, SOLVE, args, Code.REJECTED)
            route = self.call(reviewer, "engine_status", {"guide":"workflow:F02"})
            self.assertEqual(route["availability"], "checker_only")
            q = sample()
            q["policy"]["version"] = 2
            q["limits"]["max_attempts"] = 1
            answer = self.call(producer, SOLVE, dict(request=q))
            self.assertEqual(answer["proof"]["candidate"]["strategy"], "direct")
            self.assertEqual(self.call(reviewer, SOLVE, dict(request=q, action="check", proof=answer["proof"])),
                             answer["verification"])

    def test_prime_field_transgression(self):
        request = deepcopy(cp.describe()["examples"]["filtered_pages"])
        subject = request["objects"]["subject"]
        subject.update(ring="F_p", prime=2, basis=["x", "a", "b"], filtration=[0, 0, 2],
                       complex=dict(grading="cochain", degrees=[0, 1, 1],
                                    d=[["0", "2", "1"], ["0"]*3, ["0"]*3]))
        with installed_server(True) as producer, installed_server(False) as reviewer:
            self.assertFalse(self.call(producer, PLAN, dict(request=request))["missing"])
            answer = self.call(producer, SOLVE, dict(request=request))
            self.assertEqual(answer["verification"]["conclusion"]["differential_rank"], 1)
            replay = dict(request=request, proof=answer["proof"], action="check")
            self.assertEqual(self.call(reviewer, SOLVE, replay), answer["verification"])
            subject["prime"] = 3
            self.call(reviewer, SOLVE, replay, Code.REJECTED)

    def test_original_request_producer_and_native_free_review(self):
        request = sample()
        with installed_server(True) as producer, installed_server(False) as reviewer:
            for server in (producer, reviewer):
                tools = {t["name"]: t for t in server("tools/list", {})["tools"]}
                self.assertEqual(set(tools), set(registry.advertised(PROFILE)))
                for name in (PLAN, SOLVE):
                    self.assertEqual(tools[name]["outputSchema"], registry.specification(name)["outputSchema"])
                    self.assertEqual(tools[name]["inputSchema"], registry.specification(name)["inputSchema"])
            plan = self.call(producer, PLAN, {"request": request})
            check_result(PLAN, plan)
            self.assertNotIn("objective_met", plan)
            self.assertTrue(plan["alternatives"])
            answer = self.call(producer, SOLVE, {"request": request})
            check_result(SOLVE, answer)
            self.call(reviewer, SOLVE, {"request": request}, Code.UNAVAILABLE)
            replay = dict(request=request, proof=answer["proof"], action="check")
            self.assertEqual(self.call(reviewer, SOLVE, replay), answer["verification"])
            changed = deepcopy(request)
            changed["objects"]["panels"]["variables"].reverse()
            self.call(reviewer, SOLVE, dict(replay, request=changed), Code.REJECTED)
            self.call(reviewer, SOLVE, dict(replay, proof=dict(replay["proof"], extra=True)), Code.REJECTED)
            broken = deepcopy(replay)
            broken["proof"]["candidate"]["nodes"][-1]["parents"].reverse()
            self.call(reviewer, SOLVE, broken, Code.REJECTED)
            incompatible = deepcopy(request)
            rows = incompatible["objects"]["panels"]["rows"]
            rows[1].update(coefficients=["1", "1"], rhs="2")
            incompatible["objective"]["required_rule"] = "q_sparse"
            negative = self.call(producer, SOLVE, {"request": incompatible})
            self.assertEqual(negative["status"], "checked")
            self.assertFalse(negative["objective_met"])
            self.assertFalse(negative["verification"]["conclusion"]["member"])
            self.assertEqual(self.call(reviewer, SOLVE, dict(action="check", request=incompatible,
                                                            proof=negative["proof"])), negative["verification"])
            # A real successful solve whose proof no longer fits the next call.
            limited = deepcopy(request)
            limited["limits"]["max_request_bytes"] = 1200
            summary = self.call(producer, SOLVE, {"request": limited})
            self.assertEqual(summary["delivery"]["status"], "offline")
            self.assertEqual(summary["delivery"]["reason"], "request_limit")
            self.assertNotIn("proof", summary)
            denied = deepcopy(request)
            denied["policy"]["allowed_operations"] = []
            opened = self.call(producer, SOLVE, {"request": denied})
            self.assertEqual(opened["status"], "open")
            self.assertFalse(opened["objective_met"])
            self.assertTrue(opened["missing"])


if __name__ == "__main__":
    unittest.main()
