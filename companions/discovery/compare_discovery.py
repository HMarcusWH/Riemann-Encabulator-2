"""Measure checked discovery options on fixed public sentinel cases.

Run with --out report.json and optionally --native-helper PATH to include
native coordinate solves. Wall times include child process startup and work.
Python CPU and operation counts exclude the helper's internal calculations.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import tempfile
from time import perf_counter_ns

from campaign_archive import admission
from campaign_cases import BITS, CAPS, digest, generate, groups, require, wire
import discover
from synthetic_width_benchmark import local_cli


def sample(path, problem, expected, route, integer, helper):
    options = ["--integer-dots"] if integer else []
    if helper:
        options.extend(["--native-helper", helper])
    report = local_cli(discover.main, path, "--route", route, "--max-work", CAPS[-1],
                       "--max-bits", BITS, *options)
    require(report["status"] == "candidate", "unexpected construction stop")
    native = [row for row in report["trace"] if row["step"] == "native_coordinate_solve"]
    require(len(native) == int(bool(helper)) and all(row["status"] == "constructed" for row in native),
            f"native coordinate solve did not complete: {native}")
    proof = report["evidence"]
    aux = report.get("route_evidence")
    require((aux is not None) == (route == "quotient"), "route changed")
    if aux:
        require(aux["problem"] == discover.quotient_goal(problem), "wrong quotient subgoal")
    before = perf_counter_ns()
    checked = admission(problem, expected, route, proof, aux["evidence"] if aux else None)
    replay_ns = perf_counter_ns() - before
    metrics = report["metrics"]
    result = {key: metrics[key] for key in ("operations", "peak_bits", "peak_numerator_bits",
                                           "peak_denominator_bits", "evidence_bytes")}
    require(0 < result["operations"] <= CAPS[-1] and result["peak_bits"] <= BITS, "budget exceeded")
    result.update(evidence_sha256=digest([proof, aux]), replay=checked)
    timing = dict(wall_ns=metrics["wall_ns"], python_cpu_ns=metrics["cpu_ns"], replay_ns=replay_ns,
                  native_wall_ns=native[0]["wall_ns"] if helper else 0)
    return result, timing


def compare(helper, trials):
    variants = [(route, integer, native)
                for route in ("direct", "quotient")
                for native in ([None, helper] if route == "quotient" and helper else [None])
                for integer in (False, True)]
    lanes = {route + ("-native" if native else "") + ("-integer" if integer else ""):
             (route, integer, native) for route, integer, native in variants}
    totals = {lane: [0] * trials for lane in lanes}
    cases = []
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "goal.json"
        for index, key in enumerate(groups("sentinel")):
            problem, expected = generate(key)
            path.write_bytes(wire(problem))
            results = {}
            samples = {lane: [] for lane in lanes}
            for repeat in range(trials):
                # Rotate lane order within each pair of goal and repetition.
                offset = (index + repeat) % len(lanes)
                order = list(lanes)
                for lane in order[offset:] + order[:offset]:
                    route, integer, native = lanes[lane]
                    result, timing = sample(path, problem, expected, route, integer, native)
                    require(results.setdefault(route, result) == result,
                            f"work, peaks, replay or evidence drift for {key} {lane}")
                    samples[lane].append(timing)
                    totals[lane][repeat] += timing["wall_ns"]
            cases.append(dict(key=key, goal_sha256=digest(problem), expected=expected,
                              checked_by_route=results, samples=samples))
    summary = {lane: dict(wall_ns=times, median_wall_ns=median(times)) for lane, times in totals.items()}
    files = ("compare_discovery.py", "campaign_cases.py", "campaign_archive.py", "discover.py", "verify.py",
             "synthetic_width_benchmark.py", "strategy/common.py")
    source = {name: sha256((Path(__file__).parent / name).read_bytes()).hexdigest() for name in files}
    return dict(format="discovery-sentinel-comparison-v1", source=source,
                native_sha256=sha256(helper.read_bytes()).hexdigest() if helper else None,
                python=platform.python_version(), host=platform.platform(), max_work=CAPS[-1], max_bits=BITS,
                trials=trials, cases=cases, summary=summary,
                timing="Per-lane construction totals across all cases, excluding independent replay. "
                       "Wall time includes native startup and execution. Python CPU and work exclude native internals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=5, choices=range(1, 32, 2), metavar="N")
    parser.add_argument("--native-helper", type=Path)
    args = parser.parse_args()
    helper = args.native_helper.resolve(strict=True) if args.native_helper else None
    report = compare(helper, args.trials)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(report["summary"], sort_keys=True))
