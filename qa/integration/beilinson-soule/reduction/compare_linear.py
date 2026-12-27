"""Pair two encabulator-linear builds on identical BS inputs and replay their certificates.

From the RE2 root, supply baseline and candidate binary paths, optionally
--r13 DIR for the directory written by export_split.py with --tag r13.
The JSON output includes elapsed times and, on POSIX, child CPU times.
No time threshold is asserted.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time

try:
    import resource
except ImportError:
    resource = None

HERE = Path(__file__).resolve().parent
BS = HERE.parent
CHECKER = HERE.parents[3] / "verification" / "check_linear.py"


def cases(r13):
    for name in ("local-c6", "split-r12", "literal-r12"):
        yield name, "reduce", HERE / f"{name}-S.json", HERE / f"{name}-T.json"
    for name in ("odd-sums", "rank-six"):
        yield name, "gap", BS / name / "J.json", BS / name / "S.json"
    yield "elliptic-d5", "gap", BS / "elliptic-d5-J.json", BS / "elliptic-d5-S.json"
    if r13:
        pinned = json.loads((HERE / "manifest.json").read_bytes())["regenerated"]["split-r13"]
        operands = [r13 / f"split-r13-{key}.json" for key in ("S", "T")]
        for key, path in zip(("S", "T"), operands):
            if hashlib.sha256(path.read_bytes().rstrip(b"\n")).hexdigest() != pinned[key]["sha256"]:
                raise ValueError(f"{path} differs from the pinned input")
        yield "split-r13", "reduce", *operands


def child_ms():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return 1000 * (usage.ru_utime + usage.ru_stime)


def compare(name, kind, a, b, programs, repeats, directory):
    samples = [[], []]
    cpu = [[], []]
    expected = None
    target = directory / "cert.json"
    for pair in range(repeats):
        for index in ((0, 1) if pair % 2 == 0 else (1, 0)):
            target.unlink(missing_ok=True)
            command = [programs[index], kind, a, b, "--out", target]
            if resource:
                before_cpu = child_ms()
            start = time.perf_counter_ns()
            result = subprocess.run(command, check=True, stdout=subprocess.PIPE)
            samples[index].append((time.perf_counter_ns() - start) / 1e6)
            if resource:
                cpu[index].append(round(child_ms() - before_cpu, 6))
            summary = json.loads(result.stdout)
            summary.pop("seconds")
            if summary["checked"] is not True:
                raise ValueError(f"{name} did not pass native replay")
            current = summary, target.read_bytes()
            if expected is not None and current != expected:
                raise ValueError(f"{name} changed the summary, work or certificate")
            expected = current
    replay = json.loads(subprocess.check_output([sys.executable, "-IB", CHECKER, target, a, b]))
    for key in ("checked", "kind", "certificate_sha256", "replay"):
        if replay[key] != summary[key]:
            raise ValueError(f"{name} independent replay disagreed on {key}")
    before, after = map(statistics.median, samples)
    return dict(case=name, baseline_ms=samples[0], candidate_ms=samples[1],
                median_ratio=before / after, baseline_cpu_ms=cpu[0], candidate_cpu_ms=cpu[1],
                summary=summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--repeat", type=int, default=6)
    parser.add_argument("--r13", type=Path)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be positive")
    programs = args.baseline.resolve(), args.candidate.resolve()
    with tempfile.TemporaryDirectory() as work:
        results = [compare(*case, programs, args.repeat, Path(work)) for case in cases(args.r13)]
    print(json.dumps(dict(system=platform.platform(), python=platform.python_version(),
                          binary_sha256=[hashlib.sha256(p.read_bytes()).hexdigest() for p in programs],
                          results=results), indent=2))


if __name__ == "__main__":
    main()
