"""Verify exact native analytic source mappings and replay their Lean declarations."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REGISTRY = json.loads((HERE / "registry.json").read_bytes())
STANDARD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
IDENT = r"[A-Za-z_][A-Za-z0-9_']*"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def targets():
    return sorted({name for adapter in REGISTRY["adapters"] for entry in adapter["mappings"]
                   for name in entry["declarations"]})


def declarations(source):
    namespace = re.search(r"^namespace ([\w.]+)$", source, re.MULTILINE)
    if not namespace:
        return set()
    names = re.findall(rf"^(?:def|theorem|lemma) ({IDENT})\b", source, re.MULTILINE)
    return {f"{namespace[1]}.{name}" for name in names}


def check_sources(upstream):
    files = REGISTRY["files"]
    sources = {}
    for path, expected in files.items():
        data = (upstream / path).read_bytes()
        git_blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        require(git_blob == expected, f"Pinned source differs: {path}")
        sources[path] = data.decode("utf-8")
    require(sources["lean-toolchain"].strip() == REGISTRY["toolchain"], "Wrong source toolchain")
    lock = json.loads(sources["lake-manifest.json"])
    mathlib = next(p for p in lock["packages"] if p["name"] == "mathlib")
    require(mathlib["rev"] == REGISTRY["mathlib"], "Wrong source Mathlib pin")
    expected_names = []
    for path, names in REGISTRY["declarationFiles"].items():
        require(path == "Audit.lean" or path in REGISTRY["kernelBuild"], f"Missing kernel build for {path}")
        source = (HERE / path).read_text(encoding="utf-8") if path == "Audit.lean" else sources[path]
        missing = set(names) - declarations(source)
        require(not missing, f"Wrong source file for {missing}: {path}")
        expected_names.extend(names)
    require(sorted(expected_names) == targets(), "Mapped and checked declarations differ")
    for adapter in REGISTRY["adapters"]:
        rust = (ROOT / adapter["source"]).read_text(encoding="utf-8")
        require(re.search(rf"pub fn {adapter['entry']}\b", rust), "Missing public native adapter")
        prefix = re.search(r"pub const \w+_PREFIX: &\[u8\] = concat!\((.*?)\)", rust, re.S)
        expected = [adapter["record"], REGISTRY["revision"], *(files[p] for p in adapter["recordFiles"])]
        require(prefix and re.findall(r'"([^"\\]*)\\n"', prefix[1]) == expected,
                f"Native record prefix differs for {adapter['entry']}")
        if "contextOnly" in adapter:
            context = adapter["contextOnly"]
            require(context["declaration"] in declarations(sources[context["file"]]),
                    "Missing contextual source declaration")
        if "upstreamEvidence" in adapter:
            archived = adapter["upstreamEvidence"]
            for name in archived["declarations"]:
                require(f"'{name}' depends on axioms:" in sources[archived["log"]],
                        f"Missing upstream audit result for {name}")
    return sources


def cache_modules(sources):
    roots = set()
    for path in REGISTRY["kernelBuild"]:
        roots.update(re.findall(r"^import (Mathlib\.[\w.]+)$", sources[path], re.MULTILINE))
    require(roots, "Empty Mathlib import closure")
    return sorted(roots)


def verify_mathlib(mathlib):
    def head(path):
        return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    require(head(mathlib) == REGISTRY["mathlib"], "Incorrect Mathlib checkout")
    for package in json.loads((mathlib / "lake-manifest.json").read_bytes())["packages"]:
        require(head(mathlib / ".lake/packages" / package["name"]) == package["rev"],
                f"Incorrect dependency checkout: {package['name']}")


def replay(upstream, work, mathlib):
    work.mkdir(parents=True, exist_ok=False)
    if mathlib:
        verify_mathlib(mathlib)
    compiler = subprocess.check_output(["lean", "--githash"], text=True).strip()
    require(compiler == REGISTRY["compiler"], "Incorrect Lean compiler")
    build = work / "olean"
    build.mkdir()
    env = dict(os.environ)
    paths = [str(build), *(str(Path(p).resolve()) for p in env.get("LEAN_PATH", "").split(os.pathsep) if p)]
    env["LEAN_PATH"] = os.pathsep.join(paths)
    flags = ["lean", "-t0", "-DmaxHeartbeats=800000", "-DrelaxedAutoImplicit=false"]
    for relative in REGISTRY["kernelBuild"]:
        out = (build / relative).with_suffix(".olean")
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([*flags, "-R", str(upstream), "-o", str(out), str(upstream / relative)],
                       env=env, check=True)
    names = targets()
    goal = work / "NativeAnalyticAudit.lean"
    goal.write_text((HERE / "Audit.lean").read_text(encoding="utf-8") +
                    "".join(f"\n#print axioms {name}" for name in names) + "\n", encoding="utf-8")
    result = subprocess.run([*flags, "-R", str(work), str(goal)], env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, encoding="utf-8")
    (work / "kernel.log").write_text(result.stdout, encoding="utf-8")
    print(result.stdout)
    result.check_returncode()
    rows = {}
    for name in names:
        records = re.findall(rf"'{re.escape(name)}' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)",
                             result.stdout)
        require(len(records) == 1, f"Missing or duplicate axiom inventory for {name}")
        axioms = sorted(x.strip() for x in records[0].split(",") if x.strip())
        require(set(axioms) <= STANDARD_AXIOMS, f"Unexpected axioms for {name}: {axioms}")
        rows[name] = axioms
    receipt = {
        "schema": "encabulator.native-analytic-source-replay.v1", "sourceRevision": REGISTRY["revision"],
        "compilerCommit": compiler, "kernelTrust": 0, "mathlibCommitVerified": REGISTRY["mathlib"] if mathlib else None,
        "registrySha256": sha256((HERE / "registry.json").read_bytes()),
        "nativeSourcesSha256": {a["source"]: sha256((ROOT / a["source"]).read_bytes()) for a in REGISTRY["adapters"]},
        "generatedSourceSha256": sha256(goal.read_bytes()),
        "kernelLogSha256": sha256((work / "kernel.log").read_bytes()), "declarations": rows,
        "nativeTranslationProof": False,
    }
    (work / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["paths", "check", "cache", "replay"])
    parser.add_argument("--upstream", type=Path)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--mathlib", type=Path)
    args = parser.parse_args()
    if args.phase == "paths":
        print("\n".join(f"/{p}" for p in REGISTRY["files"]))
        return
    if args.upstream is None:
        parser.error("--upstream is required")
    upstream = args.upstream.resolve()
    sources = check_sources(upstream)
    if args.phase == "cache":
        print("\n".join(cache_modules(sources)))
    elif args.phase == "replay":
        if args.work is None:
            parser.error("--work is required")
        replay(upstream, args.work.resolve(), args.mathlib)
    else:
        print(f"Verified {len(sources)} immutable upstream files and {len(targets())} mapped declarations.")


if __name__ == "__main__":
    main()
