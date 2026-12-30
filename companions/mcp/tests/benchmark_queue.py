"""Fixed-input MCP pressure tests, including delivery retries and fresh Lean review.

Run from an installed environment with psutil. The server dispatcher and its
worker processes are real. Instrumentation records scheduling, worker exit
codes and sampled aggregate RSS. Use the transport matrix for wire timing.
"""
import argparse
import asyncio
from collections import Counter
from copy import deepcopy
from fractions import Fraction
import importlib.util
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
import threading
import time
from unittest.mock import patch

import psutil

from encabulator_mcp import registry, service, worker
from encabulator_mcp.backends import configure, native_identity

SPEC = importlib.util.spec_from_file_location("integrated", Path(__file__).with_name("benchmark_integrated.py"))
bench = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bench)
digest, require = bench.digest, bench.require


def now():
    return time.perf_counter_ns()/1e6


class Memory:
    """Sum samples from one process tree, without summing individual peaks."""

    def __init__(self):
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.sample, daemon=True)
        self.peak = 0
        self.count = 0
        self.processes = {}

    def sample(self):
        tree = psutil.Process()
        while True:
            total = 0
            for proc in [tree, *tree.children(recursive=True)]:
                try:
                    size = proc.memory_info().rss
                    name = proc.name()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                total += size
                key = str(proc.pid)
                row = self.processes.setdefault(key, dict(name=name, peak_rss_bytes=0))
                row["peak_rss_bytes"] = max(size, row["peak_rss_bytes"])
            self.count += 1
            self.peak = max(total, self.peak)
            if self.done.wait(.025):
                break

    def stop(self):
        self.done.set()
        self.thread.join()
        require(self.count and self.peak > 0, "missing process sampler")
        return dict(samples=self.count, tree_peak_bytes=self.peak, processes=self.processes)


async def exercise(name, packets, width, queue):
    server = service.Service(queue=queue)
    attempts, completed, active = [], {}, {}
    samples, totals = Memory(), []
    original = service.execute
    partial = worker.partial

    async def timed(*args, **kwargs):
        trace = active[asyncio.current_task()]
        trace["queue_ms"] = now() - trace["start"]
        return await original(*args, **kwargs)

    def bind(function, *args, **kwargs):
        # Observe the process created by the normal one-shot worker. Keep the
        # exact argument vector, pipes, process group, limits and cleanup.
        call = partial(function, *args, **kwargs)
        if function is not subprocess.Popen:
            return call
        trace = active[asyncio.current_task()]

        def launch():
            trace["process"] = call()
            return trace["process"]

        return launch

    async def run(index, attempt):
        trace = dict(index=index, attempt=attempt, start=now(), queue_ms=None)
        active[asyncio.current_task()] = trace
        try:
            response = await server.dispatch("tools/call", dict(name=name, arguments=packets[index]))
            content = response["structuredContent"]
            trace["duration_ms"] = now() - trace.pop("start")
            trace["status"] = content["code"] if response["isError"] else content.get("status", "ok")
            trace["timeout"] = trace["status"] == "TIMEOUT"
            proc = trace.pop("process", None)
            code = proc.returncode if proc is not None else None
            trace.update(worker_pid=proc.pid if proc is not None else None,
                         exit_code=code, signal=-code if code is not None and code < 0 else None)
            if response["isError"]:
                trace["message"] = content["message"]
            else:
                trace["result_sha256"] = digest(content)
            attempts.append(trace)
            return index, response
        finally:
            del active[asyncio.current_task()]

    samples.thread.start()
    start = now()
    try:
        with patch.object(service, "execute", timed), patch.object(worker, "partial", bind):
            for chunk in range(0, len(packets), width):
                remaining = list(range(chunk, min(chunk+width, len(packets))))
                began, count = now(), 0
                while remaining:
                    count += 1
                    require(count <= 12, "repeated BUSY or resource failure")
                    calls = [asyncio.create_task(run(i, count)) for i in remaining]
                    remaining = []
                    for job in asyncio.as_completed(calls):
                        i, reply = await job
                        body = reply["structuredContent"]
                        if reply["isError"] and (body["code"] == "BUSY" or
                                                 (body["code"] in ("RESOURCE_LIMIT", "TIMEOUT") and count == 1)):
                            remaining.append(i)
                            continue
                        require(i not in completed, "duplicate completed request")
                        completed[i] = reply
                        totals.append(now()-began)
                require(await server.dispatch("ping", {}) == {}, "unresponsive server")
    finally:
        elapsed = now() - start
        memory = samples.stop()
    require(len(completed) == len(packets) and not server.waiting and not server.slots.locked(),
            "call loss or leftover queue entries")
    queue_times = [t["queue_ms"] for t in attempts if t["queue_ms"] is not None]
    summary = dict(worker_slots=worker.PARALLEL_WORKERS, queue=server.queue_capacity, clients=width,
                   requests=len(packets), calls_finished=len(completed), input_sha256=digest(packets),
                   elapsed_ms=elapsed, completed_including_retries_ms=totals,
                   p95_including_retries_ms=(sorted(totals)[math.ceil(.95*len(totals))-1]
                                             if len(totals)>=20 else None),
                   max_queue_ms=max(queue_times, default=0), outcomes=dict(Counter(t["status"] for t in attempts)),
                   memory=memory, attempts=attempts)
    return summary, [completed[i] for i in range(len(packets))]


def inputs():
    qs, answers = [], []
    for i in range(1, 25):
        a, b = Fraction(i*i+1, 19), Fraction(-i, 13)
        qs.append(dict(operation="add", operands=[str(a), str(b)]))
        answers.append(str(a+b))
    return qs, answers


def expanded(case, route, results):
    proofs = []
    for value in results:
        items = [value]
        if route == "batch":
            require([r["index"] for r in value["items"]] == list(range(8)), "batch item order")
            items = [r["result"] for r in value["items"]]
        for item in items:
            require(item["verified"] is True, "unchecked tower")
            proofs.append(item["evidence"])
    return bench.expanded(case, route, proofs)


def save(path, report):
    path.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8", newline="\n")


async def campaign(opts):
    configure()
    report = dict(platform=platform.platform(), python=sys.version, native=native_identity(),
                  sampling="25 ms RSS sampler, server process plus all recursive children",
                  rows=[], original_task_sha256={}, repeated_task_sets=opts.sets)
    expected = {}

    async def measure(tag, tool, route, packets, check, logical_tasks):
        for width in opts.widths:
            for queued in (False, True):
                row, answers = await exercise(tool, packets*opts.sets, width, queued)
                row.update(case=tag, route=route, tasks=logical_tasks*opts.sets)
                report["rows"].append(row)
                save(opts.out, report)  # Keep the first failure if a check raises.
                results = [r["structuredContent"] for r in answers]
                require(not any(r["isError"] for r in answers), str([r["structuredContent"]
                        for r in answers if r["isError"]])[:500])
                values = []
                for i in range(opts.sets):
                    one = check(results[i*len(packets):(i+1)*len(packets)])
                    require(len(one) == logical_tasks, "missing expanded results")
                    require(digest(one)==expected.setdefault(tag+"-unit",digest(one)),
                            "proof changed on repetition")
                    values.extend(one)
                row["single_set_sha256"] = expected[tag+"-unit"]
                row["expanded_sha256"] = digest(values)
                row["expanded_item_sha256"] = [digest(v) for v in values]
                require(row["expanded_sha256"] == expected.setdefault(tag, row["expanded_sha256"]),
                        "changed evidence under concurrency or grouping")
                require(all(x["exit_code"] == 0 for x in row["attempts"] if x["status"] != "BUSY"
                            and x["status"] not in ("RESOURCE_LIMIT", "TIMEOUT")), "worker exit")
                print(tag, route, width, row["queue"], round(row["elapsed_ms"]),
                      row["outcomes"], row["expanded_sha256"][:12], flush=True)
                save(opts.out, report)

    if "arithmetic" in opts.cases:
        tasks, exact = inputs()
        report["original_task_sha256"]["arithmetic"] = digest(tasks)

        def values(results):
            require([r["value"] for r in results] == exact, "arithmetic result")
            return results

        await measure("arithmetic", "exact_arithmetic", "separate", tasks, values, len(tasks))
    if "blocks" in opts.cases:
        case = bench.corpus()["blocks_24"]
        copies = 3  # nine shared windows, enough to saturate all eight clients
        report["original_task_sha256"]["blocks"] = digest(case[0] * copies)
        for route in ("separate", "batch", "block_window"):
            one = bench.packets(case, route)
            n = len(one)

            def expand(results):
                return [item for k in range(copies) for item in
                        expanded(case, route, results[k*n:(k+1)*n])]

            await measure("blocks", "shtuka", route, one*copies, expand, len(case[0])*copies)
    if "formal" in opts.cases:
        start = now()
        source = dict(bench.corpus()["blocks_24"][0][0], action="compose")
        joint = await worker.execute("shtuka", source)
        report["formal_setup_ms"] = now()-start
        require(joint["status"] == "composed" and joint["verified"] is True, "missing bundle")
        fact = joint["conclusion"]["premises"]["integral_schur"]
        require(fact["formal"] is True, "missing formal Schur premise")
        question = dict(source, action="review", evidence=joint["evidence"])
        report["original_task_sha256"]["formal"] = digest([question]*8)

        def checked(results):
            require(all(digest(x) == digest(joint) for x in results), "changed formal review")
            return [x["evidence"] for x in results]

        await measure("formal", "shtuka", "compressed_tower", [question]*8, checked, 8)
        bad = deepcopy(question)
        bad["evidence"]["finite"]["input_sha256"] = "0"*64
        for queued in (False, True):
            row, replies = await exercise("shtuka", [bad]*8, 8, queued)
            row.update(case="mutation", route="compressed_tower", tasks=8)
            report["rows"].append(row)
            save(opts.out, report)
            require(all(r["isError"] and r["structuredContent"]["code"] == "CERTIFICATE_REJECTED"
                        for r in replies), "changed bundle escaped")
    if "recurrence" in opts.cases:
        example = registry.example("lean_recurrence")
        report["original_task_sha256"]["recurrence"] = digest([example]*8)

        def verify(results):
            require(all(x["kernel_checked"] is True for x in results), "Lean not checked")
            return results

        await measure("recurrence", "lean_recurrence", "direct", [example]*8, verify, 8)
    report["complete"] = True
    save(opts.out, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sets", type=int, default=1, choices=range(1,11),
                        help="repeat the fixed set for each policy, use at least 3 for tail latency")
    names = ("arithmetic", "blocks", "formal", "recurrence")
    parser.add_argument("--cases", nargs="+", choices=names, default=names)
    parser.add_argument("--widths", nargs="+", type=int, choices=(1, 2, 4, 8), default=(1, 2, 4, 8))
    asyncio.run(campaign(parser.parse_args()))
