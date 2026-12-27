"""Run and record the fixed host mathematical benchmark; no release admission."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import time

from benchmark_reference import run as reference

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def command(*args):
    p = subprocess.run(args, cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8")
    return p.stdout.strip()


def parse_rows(stdout, expected, batches, iterations):
    rows = {}
    for line in stdout.splitlines():
        fields = line.split("\t")
        require(len(fields) == 11 and fields[0] == "BENCHMARK", "unexpected benchmark output")
        _, case, dims, batch, count, accepted, rejected, setup, elapsed, workspace, result = fields
        require(case in expected and (dims, result) == expected[case], "reference mismatch: " + case)
        numbers = [batch, count, accepted, rejected, setup, elapsed, workspace]
        require(all(s.isascii() and s.isdecimal() for s in numbers), "non-integer counter")
        batch, count, accepted, rejected, setup, elapsed, workspace = map(int, numbers)
        require(0 <= batch < batches and count == iterations, "batch shape")
        want_rejected = count if case == "rational_reject" else 0
        require(rejected == want_rejected and accepted + rejected == count, "result counts")
        key = (case, batch)
        require(key not in rows, "duplicate benchmark batch")
        rows[key] = {"case": case, "dimensions": dims, "batch": batch,
                     "iterations": count, "accepted": accepted, "rejected": rejected,
                     "setup_ns": setup, "elapsed_ns": elapsed, "caller_workspace_bytes": workspace,
                     "exact_expected_result": result}
    require(set(rows) == {(case, i) for case in expected for i in range(batches)}, "missing benchmark batches")
    for case in expected:
        require(len({(rows[case, i]["setup_ns"], rows[case, i]["caller_workspace_bytes"])
                     for i in range(batches)}) == 1, "inconsistent workload metadata")
    return [rows[k] for k in sorted(rows)]


def capacity_report(rustc, trials):
    from run_p24_capacity import measure
    report = measure(None, "release", trials)
    require(report["rustc"] == rustc, "P24 used a different Rust compiler")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="one checked invocation per case")
    parser.add_argument("--p24-trials", type=int, choices=range(3, 32, 2), metavar="N",
                        help="include 3 to 31 ordered P24 trials per operation (odd counts only)")
    args = parser.parse_args()
    if args.smoke and args.p24_trials:
        parser.error("P24 measurements require the measured benchmark mode")
    require(command("git", "status", "--porcelain=v1", "--untracked-files=all") == "", "dirty benchmark checkout")
    commit = command("git", "rev-parse", "HEAD")
    tree = command("git", "rev-parse", "HEAD^{tree}")
    require(os.getenv("GITHUB_SHA", commit) == commit, "candidate differs from benchmark checkout")
    cases = reference(ROOT)
    batches, iterations = (1, 1) if args.smoke else (3, 1000)
    # Separate host build time from the measured per-workload batches.
    start = time.monotonic_ns()
    command("cargo", "build", "--offline", "--locked", "--release", "--example", "math_benchmark")
    build_ns = time.monotonic_ns() - start
    # Cargo locates the binary; this also works with an external CARGO_TARGET_DIR.
    meta = json.loads(command("cargo", "metadata", "--offline", "--locked", "--no-deps", "--format-version", "1"))
    binary = Path(meta["target_directory"]) / "release/examples" / ("math_benchmark.exe" if os.name == "nt" else "math_benchmark")
    mode = "--smoke" if args.smoke else "--measure"
    stdout = command(str(binary), mode)
    rows = parse_rows(stdout, cases, batches, iterations)
    # Snapshot actual identities, never infer hardware from the target triple.
    report = {"schema_version": 1, "commit": commit, "tree": tree,
              "rustc": command("rustc", "-vV"), "cargo": command("cargo", "-V"),
              "profile": "release", "host": dict(platform.uname()._asdict()),
              "logical_cpu_count": os.cpu_count(), "run_id": os.getenv("GITHUB_RUN_ID"),
              "run_attempt": os.getenv("GITHUB_RUN_ATTEMPT"),
              "mode": mode, "build_ns": build_ns, "batches": batches,
              "iterations_per_batch": iterations, "rows": rows,
              "authority": "Observed host timings of fixed ordinary mathematical examples; includes result-check overhead. No comparative or release claim."}
    if args.p24_trials:
        report["p24"] = capacity_report(report["rustc"], args.p24_trials)
    require(command("git", "rev-parse", "HEAD") == commit and
            command("git", "status", "--porcelain=v1", "--untracked-files=all") == "", "checkout changed during measurement")
    out = ROOT / "target/benchmarks"
    require(out.resolve().is_relative_to(ROOT) and not out.is_symlink(), "unsafe output directory")
    out.mkdir(parents=True, exist_ok=True)
    target = out / "math.json"
    require(not target.is_symlink(), "unsafe report path")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=out, delete=False) as f:
        json.dump(report, f, indent=2, sort_keys=True, ensure_ascii=True)
        f.write("\n")
        tmp = Path(f.name)
    require(json.loads(tmp.read_bytes()) == report, "serialized benchmark report drift")
    tmp.replace(target)
    print(stdout)
    print(f"BENCHMARK_REPORT: {len(rows)} checked batches; {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
