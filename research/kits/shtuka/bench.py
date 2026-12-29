"""Measure checked native proposals and independent replay on finite page goals.

Run on Linux from the repository root with a release encabulator-solver:
    python3 -IBS research/kits/shtuka/bench.py --solver "$SOLVER" --out research/kits/shtuka/benchmarks.json

One all-page rank goal and one lift goal per page answer different questions.
Only dimensions and outgoing ranks through first stability are shared. The
lift receipts additionally provide representatives and transition maps.
"""
import argparse
import fcntl
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns, sleep

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "verification"))
import check_solver as S

RANK = "filtered_page_ranks"
LIFTS = "filtered_lifts"
LIMITS = dict(construct_work=10_000_000, replay_work=10_000_000,
              max_bits=65536, max_attempts=1)


def canonical(obj):
    return S.raw(obj) + b"\n"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def examples():
    # The prescribed d-ranks run through the first stable page inclusive.
    # All matrices below are source columns in a two-term cochain complex.
    yield "sparse", [-2, -1, 0, 1, 2, 0, 1, 1, 3, 4], [
        [v if i == j else 0 for j in range(5)]
        for i, v in enumerate([1, 0, 1, -1, 1])
    ], [0, 1, 3, 0]
    yield "dense", [-2, -1, 0, 1, 2, 2, 3, 4, 5, 6], [
        [Fraction(1, i + j + 1) for j in range(5)] for i in range(5)
    ], [1, 0, 1, 0, 1, 0, 1, 0, 1, 0]
    yield "tied", [0] * 8, [
        [1, 1, 0, 0], [1, 0, 1, 0], [1, 0, 0, 1], [1, 1, 0, 0]
    ], [3, 0]
    yield "zero", [-3, -1, 0, 0, 1, 1, 2, 3], [[0] * 4 for _ in range(4)], [0]
    yield "delayed", [0, 1, 1, 3], [[1, 0], [1, 1]], [1, 0, 0, 1, 0]


def questions(filtration, block, ranks):
    n, m = len(filtration), len(block)
    d = [["0"] * m + list(map(str, col)) for col in block]
    d.extend([["0"] * n for _ in range(n - m)])
    common = dict(format="encabulator/solver-goal-v1", ring="Q", filtration=filtration,
                  complex=dict(grading="cochain", degrees=[0] * m + [1] * (n - m), d=d))

    def request(method, kind, expected, **extra):
        goal = dict(common, kind=kind, method=method, **extra)
        objective = dict(scope=S.provider(goal)["scope"], conclusion=dict(expected, type=method),
                         allowed_assumptions=[])
        return dict(goal=goal, objective=objective, mode="auto", limits=LIMITS)

    pages, lifts = [], []
    dimension = n
    for r, rank in enumerate(ranks):
        pages.append([r, dimension, rank])
        claim = dict(page=r, dimension=dimension, d_rank=rank, next_dimension=dimension - 2*rank)
        lifts.append(request(LIFTS, "spectral.page", claim, page=r))
        dimension -= 2*rank
    summary = dict(pages=pages, stable_from=len(ranks)-1, stable_dimension=dimension)
    return {RANK: [request(RANK, "spectral.page_ranks", summary)], LIFTS: lifts}


def checked(request, reply):
    require(reply["status"] == "checked" and reply["objective_met"] is True,
            f"native refusal: {reply.get('reason')}")
    require(canonical(reply["conclusion"]) == canonical(request["objective"]["conclusion"]),
            "native page schedule disagrees with prescribed fixture")
    require(reply["goal_sha256"] == S.digest(request["goal"]), "unbound goal")
    return reply["evidence"]


def run_cli(solver, path):
    return subprocess.check_output([solver, "solve", "--request", path], timeout=30)


def minimum_work(solver, path, request, field):
    """Threshold measurement outside timing, holding the other limit fixed."""
    lo, hi = 0, LIMITS[field]
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        limits = dict(LIMITS, **{field: mid})
        path.write_bytes(canonical(dict(request, limits=limits)))
        reply = json.loads(run_cli(solver, path))
        if reply["status"] == "open":
            require(reply["reason"] == "budget", "inconclusive budget trial")
            lo = mid
        else:
            checked(request, reply)
            hi = mid
    return hi


def high_water(pid):
    # After exec, Linux tracks VmHWM for the actual executable. wait4's
    # ru_maxrss on a very small child can include the Python launcher's RSS.
    for line in Path(f"/proc/{pid}/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1])
    return 0


def cli_peak(solver, path):
    """Sample VmHWM independently of timings, even for sub-ms solves.

    A prefilled pipe holds the child at output until the sample. This avoids
    measuring the Python launcher or missing a short-lived native process.
    """
    rd, wr = os.pipe()
    with os.fdopen(rd, "rb") as reader, os.fdopen(wr, "wb", buffering=0) as writer:
        capacity = fcntl.fcntl(writer, fcntl.F_GETPIPE_SZ)
        padding = bytes(capacity)
        require(writer.write(padding) == capacity, "short pipe prefill")
        with subprocess.Popen([solver, "solve", "--request", path], stdout=writer) as p:
            writer.close()
            # This measurement is independent of the wall-clock samples.
            sleep(0.025)
            peak = high_water(p.pid)
            require(reader.read(capacity) == padding, "bad output prefix")
            reply = json.load(reader)
            require(p.wait(timeout=30) == 0, "RSS trial failed")
        checked(json.loads(path.read_bytes()), reply)
    return peak


def replay(batch):
    units = 0
    for request, ev in batch:
        conclusion, cost = S.check(request["goal"], ev)
        require(canonical(conclusion) == canonical(request["objective"]["conclusion"]),
                "independent replay disagrees")
        units += cost
    return units


def matrix_counts(batch):
    """Observe the Python reviewer's exact ordered matrices outside timing.

    Count each Gauss-Jordan reduction for lifts, and each readout of an
    incremental rank for flags. No modification to the reviewer's functions.
    """
    prefixes, seen = defaultdict(list), set()
    count = 0

    def trace(frame, event, unused):
        nonlocal count
        if event != "call":
            return
        name = frame.f_code.co_name
        if name == "reduced" and frame.f_code.co_filename.endswith("check_solver_homological.py"):
            cols = frame.f_locals["A"]
            key = (len(cols[0]) if cols else None, tuple(map(tuple, cols)))
        elif name in ("add", "rank") and frame.f_code.co_filename.endswith("check_solver_shtuka.py"):
            span = frame.f_locals["self"]
            if name == "add":
                prefixes[span].append(tuple(frame.f_locals["col"]))
                return
            key = (span.height, tuple(prefixes[span]))
        else:
            return
        count += 1
        seen.add(key)

    previous = sys.getprofile()
    try:
        sys.setprofile(trace)
        replay(batch)
    finally:
        sys.setprofile(previous)
    require(count > 0, "matrix observer did not see the reviewer")
    return dict(matrix_queries=count, distinct_matrices=len(seen))


def worker(path, repeats):
    batch = json.loads(path.read_bytes())
    units = replay(batch)
    samples = []
    for _ in range(repeats):
        start = perf_counter_ns()
        cost = replay(batch)
        samples.append(perf_counter_ns() - start)
        require(cost == units, "inconsistent replay units")
    result = dict(replay_median_us=round(median(samples)/1000, 1),
                  replay_peak_rss_kib=high_water("self"), replay_units=units)
    result.update(matrix_counts(batch))
    print(json.dumps(result))


def benchmark(solver, requests, tmp, repeats):
    paths, batch = [], []
    for i, request in enumerate(requests):
        path = tmp / f"request{i}.json"
        path.write_bytes(canonical(request))
        paths.append(path)
        batch.append((request, checked(request, json.loads(run_cli(solver, path)))))
    samples = []
    for _ in range(repeats):
        start = perf_counter_ns()
        replies = [run_cli(solver, path) for path in paths]
        samples.append(perf_counter_ns() - start)
        for (request, ev), raw in zip(batch, replies, strict=True):
            require(canonical(checked(request, json.loads(raw))) == canonical(ev),
                    "solver produced inconsistent evidence")

    peak = max(cli_peak(solver, path) for path in paths)
    require(peak > 0, "no native RSS sample")
    proof = tmp / "batch.json"
    proof.write_bytes(canonical(batch))
    independent = json.loads(subprocess.check_output(
        [sys.executable, "-IBS", __file__, "--worker", proof, "--repeats", str(repeats)],
        timeout=120))
    work = {field: sum(minimum_work(solver, tmp / "limit.json", request, field)
                       for request in requests) for field in ("construct_work", "replay_work")}
    return dict(requests=len(batch), checked_solve_median_us=round(median(samples)/1000, 1),
                solve_peak_rss_kib=peak, evidence_bytes=sum(len(canonical(ev)) for _, ev in batch),
                **work, **independent)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solver", default=os.environ.get("SOLVER"), type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(sys.platform.startswith("linux") and Path("/proc/self/status").is_file(),
            "Linux procfs is required for peak RSS")
    require(3 <= args.repeats <= 101, "use 3 to 101 samples")
    if args.worker:
        worker(args.worker, args.repeats)
        return
    if not args.solver:
        parser.error("set SOLVER or provide --solver")
    solver = args.solver.resolve(strict=True)
    metadata = dict(
        mode="auto", repeats=args.repeats, python=platform.python_version(), system=platform.system(),
        architecture=platform.machine(), solver_sha256=sha256(solver.read_bytes()).hexdigest(),
        timing="Median wall microseconds after one warm-up per route. Checked solve includes CLI "
               "startup, construction, native replay and JSON output. Independent Python replay "
               "uses check_solver.check on decoded inputs in a warmed, isolated process.",
        memory="KiB. Largest Linux VmHWM sampled 25 ms after launching each solve with output "
               "held in a separate untimed run. Replay uses worker VmHWM through timed "
               "checks including interpreter and batch. Neither metric sums process peaks.",
        work="Sum of minimum successful native per-request construction and replay limits by "
             "binary search with the other limit fixed. Independent replay_units are checker "
             "charges. Unit scales differ by method.",
        matrices="Untimed Python trace counts Span.rank prefix queries for ranks and reduced "
                 "calls for lifts. Distinct ordered rational matrices include shape, except "
                 "empty lift inputs whose unavailable row count is recorded as null.",
        bytes="Sum of canonical UTF-8 evidence envelopes including one newline per envelope.",
        scope="One rank schedule versus individual lift requests from page 0 through first "
              "stability inclusive. Shared objectives are page dimensions and outgoing ranks. "
              "Lifts also supply representatives and maps. No automatic route change.",
        limits=LIMITS)
    cases = {}
    with tempfile.TemporaryDirectory() as directory:
        for name, filtration, block, ranks in examples():
            groups = questions(filtration, block, ranks)
            case = dict(generators=len(filtration), differential_nonzeros=sum(bool(x) for col in block for x in col),
                        page_ranks=ranks, goal_sha256=S.digest(groups[RANK][0]["goal"]))
            for method, requests in groups.items():
                case[method] = benchmark(solver, requests, Path(directory), args.repeats)
            cases[name] = case
    output = json.dumps(dict(measurement=metadata, cases=cases), indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)


if __name__ == "__main__":
    main()
