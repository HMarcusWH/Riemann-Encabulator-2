"""Time checked Rust library calls offline. Run from a clone with locked dependencies cached.

    python -B verification/run_native_api_benchmarks.py --trials 5 --json target/native.json
    python -B verification/run_native_api_benchmarks.py --baseline ../older --pairs 16

The optional paired replay builds only the arbitrary-precision library in the other checkout.
API trials use fresh processes. Timers exclude input preparation, compilation and process startup.
The nine Möbius timers cover filling caller buffers. Each filter timer covers native proof
verification only. Ratio fit and recursive forecasting have separate clocks. The two searches
on all 729 prefixes alternate which runs first. No elapsed time determines acceptance.
"""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory

from replay_mathematical_companions import RATIO_BANK, ratio_source


ROOT = Path(__file__).resolve().parents[1]
FILTER = ROOT / "qa/integration/filter/regenerate.py"
LIBRARIES = {
    "profiles/arbitrary-precision": "riemann_encabulator_arbitrary_precision",
    "profiles/finite-combinatorics": "riemann_encabulator_finite_combinatorics",
    "companions/theorems": "riemann_encabulator_theorems",
    "companions/proof-verifier": "encabulator_proof_verifier",
}
HEIGHTS = [1 << power for power in range(4, 13)]
API_CALLS = {f"{op}-{h}": 1 for h in HEIGHTS for op in ("mobius", "filter-policy")}
API_CALLS.update({"ratio-fit": 107, "ratio-next": 5136, "direct": 729, "screened": 729})
REDUCTION_CALLS = {f"reduction-sparse-{n}": 512 // n for n in (1, 16, 128, 512)}
REDUCTION_CALLS["reduction-dense-16"] = 1


def output(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def digest_files(root, files):
    digest = sha256()
    for path in sorted(files):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def identity(root, libraries):
    folders = list(libraries)
    if "profiles/finite-combinatorics" in libraries:
        folders.append(".")  # path dependency on the finite core
    files = [root / folder / file for folder in folders for file in ("Cargo.lock", "Cargo.toml")]
    tracked = [path.relative_to(root) for path in files]
    for folder in folders:
        tracked.append(Path(folder) / "src")
        files.extend((root / folder / "src").rglob("*.rs"))
    return {
        "head": output("git", "-C", root, "rev-parse", "HEAD"),
        "modified": bool(output("git", "-C", root, "status", "--porcelain", "--", *tracked)),
        "libraries_sha256": digest_files(root, files),
    }


def build(root, libraries, target, probe, exe, env):
    # Cargo reports the actual dependency directories on both supported toolchains.
    deps = set()
    flags = []
    for folder in libraries:
        lib = LIBRARIES[folder]
        records = output("cargo", "build", "--release", "--lib", "--locked", "--offline",
                         "--message-format=json-render-diagnostics", "--target-dir", target,
                         "--manifest-path", root / folder / "Cargo.toml")
        artifacts = {}
        for record in map(json.loads, records.splitlines()):
            for name in record.get("filenames", []):
                if name.endswith(".rlib"):
                    deps.add(Path(name).parent)
                    artifacts[record["target"]["name"]] = name
        flags.extend(["--extern", f"{lib}={artifacts[lib]}"])
    for directory in sorted(deps):
        flags.extend(["-L", f"dependency={directory}"])
    subprocess.run(["rustc", "--edition=2021", "-O", "-Dwarnings", *flags,
                    ROOT / "verification" / probe, "-o", exe], cwd=ROOT, env=env, check=True)


def fixtures(path):
    output(sys.executable, "-B", FILTER, "--out", path)
    cells = json.loads((path / "source.json").read_bytes())
    (path / "cells.txt").write_text(" ".join(map(str, cells)), encoding="ascii")
    (path / "ratio.rs").write_bytes(ratio_source(RATIO_BANK))

    def write(name, obj):
        (path / name).write_bytes((json.dumps(obj, sort_keys=True, indent=2) + "\n").encode("ascii"))

    for height in HEIGHTS:
        goal = json.loads((path / f"{height}.goal.json").read_bytes())
        write(f"{height}.changed.json", dict(goal, value="0"))
        for index in (0, 1):
            proof = json.loads((path / f"{height}.proof.json").read_bytes())
            proof["steps"][1]["witness"]["lower"][index]["box"] = []
            write(f"{height}.bad{index}.json", proof)


def parse(text, calls):
    result = {}
    for line in text.splitlines():
        key, count, elapsed = line.split("\t")
        if key in result or calls.get(key) != int(count) or int(elapsed) <= 0:
            raise ValueError(f"invalid or duplicate sample {key}")
        result[key] = int(elapsed)
    if result.keys() != calls.keys():
        raise ValueError("incomplete sample")
    return result


def compare(tmp, baseline, target, pairs):
    libraries = ["profiles/arbitrary-precision"]
    paths = {"base": (baseline, tmp / "base-target"), "candidate": (ROOT, target)}
    labels = list(paths)
    inputs = {k: identity(root, libraries) for k, (root, _) in paths.items()}
    for key, (root, build_dir) in paths.items():
        build(root, libraries, build_dir, "benchmark_reduction.rs", tmp / key, os.environ)
        parse(output(tmp / key), REDUCTION_CALLS)
    times = {key: {op: [] for op in REDUCTION_CALLS} for key in labels}
    for i in range(pairs):
        for key in (labels if i % 2 == 0 else labels[::-1]):
            for op, elapsed in parse(output(tmp / key), REDUCTION_CALLS).items():
                times[key][op].append(elapsed)
    if inputs != {k: identity(root, libraries) for k, (root, _) in paths.items()}:
        raise ValueError("reduction source changed during measurement")
    return {"inputs": inputs, "pairs": pairs, "order": "base first on odd pairs", "batch_ns": times,
            "calls_per_batch": REDUCTION_CALLS,
            "paired_speedup": {op: median(x / y for x, y in zip(times["base"][op], times["candidate"][op]))
                               for op in REDUCTION_CALLS}}


def measure(args, tmp):
    target = args.target_dir.resolve()
    inputs = identity(ROOT, LIBRARIES)
    fixtures(tmp / "fixtures")
    exe = tmp / "native"
    env = dict(os.environ, RATIO_SOURCE=str(tmp / "fixtures/ratio.rs"))
    build(ROOT, LIBRARIES, target, "native_api_benchmark.rs", exe, env)
    parse(output(exe, tmp / "fixtures", "normal"), API_CALLS)
    rows = []
    for i in range(args.trials):
        rows.append(parse(output(exe, tmp / "fixtures", "reverse" if i % 2 else "normal"), API_CALLS))
    if identity(ROOT, LIBRARIES) != inputs:
        raise ValueError("library source changed during measurement")
    result = {
        "inputs": inputs, "rustc": output("rustc", "-vV"), "cargo": output("cargo", "-V"),
        "host": [platform.system(), platform.machine()], "trials": args.trials,
        "probes_sha256": {file: sha256((ROOT / "verification" / file).read_bytes()).hexdigest()
                          for file in ("native_api_benchmark.rs", "benchmark_reduction.rs", Path(__file__).name)},
        "fixtures_sha256": digest_files(tmp / "fixtures", (tmp / "fixtures").iterdir()),
        "calls_per_trial": API_CALLS, "elapsed_ns": rows, "screen_order": "direct first on odd trials",
        "median_ns_per_call": {k: median(row[k] for row in rows) / n for k, n in API_CALLS.items()},
        "screened_routes": {"stored": 35, "bounded": 2, "fallback": 406, "none": 286},
        "filter_controls": {"verified": 9, "default_refusals": 9, "changed_goals": 9, "corruptions": 18},
    }
    if args.baseline:
        result["reduction"] = compare(tmp, args.baseline.resolve(), target, args.pairs)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--baseline", type=Path, help="also pair sparse and dense replay with this checkout")
    parser.add_argument("--pairs", type=int, default=16)
    parser.add_argument("--target-dir", type=Path, default=Path(os.environ.get("CARGO_TARGET_DIR", ROOT / "target")))
    parser.add_argument("--json", type=Path, help="new report file, defaults to stdout")
    args = parser.parse_args()
    if args.trials < 1 or args.pairs < 2 or args.pairs % 2:
        parser.error("use positive trials and a positive even pair count")
    with TemporaryDirectory() as work:
        result = measure(args, Path(work))
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        with args.json.open("x", encoding="utf-8") as file:
            file.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
