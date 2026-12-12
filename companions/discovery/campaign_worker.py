"""One private process per lane worker. No constructor is loaded in replay mode."""
from functools import lru_cache
import json
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter_ns, process_time_ns
import zlib

from campaign_archive import ATTEMPTS, accounting, admission, attempt_id, store, validate
from campaign_cases import BITS, CAPS, LANES, digest, generate, require, wire

MEMORY = 1 << 30


def rss():
    try:
        import resource
    except ImportError:
        return 0
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)


def limit_memory():
    if sys.platform.startswith("linux"):
        import resource
        _, hard = resource.getrlimit(resource.RLIMIT_AS)
        resource.setrlimit(resource.RLIMIT_AS, (min(MEMORY, hard) if hard >= 0 else MEMORY, hard))
        return True
    return False


def stable(node):
    if isinstance(node, dict):
        return {k: stable(v) for k, v in node.items() if not k.endswith("_ns")}
    if isinstance(node, list):
        return [stable(x) for x in node]
    return node


@lru_cache(maxsize=1)
def workspace():
    return tempfile.TemporaryDirectory(prefix="encabulator-")


def trial(problem, expected, lane, cap):
    import discover
    from strategy import engine
    from synthetic_width_benchmark import discover as run_cli

    start, cpu = perf_counter_ns(), process_time_ns()
    legacy = lane in LANES[:3]
    if legacy:
        path = Path(workspace().name) / "goal.json"
        path.write_bytes(wire(problem))
        report = run_cli(path, lane, cap, BITS)
        if "route_evidence" in report:
            route = report["route_evidence"]
            require(route["problem"] == discover.quotient_goal(problem), "wrong subgoal")
            report["auxiliary"] = route["evidence"]
        success = "candidate"
    else:
        report = engine.solve(json.loads(wire(problem)), "auto", cap, BITS, policy=lane)
        success = "verified"
    metrics = report["metrics"]
    work = metrics["operations" if legacy else "work"]
    require(0 <= work <= cap and metrics["peak_bits"] <= BITS, "construction cap exceeded")
    record = dict(lane=lane, cap=cap, work=work, metrics=stable(metrics), trace=stable(report["trace"]),
                  reason=report.get("reason"), bytes=[0, 0])
    stages = report["trace"] if legacy else report["stages"]
    if not legacy:
        record["stages"] = stable(stages)
    proofs = {}
    check_start = perf_counter_ns()
    if report["status"] == success:
        primary = report["evidence"]
        aux = report.get("auxiliary")
        record.update(status="verified", route="quotient" if aux else "direct")
        for i, (name, value) in enumerate((("primary", primary), ("aux", aux))):
            if value is not None:
                record[name] = digest(value)
                proofs[record[name]] = value
                record["bytes"][i] = len(wire(value))
        record["admission"] = admission(problem, expected, lane, primary, aux)
        if not legacy:
            require(report["result"] == {"kind": "forced", "value": expected}
                    and metrics["fresh_admission_work"] == record["admission"]["work"],
                    "constructor admission mismatch")
    else:
        require(report["status"] == "open" and cap == CAPS[0] and record["reason"]
                and not ({"evidence", "auxiliary", "route_evidence", "result"} & report.keys()),
                f"unexpected stop {report}")
        record.update(status="open", route="unfinished")
    check_ns = perf_counter_ns() - check_start
    accounting(record)
    wire(record)
    sample = dict(wall_ns=perf_counter_ns() - start, cpu_ns=process_time_ns() - cpu,
                  check_ns=check_ns, rss=rss(),
                  intervals=[{k: v for k, v in stage.items() if k.endswith("_ns")} for stage in stages],
                  stages={k: v for k, v in metrics.items() if k.endswith("_ns")})
    require(sample["rss"] <= MEMORY, "memory alert")
    return record, proofs, sample


def construct(group, key):
    problem, expected = generate(key)
    goal = digest(problem)
    records, proofs, samples = [], {}, []
    for cap, lane in ATTEMPTS:
        record, evidence, timing = trial(problem, expected, lane, cap)
        record["id"] = attempt_id(group, goal, cap, lane)
        records.append(record)
        proofs.update(evidence)
        samples.append(timing)
    require(digest(problem) == goal, "caller-owned goal changed")
    return (dict(group=group, goal=goal, attempts=records, proofs=proofs),
            samples, digest((problem, expected)))


def execute(folder, group, key, mode, origin):
    path = folder / (group + ".json.gz")
    origin = dict(origin, hard_memory_limit=limit_memory())
    recovered = False
    if mode == "replay":
        require("discover" not in sys.modules and "strategy.engine" not in sys.modules,
                "constructor loaded in replay worker")
    if mode == "replay" or path.exists():
        try:
            data, commitment = validate(path, group, key)
            return result(data, commitment, path, "replayed")
        except (ValueError, KeyError, TypeError, IndexError, OSError, EOFError, zlib.error, ArithmeticError):
            if mode == "replay":
                raise
            # Keep the offending receipt for diagnosis. Never use any part of it.
            quarantine = folder.parent / "quarantine"
            quarantine.mkdir(exist_ok=True)
            os.replace(path, quarantine / (path.name + "." + str(perf_counter_ns())))
            recovered = True
    body, timings, commitment = construct(group, key)
    store(path, body, timings, origin)
    data = dict(body=body, samples=timings, origin=origin)
    return result(data, commitment, path, "recovered" if recovered else "created")


def result(data, commitment, path, action):
    attempts = data["body"]["attempts"]
    return dict(commitment=commitment, sha256=digest(data["body"]), action=action,
                bytes=path.stat().st_size, peak=max(t["rss"] for t in data["samples"]),
                cpu_ns=sum(t["cpu_ns"] for t in data["samples"]),
                reasons=[a["reason"] for a in attempts if a["status"] == "open"],
                completed=[a["status"] == "verified" for a in attempts])
