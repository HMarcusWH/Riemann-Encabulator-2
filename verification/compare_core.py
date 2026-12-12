"""Measure two clean source checkouts with shared fixtures and alternating execution order."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import tempfile

import run_benchmarks as fixed
import run_p24_capacity as capacity

HERE = Path(__file__).resolve().parent
VERSION = "+1.85.1"
GRAM_COUNTS = {"integer-distinct": 256, "integer-equal": 256, "rational-distinct": 8, "rational-equal": 8}


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def identity(root):
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError(f"working tree must be clean: {root}")
    return git(root, "rev-parse", "HEAD")


def prepare(src, work):
    # Separate target directories prevent Cargo from reusing a build from a different checkout.
    work.mkdir()
    target = work / "target"
    subprocess.run(["cargo", VERSION, "build", "--release", "--lib", "--example", "math_benchmark",
                    "--offline", "--locked", "--target-dir", target], cwd=src, check=True)
    release = target / "release"
    suffix = ".exe" if os.name == "nt" else ""
    tools = {"fixed": release / "examples" / ("math_benchmark" + suffix)}
    for probe in ("p24_capacity", "compare_gram"):
        exe = work / (probe + suffix)
        subprocess.run(["rustc", VERSION, "--edition=2021", "-Dwarnings", "-O",
                        "--extern", f"riemann_encabulator={release / 'libriemann_encabulator.rlib'}",
                        "-L", f"dependency={release / 'deps'}", HERE / (probe + ".rs"), "-o", exe],
                       cwd=src, check=True)
        tools[probe] = exe
    return tools


def sample(tools, cases, request, exact):
    # Keep raw batch durations in execution order. Each ordinary case has three batches.
    batch = subprocess.check_output([tools["fixed"], "--measure"], text=True)
    samples = {name: [] for name in cases}
    for row in fixed.parse_rows(batch, cases, 3, 1000):
        samples[row["case"]].append(row["elapsed_ns"])
    p = subprocess.run([tools["p24_capacity"], "5"], input=request, capture_output=True, check=True)
    if p.stdout != exact:
        raise ValueError("P24 exact result, capacity decision or workspace changed")
    for case, values in capacity.parse_timings(p.stderr, 5).items():
        samples[case] = values["samples_ns"]
    gram = capacity.records(subprocess.check_output([tools["compare_gram"]]))
    if set(gram) != set(GRAM_COUNTS):
        raise ValueError("Gram case inventory changed")
    for case, (count, elapsed) in gram.items():
        if int(count) != GRAM_COUNTS[case]:
            raise ValueError("Gram batch length changed")
        samples[case] = [int(elapsed)]
    if any(v <= 0 for group in samples.values() for v in group):
        raise ValueError("insufficient clock precision")
    return samples


def summarize(rounds, counts):
    rows = {}
    for case, count in sorted(counts.items()):
        pairs = [(median(r["base"][case]) / count, median(r["candidate"][case]) / count)
                 for r in rounds]
        rows[case] = {
            "base_ns": median(x for x, _ in pairs),
            "candidate_ns": median(y for _, y in pairs),
            "paired_change_pct": round(100 * (median(y / x for x, y in pairs) - 1), 2),
            "candidate_faster_pairs": sum(y < x for x, y in pairs),
        }
    return rows


def compare(roots, directory, pairs):
    commits = {label: identity(root) for label, root in roots.items()}
    for path in ("examples/math_benchmark.rs", "tests/fixtures/benchmark.tsv"):
        if (roots["base"] / path).read_bytes() != (roots["candidate"] / path).read_bytes():
            raise ValueError(f"different workloads: {path}")
    cases = fixed.reference(roots["candidate"])
    request, expected = capacity.hilbert_32()
    tools = {k: prepare(src, directory / k) for k, src in roots.items()}
    exact = subprocess.check_output([tools["base"]["p24_capacity"], "1"], input=request,
                                    stderr=subprocess.PIPE)
    capacity.verify_exact(exact, expected)
    for setup in tools.values():
        sample(setup, cases, request, exact)
    rounds = []
    for i in range(pairs):
        order = ["base", "candidate"] if i % 2 == 0 else ["candidate", "base"]
        rounds.append({k: sample(tools[k], cases, request, exact) for k in order})
    if commits != {label: identity(root) for label, root in roots.items()}:
        raise ValueError("checkout changed during measurement")
    counts = {**dict.fromkeys(cases, 1000), **dict.fromkeys(capacity.OPERATIONS, 1), **GRAM_COUNTS}
    return {
        "commits": commits, "host": [platform.system(), platform.machine()],
        "trees": {label: git(root, "rev-parse", "HEAD^{tree}") for label, root in roots.items()},
        "rustc": subprocess.check_output(["rustc", VERSION, "-V"], text=True).strip(),
        "probe_sha256": {p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
                         for p in ("compare_gram.rs", "p24_capacity.rs", "compare_core.py",
                                   "run_benchmarks.py", "run_p24_capacity.py")},
        "first_in_pair": ["base" if i % 2 == 0 else "candidate" for i in range(pairs)],
        "calls_per_sample": counts, "summary": summarize(rounds, counts), "rounds_ns": rounds,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="new file outside the two checkouts")
    parser.add_argument("--pairs", type=int, default=16)
    args = parser.parse_args()
    if args.pairs < 2 or args.pairs % 2:
        parser.error("use an even number of pairs for balanced ordering")
    if args.out.exists():
        parser.error("choose a fresh output path")
    if any(args.out.resolve().is_relative_to(root.resolve()) for root in (args.base, args.candidate)):
        parser.error("store the report outside the source checkouts")
    with tempfile.TemporaryDirectory() as work:
        result = compare({"base": args.base.resolve(), "candidate": args.candidate.resolve()},
                         Path(work), args.pairs)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, separators=(",", ":"), sort_keys=True)
        f.write("\n")
    print(json.dumps(result["summary"], indent=2))
