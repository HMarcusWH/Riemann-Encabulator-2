"""One worker per request, independent certificates per problem."""
import asyncio
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from encabulator_mcp import exact, limits, linear, registry, worker
from encabulator_mcp.failures import Code, ToolFailure
from encabulator_mcp.service import Service


class CheckedBatches(unittest.TestCase):
    def test_only_advertised_schemas_built(self):
        registry.specification.cache_clear()
        service = Service("laws")
        self.assertEqual(registry.specification.cache_info().currsize, len(service.names))
        self.assertEqual(service.listed, [registry.catalogue()[name] for name in service.names])
        self.assertIn("native_plan_recurrence_batch", service.names)
        self.assertNotIn("linear_program_batch", service.names)

    def test_types_and_cardinality(self):
        for name, cap in [("exact_arithmetic_batch", 128), ("linear_program_batch", 8)]:
            row = registry.example(name)["items"][0]
            args = registry.model(name)
            args.model_validate({"items": [row]*cap})
            for invalid in ([], [row]*(cap+1), [dict(row, bad=True)]):
                with self.assertRaises(ValidationError):
                    args.model_validate({"items": invalid})
        with self.assertRaises(ValidationError):
            registry.model("exact_arithmetic_batch").model_validate(
                {"items": [{"operation": "add", "operands": [True]}]})

    def test_arithmetic_and_failure(self):
        items = exact.EXAMPLES["exact_arithmetic_batch"]["items"]
        self.assertEqual(exact.exact_arithmetic_batch(items*64)["values"], ["5/6", "-3/2"]*64)
        with self.assertRaises(ToolFailure):
            exact.exact_arithmetic_batch([*items, {"operation": "divide", "operands": [1, 0]}])

    def test_checked_lp_batch(self):
        items = [*linear.EXAMPLES["linear_program_batch"]["items"],
                 {"objective": [1, -2], "rhs": [1],
                  "constraints": {"rows": 1, "columns": 2, "entries": [[0, 0, 1], [0, 1, -1]]}}]
        with patch.object(linear, "_highs", side_effect=AssertionError("unexpected import")):
            results = linear.linear_program_batch(items, detail=True)["results"]
        self.assertEqual([r["status"] for r in results], ["optimal", "infeasible", "unbounded"])
        for row, result in zip(items, results, strict=True):
            self.assertTrue(result["verified"])
            replay = linear.linear_check(result["certificate"], matrix=row["constraints"],
                                         objective=row["objective"], rhs=row["rhs"])
            self.assertEqual(replay["replay"], result["replay"])
        with self.assertRaises(ToolFailure):
            linear.linear_check(results[1]["certificate"], matrix=items[1]["constraints"],
                                objective=items[1]["objective"], rhs=[1])
        with patch.object(linear, "linear_program", return_value={"text": "a"*(limits.RESULT_LIMIT//2)}):
            with self.assertRaises(ToolFailure) as failure:
                linear.linear_program_batch(items)
            self.assertEqual(failure.exception.code, Code.LIMIT)

    def test_one_fallback_only(self):
        row = linear.EXAMPLES["linear_program"]
        with patch.object(linear, "_rational_lp", side_effect=ToolFailure(Code.LIMIT, "budget")) as solve, \
                patch.object(linear, "_proposal", return_value=(None, [])) as propose:
            with self.assertRaises(ToolFailure) as failure:
                linear.linear_program(**row)
            self.assertEqual(failure.exception.code, Code.LIMIT)
            self.assertEqual((solve.call_count, propose.call_count), (1, 1))

    def test_timeout_applies_to_entire_batch(self):
        with patch.object(worker, "deadline", return_value=0):
            with self.assertRaises(ToolFailure) as failure:
                asyncio.run(worker.execute("exact_arithmetic_batch", exact.EXAMPLES["exact_arithmetic_batch"]))
            self.assertEqual(failure.exception.code, Code.TIMEOUT)


if __name__ == "__main__":
    unittest.main()
