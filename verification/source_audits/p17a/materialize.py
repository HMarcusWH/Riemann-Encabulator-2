"""Rebuild a recorded Zeta23 Lean source closure in the current scratch directory."""

import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


MODULE = re.compile(r"Zeta23(?:\.[A-Za-z0-9_]+)+")
GIT_SHA = re.compile(r"[0-9a-f]{40}")
LEAN_OPTIONS = ("-Dpp.unicode.fun=true", "-DrelaxedAutoImplicit=false", "-DmaxHeartbeats=800000")


def source_order(root, imports):
    seen = set()
    visiting = set()
    ordered = []

    def visit(name):
        if name in seen:
            return
        if name in visiting or name not in imports:
            raise ValueError(f"invalid import graph at {name}")
        visiting.add(name)
        for dependency in imports[name]:
            visit(dependency)
        visiting.remove(name)
        seen.add(name)
        ordered.append(name)

    visit(root)
    if seen != set(imports):
        raise ValueError("manifest lists disconnected source files")
    return ordered


def source_path(module):
    return Path(module.replace(".", "/") + ".lean")


def materialize(root_url, module, expected):
    if not MODULE.fullmatch(module) or not GIT_SHA.fullmatch(expected):
        raise ValueError(f"invalid source entry for {module}")
    path = source_path(module)
    if path.exists():
        source = path.read_bytes()
    else:
        source = subprocess.check_output(
            ["curl", "-fsSL", "--retry", "2", "--max-time", "30", f"{root_url}/{path.as_posix()}"]
        )
    header = f"blob {len(source)}\0".encode("ascii")
    if hashlib.sha1(header + source).hexdigest() != expected:
        raise ValueError(f"unexpected Git blob identity for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(source)


def main(manifest_path):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    revision = manifest["revision"]
    if not GIT_SHA.fullmatch(revision):
        raise ValueError("the archive revision must be an exact Git commit")
    ordered = source_order(manifest["root_module"], manifest["local"])
    blobs = manifest["blobs"]
    if set(blobs) != set(ordered):
        raise ValueError("source identities differ from the import graph")
    root_url = "https://raw.githubusercontent.com/HMarcusWH/zeta-23-lean/" + revision
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda name: materialize(root_url, name, blobs[name]), ordered))

    for module in ordered:
        source = source_path(module)
        print(f"Compiling {source}", flush=True)
        subprocess.run(
            ["lean", *LEAN_OPTIONS, f"--root={Path.cwd()}", "-o", str(source.with_suffix(".olean")), str(source)],
            check=True,
        )


if __name__ == "__main__":
    main(sys.argv[1])
