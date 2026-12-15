"""Pair six optional Rust profiles on two clean local checkouts.

Pre-fetch the locked dependencies of profiles/arbitrary-precision in each checkout.
The benchmark runs offline. Candidate-only layouts are reported separately against
the ordinary implementation in the same candidate process, in fixed order.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from compare_core import HERE, VERSION, git, identity, summarize

PROFILES = ("arbitrary-precision", "exact-complex", "finite-combinatorics",
            "integer-lattice", "multivariate", "validated-real")
SPHERES = ("1x128", "2x64", "6x16", "15x8")
COMMON = {
    **{f"sphere-{s}-full": 8 for s in SPHERES},
    **{f"residue-{m}-stride-{k}": 10
       for m in (17, 1_000_000_007, 2**64 - 1) for k in (1, 16)},
    **{f"complex-{mode}": 4 for mode in ("diagonal", "real", "complex")},
    "interval-identity": 3, "interval-dense": 1,
    **{f"lattice-{k}-per-row": 5 for k in (1, 2, 4, 8, 16, 24, 32, 48, 64)},
    "product-insert": 2, "transpose-4x4": 8,
    **{f"fraction-{bits}": 64 for bits in (128, 1024, 4096)},
}
ALTERNATIVES = {
    **{f"sphere-{s}-packed": f"sphere-{s}-full" for s in SPHERES},
    "product-scratch": "product-insert",
}
EXTRA = {name: COMMON[control] for name, control in ALTERNATIVES.items()}


def prepare(src, work, label, include_extra):
    target = work / (label + "-target")
    release = target / "release"
    exe = work / (label + (".exe" if os.name == "nt" else ""))
    args = ["rustc", VERSION, "--edition=2021", "-Dwarnings", "-O",
            "-L", f"dependency={release / 'deps'}"]
    if include_extra:
        args.extend(["--cfg", "candidate"])
    for profile in PROFILES:
        manifest = src / "profiles" / profile / "Cargo.toml"
        subprocess.run(["cargo", VERSION, "build", "--release", "--lib", "--locked",
                        "--offline", "--manifest-path", manifest, "--target-dir", target],
                       check=True, cwd=src)
        name = "riemann_encabulator_" + profile.replace("-", "_")
        args.extend(["--extern", f"{name}={release / ('lib' + name + '.rlib')}"])
    subprocess.run([*args, HERE / "compare_optional_profiles.rs", "-o", exe],
                   check=True, cwd=src)
    return exe


def sample(exe, expected):
    data = {}
    for row in subprocess.check_output([exe], text=True).splitlines():
        name, count, elapsed = row.split("\t")
        if name in data or int(count) != expected.get(name) or int(elapsed) <= 0:
            raise ValueError(f"invalid benchmark record: {row}")
        data[name] = [int(elapsed)]
    if data.keys() != expected.keys():
        raise ValueError(f"missing cases: {expected.keys() - data.keys()}")
    return data


def compare(roots, directory, pairs, common_only=False):
    commits = {label: identity(src) for label, src in roots.items()}
    extra = {} if common_only else EXTRA
    alternatives = {} if common_only else ALTERNATIVES
    counts = {"base": COMMON, "candidate": {**COMMON, **extra}}
    exes = {label: prepare(src, directory, label, label == "candidate" and not common_only)
            for label, src in roots.items()}
    for label, exe in exes.items():
        sample(exe, counts[label])
    rounds = []
    for i in range(pairs):
        order = ["base", "candidate"] if i % 2 == 0 else ["candidate", "base"]
        rounds.append({k: sample(exes[k], counts[k]) for k in order})
    if commits != {label: identity(src) for label, src in roots.items()}:
        raise ValueError("checkout changed during measurement")
    within_candidate = [
        {"base": {alt: r["candidate"][control] for alt, control in alternatives.items()},
         "candidate": r["candidate"]} for r in rounds
    ]
    return {
        "commits": commits, "host": [platform.system(), platform.machine()],
        "trees": {label: git(root, "rev-parse", "HEAD^{tree}") for label, root in roots.items()},
        "rustc": subprocess.check_output(["rustc", VERSION, "-V"], text=True).strip(),
        "probe_sha256": {p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
                         for p in ("compare_optional_profiles.rs",
                                   "compare_optional_profiles.py", "compare_core.py")},
        "first_in_pair": [next(iter(r)) for r in rounds],
        "calls_per_sample": counts["candidate"],
        "summary": summarize(rounds, COMMON),
        "candidate_only_controls": alternatives,
        "candidate_only_summary": summarize(within_candidate, extra),
        "rounds_ns": rounds,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="new file outside the two checkouts")
    parser.add_argument("--pairs", type=int, default=16)
    parser.add_argument("--common-only", action="store_true",
                        help="use identical probe flags and omit the five layout controls on both sides")
    args = parser.parse_args()
    if args.pairs < 2 or args.pairs % 2:
        parser.error("use an even number of pairs for balanced ordering")
    if args.out.exists():
        parser.error("choose a fresh output path")
    if any(args.out.resolve().is_relative_to(root.resolve()) for root in (args.base, args.candidate)):
        parser.error("store the report outside the source checkouts")
    with tempfile.TemporaryDirectory() as work:
        result = compare({"base": args.base.resolve(), "candidate": args.candidate.resolve()},
                         Path(work), args.pairs, args.common_only)
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, separators=(",", ":"), sort_keys=True)
        f.write("\n")
    for section in ("summary", "candidate_only_summary"):
        print(section, json.dumps(result[section], indent=2))
