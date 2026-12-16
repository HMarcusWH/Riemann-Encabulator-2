"""Verify the checkout, manifests and core package links before preview fan-out."""

import argparse
from pathlib import Path
import re
import subprocess
import tomllib


ROOT = Path(__file__).resolve().parents[1]
CORE = "Cargo.toml"
VERIFIER = "companions/proof-verifier/Cargo.toml"
MANIFESTS = {
    "core": (CORE,),
    "proof-verifier": (CORE, VERIFIER),
    "analytical": (CORE, VERIFIER, "companions/analytic-core/Cargo.toml",
                   "profiles/finite-combinatorics/Cargo.toml", "companions/discovery/native/Cargo.toml"),
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def committed_bytes(commit, path):
    recorded = git("show", f"{commit}:{path}")
    if (ROOT / path).read_bytes() != recorded:
        raise ValueError(f"{path} differs from the candidate's committed bytes")
    return recorded.decode("utf-8")


def check(candidate, lane):
    if not re.fullmatch(r"[a-f0-9]{40}", candidate):
        raise ValueError("the candidate must be a full Git commit hash")
    head, tree = git("rev-parse", "HEAD", "HEAD^{tree}").decode("ascii").splitlines()
    if head != candidate:
        raise ValueError(f"checkout {head} differs from candidate {candidate}")
    for path in MANIFESTS[lane]:
        package = tomllib.loads(committed_bytes(candidate, path))["package"]
        lock = str(Path(path).with_name("Cargo.lock").as_posix())
        packages = tomllib.loads(committed_bytes(candidate, lock))["package"]
        if sum((row["name"], row["version"]) == (package["name"], package["version"])
               and "source" not in row for row in packages) != 1:
            raise ValueError(f"{lock} does not lock the selected package")
    if lane == "core":
        from check_docs import inventory
        from check_markdown_links import check_core_links

        count = check_core_links(ROOT, inventory(ROOT))
        print(f"Checked {count} local links in the proposed core package")
    print(f"Preview {lane} candidate {candidate} tree {tree}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate")
    parser.add_argument("lane", choices=MANIFESTS)
    args = parser.parse_args()
    check(args.candidate, args.lane)
