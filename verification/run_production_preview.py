"""Diagnostic replay of the finite-core preview and actual staged Cargo consumer."""

import argparse
from collections import Counter
from pathlib import Path
import re
import shutil
import sys
import tempfile
from time import perf_counter_ns
import tomllib

import check_api
import check_docs as docs
import check_policy as policy
from generate_scope import parse
import preview_link_timing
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


def timed_command(argv, root, env):
    started = perf_counter_ns()
    result = qualification.command(argv, cwd=root, env=env)
    return result, perf_counter_ns() - started


def cargo_timing_file(directory, name, env):
    source = Path(env["CARGO_TARGET_DIR"]) / "cargo-timings" / "cargo-timing.html"
    filename = name + ".html"
    shutil.copyfile(source, directory / filename)
    return filename


def harness_times(result):
    seconds = re.findall(r"^test result: .* finished in (\d+\.\d+)s\s*$", result.stdout, re.M)
    targets = re.findall(r"^\s*Running (.+?) \(", result.stderr, re.M)
    if len(targets) == len(seconds):
        return [{"target": target, "reported_seconds": duration}
                for target, duration in zip(targets, seconds, strict=True)]
    return [{"reported_seconds": duration} for duration in seconds]


def largest_waited_child_peak_rss_bytes():
    if sys.platform in {"darwin", "linux"}:
        import resource

        rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        return rss * 1024 if sys.platform == "linux" else rss
    return None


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


def inherited_controls(root, env, profile, plan, timing=None):
    _, controls, targets = plan
    options = ["--release"] if profile == "release" else []
    paths = sorted({path for path, _ in controls.values()})
    started = perf_counter_ns()
    executables = production.rust_test_executables(root, env, options, paths)
    if timing is not None:
        timing["inherited_target_build_or_reuse_wall_ns"] = perf_counter_ns() - started
        timing["inherited_targets"] = []
    passed = set()
    for path in paths:
        argv = [str(executables[Path(path).stem]), "--nocapture", "--test-threads=1"]
        result, elapsed = timed_command(argv, root, env)
        names = parse_rust(result.stdout, targets[path])
        passed.update((path, name) for name in names)
        if timing is not None:
            timing["inherited_targets"].append({
                "target": path, "process_wall_ns": elapsed, "harnesses": harness_times(result),
            })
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


def rust(root, env, profile, expected, timing=None, timing_dir=None, lane=None, links=None):
    options = ["--release"] if profile == "release" else []
    cargo = ["cargo", "+1.100.1", "test", "--offline", "--locked", *options, "--all-targets"]
    if timing is not None:
        linker_setup, link_log = links
        compile_elapsed, link_timing = preview_link_timing.cold_build(
            [*cargo, "--no-run", "--timings"], root, env, linker_setup, link_log / f"{lane}-{profile}",
        )
        timing["all_targets_build_wall_ns"] = compile_elapsed
        timing["native_link_timing"] = link_timing
        timing["cargo_html"] = cargo_timing_file(timing_dir, f"{lane}-{profile}", env)
    result, elapsed = timed_command([*cargo, "--", "--nocapture", "--test-threads=1"], root, env)
    if timing is not None:
        timing["all_targets_after_build_wall_ns"] = elapsed
        timing["all_targets_harnesses"] = harness_times(result)
    actual = markers(result.stdout, "RUST_REFERENCE_CASE")
    policy.require(actual == expected, "Rust and Python fixture identity/count mismatch")
    return qualification.sha256(result.stdout.encode())


def main(timing_dir=None):
    env = qualification.local_env()
    version = tomllib.loads(docs.read(ROOT, "Cargo.toml"))["package"]["version"]
    paths = policy.inventory(ROOT)
    package_paths = docs.ROOT_FILES | docs.CONSUMER_DOCS | {"CRATE.md"} | {
        p for p in paths if p.startswith(("src/", "tests/", "examples/", "docs/guide/"))
    }
    policy.source_policy(ROOT, version, expected_paths=package_paths, env=env)
    api, contracts, sources = check_api.load(ROOT)
    check_api.validate(api, contracts, sources, production=True)
    probes = production.probe_inventory(docs.read(ROOT, production.PROBE), api)
    plan = inherited_plan(env)
    expected = reference(env, plan[0])
    host = HOSTS[sys.platform]
    toolchain = run(["rustc", "+1.100.1", "-vV"], ROOT, env)
    commit, tree = run(["git", "rev-parse", "HEAD", "HEAD^{tree}"], ROOT, env).splitlines()
    report = {"scope": "FINITE_CORE_PREVIEW", "release_admission": "BLOCKED",
              "commit": commit, "tree": tree, "host": host, "version": version,
              "toolchain": toolchain, "reference_ids": sorted(expected), "external_api_probes": probes}
    if timing_dir is not None:
        timing_dir.mkdir(parents=True, exist_ok=True)
    timing_profiles = []
    with tempfile.TemporaryDirectory(prefix="encabulator-production-preview-") as directory:
        root = Path(directory).resolve()
        links = None
        if timing_dir is not None:
            link_log = root / "link-timing"
            links = (preview_link_timing.prepare(link_log, env), link_log)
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
        run(["cargo", "+1.100.1", "generate-lockfile", "--offline"], app, consumer_env)
        consumer_checks.check_resolution(app, consumer_env, version, policy.CORE_PACKAGE)
        for profile in PROFILES:
            candidate_times, external_times = ({}, {}) if timing_dir is not None else (None, None)
            profiles.append({
                "profile": profile,
                "candidate_test_sha256": rust(
                    ROOT, candidate_env, profile, expected, candidate_times, timing_dir, "candidate", links,
                ),
                "external_test_sha256": rust(
                    app, consumer_env, profile, expected, external_times, timing_dir, "external", links,
                ),
                "candidate_inherited_controls": inherited_controls(ROOT, candidate_env, profile, plan, candidate_times),
                "external_inherited_controls": inherited_controls(app, consumer_env, profile, plan, external_times),
            })
            started = perf_counter_ns()
            profiles[-1]["recipes"] = docs.run_recipes(library, app, consumer_env, profile, recipe_loader=recipes)
            if timing_dir is not None:
                timing_profiles.append({"profile": profile, "candidate": candidate_times, "external": external_times,
                                        "recipe_build_and_execution_wall_ns": perf_counter_ns() - started})
        report["privacy"] = consumer_checks.privacy_controls(app, consumer_env)
        report["profiles"] = profiles
        doctest = ["cargo", "+1.100.1", "test", "--doc", "--offline", "--locked"]
        if timing_dir is not None:
            doctest.append("--timings")
        result, elapsed = timed_command(doctest, library, candidate_env)
        report["doctest_sha256"] = qualification.sha256(result.stdout.encode())
        if timing_dir is not None:
            diagnostic = {
                "commit": commit, "tree": tree, "host": host, "toolchain": toolchain,
                "profiles": timing_profiles,
                "largest_waited_child_peak_rss_bytes": largest_waited_child_peak_rss_bytes(),
                "staged_doctests": {
                    "cargo_html": cargo_timing_file(timing_dir, "staged-doctests", candidate_env),
                    "cargo_compile_and_run_wall_ns": elapsed, "harnesses": harness_times(result),
                },
            }
            (timing_dir / "timings.json").write_bytes(qualification.canonical(diagnostic))
    report_path = ROOT / "target" / "production-preview.json"
    report_path.parent.mkdir(exist_ok=True)
    report_path.write_bytes(qualification.canonical(report))
    print(f"PRODUCTION_PREVIEW_OK: {host}, {len(expected)} exact cases and "
          f"{len(profiles[0]['recipes'])} staged recipes per profile")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timings-dir", type=Path, help="write diagnostic timings and Cargo HTML separately")
    main(parser.parse_args().timings_dir)
