"""Time MCP request handling by stage (issue #52, U5).

    ./.mcp-local/venv/bin/python -IB companions/mcp/tests/stage_benchmark.py

Run it with the interpreter of an installation, as for benchmark.py. It prints one JSON
document. Every timing is a median over the stated number of runs, in milliseconds, with
the host, interpreter and backend versions, so two runs compare only on the same host.

- **service_cold**: a fresh interpreter importing the server and building the catalogue.
- **interpreter_start**: `python -I -c pass`, the floor under every worker, and the
  same with `import scipy.optimize`, the import cost when the numerical proposer runs.
- **psd_budget**: a direct Python call, a warm worker call, one worker call for 128
  items with psd_budget_batch, and native_analytic_batch with the same 128 decisions.
- **linear_program**: one in-process call split into proposal (HiGHS), exact
  certification, independent replay, proof admission and delivery sizing, then the
  same call through a worker. Stages are timed by wrapping the module's own functions,
  exclusively, so nested stages are not counted twice; parsing is unattributed.
"""
import asyncio
import json
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter

from encabulator_mcp.backends import configure
from encabulator_mcp.registry import catalogue
from encabulator_mcp.worker import execute


def timed(fn, runs):
    samples = []
    for _ in range(runs):
        start = perf_counter()
        fn()
        samples.append((perf_counter() - start) * 1000)
    return round(median(samples), 3)


def worker(name, args, runs):
    asyncio.run(execute(name, args))  # warm the server side once
    return timed(lambda: asyncio.run(execute(name, args)), runs)


def psd_items(n):
    return [{"id": f"q{k}", "epsilon": str(5 + k), "eta": "3", "gamma": str(k % 7)} for k in range(n)]


def lp_case(n):
    """Minimize the sum of x subject to x = 1 componentwise: optimal, value n."""
    return {"objective": ["1"] * n, "rhs": ["1"] * n,
            "constraints": {"rows": n, "columns": n, "entries": [[i, i, "1"] for i in range(n)]}}


def lp_stages(n, runs):
    from encabulator_mcp import limits, linear
    c = linear._checker()
    totals, stack = {}, []

    def wrap(owner, name, stage):
        """Exclusive time: a stage nested in another is charged to itself, not to both."""
        original = getattr(owner, name)

        def inner(*args, **kwargs):
            stack.append([perf_counter(), 0.0])
            try:
                return original(*args, **kwargs)
            finally:
                start, nested = stack.pop()
                elapsed = (perf_counter() - start) * 1000
                totals[stage] = totals.get(stage, 0.0) + elapsed - nested
                if stack:
                    stack[-1][1] += elapsed
        setattr(owner, name, inner)
        return lambda: setattr(owner, name, original)

    restore = [wrap(linear, "_highs", "proposal"), wrap(linear, "_certify_optimal", "exact_certification"),
               wrap(linear, "_farkas", "exact_certification"), wrap(linear, "_unbounded", "exact_certification"),
               wrap(c, "check", "independent_replay"), wrap(linear, "_proof_stage", "proof_admission"),
               wrap(limits, "fit_result", "delivery_sizing"), wrap(linear, "_envelope", "delivery_sizing")]
    case, rows = lp_case(n), []
    try:
        for _ in range(runs):
            totals.clear()
            start = perf_counter()
            out = linear.linear_program(case["objective"], case["constraints"], case["rhs"])
            totals["total"] = (perf_counter() - start) * 1000
            assert out["status"] == "optimal" and out["value"] == str(n)
            rows.append(dict(totals))
    finally:
        for undo in restore:
            undo()
    stages = {k: round(median(r.get(k, 0.0) for r in rows), 3) for k in rows[0]}
    stages["unattributed"] = round(stages["total"] - sum(v for k, v in stages.items() if k != "total"), 3)
    return {"n": n, "in_process": stages, "proof": out["proof"].get("established"),
            "worker_total": worker("linear_program", case, max(3, runs // 2))}


def main():
    configure()
    catalogue()
    versions = {"python": platform.python_version(), "platform": platform.platform()}
    from importlib.metadata import PackageNotFoundError, version
    for package in ("numpy", "scipy", "mcp", "pydantic"):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = None
    cold = timed(lambda: subprocess.run([sys.executable, "-IB", "-c",
                                         "from encabulator_mcp.backends import configure; "
                                         "from encabulator_mcp.registry import catalogue; configure(); catalogue()"],
                                        check=True), 5)
    start = timed(lambda: subprocess.run([sys.executable, "-I", "-c", "pass"], check=True), 9)
    scipy_start = timed(lambda: subprocess.run([sys.executable, "-I", "-c", "import scipy.optimize"], check=True), 5)
    from encabulator_mcp.analytic import psd_budget
    direct = timed(lambda: [psd_budget("5", "3", "2") for _ in range(1000)], 3) / 1000
    batch_args = {"items": psd_items(128)}
    native_args = {"queries": [{"operation": "psd-budget", "values": [i["epsilon"], i["eta"], i["gamma"]]}
                               for i in psd_items(128)]}
    single = worker("psd_budget", {"epsilon": "5", "eta": "3", "gamma": "2"}, 12)
    batch = worker("psd_budget_batch", batch_args, 7)
    native = worker("native_analytic_batch", native_args, 7)
    report = {
        "versions": versions,
        "service_cold": {"runs": 5, "ms": cold},
        "interpreter_start": {"runs": 9, "ms": start},
        "interpreter_with_scipy_optimize": {"runs": 5, "ms": scipy_start},
        "psd_budget": {"direct_call_ms": round(direct, 5), "worker_call_ms": single, "worker_runs": 12,
                       "batch_128_ms": batch, "batch_128_per_item_ms": round(batch / 128, 3),
                       "native_batch_128_ms": native, "native_batch_128_per_item_ms": round(native / 128, 3)},
        "linear_program": [lp_stages(n, 5) for n in (64, 178)],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
