"""Package the current release crates and replay isolated offline Cargo consumers."""

import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from time import perf_counter_ns
import tomllib

from release_identity import MANIFEST
from replay_mathematical_companions import COMPANIONS, consumer_source


ROOT = Path(__file__).resolve().parents[1]
PINNED = "1.100.1"
MSRV = "1.85.0"
PROFILES = (
    "integer-lattice", "arbitrary-precision", "exact-complex", "finite-combinatorics",
    "multivariate", "validated-real",
)
ARBITRARY = ROOT / "profiles/arbitrary-precision/Cargo.toml"
VERIFIER = ROOT / "companions/proof-verifier/Cargo.toml"
ANALYTIC = ROOT / "companions/analytic-core/Cargo.toml"
RELEASE = ROOT / MANIFEST
FAMILY = "riemann-encabulator-2"
REPOSITORY = "https://github.com/HMarcusWH/Riemann-Encabulator-2"
PROBE = "encabulator-profile-probe"
# Exact call counts of the fixed public fixtures, in consumer execution order.
SYNTHETIC_CALLS = {16: 196, 24: 3592, 32: 53188, 64: 4096, 128: 4096, 256: 4096, 512: 4096}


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


def check_synthetic_rows(rows):
    require(isinstance(rows, list) and len(rows) == len(SYNTHETIC_CALLS), "wrong synthetic width count")
    for row, (bits, calls) in zip(rows, SYNTHETIC_CALLS.items(), strict=True):
        baseline = "VERIFIED_TOY_FACTOR" if bits <= 32 else "OPEN_BUDGET_EXHAUSTED"
        maximum = (1 << bits) - 1
        # A positive divisor gives the same Euclidean remainder in both languages.
        # With a negative divisor only compare the exactly divisible case.
        quotient, remainder = divmod(-maximum, 2)
        fraction = Fraction(maximum - 1, -6)
        require(isinstance(row, dict) and type(row.get("bits")) is int
                and isinstance(row.get("integer"), dict) and type(row["integer"].get("baseline_calls")) is int
                and row == {
                    "bits": bits,
                    "boundary": {"exact_limit": "PASS", "one_bit_over": "PASS", "signed": "PASS",
                                 "work_limit": "PASS", "failed_charge": "PASS", "invalid_input": "PASS"},
                    "arithmetic": {
                        "min": str(-maximum), "quotient": str(quotient), "remainder": str(remainder),
                        "exact": str((maximum - 1) // -2),
                        "fraction": f"{fraction.numerator}/{fraction.denominator}", "zero": "0/1",
                        "signed_over": "Capacity", "underflow": "Capacity",
                        "zero_denominator": "DivisionByZero", "oversized_ratio": "Capacity",
                        "refused": "WorkLimitExceeded",
                    },
                    "integer": {"shared_factor": "VERIFIED", "coprime_control": "PASS",
                                "capacity_control": "PASS", "baseline": baseline, "baseline_calls": calls},
                }, f"invalid synthetic evidence at {bits} bits")


def check_synthetic_builds(builds):
    require(isinstance(builds, dict) and set(builds) == {"debug", "release"},
            "wrong synthetic build coverage")
    for rows in builds.values():
        check_synthetic_rows(rows)
    require(builds["debug"] == builds["release"], "cross-build synthetic outcome drift")


def synthetic_rows(stderr):
    def fields(line, marker):
        kind, *items = line.split(" ")
        require(kind == marker, f"expected {marker}")
        values = {}
        for item in items:
            key, separator, value = item.partition("=")
            require(key and separator and value and key not in values, f"invalid or duplicate {marker} field")
            values[key] = value
        return values

    def number(values, key):
        text = values.pop(key, "")
        require(re.fullmatch(r"0|[1-9][0-9]*", text), f"invalid synthetic {key}")
        return int(text)

    lines = [line for line in stderr.splitlines() if line.lstrip().startswith("SYNTHETIC_")]
    require(len(lines) == 3 * len(SYNTHETIC_CALLS), "missing or extra synthetic probe lines")
    rows = []
    for first, second, third in zip(lines[::3], lines[1::3], lines[2::3], strict=True):
        boundary = fields(first, "SYNTHETIC_BOUNDARY")
        arithmetic = fields(second, "SYNTHETIC_ARITHMETIC")
        integer = fields(third, "SYNTHETIC_INTEGER")
        bits = number(boundary, "bits")
        require(number(integer, "bits") == number(arithmetic, "bits") == bits,
                "synthetic row widths differ")
        integer["baseline_calls"] = number(integer, "baseline_calls")
        # Host clocks may report zero. Validate their shape but keep them out of replay identity.
        number(integer, "gcd_wall_ns")
        number(integer, "baseline_wall_ns")
        rows.append({"bits": bits, "boundary": boundary, "arithmetic": arithmetic, "integer": integer})
    check_synthetic_rows(rows)
    return rows


def run_consumer(consumer, env, toolchain, flags):
    start = perf_counter_ns()
    result = subprocess.run(["cargo", "+" + toolchain, "run", "--offline", "--locked", *flags],
                            cwd=consumer, env=env, capture_output=True, encoding="utf-8", errors="replace")
    elapsed = perf_counter_ns() - start
    sys.stderr.write(result.stderr)
    result.check_returncode()
    require(result.stdout.strip() == "staged profile and analytic consumers passed", "consumer did not finish")
    return synthetic_rows(result.stderr), elapsed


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


def readme_programs(name, text):
    programs = re.findall(r"^`{3}rust\n(.*?)^`{3}$", text, re.S | re.M)
    expected = 2 if name == FAMILY + "-validated-real" else 1
    require(len(programs) == len(set(programs)) == expected and
            all("fn main()" in source for source in programs),
            f"expected {expected} distinct runnable Rust examples in {name}")
    return programs


def replay_packaged_examples(consumer, vendor, version, members, env):
    """Run each profile and mathematical library README against the unpacked candidate."""
    examples = consumer / "examples"
    examples.mkdir()
    for manifest, name, _ in members:
        # The core recipes and standalone verifier have dedicated consumer replays.
        if manifest.parent == ROOT or manifest == VERIFIER:
            continue
        readme = vendor / f"{name}-{version}" / "README.md"
        programs = readme_programs(name, readme.read_text(encoding="utf-8"))
        stem = name.removeprefix(FAMILY + "-").replace("-", "_")
        for index, source in enumerate(programs, 1):
            example = stem if index == 1 else f"{stem}_{index}"
            (examples / (example + ".rs")).write_text(source, encoding="utf-8")
            run(["cargo", "+" + MSRV, "run", "--offline", "--locked", "--example", example], consumer, env)
        print(f"Packaged README passed for {name}", flush=True)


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
         "Cargo.toml", "Cargo.lock", "README.md", "CRATE.md", "src", "profiles/finite-combinatorics"], ROOT)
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


def offline_source(work, manifest):
    work.mkdir(parents=True, exist_ok=True)
    vendor = work / "vendor"
    run(["cargo", "+" + PINNED, "vendor", "--manifest-path", manifest, "--offline",
         "--locked", "--versioned-dirs", vendor], work)
    home = work / "cargo-home"
    home.mkdir()
    (home / "config.toml").write_text(
        '[source.crates-io]\nreplace-with = "extracted"\n[source.extracted]\ndirectory = '
        + json.dumps(vendor.as_posix()) + "\n", encoding="utf-8",
    )
    return vendor, {**os.environ, "CARGO_HOME": str(home), "CARGO_TARGET_DIR": str(work / "target"),
                    "CARGO_NET_OFFLINE": "true"}


def check_consumer_pins(version, root=ROOT):
    """Keep local consumers on the staged API while preserving their own package versions."""
    mcp_components = (*PROFILES, "analytic-core", *COMPANIONS.values())
    for path, names in [
        ("companions/discovery/native/Cargo.lock", [FAMILY, FAMILY + "-finite-combinatorics"]),
        ("companions/solver/Cargo.lock", [FAMILY, FAMILY + "-arbitrary-precision",
                                         FAMILY + "-exact-complex", FAMILY + "-validated-real"]),
        ("companions/mcp/native/Cargo.lock", [FAMILY] + [FAMILY + "-" + slug for slug in mcp_components]),
        ("verification/native_analytic_reference/Cargo.lock", [FAMILY, FAMILY + "-validated-real"]),
    ]:
        rows = toml(root / path)["package"]
        pins = sorted((item["name"], item["version"]) for item in rows
                      if item["name"] in names and "source" not in item)
        require(pins == [(name, version) for name in sorted(names)], f"stale consumer release pin in {path}")
    for path in ["verification/epochs/production-selection.json", "verification/release_scope.json"]:
        require(json.loads((root / path).read_bytes())["candidate_version"] == version,
                f"stale production candidate in {path}")


def check_registry_page(package, library, text):
    """Check the actual page Cargo sends to crates.io, including its registry links."""
    name, version = package["name"], package["version"]
    label = f"{name} registry README"
    require(package.get("readme") == "CRATE.md", f"{label} must use CRATE.md")
    blocks = re.findall(r"^`{3}toml\n(.*?)^`{3}$", text, re.S | re.M)
    require(len(blocks) == 1 and tomllib.loads(blocks[0]) == {name: "=" + version},
            f"{label} must pin its own package and version")
    require(set(re.findall(r"\b\d+\.\d+\.\d+-alpha\.\d+\b", text)) == {version},
            f"{label} contains a stale version")
    links = set(re.findall(r"\]\(([^)]+)\)", text))
    registry = {f"https://crates.io/crates/{crate}/{version}" for crate in (name, FAMILY)}
    require({url for url in links if url.startswith("https://crates.io/")} == registry,
            f"{label} has missing or unversioned crates.io links")
    require(f"https://docs.rs/{name}/{version}/{library}/" in links and
            all(url.startswith("https://") for url in links), f"{label} requires versioned API and absolute links")
    programs = re.findall(r"^`{3}rust\n(.*?)^`{3}$", text, re.S | re.M)
    require(len(programs) == 1 and "fn main()" in programs[0], f"{label} must have one Rust program")
    if name in {FAMILY + "-proof-verifier", FAMILY + "-analytic-core"}:
        require(f'cargo install --locked --version "={version}" {name}' in text.splitlines(),
                f"{label} has a stale install command")
    return programs[0]


def replay_registry_example(crate, work, env):
    manifest = toml(crate / "Cargo.toml")
    package = manifest["package"]
    name, version = package["name"], package["version"]
    code = check_registry_page(package, manifest["lib"]["name"], (crate / "CRATE.md").read_text(encoding="utf-8"))
    consumer = work / ("readme-" + name)
    (consumer / "src").mkdir(parents=True)
    (consumer / "Cargo.toml").write_text(
        f'[package]\nname = "readme-{name}"\nversion = "0.0.0"\nedition = "2021"\n'
        f'[dependencies]\n{name} = "={version}"\n', encoding="utf-8")
    (consumer / "src/main.rs").write_text(code, encoding="utf-8")
    run(["cargo", "+" + MSRV, "generate-lockfile", "--offline"], consumer, env)
    run(["cargo", "+" + MSRV, "run", "--offline", "--locked"], consumer, env)
    print(f"Registry README passed for {name}", flush=True)


def release_members():
    release = json.loads(RELEASE.read_bytes())
    version = toml(ROOT / "Cargo.toml")["package"]["version"]
    require((release["format"], release["version"]) ==
            ("encabulator-release-packages-v1", version), "wrong candidate release manifest")
    require(f"version: {version}" in (ROOT / "CITATION.cff").read_text(encoding="utf-8").splitlines(),
            "citation version differs from candidate")
    check_consumer_pins(version)
    rows = release["packages"]
    paths = {ROOT / "Cargo.toml", VERIFIER, ANALYTIC, *COMPANIONS} | {
        ROOT / "profiles" / profile / "Cargo.toml" for profile in PROFILES
    }
    require(len(rows) == len(paths) and {ROOT / row["manifest"] for row in rows} == paths,
            "duplicate, missing or unexpected release package manifest")
    require(len({row["name"] for row in rows}) == len(rows), "duplicate release package name")
    members = []
    staged = set()
    for row in rows:
        manifest = ROOT / row["manifest"]
        package = toml(manifest)["package"]
        require((package["name"], package["version"], package["publish"]) ==
                (row["name"], version, ["crates-io"]), f"incorrect candidate package identity {manifest}")
        check_registry_page(package, toml(manifest)["lib"]["name"],
                            manifest.with_name("CRATE.md").read_text(encoding="utf-8"))
        if manifest in COMPANIONS:
            require(package["name"] == FAMILY + "-" + COMPANIONS[manifest],
                    f"wrong mathematical companion for {manifest}")
        embedded = manifest not in {ARBITRARY, VERIFIER, ANALYTIC, *COMPANIONS}
        require(row["embedded"] is embedded, f"embedded portability coverage differs for {manifest}")
        require(manifest.with_name("Cargo.lock").is_file(), f"missing release lock for {manifest}")
        lock = toml(manifest.with_name("Cargo.lock"))["package"]
        if manifest in COMPANIONS:
            require(len(lock) == 1, f"mathematical companion must be standalone: {manifest}")
        local = [item for item in lock if "source" not in item]
        require(sum(item["name"] == package["name"] for item in local) == 1
                and all(item["version"] == version and item["name"] in staged | {package["name"]}
                        for item in local), f"stale lock owner or dependency out of order for {manifest}")
        staged.add(package["name"])
        members.append((manifest, row["name"], embedded))
    return version, members


def package_release(manifest, name, version, embedded, package_names, commit, evidence, work, vendor, env):
    identity = name + "-" + version
    run(["cargo", "+" + PINNED, "package", "--manifest-path", manifest,
         "--offline", "--locked"], work, env)
    archive = Path(env["CARGO_TARGET_DIR"]) / "package" / (identity + ".crate")
    crate = stage(archive, vendor, identity, commit)
    require((crate / "Cargo.toml.orig").read_bytes() == manifest.read_bytes(),
            "archived original manifest differs from checkout")
    normalized = toml(crate / "Cargo.toml")
    package = normalized["package"]
    require((package["name"], package["version"], package["repository"], package["license"]) ==
            (name, version, REPOSITORY, "Apache-2.0"), "normalized release package identity changed")
    require((crate / "CRATE.md").read_bytes() == manifest.with_name("CRATE.md").read_bytes(),
            f"packaged registry README differs from checkout for {name}")
    replay_registry_example(crate, work, env)
    for alias, dependency in normalized.get("dependencies", {}).items():
        require(not {"git", "path", "registry", "registry-index"} & dependency.keys(),
                f"dependency {alias} must resolve through crates.io")
        actual = dependency.get("package", alias)
        if actual.startswith("riemann-encabulator"):
            require(actual in package_names and dependency["version"] == "=" + version,
                    f"dependency {actual} must select the exact released package")
    if embedded:
        run(["cargo", "+" + PINNED, "check", "--manifest-path", crate / "Cargo.toml",
             "--offline", "--locked", "--lib", "--target", "thumbv7em-none-eabi"], work, env)
    shutil.copyfile(archive, evidence / archive.name)
    return {
        "name": name, "version": version, "file": archive.name, "sha256": digest(archive),
        "bytes": archive.stat().st_size, "sourceLockSha256": digest(manifest.with_name("Cargo.lock")),
        "packagedLockSha256": digest(crate / "Cargo.lock"), "embeddedChecked": embedded,
    }


def replay(work, evidence):
    version, members = release_members()
    package_names = {name for _, name, _ in members}
    vendor, env = offline_source(work, ARBITRARY)
    evidence.mkdir(parents=True)
    commit = run(["git", "rev-parse", "HEAD"], ROOT, capture=True).strip()
    external = toml(ARBITRARY.with_name("Cargo.lock"))["package"]
    expected = {(row["name"], row["version"]): row["checksum"] for row in external if "source" in row}
    archives = []
    dependencies = []
    for manifest, name, embedded in members:
        if manifest == VERIFIER:
            # The verifier's independently locked Num and autocfg versions differ from the profiles'.
            verifier_work = work / "verifier"
            verifier_vendor, verifier_env = offline_source(verifier_work, VERIFIER)
            archives.append(package_release(manifest, name, version, embedded, package_names, commit, evidence,
                                            verifier_work, verifier_vendor, verifier_env))
            install = verifier_work / "installed"
            run(["cargo", "+" + PINNED, "install", "--offline", "--locked", "--root", install,
                 "--version", "=" + version, "--bin", "encabulator-proof-verifier", name],
                verifier_work, verifier_env)
            binary = install / "bin" / ("encabulator-proof-verifier" + (".exe" if os.name == "nt" else ""))
            policy = json.loads(run([binary, "policy"], verifier_work, capture=True))
            require(policy["format"] == "riemann-encabulator/rust-proof-policy-v1", "installed CLI policy mismatch")
            optimum = json.loads(run([binary, "optimum-policy"], verifier_work, capture=True))
            require(optimum == {**policy, "allowedRules": ["positiveRealFilterOptimum", "positiveRealFilterProblem"]},
                    "installed optimum policy mismatch")
            continue
        record = package_release(manifest, name, version, embedded, package_names, commit, evidence, work, vendor, env)
        expected[(name, version)] = record["sha256"]
        archives.append(record)
        if manifest == ANALYTIC:
            install = work / "analytic-installed"
            # Install the staged archive by path. From Cargo 1.97 a registry install of a package with
            # no dependencies from a directory source fails with "failed to find package with id":
            # the second resolve never loads the source. The path is the same extracted archive and
            # --locked uses its packaged lock, so the installed binary is the one users receive.
            run(["cargo", "+" + PINNED, "install", "--offline", "--locked", "--root", install,
                 "--bin", "analytic-core", "--path", vendor / f"{name}-{version}"], work, env)
            binary = install / "bin" / ("analytic-core" + (".exe" if os.name == "nt" else ""))
            require(run([binary, "trace-rank", "3", "9", "84", "1", "9"],
                        work, capture=True).strip() == "3", "installed analytic rank mismatch")
            require(run([binary, "psd-budget", "5", "3", "2"],
                        work, capture=True).strip() == "1", "installed analytic PSD mismatch")
            for request, answer in [
                (["signed-comb", "8", "16"], "1"),
                (["signed-comb", "8", "17"], "0"),
                (["hidden-rank", "4", "1", "3", "12", "84"], "3"),
                (["hidden-rank", "4", "1", "3", "12", "83"], "-1"),
            ]:
                require(run([binary, *request], work, capture=True).strip() == answer,
                        f"installed analytic decision mismatch for {request}")
        if manifest.parent != ROOT:
            dependencies.append(f'{name} = "={version}"')

    consumer = work / "consumer"
    (consumer / "src").mkdir(parents=True)
    (consumer / "src/main.rs").write_bytes(consumer_source())
    (consumer / "Cargo.toml").write_text(
        f'[package]\nname = "{PROBE}"\nversion = "0.0.0"\nedition = "2021"\npublish = false\n'
        + "\n[dependencies]\n" + "\n".join(dependencies) + "\n", encoding="utf-8",
    )
    run(["cargo", "+" + PINNED, "generate-lockfile", "--offline"], consumer, env)
    packages = toml(consumer / "Cargo.lock")["package"]
    resolved = {(p["name"], p["version"]): p["checksum"] for p in packages if "source" in p}
    require(resolved == expected and len(packages) == len(expected) + 1,
            "consumer dependency versions or archive checksums differ from the selected closure")
    consumer_wall_ns = {}
    synthetic = {}
    for mode, toolchain, flags in [("debug", MSRV, []), ("release", PINNED, ["--release"])]:
        synthetic[mode], consumer_wall_ns[mode] = run_consumer(consumer, env, toolchain, flags)
    check_synthetic_builds(synthetic)

    replay_packaged_examples(consumer, vendor, version, members, env)
    replay_checkout_guide(work, env)
    shutil.copyfile(consumer / "Cargo.lock", evidence / "consumer.Cargo.lock")
    report = {
        "format": "encabulator-profile-package-replay-v1", "status": "technical-preview",
        "commit": commit, "archives": archives, "consumerLockSha256": digest(consumer / "Cargo.lock"),
        "consumerSourceSha256": digest(consumer / "src/main.rs"),
        "syntheticIntegers": synthetic,
        "builds": {profile: run(["rustc", "+" + version, "-vV"], work, env, capture=True)
                   for profile, version in (("debug", MSRV), ("release", PINNED))},
    }
    (evidence / "replay.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    footprints = {}
    for archive in archives:
        filename = archive["file"]
        with tarfile.open(evidence / filename, "r:gz") as packed:
            footprints[filename] = {"bytes": archive["bytes"], "members": len(packed.getmembers())}
    footprint = {
        "format": "encabulator-package-footprint-v1", "commit": commit,
        "releaseManifestSha256": digest(RELEASE), "archives": footprints,
        "totalArchiveBytes": sum(archive["bytes"] for archive in archives),
        "consumerWallNs": consumer_wall_ns,
    }
    (evidence / "footprint.json").write_text(json.dumps(footprint, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--check-manifest", action="store_true")
    args = parser.parse_args()
    if args.check_manifest:
        version, members = release_members()
        print(f"Validated {len(members)} release manifests and locks at {version}")
        raise SystemExit(0)
    with tempfile.TemporaryDirectory(prefix="encab-packages-") as directory:
        replay(Path(directory), args.out.resolve())
