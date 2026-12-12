"""Rebuild portable proof instances and compare each kernel receipt to its archive."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "verification"
ZETA = "24895bed922d8a24ed8937c1cac56547260d4ddf"
MATHLIB = "51e6992efd06126df61a496bebf8f49482a4e129"
COMPILER = "d8b18978322de05a8f3dba51ef03cf5461676c17"
LEAN = re.compile(r"Lean \(version 4\.33\.0-rc2, ([\w-]+), commit " + COMPILER + r", Release\)")
IMPORT = re.compile(r"^\s*(?:(?:public|private|meta)\s+)*import\s+([^\n]+)", re.MULTILINE)
MODULE = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)*\Z")
CORE_IDS = {
    "signed-gram", "shifted-factor", "spectral-core-shift", "linear-program-infeasible",
    "linear-inconsistency", "affine-quadratic", "positive-ldl", "singular-schur",
    "stopping-cover", "strict-high-path", "sum-of-squares",
    "linear-program-optimal", "linear-program-unbounded",
}
FLAGS = {
    "spectral-core-shift": "--spectral", "linear-program-infeasible": "--lp-infeasible",
    "linear-program-optimal": "--lp-optimal", "linear-program-unbounded": "--lp-unbounded",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def node(script, *args, **kwargs):
    subprocess.run(["node", str(VERIFY / script), *map(str, args)], check=True, **kwargs)


def module_path(module):
    require(MODULE.fullmatch(module), f"Invalid Lean module name {module!r}")
    return module.replace(".", "/") + ".lean"


def fixtures(work):
    return {p.parent.name: load(p) for p in (work / "fixtures").glob("*/manifest.json")}


def zeta_sources(work):
    grammar = load(VERIFY / "source_audits/p17a/source-inputs.json")
    require(grammar["revision"] == ZETA, "Unexpected signed Gram source revision")
    blobs = dict(grammar["blobs"])
    for row in fixtures(work).values():
        require(row["zetaCommit"] == ZETA and row["mathlibCommit"] == MATHLIB and
                row["lean"]["commit"] == COMPILER, "Fixture changed toolchain or source pins")
        source = row["source"]
        if source["module"].startswith("Zeta23."):
            require(blobs.setdefault(source["module"], source["blob"]) == source["blob"],
                    f"Conflicting source blobs for {source['module']}")
    return {module_path(module): blob for module, blob in blobs.items()}


def prepare(work):
    work.mkdir(parents=True, exist_ok=True)
    node("check_lean_instance_receipts.mjs", cwd=ROOT, stdout=sys.stderr)
    node("lean_adapter_fixtures.mjs", work / "fixtures", cwd=ROOT, stdout=sys.stderr)
    actual = set(fixtures(work))
    require(CORE_IDS | {"signed-gram-checker"} <= actual,
            f"Missing required kernel fixtures: {sorted((CORE_IDS | {'signed-gram-checker'}) - actual)}")
    print("\n".join(sorted("/" + p for p in zeta_sources(work))))


def cache_modules(work, zeta):
    files = list((work / "fixtures").glob("*/*.lean"))
    files += list((ROOT / "companions/proof-runtime/lean").glob("*.lean"))
    files += list((VERIFY / "formal").glob("*.lean"))
    files += list((VERIFY / "formal/conditional").glob("*.lean"))
    files.append(VERIFY / "lean/EncabulatorSignedGram.lean")
    for name, blob in zeta_sources(work).items():
        path = zeta / name
        data = path.read_bytes()
        require(hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == blob,
                f"Incorrect pinned Lean source {name}")
        files.append(path)
    needed = set()
    for path in files:
        for line in IMPORT.findall(path.read_text(encoding="utf-8")):
            for name in line.partition("--")[0].split():
                if name == "Mathlib" or name.startswith("Mathlib."):
                    require(name != "Mathlib" and MODULE.fullmatch(name),
                            f"Expected a selective Mathlib module in {path}")
                    needed.add(name)
    for row in fixtures(work).values():
        name = row["source"]["module"]
        if name.startswith("Mathlib."):
            module_path(name)
            needed.add(name)
    require(needed, "No Mathlib roots for the selective cache")
    print("\n".join(sorted(needed)))


def compare_receipt(stored, current):
    # Keep every proof, goal, source, checker, axiom and LF-normalized kernel log
    # digest in the comparison. The compiler host is the sole varying field.
    left, right = load(stored), load(current)
    hosts = []
    for doc in (left, right):
        version = LEAN.fullmatch(doc.pop("compilerVersion"))
        require(version is not None, f"Unexpected compiler version in {current.name}")
        hosts.append(version.group(1))
    require(hosts[1] == "x86_64-unknown-linux-gnu", f"Hosted kernel used {hosts[1]}")
    require(left == right, f"Fresh kernel receipt differs from {stored.name}")
    return {"file": stored.name, "archiveHost": hosts[0], "replayHost": hosts[1],
            "archiveSha256": hashlib.sha256(stored.read_bytes()).hexdigest(),
            "replaySha256": hashlib.sha256(current.read_bytes()).hexdigest()}


def archive_logs(output, archive):
    # Published replay inputs, generated source, raw LF-normalized kernel output
    # and receipts are small. Exclude compiled .oleans and toolchain payloads.
    for path in output.rglob("*"):
        if path.is_file() and path.suffix in {".json", ".lean", ".log", ".txt"}:
            destination = archive / path.relative_to(output)
            destination.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(path, destination)


def run_instances(tasks, logs, env, jobs, memory_mib):
    commands = [(name, ["node", str(VERIFY / "replay_lean_adapter.mjs"), *map(str, args)])
                for name, args in tasks]
    if jobs == 1:
        for _, command in commands:
            subprocess.run(command, check=True, env=env, cwd=ROOT)
        return

    require(sys.platform == "linux", "Parallel kernel replay requires Linux process-group RSS accounting")
    logs.mkdir()
    pending = iter(commands)
    active = {}
    peak_kib = 0
    try:
        while True:
            while len(active) < jobs:
                task = next(pending, None)
                if task is None:
                    break
                name, command = task
                with (logs / (name + ".log")).open("wb") as log:
                    child = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                             start_new_session=True)
                active[child.pid] = name, child
            if not active:
                break
            sizes = subprocess.check_output(["ps", "-e", "-o", "pgid=,rss="], text=True)
            rss_kib = sum(int(size) for group, size in (row.split() for row in sizes.splitlines())
                          if int(group) in active)
            peak_kib = max(peak_kib, rss_kib)
            require(rss_kib <= memory_mib * 1024, f"Lean worker RSS exceeded {memory_mib} MiB ({rss_kib} KiB)")
            for pid, (name, child) in tuple(active.items()):
                status = child.poll()
                if status is not None:
                    if status:
                        print((logs / (name + ".log")).read_text(encoding="utf-8", errors="replace"), file=sys.stderr)
                        raise subprocess.CalledProcessError(status, child.args)
                    del active[pid]
            if active:
                time.sleep(0.25)
    finally:
        for _, child in active.values():
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()
    for name, _ in commands:
        print((logs / (name + ".log")).read_text(encoding="utf-8"), end="")
    print(f"Lean instance workers used {peak_kib} KiB peak sampled RSS across {jobs} slots.")


def replay(work, zeta, mathlib, *, jobs=1, memory_mib=8192):
    rows = fixtures(work)
    recorded = {p.name: load(p) for p in
                [VERIFY / "lean_instance_receipts.json", *sorted(VERIFY.glob("lean_*_instance_receipt.json"))]}
    ids = [row["id"] for receipt in recorded.values() for row in receipt["instances"]]
    require(len(ids) == len(set(ids)) and set(ids) | {"signed-gram-checker"} == set(rows),
            "Generated fixtures and recorded instance identities differ")
    # lake env can supply paths relative to its working directory. Every
    # subprocess changes directories during isolated source and instance replay.
    env = dict(os.environ)
    env["LEAN_PATH"] = os.pathsep.join(str((mathlib / p).resolve()) for p in
                                       env["LEAN_PATH"].split(os.pathsep) if p)
    out = work / "replay"
    archive = work / "evidence"
    out.mkdir()
    archive.mkdir()
    report = {"candidate": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "zetaCommit": ZETA, "mathlibCommit": MATHLIB, "leanCompilerCommit": COMPILER,
              "kernelTrust": 0, "fixtures": sorted(rows), "receipts": [], "status": "incomplete"}
    try:
        tasks = []
        receipts = []
        for filename, receipt in recorded.items():
            arguments = []
            if filename == "lean_instance_receipts.json":
                dest, source = out / "base", zeta
            else:
                require(len(receipt["instances"]) == 1, f"Expected one instance in {filename}")
                identity = receipt["instances"][0]["id"]
                require(re.fullmatch(r"[a-z0-9-]+", identity), "Invalid fixture ID")
                arguments = [FLAGS.get(identity, "--" + identity)]
                dest = out / identity
                source = mathlib if rows[identity]["source"]["module"].startswith("Mathlib.") else zeta
            tasks.append((dest.name, [*arguments, source, dest]))
            receipts.append((filename, dest))
        require(len(tasks) == len({name for name, _ in tasks}), "Duplicate per-instance replay destination")
        run_instances(tasks, out / "workers", env, jobs, memory_mib)
        for filename, dest in receipts:
            report["receipts"].append(compare_receipt(VERIFY / filename, dest / filename))
        checker = out / "checker"
        node("replay_lean_signed_gram_checker.mjs", out / "base", checker, env=env, cwd=ROOT)
        name = "lean_checker_refinement_receipt.json"
        report["receipts"].append(compare_receipt(VERIFY / name, checker / name))
        generic = out / "generic-refinements"
        subprocess.run([sys.executable, "-B", "-I", str(VERIFY / "formal/replay.py"), out, generic],
                       check=True, env=env, cwd=ROOT)
        report["genericRefinements"] = load(generic / "generic-refinement-receipt.json")
        conditional = out / "conditional-spectral"
        subprocess.run([sys.executable, "-B", "-I", str(VERIFY / "formal/conditional/replay.py"), conditional],
                       check=True, env=env, cwd=ROOT)
        report["conditionalSpectral"] = load(conditional / "conditional-spectral-receipt.json")
        report["status"] = "passed"
        print(f"Verified {len(ids)} terminal instances and the signed Gram checker.")
    finally:
        (archive / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        archive_logs(out, archive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["prepare", "cache-modules", "replay"])
    parser.add_argument("work", type=Path)
    parser.add_argument("--zeta", type=Path)
    parser.add_argument("--mathlib", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--memory-mib", type=int, default=8192)
    args = parser.parse_args()
    work = args.work.resolve()
    if args.phase == "prepare":
        prepare(work)
    elif args.phase == "cache-modules":
        cache_modules(work, args.zeta.resolve())
    else:
        require(args.memory_mib > 0, "Worker memory cap must be positive")
        replay(work, args.zeta.resolve(), args.mathlib.resolve(), jobs=args.jobs, memory_mib=args.memory_mib)


if __name__ == "__main__":
    main()
