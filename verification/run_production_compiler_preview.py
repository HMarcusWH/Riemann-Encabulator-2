"""Capture or replay the pinned finite-core compiler diagnostic.

Rustdoc observations cover the full candidate and are separate from authored
scope expectations. A matching report remains technical preview evidence.
"""

import argparse
import os
from pathlib import Path
import re
import sys
import tempfile

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_compiler_api as compiler
import check_epoch
import production_qualification as runner
import production_review as review
import production_scope as scope
import qualification_support as qualification


WORKFLOW = ".github/workflows/production-preview.yml"
JOB = "compiler-preview"
PUSH_REFS = {
    "refs/heads/main",
    "refs/heads/production/finite-core",
    "refs/heads/codex/2.0-qualification-and-math",
}
PULL_REQUEST_REF = re.compile(r"refs/pull/[1-9][0-9]*/merge")
INVENTORY_PATH = "verification/api_inventory.json"
SPEC_PATH = "verification/compiler_api_contract.json"
SHAPE_FIELDS = {"functions": "function_shapes", "fields": "field_types",
                "constants": "constant_types", "variants": "variant_shapes"}
AUTHORITY = {"authentication": "NOT_AUTHENTICATED", "release_state": "BLOCKED",
             "publication_authorized": False}


def require(ok, message):
    qualification.require(ok, message)


def historical(repo, env):
    commit, tree = check_epoch.LEGACY_COMMIT, check_epoch.LEGACY_TREE
    require(runner.git(repo, "rev-parse", commit + "^{tree}", env=env) == tree,
            "historical compiler registry tree mismatch")
    legacy = scope.Tree(repo, tree)
    registries = {path: legacy.read(path) for path in (INVENTORY_PATH, SPEC_PATH)}
    inventory, spec = (scope.inherited.parse(registries[path], path) for path in (INVENTORY_PATH, SPEC_PATH))
    identity = {"commit": commit, "tree": tree,
                "registry_sha256": {path: qualification.sha256(raw) for path, raw in sorted(registries.items())}}
    return identity, inventory, spec


def item_set(entries):
    result = {(item["kind"], item["symbol"]) for item in entries}
    require(len(entries) == len(result), "duplicate compiler or source declaration identity")
    return result


def compare(actual, declarations, legacy_inventory, spec):
    observed = item_set(actual["entries"])
    source = item_set(declarations)
    legacy = item_set(legacy_inventory["items"])
    require(observed == source, "compiler and source declarations differ; missing=" + repr(sorted(source - observed))
            + "; extra=" + repr(sorted(observed - source)))
    require(legacy <= observed, "missing inherited compiled API: " + repr(sorted(legacy - observed)))
    for key, observed_key in SHAPE_FIELDS.items():
        expected = spec[key]
        got = actual[observed_key]
        changed = sorted(name for name, shape in expected.items() if name not in got or got[name] != shape)
        require(not changed, "inherited compiled " + key + " differ: " + repr(changed))
    return {"current_source_declarations": len(source), "current_compiler_declarations": len(observed),
            "inherited_declarations": len(legacy), "inherited_shapes": {key: len(spec[key]) for key in SHAPE_FIELDS},
            "additional_observations": len(observed - legacy)}


def source_identity(repo, commit, env):
    tree = runner.candidate_identity(repo, commit, check_epoch.LEGACY_COMMIT, env)
    candidate = scope.Tree(repo, tree)
    workflow = candidate.identity(WORKFLOW)
    require(workflow is not None, "compiler diagnostic workflow absent")
    return candidate, {"repository": scope.REPOSITORY, "commit": commit, "tree": tree,
                       "workflow_path": WORKFLOW, "workflow_sha256": workflow["sha256"]}


def validate_provider(provider, source):
    if provider is None:
        return
    review.keys(provider, "repository repository_id run_id run_attempt head_sha workflow_ref workflow_sha job event", "workflow context")
    prefix = f"{source['repository']}/{WORKFLOW}@"
    workflow_ref = provider["workflow_ref"]
    require(isinstance(workflow_ref, str) and workflow_ref.startswith(prefix),
            "stale or different compiler workflow context")
    ref = workflow_ref[len(prefix):]
    event = provider["event"]
    ref_matches_event = ((event == "push" and ref in PUSH_REFS)
                         or (event == "pull_request" and PULL_REQUEST_REF.fullmatch(ref) is not None))
    require(provider["repository"] == source["repository"] and provider["head_sha"] == source["commit"]
            and provider["workflow_sha"] == source["commit"] and provider["job"] == JOB and ref_matches_event,
            "stale or different compiler workflow context")
    require(all(type(provider[key]) is int and provider[key] > 0 for key in ("repository_id", "run_id", "run_attempt")),
            "invalid compiler provider run identity")


def provider_context(env, source):
    if env.get("GITHUB_ACTIONS") != "true":
        return None
    provider = {"repository": env["GITHUB_REPOSITORY"], "repository_id": int(env["GITHUB_REPOSITORY_ID"]),
                "run_id": int(env["GITHUB_RUN_ID"]), "run_attempt": int(env["GITHUB_RUN_ATTEMPT"]),
                "head_sha": env["GITHUB_SHA"], "workflow_ref": env["GITHUB_WORKFLOW_REF"],
                "workflow_sha": env["GITHUB_WORKFLOW_SHA"], "job": env["GITHUB_JOB"],
                "event": env["GITHUB_EVENT_NAME"]}
    validate_provider(provider, source)
    return provider


def observe(raw, declarations, inventory, spec, identity):
    paths = compiler.approved_nominal_paths({"items": declarations})
    actual = compiler.observe_exports(compiler.parse_rustdoc(raw, production=True), spec,
                                      nominal_paths=paths, production=True)
    summary = compare(actual, declarations, inventory, spec)
    actual.update(identity, rustdoc_sha256=qualification.sha256(raw), rustdoc_json=raw.decode("utf-8"))
    compiler.validate_evidence_identity(actual, spec)
    return actual, summary


def capture(repo, source, candidate, baseline, inventory, spec, env):
    require(sys.platform == "linux", "compiler diagnostic requires the Linux inspection host")
    runner.checked_tree(repo, source["commit"], repo, env)
    provider = provider_context(os.environ, source)
    declarations = review.source_declarations(candidate)
    identity = compiler.inspection_identity(spec, env)
    with tempfile.TemporaryDirectory(prefix="encabulator-compiler-preview-") as name:
        work = Path(name).resolve()
        require(not work.is_relative_to(repo), "compiler preview temporary directory inside checkout")
        build_env = {**env, "CARGO_HOME": str(work / "cargo"), "CARGO_TARGET_DIR": str(work / "target")}
        command = runner.portability_command_plan(spec["nightly"])[-1]
        execution = runner.recorded(command, repo, build_env)
        path = work / "target/doc/riemann_encabulator.json"
        require(path.is_file() and not path.is_symlink() and path.stat().st_size <= compiler.MAX_PRODUCTION_RUSTDOC_BYTES,
                "missing or oversized production Rustdoc JSON")
        actual, summary = observe(path.read_bytes(), declarations, inventory, spec, identity)
    require(runner.git(repo, "rev-parse", "HEAD", "HEAD^{tree}", env=env).splitlines() == [source["commit"], source["tree"]],
            "candidate checkout identity changed during compiler capture")
    runner.checked_tree(repo, source["commit"], repo, env)
    return {"schema_version": 1, "kind": "finite-core-compiler-preview", "source": source,
            "provider_context": provider, "historical_compiler_baseline": baseline, "command": execution,
            "source_declarations": declarations, "compiler": actual, "observed_counts": summary,
            "new_shapes_status": "OBSERVED_PENDING_INDEPENDENT_REVIEW", **AUTHORITY}


def verify(record, source, candidate, baseline, inventory, spec):
    review.keys(record, "schema_version kind source provider_context historical_compiler_baseline command "
                "source_declarations compiler observed_counts new_shapes_status authentication release_state publication_authorized",
                "compiler preview")
    require(type(record["schema_version"]) is int and record["schema_version"] == 1
            and record["kind"] == "finite-core-compiler-preview" and record["source"] == source
            and record["historical_compiler_baseline"] == baseline, "wrong compiler preview identity")
    require(record["authentication"] == AUTHORITY["authentication"] and record["release_state"] == AUTHORITY["release_state"]
            and record["publication_authorized"] is False
            and record["new_shapes_status"] == "OBSERVED_PENDING_INDEPENDENT_REVIEW", "compiler preview asserts approval")
    validate_provider(record["provider_context"], source)
    review.command_steps([record["command"]], [runner.portability_command_plan(spec["nightly"])[-1]])
    declarations = review.source_declarations(candidate)
    require(record["source_declarations"] == declarations, "wrong recorded source declaration rows")
    compiled = record["compiler"]
    compiler.validate_evidence_identity(compiled, spec)
    require(isinstance(compiled.get("rustdoc_json"), str), "missing raw compiler preview JSON")
    raw = compiled["rustdoc_json"].encode("utf-8")
    require(0 < len(raw) <= compiler.MAX_PRODUCTION_RUSTDOC_BYTES
            and qualification.sha256(raw) == compiled["rustdoc_sha256"], "compiler preview raw digest mismatch")
    fields = ("toolchain", "rustdoc_toolchain", "nightly", "compiler_commit", "compiler_release", "compiler_commit_date")
    identity = {key: compiled[key] for key in fields}
    actual, summary = observe(raw, declarations, inventory, spec, identity)
    require(compiled == actual and summary == record["observed_counts"], "raw compiler and reported preview differ")
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("capture", "verify"))
    parser.add_argument("--repo", type=Path, default=runner.ROOT)
    parser.add_argument("--candidate-commit", help="Exact commit, defaults to the current checkout")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        repo = args.repo.resolve()
        env = runner.launch_env()
        commit = args.candidate_commit or runner.git(repo, "rev-parse", "HEAD", env=env)
        candidate, source = source_identity(repo, commit, env)
        baseline, inventory, spec = historical(repo, env)
        if args.command == "capture":
            require(not args.report.exists() and not args.report.is_symlink(), "compiler preview report must be new")
            record = capture(repo, source, candidate, baseline, inventory, spec, env)
            summary = verify(record, source, candidate, baseline, inventory, spec)
            data = qualification.canonical(record)
            require(len(data) <= review.MAX_REPORT, "oversized compiler preview report")
            with args.report.open("xb") as stream:
                stream.write(data)
        else:
            require(args.report.is_file() and not args.report.is_symlink()
                    and args.report.stat().st_size <= review.MAX_REPORT, "missing or oversized compiler preview report")
            data = args.report.read_bytes()
            record = scope.inherited.parse(data, "compiler preview report")
            require(qualification.canonical(record) == data, "noncanonical compiler preview report")
            summary = verify(record, source, candidate, baseline, inventory, spec)
        print(f"PRODUCTION_COMPILER_PREVIEW_OK: {summary['current_compiler_declarations']} declarations, "
              f"{summary['inherited_declarations']} inherited; sha256={qualification.sha256(data)}")
    except (ValueError, KeyError, OSError, TypeError, RecursionError) as exc:
        parser.exit(1, f"PRODUCTION_COMPILER_PREVIEW_BLOCKED: {exc}\n")


if __name__ == "__main__":
    main()
