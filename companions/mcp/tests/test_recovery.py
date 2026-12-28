"""Contract coverage, negative controls and executable reductions for MCP recovery."""
from fractions import Fraction
import json
import os
import unittest
from unittest.mock import patch

from encabulator_mcp import domains, exact, fallbacks, recovery, registry, service, worker
from encabulator_mcp.failures import Code, ToolFailure


BIG = str(10**20)
OUTSIDE = str(2**127)


def advice(name, args, code=Code.UNAVAILABLE):
    return fallbacks.advise(name, args, ToolFailure(code, "diagnostic"))


def example(route):
    a = registry.example(route.source)
    if route.method == "rational_polynomial":
        return {"operation": "multiply", "values": [1, 1], "other": [-1, 1]}
    if route.method == "monic_observable":
        return dict(a, taps=["6", "-5", "1"])
    if route.method == "sample_fit":
        return {"samples": list(range(32))}
    if route.method == "leading_principal_minors":
        return {"matrix": [[1, BIG], [BIG, 1]]}
    if route.method == "interval_image":
        return {"operation": "square", "interval": [-2, 1]}
    if route.method == "portable_algebra":
        return {"domain": "algebra", "operation": "evaluate", "args": [["1"], "2"]}
    return a


class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = registry.catalogue() | registry.catalogue("solver-composition")

    def test_every_command_and_failure_code_has_a_procedure(self):
        report = service.runtime()
        self.assertEqual(self.names.keys(), recovery.CHECKS.keys())
        self.assertEqual(set(Code), report["recovery_actions"].keys())
        rows = {r["name"]: r for entry in (report, service.runtime("solver-composition"))
                for group in entry["groups"].values() for r in group}
        self.assertEqual(self.names.keys(), rows.keys())
        for name, row in rows.items():
            for code in Code:
                with self.subTest(name=name, code=code):
                    args = registry.example(name)
                    failure = advice(name, args, code)
                    result = failure.result(name, args)
                    data = result["structuredContent"]
                    self.assertTrue(result["isError"])
                    self.assertEqual(data["mathematical_status"], "undetermined")
                    self.assertNotIn("verified", data)
                    self.assertFalse(data["recovery"]["automatic_retry"])
                    self.assertEqual(data["recovery"]["check"], row["recovery_check"])
                    self.assertEqual(data["recovery"]["requires"], row["requires"])
                    self.assertEqual(data["recovery"]["example"], "encabulator://examples/" + name)
                    self.assertLess(len(worker.encode(result)), 4096)
                    if code not in (Code.UNAVAILABLE, Code.CAPACITY):
                        self.assertFalse(data["alternatives"])
                        self.assertEqual(data["recovery"]["action"], report["recovery_actions"][code]["action"])

    def test_all_domain_signatures_are_server_owned(self):
        failure = ToolFailure(Code.FAILED, "diagnostic")
        for domain, operations in domains.domain_catalog()["domains"].items():
            for operation, signature in operations.items():
                args = {"domain": domain, "operation": operation, "args": ["private"]}
                data = failure.result("domain_call", args)["structuredContent"]
                self.assertEqual(data["recovery"]["signature"],
                                 {"domain": domain, "operation": operation, "args": signature})
                self.assertNotIn("private", json.dumps(data))
        for unknown in ("fake-operation", 42, [], {}):
            args = {"domain": "algebra", "operation": unknown}
            self.assertNotIn("signature", failure.result("domain_call", args)["structuredContent"]["recovery"])

    def test_each_registered_route_has_a_working_unchanged_example(self):
        sources = {r.source for r in fallbacks.ROUTES}
        seen = set()
        for route in fallbacks.ROUTES:
            with self.subTest(route=route):
                key = (route.source, route.on, route.target, route.method)
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertNotIn(route.target, sources)
                self.assertEqual(registry.backend_for(route.target), "base")
                raw = example(route)
                before = json.dumps(raw)
                failure = advice(route.source, raw, route.on)
                alt, = failure.alternatives
                self.assertEqual((alt["tool"], alt["method"]), (route.target, route.method))
                self.assertTrue(alt["exact"] and alt["requires"] and alt["can_establish"])
                self.assertFalse(alt["preserves_native_certificate"])
                self.assertNotIn("_request", json.dumps(failure.packet()))
                self.assertEqual(before, json.dumps(raw))
                if route.method == "leading_principal_minors":
                    continue  # The multi-call recipe is tested against native failures in test_fallbacks.
                args = registry.model(route.source).model_validate(raw, strict=True).model_dump()
                request = route.check(args).request
                self.assertEqual(alt["argument_names"], sorted(request))
                result = registry.TOOLS[route.target](**request)
                self.assertIsInstance(result, dict)
                self.assertNotIn(result.get("status"), {"rejected", "open"})

    def test_invalid_or_unrepresentable_transforms_have_no_advice(self):
        for name, args in (
            ("core_linear", {"matrix": [[OUTSIDE], [1]], "rhs": [1]}),
            ("core_schur", {"matrix": [[OUTSIDE, 2], [1, 3]], "coupling": [1, 2], "corner": 1}),
            ("core_witness_check", {"matrix": [[1]], "kind": "negative", "witness": [1], "rhs": [1]}),
            ("core_rank_check", dict(registry.example("core_rank_check"), column_indices=[2])),
            ("core_hermite", {"nodes": [1, 1], "multiplicities": [1, 1], "values": [2, 3]}),
            ("core_polynomial", {"operation": "add", "values": [OUTSIDE], "other": ["2/4"]}),
            ("core_polynomial", {"operation": "interpolate", "values": [1, 1], "other": [1, 2]}),
            ("core_gram", {"x": [1], "y": [OUTSIDE, 0]}),
            ("core_weighted_gram", dict(registry.example("core_weighted_gram"), weights=[1])),
            ("core_pick", {"poles": [0], "samples": [0], "residues": [0]}),
            ("core_laplace", {"nodes": [0], "multiplicities": [1]}),
            ("core_eigenvalue", dict(registry.example("core_eigenvalue"), metric=[[0]])),
            ("complex_inertia", {"matrix": [[[1, 1]]]}),
            ("complex_solve", {"matrix": [[[1, 0]]], "rhs": [[1, 0], [1, 0]]}),
            ("complex_gram", {"matrix": [[[1, 0]], [[0, 0], [1, 0]]]}),
            ("finite_threshold", {"x": [1, 2], "y": [2, 1]}),
            ("finite_mobius", {"height": 7, "p": 9, "q": 8}),
            ("arbitrary_arithmetic", {"operation": "divide", "left": 2, "right": 0}),
            ("validated_interval", {"operation": "reciprocal", "interval": [-1, 1]}),
            ("native_filter", {"taps": ["1", "2"], "factor": ["1", "1"]}),
            ("native_observable", {"matrix": [["1"]], "output": ["1"], "count": 1}),
            ("native_orbit", dict(registry.example("native_orbit"), taps=["2", "3"])),
            ("native_conjecture", {"terms": ["1", "2"], "powers": [0, 1]}),
            ("native_conjecture", {"terms": ["1", "2"], "bounded_order": 3, "max_order": 2}),
            ("screened_recurrence", {"matrix": [[1]], "initial": [1]}),
            ("lean_recurrence", dict(registry.example("lean_recurrence"), output=["1"])),
            ("domain_call", {"domain": "algebra", "operation": "dividePolynomial", "args": [["1"], ["0"]]}),
        ):
            with self.subTest(name=name):
                failure = advice(name, args)
                self.assertFalse(failure.alternatives)
                self.assertTrue(failure.blocked or failure.code == Code.INVALID)
        for large in ({"x": [1]*25, "y": [1]*25}, {"x": [1]*256, "y": [1]*256}):
            self.assertEqual(advice("core_gram", large).blocked[0]["reason"], "TARGET_LIMIT")
        with patch.object(worker, "REQUEST_LIMIT", 1030):
            self.assertEqual(advice("core_linear", {"matrix": [[1]]}).blocked[0]["reason"], "REQUEST_LIMIT")

    def test_profile_fractions_reduce_before_portable_validation(self):
        matrix = [[["2/4", "0/4"]]]
        common = "1" + "0"*280
        cases = [
            ("arbitrary_arithmetic", {"operation": "add", "left": "2/4", "right": 1}, "value", "3/2"),
            ("arbitrary_arithmetic", {"operation": "add", "left": f"-{common}/{common}", "right": "1/1"},
             "value", "0"),
            ("finite_threshold", {"x": ["2/4", "0/3"], "y": ["1/3", "-2/4"]}, "value", 1),
            ("validated_interval", {"operation": "reciprocal", "interval": ["2/4", "6/4"]},
             "interval", ["2/3", "2"]),
            ("validated_interval", {"operation": "square", "interval": ["-2/4", "6/4"]},
             "interval", ["0", "9/4"]),
            ("complex_gram", {"matrix": matrix}, "matrix", [["1/4", "0"], ["0", "1/4"]]),
            ("complex_solve", {"matrix": matrix, "rhs": [["2/2", "0/8"]]}, "solution", ["2", "0"]),
            ("complex_inertia", {"matrix": matrix}, "positive", 2),
        ]
        for name, args, field, expected in cases:
            for route in fallbacks.ROUTES:
                if route.source != name:
                    continue
                with self.subTest(name=name, args=args, code=route.on):
                    failure = advice(name, args, route.on)
                    self.assertEqual(failure.code, route.on)
                    alt, = failure.alternatives
                    self.assertEqual(alt["normalization"], "reduced_rationals")
                    request = route.check(registry.model(name).model_validate(args, strict=True).model_dump()).request
                    result = registry.TOOLS[route.target](**request)
                    self.assertEqual(result[field], expected)
        for code in (Code.UNAVAILABLE, Code.CAPACITY):
            for value in ("9"*257, "1/" + "9"*257, "9"*8194):
                failure = advice("arbitrary_arithmetic", {"operation": "add", "left": value, "right": 1}, code)
                self.assertEqual(failure.code, code)
                self.assertEqual(failure.alternatives, [])
                self.assertEqual(failure.blocked[0]["reason"], "TARGET_LIMIT")
            for invalid in ("1/0", "2/-4", "02/4"):
                failure = advice("arbitrary_arithmetic", {"operation": "add", "left": invalid, "right": 1}, code)
                self.assertEqual(failure.code, Code.INVALID)
            self.assertEqual(advice("arbitrary_arithmetic", {"operation": "divide", "left": 1, "right": "0/4"},
                                    code).code, Code.INVALID)
            # Strict core and portable inputs still require the reduced representation.
            self.assertEqual(advice("core_inertia", {"matrix": [["2/4"]]}, code).code, Code.INVALID)

    def test_proof_binding_and_opt_ins(self):
        args = registry.example("verify_native")
        for name in ("admit_proof", "verify_native", "lean_export"):
            for bad in (dict(args, proof={}), dict(args, goal={"type": "different"})):
                self.assertFalse(advice(name, bad).alternatives)
        for policy in ("conditional", "complement", "filter", "bounds"):
            self.assertFalse(advice("verify_native", dict(args, policy=policy)).alternatives)
        self.assertFalse(advice("verify_native", dict(args, allowed_assumptions=[])).alternatives)
        self.assertFalse(advice("verify_native", args, Code.REJECTED).alternatives)

    def test_block_budget_and_nonzero_diagonal_after_a_swap(self):
        self.assertEqual(exact.exact_matrix("inertia", [[0, 0], [0, "1/7"]]),
                         {"positive": 1, "negative": 0, "zero": 1})
        with self.assertRaises(ValueError):
            exact.exact_matrix("inertia", [[0, 1], [2, 0]])
        with patch.object(exact, "_budget", return_value=exact._engine().Budget(max_work=0)):
            blocked = advice("core_inertia", {"matrix": [[0, 1, 2], [1, 0, 3], [2, 3, 0]]}, Code.CAPACITY)
            self.assertFalse(blocked.alternatives)
            self.assertEqual([b["reason"] for b in blocked.blocked], ["ZERO_LEADING_MINOR", "CHECK_LIMIT"])

    def test_realification_interpolation_and_interval_transforms(self):
        def replay(name, **args):
            route, = advice(name, args).alternatives
            check, = [r.check for r in fallbacks.ROUTES if r.source == name and r.on == Code.UNAVAILABLE
                      and r.method == route["method"]]
            request = check(registry.model(name).model_validate(args).model_dump()).request
            return registry.TOOLS[route["tool"]](**request)
        hermitian = [[[1, 0], [0, 1]], [[0, -1], [1, 0]]]
        self.assertEqual(replay("complex_inertia", matrix=hermitian), {"positive": 2, "zero": 2, "negative": 0})
        self.assertEqual(replay("complex_solve", matrix=[[[1, 1]]], rhs=[[2, 0]])["solution"], ["1", "-1"])
        self.assertEqual(replay("core_hermite", nodes=[2], multiplicities=[3], values=[4, 4, 1])["solution"],
                         ["0", "0", "1"])
        self.assertEqual(replay("core_schur", matrix=[[1, 0], [0, 0]], coupling=[1, 0], corner=0)["value"], "1")
        self.assertEqual(replay("core_schur", matrix=[[0]], coupling=[1], corner=0)["kind"], "inconsistent")
        self.assertEqual(replay("validated_interval", operation="square", interval=[-3, 2])["interval"], ["0", "9"])
        self.assertEqual(replay("validated_interval", operation="reciprocal", interval=[-3, -2])["interval"],
                         ["-1/2", "-1/3"])
        self.assertEqual(replay("core_laplace", nodes=[1], multiplicities=[2], convention="derivative")["value"], "1/16")
        self.assertEqual(replay("core_pick", poles=[2], residues=[-3], samples=[0])["matrix"], [["-3/4"]])
        self.assertEqual(replay("native_orbit", model={"matrix": [["1"]], "output": ["1"], "initial": ["0"]},
                                taps=["1"])["scope"], "given_initial_state")
        self.assertEqual(replay("native_observable", matrix=[["1"]], output=["1"], initial=["0"],
                                taps=["-1", "1"])["scope"], "all_initial_states")

    def test_gram_symmetry_preserves_exact_values_and_work(self):
        for m, n in [(1, 24), (3, 2), (24, 1), (24, 24)]:
            rows = [[Fraction(1+i+j, 2+j) for j in range(n)] for i in range(m)]
            meter = exact._budget()
            actual = exact._gram(rows, meter)
            expected = [[str(sum(row[i]*row[j] for row in rows)) for j in range(n)] for i in range(n)]
            self.assertEqual(actual, expected)
            self.assertEqual(meter.work, m*n*(n+1))  # two metered operations per nonzero product


class WorkerRoutes(unittest.IsolatedAsyncioTestCase):
    async def test_input_and_domain_limits_are_distinct(self):
        server = service.Service()
        for name, args in (
            ("exact_matrix", {"operation": "inertia", "matrix": [[1, 0], [1, 1]]}),
            ("exact_interval", {"operation": "divide", "left": [1, 1], "right": [-1, 1]}),
            ("exact_arithmetic", {"operation": "add", "operands": ["2/4"]}),
            ("domain_call", {"domain": "algebra", "operation": "evaluate", "args": []}),
            ("core_replay", {"contract_id": "invented"}),
        ):
            result = await server.dispatch("tools/call", {"name": name, "arguments": args})
            data = result["structuredContent"]
            self.assertEqual(data["code"], Code.INVALID)
            self.assertEqual(data["recovery"]["action"], "correct_input")
            self.assertEqual(data["alternatives"], [])

    async def test_node_resource_limit_is_terminal(self):
        if "domain_call" in service.runtime()["unavailable"]:
            self.skipTest("requires Node.js 22+")
        args = {"domain": "algebra", "operation": "multiplyPolynomials", "args": [["1"]*25, ["1", "1"]]}
        response = await service.Service().dispatch("tools/call", {"name": "domain_call", "arguments": args})
        data = response["structuredContent"]
        self.assertEqual(data["code"], Code.LIMIT)
        self.assertEqual(data["recovery"]["action"], "review_limits")
        self.assertEqual(data["alternatives"], [])

    async def test_real_missing_backends_and_terminal_paths(self):
        server = service.Service()
        with patch.dict(os.environ, ENCABULATOR_NATIVE="", ENCABULATOR_VERIFIER="", ENCABULATOR_LEAN="",
                        ENCABULATOR_ACCUMULATE="", PATH=""):
            for route in fallbacks.ROUTES:
                if route.on != Code.UNAVAILABLE:
                    continue
                args = example(route)
                result = await server.dispatch("tools/call", {"name": route.source, "arguments": args})
                self.assertTrue(result["isError"], route)
                data = result["structuredContent"]
                self.assertEqual(data["code"], Code.UNAVAILABLE, (route, data))
                alternative, = data["alternatives"]
                self.assertEqual(alternative["method"], route.method)
                self.assertFalse(alternative["preserves_native_certificate"])
            fractional_input = {"operation": "add", "left": "2/4", "right": 1}
            result = await server.dispatch("tools/call", {"name": "arbitrary_arithmetic", "arguments": fractional_input})
            self.assertTrue(result["isError"])
            data = result["structuredContent"]
            self.assertEqual(data["code"], Code.UNAVAILABLE)
            route, = data["alternatives"]
            self.assertEqual(route["normalization"], "reduced_rationals")
            self.assertIn("Reduce fractions", route["guidance"])
            actual = await worker.execute(route["tool"], {"operation": "add", "operands": ["1/2", "1"]})
            self.assertEqual(actual["value"], "3/2")
            data = await server.dispatch("tools/call", {"name": "lean_replay", "arguments": {"group": "local"}})
            self.assertTrue(data["isError"])
            self.assertEqual(data["structuredContent"]["alternatives"], [])
        rejected = await server.dispatch("tools/call", {"name": "verify_proof",
                                         "arguments": dict(registry.example("verify_proof"), goal={})})
        self.assertFalse(rejected["isError"])
        self.assertEqual(rejected["structuredContent"]["status"], "rejected")
        self.assertNotIn("recovery", rejected["structuredContent"])

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires built native engine")
    async def test_typed_native_errors_and_portable_results(self):
        server = service.Service()
        for name, args, request, field, expected in (
            ("core_linear", {"matrix": [[OUTSIDE]], "rhs": [OUTSIDE]},
             {"matrix": [[OUTSIDE]], "rhs": [OUTSIDE]}, "solution", ["1"]),
            ("core_polynomial", {"operation": "multiply", "values": [BIG], "other": [2]},
             {"coefficients": [BIG], "other": [2]}, "coefficients", [str(2*10**20)]),
            ("complex_inertia", {"matrix": [[[BIG, 0]]]},
             {"matrix": [[BIG, 0], [0, BIG]]}, "positive", 2),
            ("arbitrary_arithmetic", {"operation": "add", "left": "2/4", "right": 1, "bits": 2},
             {"operands": ["1/2", "1"]}, "value", "3/2"),
            ("arbitrary_arithmetic", {"operation": "multiply", "left": 10, "right": 10, "bits": 5},
             {"operands": [10, 10]}, "value", "100"),
            ("validated_interval", {"operation": "square", "interval": [-1, BIG]},
             {"left": [0, BIG], "right": [0, BIG]}, "interval", ["0", str(10**40)]),
            ("native_filter", {"taps": [BIG, "1"], "factor": [BIG, "1"]},
             {"coefficients": [BIG, "1"], "other": [BIG, "1"]}, "coefficients", [str(10**40), str(2*10**20), "1"]),
        ):
            result = await server.dispatch("tools/call", {"name": name, "arguments": args})
            data = result["structuredContent"]
            self.assertTrue(result["isError"], name)
            self.assertEqual(data["code"], Code.CAPACITY, name)
            route, = data["alternatives"]
            actual = await worker.execute(route["tool"], dict(request, operation=route["operation"]))
            self.assertEqual(actual[field], expected, name)
