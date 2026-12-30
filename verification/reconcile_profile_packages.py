"""Reconcile all candidate release archives and offline consumer identities across CI hosts."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile

from replay_mathematical_companions import consumer_source
from replay_profile_packages import (
    MSRV, PINNED, RELEASE, ROOT, check_synthetic_builds, digest, release_members, require,
)


HOSTS = {
    "ubuntu-latest": "x86_64-unknown-linux-gnu",
    "windows-latest": "x86_64-pc-windows-msvc",
}
# Also allow a standalone local archive audit on native Apple silicon.
LOCAL_HOSTS = {**HOSTS, "macos-15": "aarch64-apple-darwin"}


def unique_fields(pairs):
    fields = dict(pairs)
    require(len(fields) == len(pairs), "duplicate host receipt field")
    return fields


def check_host(path, host, commit, probe, expected):
    require(host in LOCAL_HOSTS, "unexpected staging host")
    report = json.loads((path / "replay.json").read_bytes(), object_pairs_hook=unique_fields)
    require((report["format"], report["status"], report["commit"]) ==
            ("encabulator-profile-package-replay-v1", "technical-preview", commit), "unexpected host receipt")
    require(report["consumerSourceSha256"] == probe, "changed external consumer probe")
    lock = digest(path / "consumer.Cargo.lock")
    require(lock == report["consumerLockSha256"], "incorrect consumer lock digest")
    expected_members = set(expected) | {"replay.json", "consumer.Cargo.lock", "footprint.json"}
    require({p.name for p in path.iterdir()} == expected_members, "wrong host artifact members")
    synthetic = report.get("syntheticIntegers")
    check_synthetic_builds(synthetic)
    for mode, version in (("debug", MSRV), ("release", PINNED)):
        lines = report["builds"][mode].splitlines()
        require([x for x in lines if x.startswith("host:")] == [f"host: {LOCAL_HOSTS[host]}"]
                and [x for x in lines if x.startswith("release:")] == [f"release: {version}"],
                "compiler host or version mismatch")
    rows = report["archives"]
    require(len(rows) == len(expected) and {r["file"] for r in rows} == set(expected),
            "duplicate, missing or substituted package record")
    footprints = {}
    for item in rows:
        filename = item["file"]
        name, version, original_lock, embedded = expected[filename]
        archive = path / filename
        require((item["name"], item["version"], item["sourceLockSha256"], item["embeddedChecked"]) ==
                (name, version, original_lock, embedded), "archive origin or profile mismatch")
        require(item["bytes"] == archive.stat().st_size and item["sha256"] == digest(archive),
                "incorrect raw archive size or SHA-256")
        with tarfile.open(archive, "r:gz") as packed:
            footprints[filename] = {"bytes": item["bytes"], "members": len(packed.getmembers())}
            prefix = f"{name}-{version}/"
            lock_member = packed.extractfile(prefix + "Cargo.lock")
            require(lock_member is not None, "missing packaged lock")
            require(hashlib.file_digest(lock_member, "sha256").hexdigest() == item["packagedLockSha256"],
                    "incorrect packaged lock digest")
            vcs_member = packed.extractfile(prefix + ".cargo_vcs_info.json")
            require(vcs_member is not None, "missing packaged commit")
            identity = json.load(vcs_member)["git"]
            require(identity["sha1"] == commit and not identity.get("dirty"),
                    "packaged commit differs from run")
    footprint = json.loads((path / "footprint.json").read_bytes())
    require((footprint["format"], footprint["commit"], footprint["releaseManifestSha256"]) ==
            ("encabulator-package-footprint-v1", commit, digest(RELEASE)), "incorrect package footprint identity")
    require(footprint["archives"] == footprints and footprint["totalArchiveBytes"] ==
            sum(row["bytes"] for row in rows), "incorrect package footprint inventory")
    timings = footprint["consumerWallNs"]
    require(set(timings) == {"debug", "release"}
            and all(type(value) is int and value > 0 for value in timings.values()), "invalid consumer timing")
    return {"archives": sorted(rows, key=lambda row: row["file"]), "consumerLockSha256": lock,
            "syntheticIntegers": synthetic}, footprint


def reconcile(directory, commit, run, attempt, output):
    dirs = {host: f"optional-profile-packages-{host}-{commit}-{run}-{attempt}" for host in HOSTS}
    require({p.name for p in directory.iterdir()} == set(dirs.values()), "wrong host or run artifact set")
    probe = hashlib.sha256(consumer_source()).hexdigest()
    expected = {}
    version, members = release_members()
    for manifest, name, embedded in members:
        expected[f"{name}-{version}.crate"] = (
            name, version, digest(manifest.with_name("Cargo.lock")), embedded,
        )
    reports = {host: check_host(directory / label, host, commit, probe, expected)
               for host, label in dirs.items()}
    results = [receipt for receipt, _ in reports.values()]
    require(all(result == results[0] for result in results[1:]),
            "cross-host package, consumer lock or synthetic evidence drift")
    output.mkdir(parents=True, exist_ok=False)
    for filename in expected:
        shutil.copyfile(directory / dirs["ubuntu-latest"] / filename, output / filename)
    (output / "profile-package-footprints.json").write_text(
        json.dumps({host: footprint for host, (_, footprint) in reports.items()}, indent=2) + "\n",
        encoding="utf-8",
    )
    return {"format": "encabulator-profile-package-reconciliation-v1", "status": "technical-preview",
            "commit": commit, "run": run, "attempt": attempt, "hosts": sorted(HOSTS),
            "consumerSourceSha256": probe, **results[0]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--attempt", required=True)
    parser.add_argument("--out", type=Path, required=True, help="fresh directory for the candidate archives and summary")
    args = parser.parse_args()
    result = reconcile(args.artifacts, args.commit, args.run, args.attempt, args.out)
    (args.out / "profile-package-summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
