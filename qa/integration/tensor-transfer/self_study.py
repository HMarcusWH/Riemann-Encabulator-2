"""Fit laws to the Encabulator's own arithmetic, then compare checked solves.

python3 -IB qa/integration/tensor-transfer/self_study.py --base ../base --pairs 8
Use a trusted sibling checkout of d5c6fc41. No Zeta checkout or network needed.
"""
import argparse
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import platform
import os
from statistics import median
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve()


def need(ok, what):
    if not ok:
        raise ValueError(what)


def system(k, n=16):
    return dict(kind="linear_solve", dimension=n, rhs=["0"]*(n-1)+["1"],
                matrix=[[str((j == i+1) - k*(j == i)) for j in range(n)] for i in range(n)])


def probe(root):
    sys.path.insert(0, str(root / "companions/discovery"))
    from strategy import engine, check
    from strategy.common import Budget
    from strategy.displacement import _levinson
    import recurrence_route as route

    def taps(values):
        goal = dict(format=route.judge.PROBLEM, scope="samples", degree_cap=4, samples=list(map(str, values)))
        result = route.propose(goal, strategy="hankel")
        law = route.judge.check(goal, result["evidence"])
        need(law["status"] == "sample_fit", "wrong law scope")
        return law["law"]["taps"]

    costs, laws = [], []
    for k in range(1, 13):
        work = []
        for n in range(3, 25):
            p = system(k, n)
            d = [Q(int(i == -1) - k*(i == 0)) for i in range(1-n, n)]
            meter = Budget()
            x, pivots = _levinson(d, list(map(Q, p["rhs"])), meter)
            need(x == [-Q(1, k**j) for j in range(n, 0, -1)] and pivots == [-k]*n, "primitive")
            work.append(meter.work)
            if n == 16:
                fit = taps(x[:10])
                need(fit == [str(-k), "1"] and all(x[i+1] == k*x[i] for i in range(9, n-1)),
                     "coefficient holdout")
                laws.append(fit)
        costs.append(work)
    need(all(row == costs[0] for row in costs), "rate-dependent cost")
    work = costs[0]
    fit = taps(work[:10])
    degree = len(fit)-1
    need(all(sum(int(a)*b for a, b in zip(fit, work[i:])) == 0
             for i in range(10-degree, len(work)-degree)), "work holdout")
    goals = [system(k) for k in range(1, 13)]

    def run():
        records = []
        cpu = time.process_time_ns()
        start = time.perf_counter_ns()
        for p in goals:
            result = engine.solve(p, "structured", 1_000_000, 4096)
            need(result["status"] == "verified", "solver")
            proof = result["evidence"]
            replay = check.admit(p, proof)
            need(replay["status"] == "accepted", "replay")
            records.append([proof, replay["result"], replay["metrics"]])
        return time.perf_counter_ns() - start, time.process_time_ns() - cpu, records

    _, _, records = run()
    for k, (proof, result, _) in enumerate(records, 1):
        need(result["solution"] == [str(-Q(1, k**j)) for j in range(16, 0, -1)], "answer")
        bad = system(k)
        bad["matrix"][1][1] = str(1-k)
        try:
            check.admit(bad, proof)
        except ValueError:
            continue
        raise ValueError("changed system accepted")
    elapsed, cpu, repeat = run()
    need(records == repeat, "unstable replay")
    # Record the exact timed sources, including the independent verifier.
    files = ("common", "displacement", "displacement_verify", "engine", "check")
    hashes = {f: hashlib.sha256((root / "companions/discovery/strategy" / (f+".py")).read_bytes()).hexdigest()
              for f in files}
    return dict(strategy_sha256=hashes, work=work, fit=fit, coefficient_laws=laws, ns=elapsed, cpu=cpu,
                proof_result_meter_sha256=hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest())


def study(base, pairs):
    need(1 <= pairs <= 100, "pair count")
    rows = {}
    for i in range(pairs):
        for name, path in [("base", base), ("candidate", ROOT)][::(-1)**i]:
            result = json.loads(subprocess.check_output([sys.executable, "-IB", HERE, "--probe", path]))
            ns, cpu = result.pop("ns"), result.pop("cpu")
            row = rows.setdefault(name, dict(values=result, times_ns=[], cpu_ns=[]))
            need(row["values"] == result, "inconsistent run")
            row["times_ns"].append(ns)
            row["cpu_ns"].append(cpu)
    a, b = [rows[key] for key in ("base", "candidate")]
    for field in ("coefficient_laws", "proof_result_meter_sha256"):
        need(a["values"][field] == b["values"][field], field)
    need(a["values"]["work"] == [3*n*n+3*n-10 for n in range(3, 25)], "baseline changed")
    need(b["values"]["work"] == [3*n-2 for n in range(3, 25)], "fast path changed")
    return dict(rows, cpus=sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
                python=platform.python_version(), host=platform.platform(),
                paired_cpu_speedup=median(x/y for x, y in zip(a["cpu_ns"], b["cpu_ns"])),
                paired_speedup=median(x/y for x, y in zip(a["times_ns"], b["times_ns"])))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--probe", type=Path)
    mode.add_argument("--base", type=Path)
    cli.add_argument("--pairs", type=int, default=8)
    args = cli.parse_args()
    print(json.dumps(probe(args.probe) if args.probe else study(args.base, args.pairs), indent=2))
