"""Issue #41: exact route selection, scope and real worker failures."""
from fractions import Fraction
from itertools import product
import json
import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from encabulator_mcp import bridge, exact, fallbacks, registry, service, worker
from encabulator_mcp.failures import Code, ToolFailure


BIG = str(10**20)  # Fits the native input. Its square overflows a signed 128-bit product.
OUTSIDE = str(2**127)
INDEFINITE = [[1, BIG], [BIG, 1]]


def advise(matrix):
    failure = ToolFailure(Code.CAPACITY, "limit", stage="input")
    return fallbacks.advise("core_inertia", {"matrix": matrix}, failure)


class Applicability(unittest.TestCase):
    def test_malformed_native_envelopes_never_advertise_reductions(self):
        for raw in (b'{"ok":{},"error":"limit","kind":"capacity_input"}',
                    b'{"error":"limit","kind":"certificate_rejected","kind":"capacity_input"}',
                    b'{"error":null,"kind":"capacity_input"}', b'{"error":"x","kind":[]}',
                    b'{"ok":{"rank":1,"rank":2}}', b'{"ok":{"rank":NaN}}', b'{"ok":null}', b'[]', b''):
            def run(*args, stdout, **kwargs):
                stdout.write(raw)
                return subprocess.CompletedProcess(args, 0)
            with self.subTest(raw=raw), patch.dict(os.environ, ENCABULATOR_NATIVE=sys.executable), \
                    patch.object(bridge.subprocess, "run", run), self.assertRaises(ToolFailure) as cm:
                bridge.native("core_ops", "inertia", {"matrix": INDEFINITE})
            failure = fallbacks.advise("core_inertia", {"matrix": INDEFINITE}, cm.exception)
            self.assertEqual(failure.code, Code.FAILED)
            self.assertEqual(failure.alternatives, [])

    def test_inventory_and_closed_dispatch(self):
        names = registry.catalogue()
        routes = service.runtime()["fallback_routes"]
        self.assertIn({"source": "core_inertia", "on": Code.CAPACITY, "tool": "exact_matrix",
                       "exact": True, "method": "leading_principal_minors"}, routes)
        for route in routes:
            self.assertIn(route["source"], names)
            self.assertIn(route["tool"], names)
            self.assertNotEqual(route["source"], route["tool"])
        for name, code in [("core_inertia", c) for c in Code if c != Code.CAPACITY] + [
                ("core_linear", Code.CAPACITY), ("exact_matrix", Code.CAPACITY)]:
            failure = ToolFailure(code, "inertia: wide arithmetic capacity exceeded")
            self.assertEqual(fallbacks.advise(name, {}, failure).alternatives, [])

    def test_legacy_and_unknown_errors_never_trigger_from_text(self):
        for extra in ({}, {"kind": "unknown"}, {"kind": "certificate_rejected"}):
            def run(*args, stdout, **kwargs):
                stdout.write(json.dumps({"error": "wide arithmetic capacity exceeded",
                                         **extra}).encode())
                return subprocess.CompletedProcess(args, 0)
            with patch.dict(os.environ, ENCABULATOR_NATIVE=sys.executable), \
                    patch.object(bridge.subprocess, "run", run), self.assertRaises(ToolFailure) as cm:
                bridge.native("core_ops", "inertia", {"matrix": INDEFINITE})
            expected = Code.REJECTED if extra.get("kind") == "certificate_rejected" else Code.FAILED
            self.assertEqual(cm.exception.code, expected)

    def test_advice_is_bounded_and_does_not_invoke_another_tool(self):
        matrix = [[OUTSIDE if i == j == 0 else int(i == j) for j in range(24)] for i in range(24)]
        original = json.dumps(matrix)
        # Import lazy tool groups before patching. Otherwise their module-level
        # native aliases keep the mock after this test runs in isolation.
        registry.modules()
        with patch.object(exact, "exact_matrix", side_effect=AssertionError), \
                patch.object(bridge, "native", side_effect=AssertionError), \
                patch.object(bridge.subprocess, "run", side_effect=AssertionError):
            failure = advise(matrix)
        self.assertEqual(json.dumps(matrix), original)
        result = failure.result("core_inertia")
        self.assertNotIn(OUTSIDE, json.dumps(result))
        self.assertLess(len(worker.encode(result)), 4096)
        self.assertEqual(failure.alternatives[0]["orders"], list(range(1, 25)))
        self.assertEqual(ToolFailure.from_packet(json.loads(worker.encode(failure.packet()))).packet(),
                         failure.packet())

    def test_all_small_symmetric_three_by_three_against_closed_form(self):
        # Includes nonsingular forms whose first or second leading minor vanishes.
        for a, b, c, d, e, f in product((-1, 0, 1), repeat=6):
            matrix = [[a, b, c], [b, d, e], [c, e, f]]
            minors = [a, a*d - b*b, a*d*f + 2*b*c*e - a*e*e - d*c*c - f*b*b]
            failure = advise(matrix)
            route, = failure.alternatives
            self.assertEqual(route["method"], "leading_principal_minors" if all(minors)
                             else "symmetric_block_pivots", matrix)
            # All roots are real, so Descartes gives the exact number of
            # positive roots of det(tI-A) after skipping zero coefficients.
            coeffs = [1, -a-d-f, a*d+a*f+d*f-b*b-c*c-e*e, -minors[-1]]
            nonzero = [x for x in coeffs if x]
            positive = sum(x*y < 0 for x, y in zip(nonzero, nonzero[1:]))
            zero = next(i for i, x in enumerate(reversed(coeffs)) if x)
            self.assertEqual(exact.exact_matrix("inertia", matrix),
                             {"positive": positive, "negative": 3-positive-zero, "zero": zero}, matrix)
            if 0 in minors:
                self.assertEqual(failure.blocked[0]["order"], minors.index(0) + 1, matrix)

    def test_invalid_input_after_an_oversized_entry(self):
        for matrix in ([[OUTSIDE, 1]], [[OUTSIDE], [0, 1]], [[OUTSIDE, 1], [2, 1]],
                       [[OUTSIDE, 0], [0, "2/4"]], [[OUTSIDE, 0], [0, False]]):
            failure = advise(matrix)
            self.assertEqual(failure.code, Code.INVALID, matrix)
            self.assertFalse(failure.alternatives)

    def test_no_route_when_budget_or_request_space_is_insufficient(self):
        matrix = [["9"*256 if i == j else 0 for j in range(5)] for i in range(5)]
        failure = advise(matrix)
        self.assertEqual(failure.blocked[0]["reason"], "CHECK_LIMIT")
        self.assertFalse(failure.alternatives)
        with patch.object(worker, "REQUEST_LIMIT", 1050):
            failure = advise(INDEFINITE)
        self.assertEqual(failure.blocked[0]["reason"], "REQUEST_LIMIT")
        self.assertFalse(failure.alternatives)


class WorkerErrors(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.server = service.Service()

    async def error(self, name, args, code):
        result = await self.server.dispatch("tools/call", {"name": name, "arguments": args})
        self.assertTrue(result["isError"], result)
        data = result["structuredContent"]
        self.assertEqual((data["tool"], data["code"], data["mathematical_status"]),
                         (name, code, "undetermined"))
        self.assertIn(data["message"], result["content"][0]["text"])
        self.assertNotIn("verified", data)
        self.assertIn(data["recovery"]["check"], result["content"][0]["text"])
        if code not in {Code.CAPACITY, Code.UNAVAILABLE} or name not in {"core_inertia", "core_linear"}:
            self.assertEqual(data["alternatives"], [])
        return data

    async def test_validation_resources_and_missing_backends(self):
        await self.error("core_inertia", [], Code.INVALID)
        await self.error("core_inertia", {"matrix": [[True]]}, Code.INVALID)
        await self.error("core_inertia", {"matrix": [[2**53]]}, Code.INVALID)
        await self.error("core_inertia", {"matrix": [[1]], "kind": "capacity_input"}, Code.INVALID)
        await self.error("core_inertia", {"matrix": [["1"*worker.REQUEST_LIMIT]]}, Code.LIMIT)
        with patch.dict(os.environ, ENCABULATOR_NATIVE="", ENCABULATOR_REFERENCE=""):
            missing = await self.error("core_inertia", {"matrix": INDEFINITE}, Code.UNAVAILABLE)
            self.assertEqual(missing["alternatives"][0]["method"], "symmetric_block_pivots")
            await self.error("core_replay", {"contract_id": "all"}, Code.UNAVAILABLE)
        with patch.object(worker, "TIMEOUT", .001):
            await self.error("core_inertia", {"matrix": INDEFINITE}, Code.TIMEOUT)
        async with self.server.slots, self.server.slots:
            await self.error("core_inertia", {"matrix": INDEFINITE}, Code.BUSY)

    async def test_exact_capacity_is_terminal_and_distinct_from_zero_division(self):
        await self.error("exact_arithmetic", {"operation": "divide", "operands": [1, 0]}, Code.INVALID)
        await self.error("exact_arithmetic", {"operation": "power", "operands": ["9"*200, 200]},
                         Code.CAPACITY)
        matrix = [["9"*256 if i == j else 0 for j in range(5)] for i in range(5)]
        await self.error("exact_matrix", {"operation": "determinant", "matrix": matrix}, Code.CAPACITY)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires built native engine")
    async def test_capacity_stages_and_exact_followups(self):
        cases = [
            (INDEFINITE, "arithmetic", [1, 1-10**40], 1),
            ([[BIG, 0], [0, BIG]], "independent_rank", [10**20, 10**40], 0),
            ([[OUTSIDE]], "input", [2**127], 0),
            ([["-1/" + OUTSIDE, 0], [0, "-1/2"]], "input",
             [Fraction(-1, 2**127), Fraction(1, 2**128)], 2),
        ]
        for matrix, stage, expected, negative in cases:
            data = await self.error("core_inertia", {"matrix": matrix}, Code.CAPACITY)
            self.assertEqual(data["stage"], stage)
            route, = data["alternatives"]
            self.assertEqual(route["can_establish"], "inertia_counts")
            self.assertFalse(route["preserves_native_certificate"])
            self.assertTrue(route["exact"])
            self.assertEqual(route["combine"], {"initial_sign": 1, "negative": "sign_changes",
                                                "positive": "sign_preservations", "zero": 0,
                                                "stop_on": ["error", "zero_minor"]})
            self.assertEqual(route["requires"], ["square_symmetric", "nonzero_leading_minors"])
            values = []
            for k in route["orders"]:
                result = await worker.execute(route["tool"], {"operation": route["operation"],
                                              "matrix": [row[:k] for row in matrix[:k]]})
                values.append(Fraction(result["value"]))
            self.assertEqual(values, expected)
            self.assertEqual(sum(a*b < 0 for a, b in zip([1] + values, values)), negative)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires built native engine")
    async def test_zero_minors_invalid_premises_and_real_pivot_recovery(self):
        for matrix, order, counts in [([[0, OUTSIDE], [OUTSIDE, 0]], 1, (1, 1, 0)),
                                      ([[OUTSIDE, 0], [0, 0]], 2, (1, 0, 1)),
                                      ([[OUTSIDE, 0, 0], [0, 0, 1], [0, 1, 0]], 2, (2, 1, 0))]:
            data = await self.error("core_inertia", {"matrix": matrix}, Code.CAPACITY)
            route, = data["alternatives"]
            self.assertEqual(route["method"], "symmetric_block_pivots")
            result = await worker.execute(route["tool"], {"operation": route["operation"], "matrix": matrix})
            self.assertEqual((result["positive"], result["negative"], result["zero"]), counts)
            block, = data["blocked"]
            self.assertEqual((block["reason"], block["order"]), ("ZERO_LEADING_MINOR", order))
        for matrix in ([[OUTSIDE, 1], [0, 2]], [[OUTSIDE, 0], [0, "2/4"]], [[1, 0], [2, 1]],
                       [["2/4"]], [[1, 0], [0]]):
            await self.error("core_inertia", {"matrix": matrix}, Code.INVALID)
        data = await self.error("core_linear", {"matrix": [[OUTSIDE]]}, Code.CAPACITY)
        self.assertEqual(data["alternatives"][0]["operation"], "rank")
        result = await worker.execute("core_inertia", {"matrix": [[0, 1], [1, 0]]})
        self.assertTrue(result["verified"])
        self.assertEqual((result["positive"], result["negative"], result["zero"]), (1, 1, 0))
        self.assertNotIn("alternatives", result)
