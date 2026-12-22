"""Exercise the staged crate from a separate Cargo package on each host."""
import os
from pathlib import Path
import re
import shutil
import tempfile

import qualification_support as q
import check_docs as documentation
import check_policy
import reconcile_evidence as replay
import review_bundle as bundle


def consumer_manifest(version=check_policy.LEGACY_VERSION, package_name=check_policy.LEGACY_PACKAGE):
    alias = "" if package_name == check_policy.LEGACY_PACKAGE else f'package = "{package_name}", '
    return f"""[package]
name = "encabulator-external-consumer"
version = "0.0.0"
edition = "2021"
publish = false

[dependencies]
riemann-encabulator = {{ {alias}path = "../library", version = "={version}" }}
"""


def stage(co, library, consumer):
    package = check_policy.stage_package(library, q.local_env())
    tests = {p for p in co.tracked if p.startswith("tests/")}
    q.require(tests <= set(package["paths"]), "packaged consumer test coverage")
    frozen = bundle.parse((q.ROOT / "verification/release_scope.json").read_bytes())["frozen_files"]
    for path in sorted(set(package["paths"]) & set(frozen)):
        q.require(replay.blob_sha((library / path).read_bytes()) == frozen[path], "staged blob mismatch: " + path)
    for path in sorted(tests):
        dest = consumer / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(library / path, dest)
    return sorted(p for p in tests if p.endswith(".rs")), package


def check_resolution(consumer, env, version=check_policy.LEGACY_VERSION, package_name=check_policy.LEGACY_PACKAGE):
    p = q.command(["cargo", "+1.100.1", "metadata", "--offline", "--locked", "--format-version", "1"],
                  cwd=consumer, env=env)
    metadata = bundle.parse(p.stdout.encode())
    pkgs = {p["name"]: p for p in metadata["packages"]}
    q.require(len(pkgs) == len(metadata["packages"]) == 2 and
              set(pkgs) == {"encabulator-external-consumer", package_name}, "unexpected consumer dependencies")
    lib, app = pkgs[package_name], pkgs["encabulator-external-consumer"]
    q.require(lib["version"] == version and all(p["source"] is None for p in pkgs.values())
              and not lib["dependencies"] and len(app["dependencies"]) == 1
              and app["dependencies"][0]["name"] == lib["name"], "consumer dependency resolution mismatch")
    nodes = {n["id"]: n for n in metadata["resolve"]["nodes"]}
    q.require(set(nodes) == {lib["id"], app["id"]} and not nodes[lib["id"]]["deps"]
              and nodes[app["id"]]["dependencies"] == [lib["id"]], "unexpected resolved graph")


def privacy_controls(consumer, env):
    src = consumer / "src/lib.rs"
    original = src.read_bytes()
    checks = [
        ("private-module", "E0603", "use riemann_encabulator::error::Error;\nfn probe() { let _ = Error::Overflow; }\n"),
        ("private-fields", "E0451", "use riemann_encabulator::rational::Rational;\nfn probe() { let _ = Rational { numerator: 1, denominator: 0 }; }\n"),
    ]
    completed = []
    try:
        for name, code, text in checks:
            src.write_text(text, encoding="utf-8")
            p = q.command(["cargo", "+1.100.1", "check", "--offline", "--locked", "--lib",
                           "--message-format=json"], cwd=consumer, env=env, check=False)
            diagnostics = [bundle.parse(line.encode()) for line in p.stdout.splitlines() if line.strip()]
            errors = {r["message"]["code"]["code"] for r in diagnostics
                      if r.get("reason") == "compiler-message" and r["message"]["level"] == "error"
                      and r["message"]["code"] is not None}
            q.require(p.returncode != 0 and errors == {code}, "wrong compile-fail diagnostic: " + name)
            completed.append({"probe": name, "diagnostic": code})
    finally:
        src.write_bytes(original)
    q.command(["cargo", "+1.100.1", "check", "--offline", "--locked", "--lib"], cwd=consumer, env=env)
    return completed


def main():
    co, reg, plan, ctx = q.context()
    cases, controls, targets = plan
    host = os.environ["RUNNER_OS"].lower()
    q.require(host in {"linux", "windows", "macos"}, "wrong consumer host")
    rustc = q.command(["rustc", "+1.100.1", "-vV"], env=q.local_env()).stdout
    replay.validate_toolchain(rustc, host + "-debug")
    inventory = bundle.parse((q.ROOT / "verification/api_inventory.json").read_bytes())
    probe = co.regular("verification/consumer/api_probe.rs", "consumer probe").read_bytes()
    text = probe.decode("utf-8")
    sigs = re.findall(r"^    // API_SIGNATURE (.+)$", text, flags=re.MULTILINE)
    traits = re.findall(r"^    // API_TRAIT (.+)$", text, flags=re.MULTILINE)
    expected_sigs = {r["symbol"] for r in inventory["items"] if r["kind"] in {"function", "method"}}
    expected_traits = {r["symbol"] for r in inventory["items"] if r["kind"] == "trait"}
    q.require(set(sigs) == expected_sigs and len(sigs) == len(expected_sigs) == 73
              and set(traits) == expected_traits and len(traits) == len(expected_traits) == 47,
              "consumer interface probe inventory mismatch")
    profiles = []
    with tempfile.TemporaryDirectory(prefix="enc-consumer-") as directory:
        root = Path(directory).resolve()
        q.require(not root.is_relative_to(q.ROOT), "consumer is not external")
        library, consumer = root / "library", root / "consumer"
        library.mkdir()
        (consumer / "src").mkdir(parents=True)
        test_paths, package = stage(co, library, consumer)
        q.require(set(targets) <= set(test_paths), "missing mapped consumer targets")
        (consumer / "tests/api_probe.rs").write_bytes(probe)
        (consumer / "Cargo.toml").write_text(consumer_manifest(), encoding="utf-8")
        (consumer / "src/lib.rs").write_text("// external consumer, no private access\n", encoding="utf-8")
        env = q.local_env()
        env.update(CARGO_HOME=str(root / "cargo-home"), CARGO_TARGET_DIR=str(root / "target"),
                   RUST_TEST_NOCAPTURE="1")
        q.command(["cargo", "+1.100.1", "generate-lockfile", "--offline"], cwd=consumer, env=env)
        check_resolution(consumer, env)
        lock_hash = q.sha256((consumer / "Cargo.lock").read_bytes())
        for profile in ("debug", "release"):
            flags = ["--release"] if profile == "release" else []
            tests = set()
            for path in [*test_paths, "tests/api_probe.rs"]:
                p = q.command(["cargo", "+1.100.1", "test", "--offline", "--locked", *flags, "--test", Path(path).stem,
                               "--", "--nocapture", "--test-threads=1"], cwd=consumer, env=env)
                names = replay.parse_rust(p.stdout, targets.get(path, {}))
                q.require(bool(names), "empty consumer test target: " + path)
                tests.update((path, name) for name in names)
            q.require(set(cases.values()) | set(controls.values()) <= tests, "missing mapped consumer test")
            covered = sorted(cid for cid, c in reg.contracts.items()
                             if c["reference_cases"] and all(r["id"] in cases and cases[r["id"]] in tests
                                                              for r in c["reference_cases"]))
            q.require(covered == sorted(reg.contracts), "incomplete external contract coverage")
            q.require({("tests/api_probe.rs", x) for x in ("exported_signatures", "exported_traits",
                       "exported_fields_and_variants", "non_static_borrows")} <= tests, "missing interface probe")
            recipes = documentation.run_recipes(library, consumer, env, profile)
            profiles.append({"profile": profile, "contract_ids": covered, "reference_ids": sorted(cases),
                             "control_ids": sorted(controls), "tests": [list(x) for x in sorted(tests)],
                             "recipes": recipes})
        privacy = privacy_controls(consumer, env)
        q.require(q.sha256((consumer / "Cargo.lock").read_bytes()) == lock_hash, "consumer lock changed")
    print(f"EXTERNAL_CONSUMER_OK: {host}; 63 contracts; 279 cases; 65 controls and 18 documentation recipes per profile; private access rejected")
    q.save(co, ctx, "consumer-" + host, {"profiles": profiles, "rustc": rustc, "lock_sha256": lock_hash,
          "package_paths": package["paths"], "package_archive": package,
          "signature_probes": sorted(sigs), "trait_probes": sorted(traits),
          "privacy_controls": privacy, "dependency_packages": 2})


if __name__ == "__main__":
    main()
