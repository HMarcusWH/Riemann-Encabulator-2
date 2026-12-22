"""Run exact inherited replay and technical checks for one approved production tree.

Run this file and its imports from an independently trusted checkout. Supply the
approval file and its SHA-256 through the review channel. A local host report
carries technical observations and cannot authenticate or authorize a release.
"""

import argparse
from contextlib import contextmanager
from functools import partial
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

# Isolated Python omits the script directory; use only the trusted siblings.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_api
import check_compiler_api as compiler
import check_docs as docs
import check_epoch
import check_policy as policy
from generate_scope import REGISTRY_PATHS, decode_registries, decoded_members, parse, sha256
import qualification_support as qualification
import reconcile_evidence as evidence
import run_consumer as consumer_checks

ROOT = Path(__file__).resolve().parents[1]
INHERITED_COMMIT = "f9c3d7afac9c94215509c7768f016b300a28c037"
INHERITED_TREE = "80ada07cf022557ec0629cdd10e317ea905893cb"
HOSTS = {"linux": "linux", "win32": "windows", "darwin": "macos"}
RUST_RELEASES = {"1.100.1": ("20ddd01716a87c0fcf06ae4752d85a4abc15bcdf", "2026-11-25"),
                 "1.85.1": ("4eb161250e340c8f48f66e2b929ef4a5bed7c181", "2025-03-15"),
                 "1.85.0": ("4d91de4e48198da2e33413efdcd9cd2cc0c46688", "2025-02-17")}
# The core sources are frozen by the release scope. Lints added after Rust 1.85 stay allowed there.
CORE_CLIPPY_ALLOW = ("-A", "clippy::manual_div_ceil", "-A", "clippy::needless_range_loop")
RUST_TARGETS = {"linux": "unknown-linux-gnu", "windows": "pc-windows-msvc", "macos": "apple-darwin"}
PROFILES = ("debug", "release")
PROBE_TESTS = {"exported_signatures", "exported_traits", "exported_fields_and_variants", "non_static_borrows"}
EXAMPLES = ("rational_arithmetic", "matrix_algebra", "polynomial_interpolation",
            "matrix_certification", "finite_tree", "math_benchmark")
REFERENCE = "verification/reference.py"
PROBE = "verification/consumer/api_probe.rs"
SHA1 = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")


def require(ok, message):
    qualification.require(ok, message)


def launch_env():
    env = compiler.inspection_env()
    for key in list(env):
        if key.startswith(("GIT_", "CARGO_", "RUST_TEST_")) or key in {
            "RUSTUP_TOOLCHAIN", "RUSTDOCFLAGS", "RUSTFLAGS", "RUSTC_BOOTSTRAP", "RUST_BACKTRACE",
        }:
            env.pop(key)
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, CARGO_NET_OFFLINE="true",
               CARGO_TERM_COLOR="never", PYTHONDONTWRITEBYTECODE="1")
    return env


def git(root, *args, env):
    command = ["git", "--no-replace-objects", "-c", "core.autocrlf=false", "-c", "core.eol=lf",
               "-c", "core.hooksPath=" + os.devnull]
    return qualification.command([*command, *args], cwd=root, env=env).stdout.strip()


def candidate_identity(repo, commit, base_commit, env):
    for name in (commit, base_commit):
        require(isinstance(name, str) and SHA1.fullmatch(name) is not None, "full commit object ID required")
        require(git(repo, "rev-parse", "--verify", name + "^{commit}", env=env) == name,
                "expected an exact commit object ID")
    require(commit != base_commit, "production candidate must follow the reviewed base")
    git(repo, "merge-base", "--is-ancestor", base_commit, commit, env=env)
    return git(repo, "rev-parse", "--verify", commit + "^{tree}", env=env)


def verifier_identity(expected_commit, env):
    require(SHA1.fullmatch(expected_commit) is not None, "full trusted verifier commit required")
    commit, tree = git(ROOT, "rev-parse", "HEAD", "HEAD^{tree}", env=env).splitlines()
    require(commit == expected_commit, "verifier checkout differs from independently pinned commit")
    checked_tree(ROOT, commit, ROOT, env)
    return {"commit": commit, "tree": tree}


def load_approval(path, digest, repo):
    require(SHA256.fullmatch(digest) is not None, "full external approval SHA-256 required")
    require(path.is_file() and not path.is_symlink(), "external approval must be a regular file")
    absolute = path.resolve()
    require(not absolute.is_relative_to(repo) and not absolute.is_relative_to(ROOT),
            "approval file must be outside the candidate and trusted checkouts")
    raw = absolute.read_bytes()
    require(sha256(raw) == digest, "external approval digest mismatch")
    return raw


def checked_tree(repo, commit, checkout, env):
    """Check real checkout bytes, including files Git may filter on checkout."""
    entries = check_epoch.tree_entries(repo, commit)
    require(all(mode in {"100644", "100755"} and kind == "blob" for mode, kind, oid in entries.values()),
            "qualification only accepts regular Git blobs")
    for path, (_, _, oid) in entries.items():
        source = docs.regular(checkout, path)
        require(check_api.blob_sha(source.read_bytes()) == oid, "checkout blob differs from reviewed tree: " + path)
    require(not git(checkout, "status", "--porcelain=v1", "--untracked-files=all", env=env),
            "unexpected checkout changes during qualification")
    return set(entries)


@contextmanager
def worktree(repo, commit, tree, path, env):
    git(repo, "worktree", "add", "--detach", str(path), commit, env=env)
    try:
        require(git(path, "rev-parse", "HEAD", "HEAD^{tree}", env=env).splitlines() == [commit, tree],
                "detached qualification checkout identity mismatch")
        yield checked_tree(repo, commit, path, env)
        checked_tree(repo, commit, path, env)
    finally:
        git(repo, "worktree", "remove", "--force", str(path), env=env)


def recorded(argv, root, env):
    result = qualification.command(argv, cwd=root, env=env)
    return {"argv": argv, "stdout_sha256": sha256(result.stdout.encode()),
            "stderr_sha256": sha256(result.stderr.encode())}


def cargo(command, args=(), *, toolchain="1.100.1"):
    return ["cargo", "+" + toolchain, command, "--offline", "--locked", *args]


def host_command_plan():
    commands = [cargo("check", ["--lib"]), cargo("doc", ["--no-deps"]), cargo("test", ["--doc"])]
    commands.extend(cargo("run", ["--example", example, *(["--", "--smoke"] if example == "math_benchmark" else [])])
                    for example in EXAMPLES)
    return commands


def staged_command_plan():
    return [cargo(step, [flag]) for step, flag in (("check", "--lib"), ("check", "--all-targets"), ("test", "--doc"))]


def portability_command_plan(nightly):
    return [cargo("test", ["--all-targets"], toolchain="1.85.0"),
            cargo("check", ["--lib", "--target", "thumbv7em-none-eabi"]),
            cargo("clippy", ["--all-targets", "--", "-D", "warnings", *CORE_CLIPPY_ALLOW]),
            ["cargo", "+1.100.1", "fmt", "--all", "--", "--check"], cargo("tree"),
            cargo("rustdoc", ["--lib", "--", "-Z", "unstable-options", "--output-format", "json"], toolchain=nightly)]


def validate_rustc(version_output, host, release="1.100.1"):
    commit, date = RUST_RELEASES[release]
    lines = version_output.splitlines()
    require(lines and lines[0] == f"rustc {release} ({commit[:9]} {date})", "unexpected stable rustc header")
    fields = {}
    for line in lines[1:]:
        key, sep, value = line.partition(": ")
        require(sep and key and key not in fields, "invalid or duplicate stable rustc field")
        fields[key] = value
    require(all(fields.get(key) == value for key, value in (("commit-hash", commit), ("commit-date", date),
                ("release", release), ("binary", "rustc"))), "wrong pinned stable rustc identity")
    require(fields.get("host") in {arch + "-" + RUST_TARGETS[host] for arch in ("x86_64", "aarch64")},
            "wrong stable rustc host")


def recipe_scope(root, package_paths, selected):
    found = {}
    for path in sorted(p for p in package_paths if p.endswith(".md")):
        recipes = docs.parse_recipes(docs.read(root, path), path)
        require(not (set(found) & set(recipes)), "duplicate documentation recipe ID")
        found.update(recipes)
    receipt_rows = [{"id": row["id"], "path": row["path"]} for _, row in sorted(found.items())]
    require(receipt_rows == selected, "documentation recipe identities differ from reviewed scope")
    docs.check_cookbook(root, found)
    return found


def approved_inputs(root, approved, tracked):
    registry = {path: docs.regular(root, path).read_bytes() for path in REGISTRY_PATHS}
    for path, raw in registry.items():
        require(sha256(raw) == approved["registry_sha256"][path], "registry bytes changed: " + path)
    package_paths = set(approved["package_paths"])
    require(package_paths <= tracked and docs.ROOT_FILES | docs.CONSUMER_DOCS <= package_paths,
            "approved package lost inherited consumer paths")
    verify_recipes = partial(recipe_scope, package_paths=package_paths, selected=approved["membership"]["recipes"])
    recipes = verify_recipes(root)
    by_name = decode_registries(registry)
    actual = decoded_members(by_name, {path: docs.regular(root, path).read_bytes()
                                       for path in {row["path"] for row in recipes.values()}})
    require(all(rows == approved["membership"][kind] for kind, rows in actual.items()),
            "checked registry membership differs from reviewed scope")
    contracts = by_name["module_contracts"]["contracts"]
    plan = evidence.expected_plan(contracts, by_name["counterexamples"]["controls"],
                                  target_pattern=r"tests/[a-z_][a-z_0-9]*\.rs")
    require(set(plan[2]) <= package_paths and REFERENCE in tracked and PROBE in tracked,
            "reviewed execution inputs are missing")
    return by_name, plan, package_paths, verify_recipes


def rust_test_executables(root, env, flags, paths):
    sources = {Path(path).stem: path for path in paths}
    require(len(sources) == len(paths), "duplicate Rust test target")
    selection = [arg for name in sources for arg in ("--test", name)]
    return docs.cargo_executables(root, env,
        ["test", "--offline", "--locked", "--no-run", *flags, *selection], "test", sources)


def rust_target(root, env, executables, path, expected):
    argv = [str(executables[Path(path).stem]), "--nocapture", "--test-threads=1"]
    output = qualification.command(argv, cwd=root, env=env).stdout
    tests = evidence.parse_rust(output, expected)
    require(bool(tests), "empty test target: " + path)
    return {"path": path, "tests": sorted(tests), "stdout": output, "stdout_sha256": sha256(output.encode())}


def rust_profiles(root, env, plan):
    cases, controls, targets = plan
    rows = []
    for profile in PROFILES:
        flags = ["--release"] if profile == "release" else []
        all_targets = recorded(cargo("test", [*flags, "--all-targets"]), root, env)
        executables = rust_test_executables(root, env, flags, list(targets))
        tests = [rust_target(root, env, executables, path, names)
                 for path, names in sorted(targets.items())]
        rows.append({"profile": profile, "all_targets": all_targets, "targets": tests,
                     "case_ids": sorted(cases), "control_ids": sorted(controls)})
    return rows


def reference_profiles(root, env, cases):
    version = qualification.command([sys.executable, "-E", "--version"], cwd=root, env=env).stdout
    evidence.validate_toolchain(version, "reference-normal")
    rows = []
    for mode in ("normal", "optimized"):
        flags = ["-O"] if mode == "optimized" else []
        stdout = qualification.command([sys.executable, "-B", "-E", *flags, REFERENCE], cwd=root, env=env).stdout
        rows.append({"mode": mode, "python": version.strip(), "case_ids": sorted(evidence.parse_reference(stdout, cases)),
                     "stdout": stdout, "stdout_sha256": sha256(stdout.encode())})
    return rows


def probe_inventory(text, inventory):
    probes = {}
    for label, kinds in (("SIGNATURE", {"function", "method"}), ("TRAIT", {"trait"})):
        matched = re.findall(r"^    // API_" + label + r" (.+)$", text, flags=re.MULTILINE)
        expected = sorted(row["symbol"] for row in inventory["items"] if row["kind"] in kinds)
        require(sorted(matched) == expected, "external compiler probe coverage differs: " + label)
        probes[label.lower()] = expected
    return probes


def consumer(root, env, library, work, plan, package_paths, version, inventory, recipes, contract_ids):
    cases, controls, targets = plan
    probe = docs.regular(root, PROBE).read_bytes()
    probes = probe_inventory(probe.decode("utf-8"), inventory)
    app = work / "consumer"
    (app / "src").mkdir(parents=True)
    test_sources = sorted(path for path in package_paths if path.startswith("tests/"))
    tests = [path for path in test_sources if re.fullmatch(r"tests/[a-z_][a-z_0-9]*\.rs", path)]
    require("tests/api_probe.rs" not in test_sources and set(targets) <= set(tests), "packaged consumer test coverage")
    for path in test_sources:
        destination = app / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(docs.regular(library, path), destination)
    (app / "tests/api_probe.rs").write_bytes(probe)
    (app / "Cargo.toml").write_text(consumer_checks.consumer_manifest(version, policy.CORE_PACKAGE), encoding="utf-8")
    (app / "src/lib.rs").write_text("// External consumer crate\n", encoding="utf-8")
    qualification.command(["cargo", "+1.100.1", "generate-lockfile", "--offline"], cwd=app, env=env)
    consumer_checks.check_resolution(app, env, version, policy.CORE_PACKAGE)
    lock_hash = sha256((app / "Cargo.lock").read_bytes())
    profiles = []
    for profile in PROFILES:
        flags = ["--release"] if profile == "release" else []
        api_path = "tests/api_probe.rs"
        executables = rust_test_executables(app, env, flags, [*tests, api_path])
        rows = [rust_target(app, env, executables, path, targets.get(path, {})) for path in tests]
        interface = rust_target(app, env, executables, api_path, {})
        require(PROBE_TESTS <= set(interface["tests"]), "external API probe tests missing")
        recipes_run = docs.run_recipes(library, app, env, profile, recipe_loader=recipes)
        profiles.append({"profile": profile, "targets": rows, "interface": interface,
                         "contract_ids": contract_ids, "case_ids": sorted(cases), "control_ids": sorted(controls),
                         "recipes": recipes_run})
    privacy = consumer_checks.privacy_controls(app, env)
    require(sha256((app / "Cargo.lock").read_bytes()) == lock_hash, "consumer lock changed during verification")
    return {"profiles": profiles, "probes": probes, "lock_sha256": lock_hash, "privacy_controls": privacy}


def linux_checks(root, env, work, inventory, spec):
    stable = qualification.command(["rustc", "+1.85.0", "-vV"], cwd=root, env=env).stdout
    validate_rustc(stable, "linux", "1.85.0")
    commands = portability_command_plan(spec["nightly"])
    steps = [recorded(command, root, env) for command in commands[:-1]]
    original = parse((ROOT / "verification/compiler_api_contract.json").read_bytes(), "trusted compiler spec")
    toolchain_keys = ("nightly", "compiler_commit", "compiler_commit_date", "compiler_release",
                      "compiler_hosts", "rustdoc_format_version")
    require(all(spec[key] == original[key] for key in toolchain_keys), "inspection toolchain differs from trusted schema adapter")
    identity = compiler.inspection_identity(spec, env)
    doc_env = {**env, "CARGO_TARGET_DIR": str(work / "rustdoc-target")}
    steps.append(recorded(commands[-1], root, doc_env))
    rustdoc = work / "rustdoc-target/doc/riemann_encabulator.json"
    raw = compiler.read_rustdoc(rustdoc, production=True)
    nominal_paths = compiler.approved_nominal_paths(inventory)
    compiled = compiler.build_evidence(raw, inventory, spec, identity, nominal_paths=nominal_paths, production=True)
    compiler.verify_raw_evidence(compiled, inventory, spec, nominal_paths=nominal_paths, production=True)
    return {"msrv_toolchain": stable, "commands": steps, "compiler": compiled}


def production(root, approved, tracked, work, env, host):
    registries, plan, package_paths, recipes = approved_inputs(root, approved, tracked)
    inventory, spec = registries["api_inventory"], registries["compiler_api_contract"]
    sources = check_api.load_sources(root)
    api_items, contracts = check_api.validate(inventory, registries["module_contracts"], sources, production=True)
    require(api_items == len(approved["membership"]["api"]) and contracts == len(approved["membership"]["contracts"]),
            "source API census differs from reviewed scope")
    version = approved["candidate_version"]
    policy.source_policy(root, version, expected_paths=package_paths, env=env)
    rustc = qualification.command(["rustc", "+1.100.1", "-vV"], cwd=root, env=env).stdout
    validate_rustc(rustc, host)
    profiles = rust_profiles(root, env, plan)
    host_steps = [recorded(command, root, env) for command in host_command_plan()]
    library = work / "library"
    library.mkdir()
    package = policy.stage_package(library, env, root=root, version=version, expected_paths=package_paths,
                                   recipe_loader=recipes)
    stage_steps = [recorded(command, library, env) for command in staged_command_plan()]
    external = consumer(root, env, library, work, plan, package_paths, version, inventory, recipes,
                        sorted(row["id"] for row in approved["membership"]["contracts"]))
    report = {"rustc": rustc, "profiles": profiles, "host_commands": host_steps,
              "package": package, "staged_commands": stage_steps, "external_consumer": external}
    if host == "linux":
        report["reference_modes"] = reference_profiles(root, env, plan[0])
        report["portability_and_compiler"] = linux_checks(root, env, work, inventory, spec)
    return report


def observe_candidate(repo, commit, tree, selected, env, host):
    with tempfile.TemporaryDirectory(prefix="encabulator-production-") as name:
        work = Path(name).resolve()
        require(not work.is_relative_to(repo) and not work.is_relative_to(ROOT), "qualification inside a source tree")
        env.update(CARGO_HOME=str(work / "cargo-home"), CARGO_TARGET_DIR=str(work / "target"))
        inherited = {"commit": INHERITED_COMMIT, "tree": INHERITED_TREE,
                     "legacy_commit": check_epoch.LEGACY_COMMIT, "legacy_tree": check_epoch.LEGACY_TREE}
        if host == "linux":
            baseline = work / "inherited"
            with worktree(repo, INHERITED_COMMIT, INHERITED_TREE, baseline, env):
                inherited["reproduction"] = recorded([sys.executable, "-B", "-E", "verification/reproduce.py", "--local"],
                                                      baseline, env)
                inherited["compiler_preflight"] = recorded([sys.executable, "-B", "-E", "verification/compiler_preflight.py"],
                                                            baseline, env)
        current = work / "candidate"
        with worktree(repo, commit, tree, current, env) as tracked:
            observed = production(current, selected, tracked, work, env, host)
    return inherited, observed


def qualify(repo, commit, base, approval_file, approval_sha, trusted_commit, host):
    env = launch_env()
    verifier = verifier_identity(trusted_commit, env)
    tree = candidate_identity(repo, commit, base, env)
    approval = load_approval(approval_file, approval_sha, repo)
    # The independently trusted checkout supplies the validator. Candidate Git
    # objects cannot select its code, approval path, or expected approval SHA.
    from production_scope import validate

    approved = validate(repo, tree, base, approval, approval_sha)
    require(approved["candidate_tree"] == tree and approved["base"]["commit"] == base,
            "scope validator returned a different candidate or base")
    inherited, observed = observe_candidate(repo, commit, tree, approved, env, host)
    return {"schema_version": 1, "kind": "production-host-technical-evidence", "host": host,
            "candidate_commit": commit, "candidate_tree": tree, "approved_scope": approved,
            "approval_sha256": approval_sha, "trusted_verifier": verifier, "inherited": inherited, "observed": observed,
            "authentication": "NOT_AUTHENTICATED", "release_state": "BLOCKED", "publication_authorized": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--candidate-commit", required=True)
    parser.add_argument("--base-commit", required=True)
    parser.add_argument("--trusted-commit", required=True, help="Independently pinned verifier checkout commit")
    parser.add_argument("--approval-file", type=Path, required=True)
    parser.add_argument("--approval-sha256", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        host = HOSTS.get(sys.platform)
        require(host is not None, "unsupported production qualification host")
        repo = args.repo.resolve()
        report = args.report.absolute()
        require(not report.exists() and not report.is_symlink() and
                not report.parent.resolve().is_relative_to(repo) and not report.parent.resolve().is_relative_to(ROOT),
                "report must be a new file outside source checkouts")
        result = qualify(repo, args.candidate_commit, args.base_commit, args.approval_file, args.approval_sha256,
                         args.trusted_commit, host)
        raw = qualification.canonical(result)
        with report.open("xb") as stream:
            stream.write(raw)
        print(f"PRODUCTION_HOST_EVIDENCE_OK: {host}; sha256={sha256(raw)}")
    except (ValueError, KeyError, OSError, ImportError) as exc:
        parser.exit(1, f"PRODUCTION_QUALIFICATION_BLOCKED: {exc}\n")


if __name__ == "__main__":
    main()
