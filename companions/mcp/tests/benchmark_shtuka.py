"""Measure eight checked calls with two distinct jet inputs in installed MCP workers."""
import asyncio
import json
from statistics import median
from time import perf_counter

from encabulator_mcp.backends import configure
from encabulator_mcp.limits import encode
from encabulator_mcp.shtuka import describe, producer_available
from encabulator_mcp.worker import execute


async def measure():
    configure()
    if not producer_available():
        raise RuntimeError("install matching native producer")
    example = describe("select_candidates")["operations"]["select_candidates"]["example"]
    data = example["data"]
    inputs = data["candidates"][:2] * 4
    requests = [dict(action="solve", operation=data["operation"], data=x) for x in inputs]
    search = dict(example, data=dict(data, candidates=inputs))

    async def run(name):
        start = perf_counter()
        if name == "separate":
            output = [await execute("shtuka", x) for x in requests]
        else:
            output = await execute("shtuka", dict(batch=requests) if name == "batch" else search)
        return output, (perf_counter() - start) * 1000

    times = {key: [] for key in ("separate", "batch", "selection")}
    order = list(times)
    for i in range(8):
        results = {}
        for key in order:
            results[key], elapsed = await run(key)
            if i:
                times[key].append(round(elapsed, 2))
        order = order[1:] + order[:1]
        baseline = results["separate"]
        if baseline != [item["result"] for item in results["batch"]["items"]]:
            raise RuntimeError("batch changed a checked answer")
        selected = results["selection"]["evidence"]["result"]
        expanded = [selected["witnesses"][row["witness"]] for row in selected["decisions"]]
        if expanded != [x["evidence"]["result"] for x in baseline]:
            raise RuntimeError("selection changed a checked witness")
        if len(selected["witnesses"]) != 2 or [r["status"] for r in selected["decisions"]] != ["fail", "pass"]*4:
            raise RuntimeError("candidate coverage changed")
    print(json.dumps(dict(candidates=len(inputs), distinct=len(selected["witnesses"]),
                          median_ms={k: median(v) for k, v in times.items()},
                          result_bytes={k: len(encode(v)) for k, v in results.items()},
                          samples_ms=times), indent=2))


if __name__ == "__main__":
    asyncio.run(measure())
