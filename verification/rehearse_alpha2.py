"""Rehearse release order and package contents offline from the reconciled alpha.2 archives."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tomllib

from reconcile_profile_packages import HOSTS, unique_fields
from replay_profile_packages import RELEASE, ROOT, digest, release_members, require, toml


VERSION = "2.0.0-alpha.2"
REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"


def check_lock(lock, source, name, prior):
    """Replace only sibling path entries with checksums of earlier staged archives."""
    dependencies = []
    for row in source["package"]:
        if row["name"] == name:
            require(row["version"] == VERSION and "source" not in row, "unexpected owner in source lock")
        elif "source" not in row:
            dependency = row["name"]
            require(dependency in prior and row["version"] == VERSION,
                    f"{name} requires {dependency} earlier in release order")
            dependencies.append(dependency)
            row.update(source=REGISTRY, checksum=prior[dependency])
        else:
            require(row["source"] == REGISTRY and "checksum" in row, "unexpected external dependency")
    require(source == lock, f"{name} normalized Cargo.lock differs from staged dependencies")
    return dependencies


def check_blob(blobs, path, data):
    # Compare raw source members to Git objects without trusting archive paths on disk.
    oid = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    require(blobs.get(path.as_posix()) == oid, f"content differs from candidate: {path}")


def inspect_crate(archive, manifest, row, commit, blobs, prior):
    name = row["name"]
    base = manifest.relative_to(ROOT).parent
    lock_path = manifest.with_name("Cargo.lock")
    require(archive.stat().st_size == row["bytes"] and digest(archive) == row["sha256"]
            and digest(lock_path) == row["sourceLockSha256"], f"archive or source lock drift for {name}")
    check_blob(blobs, base / "Cargo.lock", lock_path.read_bytes())
    metadata = {}
    seen = set()
    with tarfile.open(archive, "r:gz") as packed:
        for member in packed:
            prefix, _, filename = member.name.partition("/")
            require(member.isfile() and prefix == archive.stem and filename and filename not in seen
                    and ".." not in Path(filename).parts and not Path(filename).is_absolute(),
                    f"invalid crate member {member.name}")
            seen.add(filename)
            data = packed.extractfile(member).read()
            if filename in {"Cargo.lock", "Cargo.toml", ".cargo_vcs_info.json"}:
                metadata[filename] = data
            else:
                check_blob(blobs, base / ("Cargo.toml" if filename == "Cargo.toml.orig" else filename), data)
    require({"Cargo.toml.orig", "src/lib.rs"} <= seen, "missing original manifest or library")
    vcs = json.loads(metadata[".cargo_vcs_info.json"], object_pairs_hook=unique_fields)
    require(vcs == {"git": {"sha1": commit}, "path_in_vcs": "/".join(base.parts)}, "wrong package VCS origin")
    require(hashlib.sha256(metadata["Cargo.lock"]).hexdigest() == row["packagedLockSha256"],
            "packaged lock digest differs from reconciliation")
    dependencies = check_lock(tomllib.loads(metadata["Cargo.lock"].decode()), toml(lock_path), name, prior)
    normalized = tomllib.loads(metadata["Cargo.toml"].decode())
    package = normalized["package"]
    require((package["name"], package["version"], package["publish"]) ==
            (name, VERSION, ["crates-io"]), "wrong normalized package identity")
    expected = {}
    for alias, dep in toml(manifest).get("dependencies", {}).items():
        spec = {"version": dep} if isinstance(dep, str) else dep
        if spec.pop("path", None) is not None:
            require(spec.get("package", alias) in dependencies and spec["version"] == "=" + VERSION,
                    f"wrong internal dependency {alias}")
        expected[alias] = spec
    require(normalized.get("dependencies", {}) == expected, "normalized package dependencies changed")
    return dependencies


def rehearse(directory, commit, run, attempt):
    head, tree = subprocess.check_output(["git", "rev-parse", "HEAD", "HEAD^{tree}"],
                                         cwd=ROOT, text=True).splitlines()
    require(head == commit, "candidate differs from checkout")
    index = subprocess.check_output(["git", "ls-tree", "-r", "-z", commit], cwd=ROOT)
    blobs = {}
    for entry in index.decode().split("\0"):
        if entry:
            info, path = entry.split("\t", 1)
            blobs[path] = info.split()[2]
    check_blob(blobs, RELEASE.relative_to(ROOT), RELEASE.read_bytes())
    version, members = release_members()
    require(version == VERSION and len(members) == 9, "expected the nine alpha.2 packages")
    summary = directory / "profile-package-summary.json"
    receipt = json.loads(summary.read_bytes(), object_pairs_hook=unique_fields)
    require((receipt["format"], receipt["status"], receipt["hosts"], receipt["commit"],
             receipt["run"], receipt["attempt"]) == ("encabulator-profile-package-reconciliation-v1",
             "technical-preview", sorted(HOSTS), commit, run, attempt), "reconciliation identity differs")
    rows = {row["name"]: row for row in receipt["archives"]}
    require(len(receipt["archives"]) == len(members) and set(rows) == {name for _, name, _ in members},
            "archive set differs from release manifest")
    require({p.name for p in directory.glob("*.crate")} == {f"{name}-{VERSION}.crate" for name in rows},
            "missing or unexpected staged archive")
    prior = {}
    order = []
    for manifest, name, embedded in members:
        row = rows[name]
        filename = f"{name}-{VERSION}.crate"
        require((row["version"], row["file"]) == (VERSION, filename) and row["embeddedChecked"] is embedded,
                "unexpected package record")
        dependencies = inspect_crate(directory / filename, manifest, row, commit, blobs, prior)
        prior[name] = row["sha256"]
        order.append({"name": name, "sha256": row["sha256"], "requires": dependencies,
                      "packagedLockSha256": row["packagedLockSha256"]})
    return {"format": "encabulator-alpha2-dry-run-v1", "publicationAuthorized": False, "version": VERSION,
            "commit": commit, "tree": tree, "run": run, "attempt": attempt, "releaseManifestSha256": digest(RELEASE),
            "summarySha256": digest(summary), "order": order}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--attempt", required=True)
    args = parser.parse_args()
    print(json.dumps(rehearse(args.artifacts, args.commit, args.run, args.attempt), indent=2))
