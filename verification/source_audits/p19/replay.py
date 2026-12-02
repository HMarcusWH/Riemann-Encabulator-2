#!/usr/bin/env python3
"""Compile the exact P19 Lean source closures and verify the source receipts."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess


BUNDLE = Path(__file__).resolve().parent
ARCHIVE = "24895bed922d8a24ed8937c1cac56547260d4ddf"
ARCHIVE_TREE = "8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2"
MATHLIB = "51e6992efd06126df61a496bebf8f49482a4e129"
LEAN_VERSION = "version 4.33.0-rc2, x86_64-unknown-linux-gnu, commit d8b18978322de05a8f3dba51ef03cf5461676c17"
OPTIONS = ["-Dpp.unicode.fun=true", "-DrelaxedAutoImplicit=false", "-DmaxHeartbeats=800000"]
WRAPPERS = {"projection": "ProjectionAudit.lean", "confluent": "ConfluentAudit.lean"}


def git(checkout, *arguments):
    return subprocess.check_output(["git", "-C", str(checkout), *arguments])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def dependencies(manifest):
    return {package["name"]: package["rev"] for package in json.loads(manifest)["packages"]}


def check_pins(sources, mathlib):
    require(LEAN_VERSION in subprocess.check_output(["lean", "--version"], text=True),
            "Lean compiler pin does not match")
    require(git(sources, "rev-parse", f"{ARCHIVE}^{{tree}}").decode().strip() == ARCHIVE_TREE,
            "Zeta23 archive tree pin does not match")
    require(git(mathlib, "rev-parse", "HEAD").decode().strip() == MATHLIB,
            "Mathlib checkout pin does not match")
    archive_deps = dependencies(git(sources, "show", f"{ARCHIVE}:lake-manifest.json"))
    mathlib_deps = dependencies((mathlib / "lake-manifest.json").read_bytes())
    require(archive_deps.pop("mathlib") == MATHLIB and archive_deps == mathlib_deps and len(mathlib_deps) == 8,
            "pinned Mathlib and archive dependency locks differ")
    for name, revision in mathlib_deps.items():
        checkout = mathlib / ".lake" / "packages" / name
        require(git(checkout, "rev-parse", "HEAD").decode().strip() == revision,
                f"installed dependency pin does not match for {name}")


def materialize(sources, output, manifest):
    require(manifest["revision"] == ARCHIVE, "input manifest uses a different archive")
    for item in manifest["local"]:
        relative = Path(item["path"])
        contents = git(sources, "show", f"{ARCHIVE}:{relative.as_posix()}")
        header = f"blob {len(contents)}\0".encode("ascii")
        require(hashlib.sha1(header + contents).hexdigest() == item["blob"],
                f"archive source blob mismatch for {relative}")
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(contents)


def check_cache(manifest, lean_path):
    for name in manifest["external"]:
        relative = Path(name.replace(".", "/")).with_suffix(".olean")
        require(any((Path(directory) / relative).is_file() for directory in lean_path.split(os.pathsep) if directory),
                f"missing pinned external compiler input {relative}")


def compile_sources(output, manifest, compiled, environment, jobs):
    def build(item, dependencies):
        for dependency in dependencies:
            dependency.result()
        path = Path(item["path"])
        print(f"Compiling {path}", flush=True)
        log = (output / path).with_suffix(".compile.log")
        command = ["lean", *OPTIONS, "--trust=0", f"--root={output}", "-o", str(path.with_suffix(".olean")), str(path)]
        with log.open("wb") as stream:
            result = subprocess.run(command, cwd=output, env=environment, stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(f"Lean failed compiling {path}\n{log.read_text()}")

    work = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for item in manifest["local"]:
            module = item["path"].removesuffix(".lean").replace("/", ".")
            if module not in compiled:
                imports = [work[name] for name in item["imports"] if name not in compiled]
                work[module] = pool.submit(build, item, imports)
        for future in work.values():
            future.result()
    compiled.update(work)


def receipt(kind, output, manifest, environment, compare):
    wrapper = WRAPPERS[kind]
    (output / wrapper).write_bytes((BUNDLE / wrapper).read_bytes())
    command = ["lean", *OPTIONS, f"--root={output}"]
    default = subprocess.check_output([*command, wrapper], cwd=output, env=environment, stderr=subprocess.STDOUT)
    trust_zero = subprocess.check_output([*command, "--trust=0", wrapper], cwd=output, env=environment, stderr=subprocess.STDOUT)
    require(default == trust_zero, f"{kind} default and zero-trust wrapper outputs differ")
    (output / f"{kind}-full-wrapper.log").write_bytes(default)
    lines = default.decode("utf-8").splitlines()
    prefix = "P19_IMPORT "
    import_lines = [line.split(prefix, 1)[1] for line in lines if prefix in line]
    closure = sorted(set(import_lines) - {manifest["root"]})
    require(manifest["root"] in import_lines and closure, f"missing {kind} compiler import closure")
    expected_local = {item["path"].removesuffix(".lean").replace("/", ".") for item in manifest["local"]}
    actual_local = {name for name in import_lines if name.startswith("Zeta23.")}
    require(expected_local == actual_local, f"{kind} exact-source list differs from the compiler import closure")
    closure_bytes = ("\n".join(closure) + "\n").encode("utf-8")
    (output / f"{kind}-import-closure.txt").write_bytes(closure_bytes)
    declarations = ("\n".join(line for line in lines if prefix not in line) + "\n").encode("utf-8")
    facts = {
        "archive": ARCHIVE,
        "toolchain": LEAN_VERSION,
        "mathlib": MATHLIB,
        "module": manifest["root"],
        "local_source_count": len(manifest["local"]),
        "direct_external_input_count": len(manifest["external"]),
        "transitive_import_count": len(closure),
        "transitive_import_sha256": hashlib.sha256(closure_bytes).hexdigest(),
        "wrapper_output_sha256": hashlib.sha256(default).hexdigest(),
        "theorem_receipt_sha256": hashlib.sha256(declarations).hexdigest(),
    }
    records = {f"{kind}-theorem-receipt.txt": declarations,
               f"{kind}-closure.json": (json.dumps(facts, indent=2) + "\n").encode("utf-8")}
    for name, data in records.items():
        (output / name).write_bytes(data)
        if compare:
            require(data == (BUNDLE / name).read_bytes(), f"replayed source evidence differs for {name}")
    print(f"Verified {kind}: {len(closure)} transitive imports", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--mathlib", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--kind", choices=[*WRAPPERS, "both"], default="both")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--compare", action="store_true", help="compare output with the recorded receipts")
    args = parser.parse_args()
    require(args.jobs > 0, "jobs must be positive")
    sources, mathlib, output = (path.resolve() for path in (args.sources, args.mathlib, args.output))
    output.mkdir(parents=True, exist_ok=True)
    check_pins(sources, mathlib)
    environment = os.environ.copy()
    environment.pop("LEAN_PATH", None)
    environment.pop("LEAN_SRC_PATH", None)
    lean_path = subprocess.check_output(
        ["lake", "env", "printenv", "LEAN_PATH"], cwd=mathlib, env=environment, text=True
    ).strip()
    environment["LEAN_PATH"] = str(output) + os.pathsep + lean_path
    compiled = set()
    for kind in (WRAPPERS if args.kind == "both" else [args.kind]):
        manifest = json.loads((BUNDLE / f"{kind}-inputs.json").read_bytes())
        check_cache(manifest, lean_path)
        materialize(sources, output, manifest)
        compile_sources(output, manifest, compiled, environment, args.jobs)
        receipt(kind, output, manifest, environment, args.compare)


if __name__ == "__main__":
    main()
