"""Audit the archived Lean run or execute fresh statement, proof and kernel checks."""

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
TARGET = "65cb197619e96c4d6ec94e022ec2f616071c199508d1a932fc9d1fd70f054117"
TOOLCHAIN = "d8b18978322de05a8f3dba51ef03cf5461676c17"
FOUNDATIONS = frozenset({"propext", "Classical.choice", "Quot.sound"})
AXIOMS = {
    "affine_chain": FOUNDATIONS,
    "polynomial_fibres": FOUNDATIONS,
    "quotient_solve": FOUNDATIONS,
    "vector_field_composition": frozenset(),
    "projection_split": FOUNDATIONS,
    "commuting_split": frozenset({"propext", "Quot.sound"}),
    "scalar_commutant": FOUNDATIONS,
    "diagonal_displacement": frozenset({"propext", "Quot.sound"}),
    "tangent_quotient": FOUNDATIONS,
}
FLAGS = {
    "targets": ["-j2", "-DwarningAsError=true", "Targets.lean"],
    "compile": ["-j2", "-DwarningAsError=true", "-o", "Proof.olean", "Proof.lean"],
    "recheck": ["--verbose", "Proof"],
}
REPLAY_MARKER = "replaying Proof"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(content):
    return sha256(content).hexdigest()


def proof_source():
    target = (ROOT / "Targets.lean").read_bytes()
    require(digest(target) == TARGET == (ROOT / "Targets.sha256").read_text().strip(),
            "Formal target commitment differs")
    proof = target.rstrip() + b"\n\n" + (ROOT / "Proofs.txt").read_bytes()
    require(not re.search(rb"\b(?:sorry|admit|axiom|unsafe|native_decide|implemented_by)\b", proof),
            "Unchecked declaration or tactic in formal source")
    return target, proof


def audit_axioms(log):
    observed = {}
    pattern = (r"'EncabulatorStrategy\.([a-z_]+)' "
               r"(?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)")
    for name, axioms in re.findall(pattern, log):
        require(name not in observed, f"Repeated axiom line for {name}")
        observed[name] = frozenset(filter(None, axioms.split(", ")))
    require(observed == AXIOMS, f"Unexpected axiom output: {observed}")
    require(len(log.splitlines()) == len(observed), "Unexpected compile output")


def audit(receipts):
    _, proof = proof_source()
    run = json.loads((receipts / "runs.json").read_bytes())
    require(TOOLCHAIN in run["toolchain"], "Toolchain revision differs")
    require(run["targets_sha256"] == TARGET, "Wrong target in receipt")
    require(run["proof_sha256"] == digest(proof), "Wrong proof in receipt")
    require((receipts / "Proof.lean").read_bytes() == proof, "Archived proof differs")
    require(run["dependencies_sha256"] == digest((ROOT / "dependencies.json").read_bytes()),
            "Dependency manifest differs")
    require(run["replay_sha256"] == digest(Path(__file__).read_bytes()), "Replay driver differs")
    require([phase["name"] for phase in run["phases"]] == list(FLAGS), "Replay order differs")
    for item in run["phases"]:
        stage = item["name"]
        log_data = (receipts / f"{stage}.log").read_bytes()
        require(item["log_sha256"] == digest(log_data), f"{stage} log digest differs")
        require(item["flags"] == FLAGS[stage], f"{stage} flags differ")
        require(item["exit"] == 0 and item["wall_ns"] > 0, f"{stage} did not complete")
        if stage == "compile":
            audit_axioms(log_data.decode("utf-8"))
        if stage == "recheck":
            require(REPLAY_MARKER in log_data.decode("utf-8"), "Missing kernel replay marker")
    print(f"Audited {len(AXIOMS)} exact theorem statements with archived compilation and kernel replay.")


def run_stage(executable, flags, workspace, env):
    start = perf_counter_ns()
    try:
        job = subprocess.run([executable, *flags], cwd=workspace, env=env,
                             capture_output=True, timeout=240, check=False)
        status = job.returncode
        logs = job.stdout + job.stderr
    except subprocess.TimeoutExpired as stopped:
        status = "timeout"
        logs = (stopped.stdout or b"") + (stopped.stderr or b"")
    return status, logs.decode("utf-8"), perf_counter_ns() - start


def execute(lean, packages, receipts):
    lean, packages, receipts = lean.resolve(), packages.resolve(), receipts.resolve()
    checker = lean.with_name("leanchecker" + lean.suffix)
    version = subprocess.check_output([lean, "--version"], encoding="utf-8").strip()
    require(TOOLCHAIN in version, f"Unexpected Lean build: {version}")
    dependencies = json.loads((ROOT / "dependencies.json").read_bytes())
    for item in dependencies:
        actual = subprocess.check_output(
            ["git", "-C", packages / item["name"], "rev-parse", "HEAD"], encoding="utf-8"
        ).strip()
        require(actual == item["revision"], f"Wrong revision for {item['name']}")
    imports = sorted(packages.glob("*/.lake/build/lib/lean"))
    require(any((p / "Mathlib" / "Algebra" / "MvPolynomial" / "PDeriv.olean").is_file()
                for p in imports), "Prebuilt Mathlib is missing")
    target, proof = proof_source()
    receipts.mkdir(parents=True, exist_ok=False)
    (receipts / "Proof.lean").write_bytes(proof)
    run = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "toolchain": version,
        "targets_sha256": TARGET,
        "proof_sha256": digest(proof),
        "dependencies_sha256": digest((ROOT / "dependencies.json").read_bytes()),
        "replay_sha256": digest(Path(__file__).read_bytes()),
        "phases": [],
    }
    with TemporaryDirectory(prefix="encabulator-strategy-lean-") as temp:
        workspace = Path(temp)
        env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, [workspace, *imports])))
        (workspace / "Targets.lean").write_bytes(target)
        (workspace / "Proof.lean").write_bytes(proof)
        for stage, flags in FLAGS.items():
            status, log, elapsed = run_stage(
                checker if stage == "recheck" else lean, flags, workspace, env
            )
            for current, display in ((workspace, "[scratch]"), (packages, "[packages]"),
                                     (lean.parent, "[tools]")):
                log = log.replace(str(current), display).replace(current.as_posix(), display)
            log = log.replace("\r\n", "\n")
            log_data = log.encode("utf-8")
            (receipts / f"{stage}.log").write_bytes(log_data)
            run["phases"].append({"name": stage, "flags": flags, "exit": status,
                                  "wall_ns": elapsed, "log_sha256": digest(log_data)})
            (receipts / "runs.json").write_bytes((json.dumps(run, indent=2) + "\n").encode())
            print(f"{stage} {elapsed / 1e9:.3f}s")
            if log:
                print(log, end="" if log.endswith("\n") else "\n")
            require(status == 0, f"{stage} did not complete successfully")
    audit(receipts)


def main():
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    check = modes.add_parser("audit")
    check.add_argument("receipts", nargs="?", type=Path, default=ROOT / "verified")
    fresh = modes.add_parser("run")
    for name in ("lean", "packages", "receipts"):
        fresh.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.mode == "audit":
        audit(args.receipts)
    else:
        execute(args.lean, args.packages, args.receipts)


if __name__ == "__main__":
    main()
