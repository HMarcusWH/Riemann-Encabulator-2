"""Paired worker and local measurements, fixed concurrency one, with full receipt comparisons.

Set ENCABULATOR_NATIVE to the built executable and PYTHONPATH to companions/mcp/src.
Run python3 -B companions/mcp/tests/benchmark_goal_batches.py --repeats 5.
"""
import argparse
import asyncio
import json
from math import ceil
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import time

from encabulator_mcp import limits, registry, solver, worker
from encabulator_mcp.backends import configure

FIXTURES = Path(__file__).resolve().parents[2] / "solver/fixtures/examples"


def example(num, op):
    fixture = json.loads(next(FIXTURES.glob(f"{num:02}-*.json")).read_bytes())
    return fixture[op + "_call"]["params"]["arguments"]


def usage():
    if sys.platform == "linux":
        import resource

        own, children = [resource.getrusage(k) for k in (resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN)]
        cpu = sum(x.ru_stime + x.ru_utime for x in (own, children))
        return cpu, own.ru_maxrss, children.ru_maxrss
    return None, None, None


def stats(times):
    return {"median_ms": round(median(times), 3),
            "p95_ms": round(sorted(times)[ceil(0.95 * len(times)) - 1], 3)}


async def measure(repeats, name, args):
    fn = registry.TOOLS[name]
    rows = args.get("batch", [args])
    baseline = [fn(**q) if q else None for q in rows]
    if any(v is not None and not (v.get("status") == "checked" or v.get("replayed")) for v in baseline):
        raise ValueError("unverified baseline")
    samples = {"isolated_worker": [], "local": [], "codec": []}
    cpu = {tag: [] for tag in samples}
    pins = []
    for trial in range(repeats):
        for tag in (("isolated_worker", "local") if trial % 2 == 0 else ("local", "isolated_worker")):
            before = usage()[0]
            start = time.perf_counter_ns()
            if tag == "isolated_worker":
                got = await worker.execute(name, args, profile="solver")
            else:
                got = fn(**registry.model(name).model_validate(args, strict=True).model_dump())
            samples[tag].append((time.perf_counter_ns() - start) / 1e6)
            if before is not None:
                cpu[tag].append((usage()[0] - before) * 1000)
            if "batch" in args:
                if [x["index"] for x in got["items"]] != list(range(len(rows))):
                    raise ValueError("changed item order")
                for expected, item in zip(baseline, got["items"], strict=True):
                    if expected is None:
                        if item["failure"]["code"] != "INVALID_INPUT" or "result" in item:
                            raise ValueError("invalid item was accepted")
                    elif item["result"] != expected:
                        raise ValueError("changed receipt")
            elif baseline[0] != got:
                raise ValueError("changed individual receipt")
            if pins and pins[-1] != got:
                raise ValueError("nondeterministic result")
            pins[:] = [got]
        before = usage()[0]
        start = time.perf_counter_ns()
        wire = limits.encode([name, args])
        limits.decode(wire)
        reply = limits.encode({"ok": got})
        limits.decode(reply)
        samples["codec"].append((time.perf_counter_ns() - start) / 1e6)
        if before is not None:
            cpu["codec"].append((usage()[0] - before) * 1000)
    return {
        "items": len(rows),
        "decisions": [None if v is None else v.get("conclusion", v.get("objectives")) for v in baseline],
        "request_bytes": len(wire), "reply_bytes": len(reply),
        "wall": {k: stats(v) for k, v in samples.items()},
        "cpu": {k: stats(v) for k, v in cpu.items() if v},
    }


def stages(repeats):
    # Independent probes, not additive components of the worker timing.
    args = example(2, "solve")
    checker = solver._engine().load_module("_bench", solver.ROOT / "verification/check_solver.py")
    reply = solver.native("solver", "solve", args)
    boot = ("import sys; sys.path.insert(0,sys.argv[1]); "
            "from encabulator_mcp import worker; worker.load_group('solver'); worker.model('goal_solve')")
    calls = {
        "python_solver_worker_import": lambda: subprocess.run(
            [sys.executable, "-IB", "-c", boot, str(Path(worker.__file__).resolve().parents[1])], check=True),
        "native_plan_process": lambda: solver.native("solver", "plan", args),
        "native_search_and_rust_check_process": lambda: solver.native("solver", "solve", args),
        "python_replay": lambda: solver._verify(checker, args, reply, "solve"),
    }
    out = {}
    for key, call in calls.items():
        times = []
        for _ in range(repeats):
            start = time.perf_counter_ns()
            call()
            times.append((time.perf_counter_ns() - start) / 1e6)
        out[key] = stats(times)
    return out


async def run(repeats):
    configure()
    registry.modules()
    report = {"python": platform.python_version(), "platform": platform.platform(),
              "repeats": repeats, "concurrency": 1, "stages": stages(repeats)}
    for tool, op in (("goal_solve", "solve"), ("case_replay", "replay")):
        a, b, c, d = (example(i, op) for i in (2, 1, 4, 6))
        report[tool] = {}
        for label, args in (("single", a), ("one", {"batch": [a]}),
                            ("repeated", {"batch": [a] * 4}), ("maximum", {"batch": [a] * 8}),
                            ("unrelated", {"batch": [a, b, c, d]}),
                            ("invalid_middle", {"batch": [a, {}, c, d]})):
            report[tool][label] = await measure(repeats, tool, args)
    _, own, child = usage()
    report.update(process_peak_kib=own, child_peak_kib=child)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5, choices=range(1, 51))
    print(json.dumps(asyncio.run(run(parser.parse_args().repeats)), indent=2))
