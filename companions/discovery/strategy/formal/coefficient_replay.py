"""Pin and replay the Jacobian coefficient criterion with the proved fibre theorem."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from replay import FOUNDATIONS, ROOT, TOOLCHAIN, digest, proof_source, require

DRAFT = ROOT / "CoefficientTargets.lean"
STAMP = ROOT / "CoefficientTargets.sha256"
BODY = ROOT / "CoefficientProofs.txt"
RESULTS = ROOT / "coefficient-verified"
FLAGS = ["-j2", "-DwarningAsError=true"]
CLAIM = "coefficient_lumping"


def read_sources():
    target = DRAFT.read_bytes()
    require(digest(target) == STAMP.read_text().strip(), "Coefficient target commitment differs")
    source = target.rstrip() + b"\n\n" + BODY.read_bytes()
    require(not re.search(rb"\b(?:sorry|admit|axiom|unsafe|native_decide|implemented_by)\b", source),
            "Unchecked declaration or tactic in coefficient proof")
    return target, source


def audit(receipts):
    target, source = read_sources()
    _, original = proof_source()
    meta = json.loads((receipts / "runs.json").read_bytes())
    require(TOOLCHAIN in meta["toolchain"], "Wrong toolchain")
    require(meta["targets_sha256"] == digest(target), "Wrong coefficient targets")
    require(meta["proof_sha256"] == digest(source), "Wrong coefficient proof")
    require((receipts / "CoefficientProof.lean").read_bytes() == source, "Unknown archived proof")
    require(meta["imported_proof_sha256"] == digest(original), "Wrong fibre proof")
    require(meta["dependencies_sha256"] == digest((ROOT / "dependencies.json").read_bytes()),
            "Dependency manifest differs")
    require(meta["replay_sha256"] == digest(Path(__file__).read_bytes()), "Replay driver differs")
    commands = {
        "base": [*FLAGS, "-o", "Proof.olean", "Proof.lean"],
        "targets": [*FLAGS, "CoefficientTargets.lean"],
        "compile": [*FLAGS, "-o", "CoefficientProof.olean", "CoefficientProof.lean"],
        "recheck": ["--verbose", "CoefficientProof"],
    }
    require(list(meta["stages"]) == list(commands), "Wrong replay order")
    for stage, expected in commands.items():
        record = meta["stages"][stage]
        require(record["flags"] == expected and record["exit"] == 0, f"Failed {stage} stage")
        log = (receipts / f"{stage}.log").read_bytes()
        require(digest(log) == record["sha256"], f"Wrong {stage} log")
        if stage == "compile":
            match = re.fullmatch(
                rf"'EncabulatorStrategy\.{CLAIM}' depends on axioms: \[([^\]]*)\]\n",
                log.decode(),
            )
            require(match is not None, "Axiom line missing")
            require(frozenset(match[1].split(", ")) == FOUNDATIONS, "Wrong axiom closure")
        if stage == "recheck":
            require(b"replaying CoefficientProof" in log, "Independent replay marker missing")
    print("Audited one exact Jacobian coefficient criterion and its imported proof bridge.")


def execute(mode, lean, packages, receipts):
    lean, packages, receipts = lean.resolve(), packages.resolve(), receipts.resolve()
    checker = lean.with_name("leanchecker" + lean.suffix)
    version = subprocess.check_output([lean, "--version"], encoding="utf-8").strip()
    require(TOOLCHAIN in version, "Unexpected Lean build")
    imports = sorted(packages.glob("*/.lake/build/lib/lean"))
    for item in json.loads((ROOT / "dependencies.json").read_bytes()):
        git = subprocess.check_output(
            ["git", "-C", packages / item["name"], "rev-parse", "HEAD"], encoding="utf-8"
        ).strip()
        require(git == item["revision"], f"Wrong revision for {item['name']}")
    _, original = proof_source()
    if mode == "freeze":
        require(not STAMP.exists(), "Coefficient commitment already exists")
        require(not BODY.exists(), "Freeze the coefficient target before writing the proof")
        target, source = DRAFT.read_bytes(), None
    else:
        target, source = read_sources()
        receipts.mkdir(parents=True, exist_ok=False)
        (receipts / "CoefficientProof.lean").write_bytes(source)
    staged = {"base": (lean, [*FLAGS, "-o", "Proof.olean", "Proof.lean"]),
              "targets": (lean, [*FLAGS, "CoefficientTargets.lean"])}
    if mode != "freeze":
        staged["compile"] = (lean, [*FLAGS, "-o", "CoefficientProof.olean", "CoefficientProof.lean"])
        staged["recheck"] = (checker, ["--verbose", "CoefficientProof"])
    timings = {}
    with TemporaryDirectory(prefix="encabulator-coeff-lean-") as temp:
        workspace = Path(temp)
        env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, [workspace, *imports])))
        (workspace / "Proof.lean").write_bytes(original)
        (workspace / DRAFT.name).write_bytes(target)
        if source is not None:
            (workspace / "CoefficientProof.lean").write_bytes(source)
        from time import perf_counter_ns

        for stage, (tool, flags) in staged.items():
            begin = perf_counter_ns()
            reply = subprocess.run([tool, *flags], cwd=workspace, env=env, capture_output=True,
                                   timeout=240, check=False)
            elapsed = perf_counter_ns() - begin
            log = (reply.stdout + reply.stderr).decode("utf-8").replace("\r\n", "\n")
            for path, replacement in ((workspace, "[scratch]"), (packages, "[packages]"),
                                      (lean.parent, "[tools]")):
                log = log.replace(str(path), replacement).replace(path.as_posix(), replacement)
            print(f"{stage} {elapsed / 1e9:.3f}s")
            if log:
                print(log, end="" if log.endswith("\n") else "\n")
            log_data = log.encode()
            if source is not None:
                (receipts / f"{stage}.log").write_bytes(log_data)
            timings[stage] = {"flags": flags, "exit": reply.returncode, "sha256": digest(log_data),
                              "wall_ns": elapsed}
            require(reply.returncode == 0, f"Compilation failed in {stage}")
    if mode == "freeze":
        STAMP.write_bytes((digest(target) + "\n").encode())
        print(f"Committed coefficient target {digest(target)}")
    else:
        record = {
            "toolchain": version,
            "targets_sha256": digest(target),
            "proof_sha256": digest(source),
            "imported_proof_sha256": digest(original),
            "dependencies_sha256": digest((ROOT / "dependencies.json").read_bytes()),
            "replay_sha256": digest(Path(__file__).read_bytes()),
            "stages": timings,
        }
        (receipts / "runs.json").write_bytes((json.dumps(record, indent=2) + "\n").encode())
        audit(receipts)


def main():
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for name in ("run", "freeze"):
        mode = modes.add_parser(name)
        mode.add_argument("lean", type=Path)
        mode.add_argument("packages", type=Path)
        mode.add_argument("receipts", nargs="?", type=Path, default=RESULTS)
    check = modes.add_parser("audit")
    check.add_argument("receipts", nargs="?", type=Path, default=RESULTS)
    args = parser.parse_args()
    if args.mode == "audit":
        audit(args.receipts)
    else:
        execute(args.mode, args.lean, args.packages, args.receipts)


if __name__ == "__main__":
    main()
