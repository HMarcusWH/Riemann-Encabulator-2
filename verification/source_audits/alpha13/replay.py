"""Recheck the twelve primary sources from their historical Git objects in a clean Mathlib environment."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "verification"))
from lean_registry import AXIOM_LINE, require, validate_source

LEAN = "d8b18978322de05a8f3dba51ef03cf5461676c17"
MATHLIB = "51e6992efd06126df61a496bebf8f49482a4e129"
ZETA = "d649f57310bb05a306d3d488ba019e4ab45b0b20"
SOURCES = ("FINITE-POSDEF-SHIFT", "FINITE-QUAD", "OBS-TREE-COVER", "OBS-TREE-HIGH", "OBS-TREE-VALUE",
           "STOPPING-COVER", "STOPPING-HIGH", "WEIGHTED-CROSS", "WEIGHTED-DET-NONNEG", "WEIGHTED-ENERGY",
           "WEIGHTED-MINORS", "WEIGHTED-SIGNED-ENERGY")
THEOREMS = {"FINITE-POSDEF-SHIFT", "STOPPING-COVER", "STOPPING-HIGH",
            "WEIGHTED-DET-NONNEG", "WEIGHTED-MINORS", "WEIGHTED-SIGNED-ENERGY"}


def git(repo, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", repo, *args])


def selection():
    rows = json.loads((ROOT / "verification/theorem_map.json").read_bytes())["sources"]
    index = {row["id"]: row for row in rows}
    require(len(index) == len(rows), "duplicate theorem-map source")
    result = []
    for key in SOURCES:
        record = index["src:" + key]
        validate_source(record)
        require(record["repo"] == "HMarcusWH/zeta-23-lean" and record["commit"] == ZETA
                and re.fullmatch(r"Zeta23(?:\.[A-Za-z0-9_]+)+", record["declaration"]), key)
        result.append(dict(name=record["declaration"], kind="theorem" if key in THEOREMS else "definition",
                           source={field: record[field] for field in ("repo", "commit", "path", "blob_sha1")}))
    return result


def wrapper(entries):
    modules = sorted({entry["source"]["path"][:-5].replace("/", ".") for entry in entries})
    lines = ["import " + name for name in modules] + [""]
    for entry in entries:
        lines.extend(["#check " + entry["name"], "#print axioms " + entry["name"]])
    return ("\n".join(lines)+"\n").encode()


def lock(zeta, mathlib):
    require(git(mathlib, "rev-parse", "HEAD").decode().strip() == MATHLIB, "wrong Mathlib")
    require(git(zeta, "show", ZETA + ":lean-toolchain").strip() == b"leanprover/lean4:v4.33.0-rc2",
            "wrong source toolchain")
    pinned = json.loads(git(zeta, "show", ZETA + ":lake-manifest.json"))
    math = json.loads(git(mathlib, "show", MATHLIB + ":lake-manifest.json"))
    deps = {r["name"]: r["rev"] for r in math["packages"]}
    require(len(deps) == 8 and dict(deps, mathlib=MATHLIB) ==
            {r["name"]: r["rev"] for r in pinned["packages"]}, "mismatched dependency lock")
    for name, revision in deps.items():
        repo = mathlib / ".lake/packages" / name
        require(git(repo, "rev-parse", "HEAD").decode().strip() == revision, name)
    compiler = subprocess.check_output(["lean", "--version"], text=True).strip()
    require("4.33.0-rc2," in compiler and LEAN in compiler, "wrong compiler")
    print(compiler, flush=True)


def run(zeta, mathlib, work):
    lock(zeta, mathlib)
    entries = selection()
    source = wrapper(entries)
    require(source == (HERE / "Audit.lean").read_bytes(), "wrapper does not cover the expected sources")
    env = os.environ.copy()
    # Resolve Lake's relative directories while still in the Mathlib checkout.
    libs = [str(Path(p).resolve()) for p in env["LEAN_PATH"].split(os.pathsep) if p]
    require(not any((Path(p) / "Zeta23").exists() for p in libs), "unexpected existing Zeta modules")
    env["LEAN_PATH"] = os.pathsep.join([str(work), *libs])
    (work / "Audit.lean").write_bytes(source)
    files = sorted({entry["source"]["path"] for entry in entries})
    for file in files:
        blob = git(zeta, "rev-parse", ZETA + ":" + file).decode().strip()
        require(all(entry["source"]["blob_sha1"] == blob for entry in entries
                    if entry["source"]["path"] == file), "source mismatch " + file)
        dest = work / file
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(git(zeta, "cat-file", "blob", blob))
    receipts = []
    for flags in ([], ["--trust=0"]):
        for file in files:
            print("Compile", flags, file, flush=True)
            subprocess.run(["lean", *flags, "-o", file[:-5]+".olean", file], cwd=work, env=env, check=True)
        receipt = subprocess.check_output(["lean", *flags, "Audit.lean"], cwd=work, env=env)
        receipts.append(receipt.replace(b"\r\n", b"\n"))
    require(receipts[0] == receipts[1], "default and trust-zero receipts differ")
    recorded = AXIOM_LINE.findall(receipts[0].decode("utf-8"))
    require([name for name, _ in recorded] == [entry["name"] for entry in entries], "declaration inventory")
    for entry, (_, raw) in zip(entries, recorded, strict=True):
        entry["axioms"] = sorted(x.strip() for x in raw.split(",") if x.strip())
        require(set(entry["axioms"]) <= {"propext", "Classical.choice", "Quot.sound"}, entry["name"])
    return receipts[0], entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zeta", required=True, type=Path)
    parser.add_argument("--mathlib", required=True, type=Path)
    parser.add_argument("--out", type=Path, help="Record a fresh, separate receipt for review")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        result, names = run(args.zeta.resolve(), args.mathlib.resolve(), Path(work).resolve())
    if args.out:
        args.out.mkdir()
        (args.out / "axioms.txt").write_bytes(result)
        (args.out / "declarations.json").write_text(json.dumps(names, indent=2)+"\n", encoding="utf-8", newline="\n")
    else:
        require(result == (HERE / "axioms.txt").read_bytes(), "compiled source receipt changed")
        rows = json.loads((ROOT / "verification/lean_source_receipts.json").read_bytes())["receipts"]
        entry, = [r for r in rows if r["id"] == "alpha13-primary"]
        require(entry["declarations"] == names, "source or axiom registry changed")
    print("Validated", len(names), "primary declarations", sha256(result).hexdigest())


if __name__ == "__main__":
    main()
