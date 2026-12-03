"""Package all six opt-in Rust profiles and replay an independent, offline consumer."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import tomllib


ROOT = Path(__file__).resolve().parents[1]
PINNED = "1.85.1"
MSRV = "1.85.0"
PROFILES = (
    "integer-lattice", "arbitrary-precision", "exact-complex", "finite-combinatorics",
    "multivariate", "validated-real",
)
ARBITRARY = ROOT / "profiles/arbitrary-precision/Cargo.toml"
PROBE = "encabulator-profile-probe"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def toml(path):
    with path.open("rb") as source:
        return tomllib.load(source)


def run(args, cwd, env=None, capture=False):
    return subprocess.run(
        list(map(str, args)), cwd=cwd, check=True, env=env, encoding="utf-8",
        stdout=subprocess.PIPE if capture else None,
    ).stdout


def stage(archive, vendor, identity, commit):
    with tarfile.open(archive, "r:gz") as packed:
        members = packed.getmembers()
        names = [entry.name for entry in members]
        require(len(names) == len(set(names)) and all(
            name.startswith(identity + "/") for name in names
        ), "unexpected archive root or duplicate member")
        require(all(entry.isfile() or entry.isdir() for entry in members), "non-file crate member")
        packed.extractall(vendor, filter="data")
    crate = vendor / identity
    vcs = json.loads((crate / ".cargo_vcs_info.json").read_text(encoding="utf-8"))
    require(vcs["git"]["sha1"] == commit and not vcs["git"].get("dirty"), "wrong crate VCS identity")
    # Cargo's directory source checks both the archive checksum and member digests.
    files = {path.relative_to(crate).as_posix(): digest(path)
             for path in sorted(crate.rglob("*")) if path.is_file()}
    require(".cargo-checksum.json" not in files, "unexpected packaged source metadata")
    (crate / ".cargo-checksum.json").write_text(
        json.dumps({"package": digest(archive), "files": files}, sort_keys=True), encoding="utf-8"
    )
    return crate


def replay_checkout_guide(work, env):
    guide = (ROOT / "docs/OPTIONAL_PROFILE_PACKAGES.md").read_text(encoding="utf-8")
    blocks = {}
    for language in ("rust", "toml"):
        matches = re.findall(r"^```" + language + r"\n(.*?)^```$", guide, re.MULTILINE | re.DOTALL)
        require(len(matches) == 1, f"expected one {language} example in the profile consumer guide")
        blocks[language] = matches[0]

    # Reproduce the documented sibling layout even when the real checkout has another name.
    snapshot = work / "guide-source.tar"
    run(["git", "archive", "--format=tar", "--output", snapshot, "HEAD", "--",
         "Cargo.toml", "Cargo.lock", "README.md", "src", "profiles/finite-combinatorics"], ROOT)
    with tarfile.open(snapshot, "r:") as source:
        source.extractall(work / "Riemann-Encabulator-2", filter="data")

    app = work / "guide-consumer"
    (app / "src").mkdir(parents=True)
    (app / "src/main.rs").write_text(blocks["rust"], encoding="utf-8")
    (app / "Cargo.toml").write_text(
        '[package]\nname = "guide-consumer"\nversion = "0.0.0"\nedition = "2021"\n\n' + blocks["toml"],
        encoding="utf-8",
    )
    run(["cargo", "+" + PINNED, "generate-lockfile", "--offline"], app, env)
    run(["cargo", "+" + PINNED, "run", "--offline", "--locked"], app, env)


def replay(work, evidence):
    vendor = work / "vendor"
    run(["cargo", "+" + PINNED, "vendor", "--manifest-path", ARBITRARY, "--offline",
         "--locked", "--versioned-dirs", vendor], work)
    home = work / "cargo-home"
    home.mkdir()
    (home / "config.toml").write_text(
        '[source.crates-io]\nreplace-with = "extracted"\n[source.extracted]\ndirectory = '
        + json.dumps(vendor.as_posix()) + "\n", encoding="utf-8",
    )
    target = work / "target"
    env = {**os.environ, "CARGO_HOME": str(home), "CARGO_TARGET_DIR": str(target),
           "CARGO_NET_OFFLINE": "true"}
    commit = run(["git", "rev-parse", "HEAD"], ROOT, capture=True).strip()
    external = toml(ARBITRARY.with_name("Cargo.lock"))["package"]
    expected = {(row["name"], row["version"]): row["checksum"] for row in external if "source" in row}
    archives = []
    dependencies = []
    roots = [ROOT] + [ROOT / "profiles" / profile for profile in PROFILES]
    for package_root in roots:
        manifest = package_root / "Cargo.toml"
        package = toml(manifest)["package"]
        name, version = package["name"], package["version"]
        identity = name + "-" + version
        run(["cargo", "+" + PINNED, "package", "--manifest-path", manifest,
             "--offline", "--locked", "--no-verify"], work, env)
        archive = target / "package" / (identity + ".crate")
        crate = stage(archive, vendor, identity, commit)
        require((crate / "Cargo.toml.orig").read_bytes() == manifest.read_bytes(),
                "archived original manifest differs from checkout")
        if manifest != ARBITRARY:
            run(["cargo", "+" + PINNED, "check", "--manifest-path", crate / "Cargo.toml",
                 "--offline", "--locked", "--lib", "--target", "thumbv7em-none-eabi"], work, env)
        expected[(name, version)] = digest(archive)
        archives.append({
            "name": name, "version": version, "file": archive.name, "sha256": digest(archive),
            "bytes": archive.stat().st_size, "sourceLockSha256": digest(package_root / "Cargo.lock"),
            "packagedLockSha256": digest(crate / "Cargo.lock"), "embeddedChecked": manifest != ARBITRARY,
        })
        if package_root != ROOT:
            dependencies.append(f'{name} = "={version}"')

    consumer = work / "consumer"
    (consumer / "src").mkdir(parents=True)
    shutil.copyfile(ROOT / "verification/profile_package_consumer.rs", consumer / "src/main.rs")
    (consumer / "Cargo.toml").write_text(
        f'[package]\nname = "{PROBE}"\nversion = "0.0.0"\nedition = "2021"\npublish = false\n'
        + "\n[dependencies]\n" + "\n".join(dependencies) + "\n", encoding="utf-8",
    )
    run(["cargo", "+" + PINNED, "generate-lockfile", "--offline"], consumer, env)
    packages = toml(consumer / "Cargo.lock")["package"]
    resolved = {(p["name"], p["version"]): p["checksum"] for p in packages if "source" in p}
    require(resolved == expected and len(packages) == len(expected) + 1,
            "consumer dependency versions or archive checksums differ from the selected closure")
    for toolchain, flags in [(MSRV, []), (PINNED, ["--release"])]:
        result = run(["cargo", "+" + toolchain, "run", "--offline", "--locked", *flags],
                     consumer, env, capture=True)
        require(result.strip() == "six staged profile consumers passed", "consumer did not finish")

    replay_checkout_guide(work, env)
    evidence.mkdir(parents=True)
    for archive in archives:
        shutil.copyfile(target / "package" / archive["file"], evidence / archive["file"])
    shutil.copyfile(consumer / "Cargo.lock", evidence / "consumer.Cargo.lock")
    report = {
        "format": "encabulator-profile-package-replay-v1", "status": "technical-preview",
        "commit": commit, "archives": archives, "consumerLockSha256": digest(consumer / "Cargo.lock"),
        "consumerSourceSha256": digest(consumer / "src/main.rs"),
        "builds": {profile: run(["rustc", "+" + version, "-vV"], work, env, capture=True)
                   for profile, version in (("debug", MSRV), ("release", PINNED))},
    }
    (evidence / "replay.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="encab-packages-") as directory:
        replay(Path(directory), args.out.resolve())
