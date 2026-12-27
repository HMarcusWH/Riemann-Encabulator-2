"""Replay frozen workloads with the selected checkout's native dependencies.

Only run against a trusted clean checkout. Original manifests and results stay
in Git. The new lockfiles and receipts belong to a separate replication.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args])


def extract(repo, output, *paths):
    output.mkdir(parents=True)
    subprocess.run(["tar", "-xf", "-", "-C", output],
                   input=git(repo, "archive", "HEAD", *paths), check=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(path, old, new):
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise ValueError(f"Unexpected binding in {path}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def change_lock(folder, version):
    lock = folder / "Cargo.lock"
    old = digest(lock)
    replace_once(lock, 'version = "2.0.0-alpha.2"', f'version = "{version}"')
    return {"original": old, "replication": digest(lock)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("banks", "implicit", "wide", "dense"))
    parser.add_argument("checkout", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = args.checkout.resolve()
    out = args.output.resolve()
    if not __debug__ or git(root, "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Use a clean checkout and keep Python assertions enabled")
    commit, tree = git(root, "rev-parse", "HEAD", "HEAD^{tree}").decode().split()
    version = tomllib.loads((root / "Cargo.toml").read_text(encoding="utf-8"))["package"]["version"]
    receipt = dict(study=args.study, commit=commit, tree=tree, version=version)
    if args.study == "dense":
        extract(root, out, "research/recurrence-benchmarks/dense")
        folder = out / "research/recurrence-benchmarks/dense"
        os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
        driver = folder / "measure.py"
        old = "dc1c65393cf2e6f25d27aaace2162cd1d4782001"
        receipt["original_driver"] = digest(driver)
        replace_once(driver, old, commit)
        receipt["replication_driver"] = digest(driver)
        subprocess.run([sys.executable, "-IB", "measure.py", root, "fresh"], cwd=folder, check=True)
        subprocess.run([sys.executable, "-IB", "summarize.py", "fresh"], cwd=folder, check=True)
    else:
        extract(root, out, "research/autonomous")
        study = out / "research/autonomous"
        extract(root, study / "native", "Cargo.toml", "Cargo.lock", "LICENSE", "NOTICE",
                "src", "companions/discovery", "profiles/arbitrary-precision",
                "profiles/finite-combinatorics")
        if args.study == "banks":
            sys.path.insert(0, str(study))
            import banks
            banks.pins()
            with tempfile.TemporaryDirectory() as work:
                tmp = Path(work)
                stages = banks.stage_pairs(tmp)
                banks.replay_archive(tmp)
                # Align the library and its num-integer pin after checking each
                # frozen search, before building the two independent workers.
                for name, stage in stages.items():
                    core = stage / "core"
                    manifest = core / "Cargo.toml"
                    original = digest(manifest)
                    replace_once(manifest, 'num-integer="=0.1.46"', 'num-integer="=0.1.47"')
                    record = change_lock(core, version)
                    subprocess.run(["cargo", "+1.85.1", "update", "--offline", "-p",
                                    "num-integer", "--precise", "0.1.47"], cwd=core, check=True)
                    record.update(manifest_before=original, manifest_after=digest(manifest),
                                  replication=digest(core / "Cargo.lock"))
                    receipt[name] = record
                banks.reproduce(tmp, stages, out / "banks")
        else:
            folder = study / args.study
            if args.study == "implicit":
                subprocess.run(["sha256sum", "--check", "CODE.sha256"], cwd=folder, check=True)
            lock = change_lock(folder, version)
            receipt["lock"] = lock
            if args.study == "implicit":
                replace_once(folder / "CODE.sha256", lock["original"], lock["replication"])
                # Give each child longer on shared runners. Keep the memory
                # budget, solver, inputs, number of passes and checks intact.
                runner = folder / "run.py"
                before = digest(runner)
                replace_once(runner, "timeout=180", "timeout=900")
                after = digest(runner)
                replace_once(folder / "CODE.sha256", before, after)
                receipt["process_timeout"] = dict(original=before, replication=after,
                                                  seconds=900)
                capture = root / "verification/measurements/2026-12-27/research/capture_study.py"
                command = [capture, out / "timings", "implicit/run.py"]
            else:
                command = ["wide/run.py", "run", out / "wide"]
            subprocess.run([sys.executable, "-IB", *command], cwd=study, check=True)
    if commit != git(root, "rev-parse", "HEAD").decode().strip():
        raise ValueError("Checkout moved during replay")
    (out / "binding.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n",
                                     encoding="utf-8")


if __name__ == "__main__":
    main()
