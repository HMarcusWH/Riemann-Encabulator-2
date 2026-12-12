"""Prepare review inputs or reconcile raw local technical reports for an exact tree.

Run from the separately pinned trusted checkout. Inspection reads Git objects
without checking out or running candidate files. Local report reconciliation
carries no GitHub artifact origin, independent mathematical review or release
authority.
"""

import argparse
from collections import defaultdict
from pathlib import Path
import re
import subprocess
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_api
import check_compiler_api as compiler
import check_docs as docs
import production_qualification as runner
import production_scope as scope
import qualification_support as qualification
import reconcile_evidence as evidence


MAX_REPORT = 32 * 1024 * 1024
MAX_PACKAGE = 16 * 1024 * 1024
HOSTS = {"linux", "macos", "windows"}
TEST_PATH = r"tests/[a-z_][a-z_0-9]*\.rs"
KINDS = {"signature": {"function", "method"}, "trait": {"trait"}}


def require(ok, message):
    qualification.require(ok, message)


def git_bytes(root, *args, env):
    local_env = {**env, "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"}
    try:
        result = subprocess.run(["git", "--no-replace-objects", *args], cwd=root, env=local_env,
                                capture_output=True, check=False, timeout=15)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("pinned Git source lookup timed out: " + args[0]) from exc
    require(result.returncode == 0, "pinned Git source lookup failed: " + " ".join(args))
    return result.stdout


def external_sources(repo, sources, env):
    paths_by_commit = defaultdict(set)
    for source in sources:
        commit = source["commit"]
        require(runner.SHA1.fullmatch(commit) is not None, "invalid source commit")
        paths_by_commit[commit].add(scope.path(source["path"]))
    pins = {}
    for commit, paths in sorted(paths_by_commit.items()):
        require(git_bytes(repo, "cat-file", "-t", commit, env=env) == b"commit\n", "source pin is not a commit")
        names = sorted(paths)
        for offset in range(0, len(names), 64):
            chunk = names[offset:offset + 64]
            raw = git_bytes(repo, "ls-tree", "-z", "--full-tree", commit, "--",
                            *(":(literal)" + name for name in chunk), env=env)
            files = scope.inherited.tree_blobs(raw)
            missing = set(chunk) - files.keys()
            require(files.keys() == set(chunk), "source path missing or ambiguous: " + ", ".join(sorted(missing)))
            pins.update({(commit, name): oid for name, oid in files.items()})
    for source in sources:
        key = source["commit"], source["path"]
        require(pins[key] == source["blob_sha1"], "source blob mismatch: " + source["id"])
    local_env = {**env, "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"}
    digests = scope.inherited.batch_blobs(repo, pins.values(), env=local_env, timeout=15)
    return {key: digests[oid][1] for key, oid in pins.items()}


def external_source(repo, source, env):
    return external_sources(repo, [source], env)[source["commit"], source["path"]]


def inspect_sources(candidate, expected, roots, env):
    membership = expected["membership"]
    external = defaultdict(list)
    local = set()
    for item in membership["sources"]:
        if membership["source_authority"].get(item["id"]) == "NEW_LOCAL_JUSTIFICATION":
            local.add(item["path"])
        elif item["repo"] in roots:
            external[item["repo"]].append(item)
    if local:
        candidate.prefetch(local & candidate.files.keys())
    pins = {repo: external_sources(roots[repo], sources, env) for repo, sources in external.items()}
    results = []
    for item in membership["sources"]:
        ident = item["id"]
        authority = membership["source_authority"].get(ident)
        result = {"id": ident, "repository": item["repo"], "commit": item["commit"],
                  "path": item["path"], "git_blob_sha1": item["blob_sha1"], "authority": authority,
                  "kind": item["kind"], "declaration": item["declaration"], "locator": item["locator"]}
        if authority == "NEW_LOCAL_JUSTIFICATION":
            identity = candidate.identity(item["path"])
            require(identity is not None and identity["blob"] == item["blob_sha1"], "local source differs: " + ident)
            result.update(status="CANDIDATE_SOURCE_BLOB_MATCH", sha256=identity["sha256"])
        elif item["repo"] in roots:
            digest = pins[item["repo"]][item["commit"], item["path"]]
            result.update(status="PINNED_GIT_SOURCE_BLOB_MATCH", sha256=digest)
        else:
            result.update(status="SOURCE_CLONE_REQUIRED", sha256=None)
        results.append(result)
    return results


def inspect(repo, commit, tree, base, verifier, sources, env):
    expected = scope.proposal(repo, tree, base)
    census = {kind: len(rows) for kind, rows in expected["membership"].items()}
    audit = inspect_sources(scope.Tree(repo, tree), expected, sources, env)
    return {"schema_version": 1, "kind": "production-review-input", "candidate_commit": commit,
            "candidate_tree": tree, "trusted_verifier": verifier,
            "trusted_verifier_sha256": scope.verifier_digests(), "expected": expected,
            "expected_sha256": qualification.sha256(scope.CANONICAL(expected)), "counts": census,
            "source_blobs": audit, "source_review": "INDEPENDENT_REVIEW_PENDING",
            "authentication": "NOT_AUTHENTICATED", "release_state": "BLOCKED", "publication_authorized": False}


def source_declarations(candidate):
    """Read the source census from pinned Git blobs, without compiler output."""
    root = "src/lib.rs"
    root_items = check_api.scan(root, candidate.read(root), production=True)
    public = {root, "src/error.rs"} | {
        "src/" + entry.rsplit("::", 1)[-1] + ".rs" for entry in root_items if entry.startswith("module|")
    }
    entries = []
    for path in sorted(public):
        for key in sorted(check_api.scan(path, candidate.read(path), production=True)):
            kind, symbol = key.split("|", 1)
            entries.append({"path": path, "kind": kind, "symbol": symbol})
    return entries


def inventory(repo, commit, tree, base, verifier, env):
    """List candidate source declarations before any production selection exists."""
    base_tree = runner.git(repo, "rev-parse", base + "^{tree}", env=env)
    candidate, predecessor = scope.Tree(repo, tree), scope.Tree(repo, base_tree)
    legacy_inventory_path = "verification/api_inventory.json"
    raw = predecessor.read(legacy_inventory_path)
    prior = scope.inherited.parse(raw, legacy_inventory_path)
    old = {(row["path"], row["kind"], row["symbol"]) for row in prior["items"]}
    require(len(old) == len(prior["items"]), "duplicate predecessor API identity")
    current = {(row["path"], row["kind"], row["symbol"]) for row in source_declarations(candidate)}
    paths = {path for path in candidate.files.keys() | predecessor.files.keys()
             if path.startswith("src/") and path.endswith(".rs")}
    changes = {path: {"predecessor": predecessor.identity(path), "candidate": candidate.identity(path)}
               for path in sorted(paths) if candidate.files.get(path) != predecessor.files.get(path)}

    def rows(entries):
        return [{"path": path, "kind": kind, "symbol": symbol} for path, kind, symbol in sorted(entries)]

    return {"schema_version": 1, "kind": "production-api-review-inventory", "candidate_commit": commit,
            "candidate_tree": tree, "base_commit": base, "base_tree": base_tree, "trusted_verifier": verifier,
            "base_api_sha256": qualification.sha256(raw), "candidate_api_count": len(current),
            "added_declarations": rows(current - old), "missing_predecessor_declarations": rows(old - current),
            "changed_source_blobs": changes, "production_selection_present": scope.SELECTION in candidate.files,
            "status": "SOURCE_CENSUS_FOR_REVIEW", "authentication": "NOT_AUTHENTICATED",
            "release_state": "BLOCKED", "publication_authorized": False}


def keys(row, required, label):
    require(type(row) is dict and set(row) == set(required.split()), "unexpected " + label + " fields")


def has_digest(value):
    return isinstance(value, str) and runner.SHA256.fullmatch(value) is not None


def read_receipt(filename, pinned_digest, repo):
    require(has_digest(pinned_digest), "full external report digest required")
    require(filename.is_file() and not filename.is_symlink() and filename.stat().st_size <= MAX_REPORT,
            "missing, unsafe or oversized report")
    path = filename.resolve()
    require(not path.is_relative_to(repo) and not path.is_relative_to(runner.ROOT), "host reports must be external files")
    raw = path.read_bytes()
    require(len(raw) <= MAX_REPORT and qualification.sha256(raw) == pinned_digest, "host report digest mismatch")
    row = scope.inherited.parse(raw, "host report")
    require(qualification.canonical(row) == raw, "host report is not canonical")
    return row


def raw_stdout(row):
    value = row["stdout"]
    require(isinstance(value, str) and qualification.sha256(value.encode()) == row["stdout_sha256"],
            "raw stdout digest mismatch")
    return value


def command_steps(records, expected):
    require([row["argv"] for row in records] == expected, "wrong ordered command receipt membership")
    for row in records:
        keys(row, "argv stdout_sha256 stderr_sha256", "command receipt")
        require(has_digest(row["stdout_sha256"]) and has_digest(row["stderr_sha256"]), "missing command output digest")


def replay_targets(rows, expected_paths, plan):
    require([row["path"] for row in rows] == expected_paths, "wrong ordered test target membership")
    for row in rows:
        keys(row, "path tests stdout stdout_sha256", "Rust target")
        tests = sorted(evidence.parse_rust(raw_stdout(row), plan.get(row["path"], {})))
        require(tests and tests == row["tests"], "Rust target test receipt differs from actual output")


def derived_recipe_records(candidate, approved):
    found = {}
    for path in sorted({row["path"] for row in approved["membership"]["recipes"]}):
        for ident, row in docs.parse_recipes(candidate.read(path).decode("utf-8"), path).items():
            require(ident not in found, "duplicate approved documentation recipe")
            found[ident] = row
    require([{"id": ident, "path": row["path"]} for ident, row in sorted(found.items())]
            == approved["membership"]["recipes"], "wrong approved recipe membership")
    return [docs.record(row, row["expected"]) for _, row in sorted(found.items())]


def exact_registry(candidate, approved, suffix):
    path = f"verification/{suffix}.json"
    raw = candidate.read(path)
    require(qualification.sha256(raw) == approved["registry_sha256"][path], "approved registry digest mismatch")
    return scope.inherited.parse(raw, path)


def report_authority(row, host, commit, tree, verifier, approved):
    keys(row, "schema_version kind host candidate_commit candidate_tree approved_scope approval_sha256 "
         "trusted_verifier inherited observed authentication release_state publication_authorized", "host report")
    require(type(row["schema_version"]) is int and row["schema_version"] == 1
            and row["kind"] == "production-host-technical-evidence" and row["host"] == host
            and (row["candidate_commit"], row["candidate_tree"]) == (commit, tree)
            and row["trusted_verifier"] == verifier and row["approved_scope"] == approved
            and row["approval_sha256"] == approved["approval_sha256"], "stale or different host report context")
    require(row["authentication"] == "NOT_AUTHENTICATED" and row["release_state"] == "BLOCKED"
            and row["publication_authorized"] is False, "host report asserts release authority")
    check_inherited(row["inherited"], host)


def check_inherited(inherited, host):
    require((inherited["commit"], inherited["tree"], inherited["legacy_commit"], inherited["legacy_tree"])
            == (runner.INHERITED_COMMIT, runner.INHERITED_TREE, runner.check_epoch.LEGACY_COMMIT,
                runner.check_epoch.LEGACY_TREE), "wrong inherited replay identity")
    if host == "linux":
        replay, preflight = inherited["reproduction"], inherited["compiler_preflight"]
        require(replay["argv"][1:] == ["-B", "-E", "verification/reproduce.py", "--local"]
                and preflight["argv"][1:] == ["-B", "-E", "verification/compiler_preflight.py"],
                "wrong inherited replay commands")
        command_steps([replay, preflight], [replay["argv"], preflight["argv"]])


def report_package(observed, allowlist):
    package = observed["package"]
    keys(package, "paths archive_paths sha256 size_bytes", "package")
    require(package["paths"] == allowlist and has_digest(package["sha256"])
            and type(package["size_bytes"]) is int and 0 < package["size_bytes"] <= MAX_PACKAGE,
            "wrong package receipt")
    expected = sorted(set(allowlist) | {".cargo_vcs_info.json", "Cargo.toml.orig"})
    require(docs.check_package_list(package["archive_paths"], allowlist) == package["archive_paths"] == expected,
            "wrong actual package member inventory")
    return package["sha256"], package["size_bytes"]


def check_report(row, host, plan, inventory, spec, recipes, approved):
    observed = row["observed"]
    runner.validate_rustc(observed["rustc"], host)
    command_steps(observed["host_commands"], runner.host_command_plan())
    command_steps(observed["staged_commands"], runner.staged_command_plan())
    case_ids, control_ids, targets = plan
    for profiles in (observed["profiles"], observed["external_consumer"]["profiles"]):
        require([profile["profile"] for profile in profiles] == list(runner.PROFILES), "wrong profile sequence")
        for profile in profiles:
            require(profile["case_ids"] == sorted(case_ids) and profile["control_ids"] == sorted(control_ids),
                    "wrong replay case or control inventory")
    external = observed["external_consumer"]
    require(has_digest(external["lock_sha256"]), "missing external consumer lock identity")
    require(external["probes"] == {label: sorted(item["symbol"] for item in inventory["items"] if item["kind"] in kinds)
                                   for label, kinds in KINDS.items()}, "wrong external consumer API probe inventory")
    require(external["privacy_controls"] == [{"probe": "private-module", "diagnostic": "E0603"},
                                              {"probe": "private-fields", "diagnostic": "E0451"}],
            "wrong external privacy controls")
    allowlist = approved["package_paths"]
    package_targets = sorted(path for path in allowlist if re.fullmatch(TEST_PATH, path))
    for actual, isolated in zip(observed["profiles"], external["profiles"], strict=True):
        flags = ["--release"] if actual["profile"] == "release" else []
        command_steps([actual["all_targets"]], [runner.cargo("test", [*flags, "--all-targets"])])
        replay_targets(actual["targets"], sorted(targets), targets)
        replay_targets(isolated["targets"], package_targets, targets)
        replay_targets([isolated["interface"]], ["tests/api_probe.rs"], {})
        require(runner.PROBE_TESTS <= set(isolated["interface"]["tests"])
                and isolated["recipes"] == recipes
                and isolated["contract_ids"] == sorted(item["id"] for item in approved["membership"]["contracts"]),
                "wrong staged consumer recipe, test or contract scope")
    if host == "linux":
        modes = observed["reference_modes"]
        require([item["mode"] for item in modes] == ["normal", "optimized"], "wrong Python mode membership")
        for mode in modes:
            evidence.validate_toolchain(mode["python"], "reference-" + mode["mode"])
            require(sorted(evidence.parse_reference(raw_stdout(mode), case_ids)) == mode["case_ids"],
                    "wrong Python case receipt")
        inspection = observed["portability_and_compiler"]
        runner.validate_rustc(inspection["msrv_toolchain"], "linux", "1.85.0")
        command_steps(inspection["commands"], runner.portability_command_plan(spec["nightly"]))
        raw = inspection["compiler"]
        compiler.verify_raw_evidence(raw, inventory, spec, nominal_paths=compiler.approved_nominal_paths(inventory),
                                     production=True)
    else:
        require("reference_modes" not in observed and "portability_and_compiler" not in observed,
                "unexpected non-Linux inspection lane")
    return report_package(observed, allowlist)


def replay_inputs(candidate, selected):
    inventory = exact_registry(candidate, selected, "api_inventory")
    spec = exact_registry(candidate, selected, "compiler_api_contract")
    contracts = exact_registry(candidate, selected, "module_contracts")["contracts"]
    controls = exact_registry(candidate, selected, "counterexamples")["controls"]
    plan = evidence.expected_plan(contracts, controls, target_pattern=TEST_PATH)
    recipes = derived_recipe_records(candidate, selected)
    return plan, inventory, spec, recipes


def reconcile(repo, commit, tree, verifier, approved, receipts):
    require(set(receipts) == HOSTS, "exact Linux, macOS and Windows report inputs required")
    candidate = scope.Tree(repo, tree)
    plan, inventory, spec, recipes = replay_inputs(candidate, approved)
    packages = set()
    for host, (path, digest) in sorted(receipts.items()):
        row = read_receipt(path, digest, repo)
        report_authority(row, host, commit, tree, verifier, approved)
        packages.add(check_report(row, host, plan, inventory, spec, recipes, approved))
    require(len(packages) == 1, "staged package archive differs by host")
    digest, size = packages.pop()
    return {"schema_version": 1, "kind": "production-local-report-reconciliation", "candidate_commit": commit,
            "candidate_tree": tree, "trusted_verifier": verifier, "scope_sha256": approved["selection_sha256"],
            "approval_sha256": approved["approval_sha256"], "graph_sha256": approved["graph_sha256"],
            "reports": {host: row[1] for host, row in sorted(receipts.items())},
            "package_sha256": digest, "package_size_bytes": size, "reference_cases": len(plan[0]),
            "negative_controls": len(plan[1]), "recipes": len(recipes), "raw_compiler_rechecked": True,
            "provider_integrity": "NOT_ESTABLISHED_BY_LOCAL_REPORTS", "authentication": "NOT_AUTHENTICATED",
            "release_state": "BLOCKED", "publication_authorized": False}


def collect(raw, delimiter, count):
    result = {}
    for item in raw:
        fields = item.split(delimiter, count - 1)
        require(len(fields) == count and all(fields), "malformed input mapping")
        key = fields[0]
        require(key not in result, "repeated input mapping: " + key)
        result[key] = fields[1:]
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("inventory", "inspect", "reconcile-local"))
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--candidate-commit", required=True)
    parser.add_argument("--base-commit", required=True)
    parser.add_argument("--trusted-commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--source-repo", action="append", default=[], metavar="OWNER/REPOSITORY=PATH")
    parser.add_argument("--receipt", action="append", default=[], metavar="HOST=SHA256=PATH")
    parser.add_argument("--approval-file", type=Path)
    parser.add_argument("--approval-sha256")
    args = parser.parse_args(argv)
    try:
        repo = args.repo.resolve()
        output = args.output.absolute()
        require(not output.exists() and not output.is_symlink() and not output.parent.resolve().is_relative_to(repo)
                and not output.parent.resolve().is_relative_to(runner.ROOT), "output must be a new external file")
        env = runner.launch_env()
        verifier = runner.verifier_identity(args.trusted_commit, env)
        tree = runner.candidate_identity(repo, args.candidate_commit, args.base_commit, env)
        if args.command == "inventory":
            require(not (args.receipt or args.approval_file or args.approval_sha256 or args.source_repo),
                    "inventory takes no approval, reports or research checkouts")
            result = inventory(repo, args.candidate_commit, tree, args.base_commit, verifier, env)
        elif args.command == "inspect":
            require(not (args.receipt or args.approval_file or args.approval_sha256), "inspect takes no approval or reports")
            source_roots = {name: Path(values[0]).resolve() for name, values in collect(args.source_repo, "=", 2).items()}
            result = inspect(repo, args.candidate_commit, tree, args.base_commit, verifier, source_roots, env)
        else:
            require(not args.source_repo and args.approval_file and args.approval_sha256,
                    "reconciliation requires externally pinned approval and report digests")
            raw = runner.load_approval(args.approval_file, args.approval_sha256, repo)
            approved = scope.validate(repo, tree, args.base_commit, raw, args.approval_sha256)
            paths = {host: (Path(values[1]), values[0]) for host, values in collect(args.receipt, "=", 3).items()}
            result = reconcile(repo, args.candidate_commit, tree, verifier, approved, paths)
        data = qualification.canonical(result)
        with output.open("xb") as stream:
            stream.write(data)
        print(f"PRODUCTION_REVIEW_RECORD_OK: {args.command}; sha256={qualification.sha256(data)}")
    except (ValueError, KeyError, TypeError, OSError, UnicodeError, RecursionError) as exc:
        parser.exit(1, f"PRODUCTION_REVIEW_BLOCKED: {exc}\n")


if __name__ == "__main__":
    main()
