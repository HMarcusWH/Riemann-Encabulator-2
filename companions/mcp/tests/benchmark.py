"""Measure isolated tool calls using the Python interpreter of a full installation."""
import asyncio
import json
from statistics import median
from time import perf_counter

from encabulator_mcp.__main__ import check_result
from encabulator_mcp.backends import configure
from encabulator_mcp.registry import catalogue, example
from encabulator_mcp.worker import execute


TOOLS = ("exact_arithmetic", "native_observable", "verify_proof", "rule90_intersection",
         "core_linear", "complex_inertia", "check_recurrence", "domain_call")


async def measure():
    configure()
    catalogue()
    samples = {name: [] for name in TOOLS}
    for i in range(6):
        for name in TOOLS[i:] + TOOLS[:i]:
            args = example(name)
            start = perf_counter()
            result = await execute(name, args)
            elapsed = (perf_counter() - start) * 1000
            check_result(name, result)
            if i:
                samples[name].append(round(elapsed, 2))
    print(json.dumps({"median_ms": median(t for row in samples.values() for t in row),
                      "samples_ms": samples}, indent=2))


if __name__ == "__main__":
    asyncio.run(measure())
