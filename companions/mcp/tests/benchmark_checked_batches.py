"""Measure checked worker calls, including process startup and reply delivery."""
import argparse
import asyncio
import json
from statistics import median
import sys
from time import perf_counter_ns

from encabulator_mcp import limits, registry, worker
from encabulator_mcp.backends import configure


def reference(name, n, single):
    if n == 0:
        return single
    if name == "exact_arithmetic":
        return {"values": [single["value"]]*n}
    if name == "psd_budget":
        fields = {k: v for k, v in single.items() if k != "premise"}
        return {"results": [dict(fields, id=str(j)) for j in range(n)],
                "counts": {single["status"]: n}, "premise": single["premise"]}
    return {"results": [single]*n}


async def run(repeats):
    configure()
    report = []
    for name, sizes in [("exact_arithmetic", [1, 8, 16, 32, 64, 128]),
                        ("linear_program", [1, 4, 8]), ("psd_budget", [1, 8, 16, 32, 64, 128])]:
        batch = name + "_batch"
        row = registry.example(batch)["items"][0]
        single = {k: v for k, v in row.items() if k != "id"}
        expected = await worker.execute(name, single)
        if name == "linear_program" and not expected["verified"]:
            raise ValueError("LP replay did not pass")
        timings = {n: [] for n in [0, *sizes]}
        for turn in range(repeats):
            for n in list(timings)[::(-1 if turn % 2 else 1)]:
                args = {"items": [dict(row, id=str(j)) if "id" in row else row for j in range(n)]}
                start = perf_counter_ns()
                got = await worker.execute(batch, args) if n else await worker.execute(name, single)
                timings[n].append(perf_counter_ns()-start)
                if got != reference(name, n, expected) or limits.result_bytes(got) > limits.RESULT_LIMIT:
                    raise ValueError((name, n, "different checked reply"))
        for n, times in timings.items():
            request = {"items": [dict(row, id=str(j)) if "id" in row else row for j in range(n)]} if n else single
            report.append({"tool": batch if n else name, "items": n or 1,
                           "request_bytes": len(limits.encode(request)),
                           "reply_bytes": limits.result_bytes(reference(name, n, expected)),
                           "ns": times, "median_ns_per_item": median(times)/(n or 1)})
    result = {"samples": report, "python": sys.version.split()[0], "repeats": repeats}
    if sys.platform == "linux":
        import resource
        result["child_peak_kib"] = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5, choices=range(1, 51))
    print(json.dumps(asyncio.run(run(parser.parse_args().repeats)), indent=2))
