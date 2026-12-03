"""Diagnostic replay of the finite-core preview and actual staged Cargo consumer."""

from collections import Counter
from pathlib import Path
import shutil
import sys
import tempfile
import tomllib

import check_api
import check_docs as docs
import check_policy as policy
from generate_scope import parse
import production_qualification as production
import qualification_support as qualification
from reconcile_evidence import MARKER, TEST, expected_plan, parse_reference, parse_rust
import run_consumer as consumer_checks


ROOT = Path(__file__).resolve().parents[1]
FLOOR = "f9c3d7afac9c94215509c7768f016b300a28c037"
PROFILES = ("debug", "release")
HOSTS = {"linux": "linux", "win32": "windows", "darwin": "macos"}


def recipes(root):
    paths = sorted(docs.CONSUMER_DOCS | {
        "docs/guide/" + p.name for p in (root / "docs" / "guide").glob("*.md")
    })
    found = {}
    for path in paths:
        additions = docs.parse_recipes(docs.read(root, path), path)
        policy.require(not set(additions) & set(found), "duplicate packaged recipe ID")
        found.update(additions)
    docs.check_cookbook(root, found)
    return found


def run(argv, root, env):
    return qualification.command(argv, cwd=root, env=env).stdout


def markers(output, kind):
    result = Counter()
    for line in output.splitlines():
        if "REFERENCE_CASE" in line:
            text = line.strip()
            prefix = TEST.fullmatch(text) if kind == "RUST_REFERENCE_CASE" else None
            if prefix:
                text = (prefix[2] or "").strip()
            match = MARKER.fullmatch(text)
            policy.require(match is not None and match[1] == kind, "malformed fixture marker")
            result[match[2]] += 1
    return result


def inherited_plan(env):
    def frozen(path):
        raw = run(["git", "show", FLOOR + ":verification/" + path], ROOT, env)
        return parse(raw.encode(), "inherited " + path)

    contracts = [c for c in frozen("module_contracts.json")["contracts"]
                 if c["state"] == "implemented"]
    controls = frozen("counterexamples.json")["controls"]
    cases, control_map, targets = expected_plan(contracts, controls)
    policy.require(len(contracts) == 63 and len(cases) == 279 and len(control_map) == 65,
                   "inherited contract, fixture, or counterexample floor changed")
    return cases, control_map, targets


def inherited_controls(root, env, profile, plan):
    _, controls, targets = plan
    options = ["--release"] if profile == "release" else []
    passed = set()
    for path in sorted({path for path, _ in controls.values()}):
        output = run(["cargo", "+1.85.1", "test", "--offline", "--locked", *options,
                      "--test", Path(path).stem, "--", "--nocapture", "--test-threads=1"], root, env)
        names = parse_rust(output, targets[path])
        passed.update((path, name) for name in names)
    policy.require(set(controls.values()) <= passed, "missing inherited control result")
    return sorted(controls)


def reference(env, inherited_cases):
    plain = run([sys.executable, "-B", "verification/reference.py"], ROOT, env)
    optimized = run([sys.executable, "-B", "-O", "verification/reference.py"], ROOT, env)
    policy.require(plain == optimized, "normal and optimized Python outputs differ")
    keys = markers(plain, "REFERENCE_CASE")
    policy.require(inherited_cases.keys() <= keys.keys(), "missing inherited Python fixture")
    policy.require(parse_reference(plain, keys) == keys.keys(), "incomplete Python fixture replay")
    return keys


def rust(root, env, profile, expected):
    options = ["--release"] if profile == "release" else []
    output = run(["cargo", "+1.85.1", "test", "--offline", "--locked", *options,
                  "--all-targets", "--", "--nocapture", "--test-threads=1"], root, env)
    actual = markers(output, "RUST_REFERENCE_CASE")
    policy.require(actual == expected, "Rust and Python fixture identity/count mismatch")
    return qualification.sha256(output.encode())


def main():
    env = qualification.local_env()
    version = tomllib.loads(docs.read(ROOT, "Cargo.toml"))["package"]["version"]
    paths = policy.inventory(ROOT)
    package_paths = docs.ROOT_FILES | docs.CONSUMER_DOCS | {
        p for p in paths if p.startswith(("src/", "tests/", "examples/", "docs/guide/"))
    }
    policy.source_policy(ROOT, version, expected_paths=package_paths, env=env)
    api, contracts, sources = check_api.load(ROOT)
    check_api.validate(api, contracts, sources, production=True)
    probes = production.probe_inventory(docs.read(ROOT, production.PROBE), api)
    plan = inherited_plan(env)
    expected = reference(env, plan[0])
    host = HOSTS[sys.platform]
    toolchain = run(["rustc", "+1.85.1", "-vV"], ROOT, env)
    commit, tree = run(["git", "rev-parse", "HEAD", "HEAD^{tree}"], ROOT, env).splitlines()
    report = {"scope": "FINITE_CORE_PREVIEW", "release_admission": "BLOCKED",
              "commit": commit, "tree": tree, "host": host, "version": version,
              "toolchain": toolchain, "reference_ids": sorted(expected), "external_api_probes": probes}
    with tempfile.TemporaryDirectory(prefix="encabulator-production-preview-") as directory:
        root = Path(directory).resolve()
        target, library, app = root / "target", root / "library", root / "consumer"
        library.mkdir()
        (app / "src").mkdir(parents=True)
        profiles = []
        candidate_env = {**env, "CARGO_TARGET_DIR": str(target)}
        report["package"] = policy.stage_package(
            library, candidate_env, root=ROOT, version=version,
            expected_paths=package_paths, recipe_loader=recipes,
        )
        for path in sorted(package_paths):
            if path.startswith("tests/"):
                where = app / path
                where.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(library / path, where)
        shutil.copyfile(ROOT / "verification/consumer/api_probe.rs", app / "tests/api_probe.rs")
        (app / "Cargo.toml").write_text(
            consumer_checks.consumer_manifest(version, policy.CORE_PACKAGE), encoding="utf-8"
        )
        (app / "src/lib.rs").write_text("// external crate\n", encoding="utf-8")
        consumer_env = {**env, "CARGO_HOME": str(root / "cargo"),
                        "CARGO_TARGET_DIR": str(root / "consumer-target")}
        run(["cargo", "+1.85.1", "generate-lockfile", "--offline"], app, consumer_env)
        consumer_checks.check_resolution(app, consumer_env, version, policy.CORE_PACKAGE)
        for profile in PROFILES:
            profiles.append({
                "profile": profile,
                "candidate_test_sha256": rust(ROOT, candidate_env, profile, expected),
                "external_test_sha256": rust(app, consumer_env, profile, expected),
                "candidate_inherited_controls": inherited_controls(ROOT, candidate_env, profile, plan),
                "external_inherited_controls": inherited_controls(app, consumer_env, profile, plan),
                "recipes": docs.run_recipes(library, app, consumer_env, profile, recipe_loader=recipes),
            })
        report["privacy"] = consumer_checks.privacy_controls(app, consumer_env)
        report["profiles"] = profiles
        report["doctest_sha256"] = qualification.sha256(run(
            ["cargo", "+1.85.1", "test", "--doc", "--offline", "--locked"], library, candidate_env,
        ).encode())
    report_path = ROOT / "target" / "production-preview.json"
    report_path.parent.mkdir(exist_ok=True)
    report_path.write_bytes(qualification.canonical(report))
    print(f"PRODUCTION_PREVIEW_OK: {host}, {len(expected)} exact cases and "
          f"{len(profiles[0]['recipes'])} staged recipes per profile")


if __name__ == "__main__":
    main()
