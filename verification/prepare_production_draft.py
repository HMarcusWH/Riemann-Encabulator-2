"""Observe an exact Git candidate and create an editable, unapproved review worklist."""

import argparse
from collections import defaultdict
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile

# The authoring tool uses its own support files under isolated Python.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_api
import check_compiler_api as compiler
import generate_scope as inherited
import production_qualification as qualification
import production_scope as scope
from reconcile_evidence import MARKER, TEST, parse_reference, parse_rust
from run_production_preview import recipes


ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()
REFERENCE = "verification/reference.py"
FORMAT = "production-scope-draft-v1"
AUTHORITY = "OBSERVED_REVIEW_INPUT"
FIXTURE_ROOTS = ("tests/data/", "tests/fixtures/")
CARGO_TARGET = re.compile(r"Running (?:unittests )?(.+?) \(.+\)")
CATEGORIES = {"modules", "api", "cases", "tests", "fixtures", "recipes", "protected_paths",
              "fragments", "package_paths", "contracts", "controls", "sources", "bindings"}
ARTIFACTS = {"rustdoc.json", "rust-debug.log", "rust-release.log",
             "reference-normal.json", "reference-optimized.json"}


def api_key(kind, symbol):
    return kind + " " + symbol


def worklist_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


class ReferenceOutput(io.StringIO):
    def __init__(self, root):
        super().__init__()
        self.root = root
        self.locations = defaultdict(list)

    def write(self, text):
        for line in text.splitlines():
            marker = MARKER.fullmatch(line.strip())
            if marker is not None and marker[1] == "REFERENCE_CASE":
                frame = sys._getframe(1)
                while frame:
                    file = Path(frame.f_code.co_filename)
                    if file.is_absolute() and file.is_relative_to(self.root):
                        self.locations[marker[2]].append({
                            "path": file.relative_to(self.root).as_posix(), "line": frame.f_lineno,
                        })
                        break
                    frame = frame.f_back
        return super().write(text)


def trace_reference(root):
    output = ReferenceOutput(root)
    sys.argv = [str(root / REFERENCE)]
    sys.path.insert(0, str(root / "verification"))
    with redirect_stdout(output):
        runpy.run_path(sys.argv[0], run_name="__main__")
    text = output.getvalue()
    parse_reference(text, output.locations)
    scope.require(all(len(rows) == 1 for rows in output.locations.values()),
                  "unbound or repeated Python emitter")
    return {"stdout": text, "owners": {key: values[0] for key, values in output.locations.items()}}


def rust_members(log, tracked):
    """Split combined sequential Cargo output and check each libtest record."""
    blocks = {}
    current = None
    for line in log.splitlines():
        target = CARGO_TARGET.fullmatch(line.strip())
        if target:
            current = target[1].replace("\\", "/")
            scope.require(current in tracked and current not in blocks, f"unknown or duplicate Rust target: {current}")
            blocks[current] = []
        elif current is not None:
            blocks[current].append(line)
    scope.require(blocks, "no Rust test targets observed")
    tests, cases = {}, {}
    for path, block in blocks.items():
        ownership = {}
        active = None
        for line in block:
            line = line.strip()
            test = TEST.fullmatch(line)
            if test:
                active = test[1]
                scope.require(active not in ownership, f"duplicate Rust test: {path}::{active}")
                ownership[active] = set()
                line = (test[2] or "").strip()
            marker = MARKER.fullmatch(line)
            if marker and marker[1] == "RUST_REFERENCE_CASE":
                rid = marker[2]
                scope.require(active in ownership and rid not in cases, f"unbound or repeated Rust case: {rid}")
                ownership[active].add(rid)
                cases[rid] = {"path": path, "test": active}
        names = parse_rust("\n".join(block), ownership)
        scope.require(names == ownership.keys(), f"Rust test inventory differs: {path}")
        for name in sorted(names):
            tests[f"{path}::{name}"] = {"path": path, "name": name, "case_ids": sorted(ownership[name])}
    return tests, cases, sorted(blocks)


def run_combined(command, root, env):
    result = subprocess.run(command, cwd=root, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, encoding="utf-8", check=False)
    scope.require(result.returncode == 0, f"failed command: {' '.join(command)}\n{result.stdout[-4000:]}")
    return result.stdout


def compiler_inventory(raw, spec, tree):
    with redirect_stdout(sys.stderr):
        document = compiler.parse_rustdoc(raw, production=True)
    # This map contains observed names. The actual qualification route still
    # builds its nominal map from the independently approved inventory.
    nominal = {**compiler.LOCAL_PATHS, **{
        "::".join(row["path"]): row["path"][-1]
        for row in document["paths"].values()
        if row["crate_id"] == 0 and row["kind"] in {"struct", "enum"}
    }}
    scope.require(len(nominal.values()) == len(set(nominal.values())), "observed nominal spellings collide")
    report = compiler.observe_exports(document, spec, nominal_paths=nominal, production=True, include_item_ids=True)
    modules, source_paths, diagnostics = {}, defaultdict(list), {}
    private_modules = []
    for path in sorted(tree.files):
        if not path.startswith("src/") or not path.endswith(".rs"):
            continue
        modules[path] = tree.identity(path)
        if check_api.is_private_production_module(path, tree.read):
            private_modules.append(path)
            continue
        try:
            names = check_api.scan(path, tree.read(path), production=True)
        except ValueError as exc:
            diagnostics[path] = str(exc)
            continue
        for declaration in names:
            kind, symbol = declaration.split("|", 1)
            source_paths[api_key(kind, symbol)].append(path)
    shapes = {"function": "function_shapes", "method": "function_shapes", "field": "field_types",
              "constant": "constant_types", "variant": "variant_shapes"}
    observed_api = {}
    for row in report["entries"]:
        kind, symbol = row["kind"], row["symbol"]
        key = api_key(kind, symbol)
        item = document["index"][row["rustdoc_id"]]
        span = item["span"]
        if span is not None:
            name = span["filename"].replace("\\", "/")
            scope.require(name in modules, f"untracked compiler source span: {key}: {name}")
            span = {**span, "filename": name}
        observed_api[key] = {**row, "source_paths": sorted(source_paths.get(key, [])), "span": span,
                             "shape": report[shapes[kind]][symbol] if kind in shapes else item["inner"],
                             "signature_metadata": report["signature_metadata"].get(symbol)}
    return modules, observed_api, {
        "private_source_modules": private_modules,
        "unparsed_source_files": diagnostics,
        "source_only": sorted(source_paths.keys() - observed_api.keys()),
        "compiler_only": sorted(observed_api.keys() - source_paths.keys()),
    }


def fixture_inventory(tree):
    locations, fixtures = defaultdict(list), {}
    for path in sorted(tree.files):
        if not path.startswith(FIXTURE_ROOTS):
            continue
        fixtures[path] = tree.identity(path)
        for number, line in enumerate(tree.read(path).decode("utf-8").splitlines(), 1):
            token = re.match(r"(REF-[A-Z0-9-]+)(?=[|,\t ]|$)", line)
            if token:
                locations[token[1]].append({"path": path, "line": number})
    return fixtures, locations


def authored_inputs(before, candidate):
    """Bind the inherited rows and pre-existing authored fragments as separate hints."""
    modules, api, contracts, cases, controls, sources, bindings, protected, recipe_paths = (
        defaultdict(list) for _ in range(9)
    )
    fragments = {}
    package_additions = set()

    def add(owner, registries):
        for row in registries.get("module_contracts", {}).get("modules", []):
            modules[row["path"]].append({"source": owner, "value": row})
        for row in registries.get("module_contracts", {}).get("contracts", []):
            value = {key: item for key, item in row.items() if key != "reference_cases"}
            contracts[row["id"]].append({"source": owner, "value": value})
            for case in row["reference_cases"]:
                cases[case["id"]].append({"source": owner, "value": {**case, "contract_id": row["id"]}})
        compiler_spec = registries.get("compiler_api_contract", {})
        shapes = {"function": "functions", "method": "functions", "field": "fields",
                  "constant": "constants", "variant": "variants"}
        for row in registries.get("api_inventory", {}).get("items", []):
            shape = compiler_spec.get(shapes.get(row["kind"]), {}).get(row["symbol"])
            api[api_key(row["kind"], row["symbol"])].append({"source": owner, "value": row, "shape": shape})
        for row in registries.get("counterexamples", {}).get("controls", []):
            controls[row["id"]].append({"source": owner, "value": row})
        for row in registries.get("theorem_map", {}).get("sources", []):
            sources[row["id"]].append({"source": owner, "value": row})
        for row in registries.get("theorem_map", {}).get("bindings", []):
            bindings[row["contract_id"]].append({"source": owner, "value": row})

    add("PINNED_PREDECESSOR", {name: inherited.parse(before.read(scope.registry(name)), name)
                               for name in scope.REGISTRIES})
    for path in sorted(candidate.files):
        if not path.startswith(scope.PREFIX):
            continue
        raw = candidate.read(path)
        fragment = scope.canonical_json(raw, path)
        fragments[path] = {"path": path, "sha256": scope.SHA256(raw),
                           "package_id": fragment["package_id"], "scope_epoch": fragment["scope_epoch"]}
        add(path, fragment.get("registries", {}))
        package_additions.update(fragment.get("package_additions", []))
        for row in fragment.get("protected_paths", []):
            protected[row["path"]].append({"source": path, "value": row})
        for row in fragment.get("recipes", []):
            recipe_paths[row["id"]].append({"source": path, "value": row})
    for recipe, path in scope.authored_recipe_paths(before).items():
        recipe_paths[recipe].append({"source": "PINNED_PREDECESSOR", "value": {"id": recipe, "path": path}})
    return {"modules": modules, "api": api, "contracts": contracts, "cases": cases,
            "controls": controls, "sources": sources, "bindings": bindings, "fragments": fragments,
            "protected_paths": protected, "recipes": recipe_paths, "package_additions": package_additions}


def members(before, candidate, root, rustdoc, spec, python, rust):
    authored = authored_inputs(before, candidate)
    modules, api, discrepancies = compiler_inventory(rustdoc, spec, candidate)
    fixtures, locations = fixture_inventory(candidate)
    tests, rust_cases, targets = rust
    scope.require(python.keys() == rust_cases.keys(), "Python and actual Rust case IDs differ")
    scope.require(all(row["path"] in candidate.files for row in python.values()), "untracked Python emitter")
    cases = {key: {"python": python[key], "rust": rust_cases[key], "fixture_locations": locations.get(key, [])}
             for key in python}
    discrepancies.update({
        "authored_api_missing": sorted(authored["api"].keys() - api.keys()),
        "authored_cases_missing": sorted(authored["cases"].keys() - cases.keys()),
        "fixture_ids_without_markers": sorted(locations.keys() - cases.keys()),
        "authored_api_shape_changes": sorted(
            [key, record["source"]] for key in api.keys() & authored["api"].keys()
            for record in authored["api"][key] if record["shape"] is not None and record["shape"] != api[key]["shape"]
        ),
        "authored_case_ownership_changes": sorted(
            [key, record["source"]] for key in cases.keys() & authored["cases"].keys()
            for record in authored["cases"][key]
            if (record["value"]["rust_test_path"], record["value"]["rust_test_name"])
            != (cases[key]["rust"]["path"], cases[key]["rust"]["test"])
        ),
    })
    for key, rows in authored["controls"].items():
        for definition in rows:
            record = definition["value"]
            locator = f'{record["test_path"]}::{record["test_name"]}'
            if locator in tests:
                tests[locator].setdefault("known_control_ids", []).append(key)
            else:
                discrepancies.setdefault("authored_controls_missing", []).append([key, locator])
    for test in tests.values():
        test["known_control_ids"] = sorted(set(test.get("known_control_ids", [])))
    pkg, package = scope.package_policy(candidate)
    _, base_package = scope.package_policy(before, predecessor=True)
    packaged_recipes = recipes(root)
    previous_scope = inherited.parse(before.read(scope.RELEASE_SCOPE), scope.RELEASE_SCOPE)
    frozen = set(previous_scope["frozen_files"]) | set(inherited.REGISTRY_PATHS) | {
        path for path in candidate.files.keys() | before.files.keys() if path.startswith(scope.PROTECTED_ROOTS)
    }
    protected = {name: {"old": before.identity(name), "new": candidate.identity(name),
                        "change": before.files.get(name) != candidate.files.get(name)}
                 for name in sorted(frozen)}
    generated = set(inherited.REGISTRY_PATHS)
    changed = {name for name, row in protected.items() if row["change"]}
    discrepancies["missing_authored_owners"] = {
        "package_paths": sorted(package - base_package - authored["package_additions"]),
        "protected_paths": sorted(changed - generated - authored["protected_paths"].keys()),
        "recipes": sorted(packaged_recipes.keys() - authored["recipes"].keys()),
    }
    found = {"modules": modules, "api": api, "cases": cases, "tests": tests, "fixtures": fixtures,
             "recipes": packaged_recipes, "protected_paths": protected, "fragments": authored["fragments"],
             "package_paths": {path: candidate.identity(path) for path in sorted(package)}}
    for category in ("contracts", "controls", "sources", "bindings"):
        found[category] = {name: {} for name in authored[category]}
    for category in ("modules", "api", "cases", "controls", "contracts", "sources",
                     "bindings", "protected_paths", "recipes"):
        for name, row in found[category].items():
            row["previous_rows"] = authored[category].get(name, [])
    return found, discrepancies, targets, pkg


def draft_defaults(category, observed):
    previous = observed.get("previous_rows", [])
    value = previous[0]["value"] if previous else {}
    common = {"status": "UNREVIEWED", "rationale": None}
    test_roles = [role for role, field in (("REFERENCE", "case_ids"), ("CONTROL", "known_control_ids"))
                  if observed.get(field)]
    details = {
        "modules": {"module_id": value.get("id"), "depends_on": value.get("depends_on"), "description": None},
        "api": {"expected_path": value.get("path"), "expected_shape": previous[0].get("shape") if previous else None,
                "module_id": value.get("module_id"), "contract_id": value.get("contract_id")},
        "cases": {"contract_id": value.get("contract_id"), "fixture_paths": value.get("fixture_paths"),
                  "reference_path": value.get("reference_path"), "reference_case": value.get("reference_case"),
                  "rust_test_path": value.get("rust_test_path"), "rust_test_name": value.get("rust_test_name"),
                  "expected": value.get("expected")},
        "tests": {"classification": "_AND_".join(test_roles) or None,
                  "control_ids": observed.get("known_control_ids", []), "contract_ids": []},
        "controls": {"contract_id": value.get("contract_id"), "control": value or None},
        "contracts": {"contract": value or None},
        "sources": {"source": value or None, "authority": None},
        "bindings": {"binding": value or None},
        "protected_paths": {"contract_ids": value.get("contracts", []), "disposition": None,
                            "change_rationale": value.get("rationale")},
        "recipes": {"expected_path": value.get("path"), "expected": None, "disposition": None},
        "package_paths": {"include": None},
        "fixtures": {"contract_ids": [], "case_ids": []},
        "fragments": {"selected": None, "dependencies": None},
    }
    return {**common, **details[category]}


def build_worklist(observation, observation_sha):
    return {"format": FORMAT, "authority": AUTHORITY, "status": "PROPOSED",
            "release_authorized": False, "observation_sha256": observation_sha,
            "candidate": observation["candidate"], "base": observation["base"],
            "selection": {"scope_epoch": observation["scope_epoch"], "candidate_version": observation["candidate"]["version"],
                          "contract_ids": [], "fragment_ids": [], "exclusions": None, "profiles": None,
                          "version_policy": None},
            "review": {name: {key: draft_defaults(name, row) for key, row in rows.items()}
                       for name, rows in observation["members"].items()}}


def exact_outputs(repo, base_commit, commit):
    env = qualification.launch_env()
    oid = qualification.candidate_identity(repo, commit, base_commit, env)
    base, before = scope.open_base(repo, base_commit)
    original = {name: inherited.parse(before.read(scope.registry(name)), name) for name in scope.REGISTRIES}
    original_scope = inherited.parse(before.read(scope.RELEASE_SCOPE), scope.RELEASE_SCOPE)
    scope.check_inherited_floor(repo, before, original, original_scope)
    scope.check_predecessor_bytes(repo, before, original_scope)
    candidate = scope.Tree(repo, oid)
    artifacts = {}
    with tempfile.TemporaryDirectory(prefix="encabulator-scope-draft-") as directory:
        work = Path(directory).resolve()
        checkout = work / "candidate"
        with qualification.worktree(repo, commit, oid, checkout, env) as tracked:
            env = {**env, "CARGO_TARGET_DIR": str(work / "target")}
            ident = compiler.inspection_identity(original["compiler_api_contract"], env)
            host = qualification.HOSTS[sys.platform]
            rust_version = run_combined(["rustc", "+1.100.1", "-vV"], checkout, env)
            qualification.validate_rustc(rust_version, host)
            nightly = ident["nightly"]
            run_combined(qualification.cargo("rustdoc", ["--lib", "--", "-Z", "unstable-options", "--output-format", "json"],
                                             toolchain=nightly), checkout, env)
            artifacts["rustdoc.json"] = compiler.read_rustdoc(
                work / "target" / "doc" / "riemann_encabulator.json", production=True,
            )
            parsed_rust = {}
            for profile in ("debug", "release"):
                flags = ["--release"] if profile == "release" else []
                log = run_combined(qualification.cargo("test", [*flags, "--all-targets", "--", "--nocapture", "--test-threads=1"]),
                                   checkout, env)
                artifacts[f"rust-{profile}.log"] = log.encode()
                parsed_rust[profile] = rust_members(log, tracked)
            scope.require(parsed_rust["debug"] == parsed_rust["release"], "Rust mode ownership differs")
            python = []
            for flags in ([], ["-O"]):
                result = run_combined([sys.executable, "-B", "-I", *flags, str(SELF), "_trace", str(checkout)],
                                      checkout, env)
                parsed = inherited.parse(result.encode(), "traced Python reference")
                python.append(parsed)
                name = "reference-optimized.json" if flags else "reference-normal.json"
                artifacts[name] = inherited.canonical(parsed)
            scope.require(python[0] == python[1], "Python mode ownership or results differ")
            observed, notes, targets, pkg = members(
                before, candidate, checkout, artifacts["rustdoc.json"], original["compiler_api_contract"],
                python[0]["owners"], parsed_rust["debug"],
            )
    observation = {"format": FORMAT, "authority": AUTHORITY, "status": "PROPOSED",
                   "release_authorized": False,
                   "base": base, "candidate": {"commit": commit, "tree": oid, "version": pkg["version"]},
                   "scope_epoch": scope.next_epoch(before), "compiler": ident, "rust_targets": targets,
                   "replay_toolchain": {"host": host, "rustc": rust_version, "python": sys.version},
                   "members": observed, "review_notes": notes,
                   "evidence_sha256": {name: scope.SHA256(raw) for name, raw in artifacts.items()}}
    observation_raw = inherited.canonical(observation)
    return {**artifacts, "observation.json": observation_raw,
            "review-worklist.json": worklist_bytes(build_worklist(observation, scope.SHA256(observation_raw)))}


def check_draft(directory):
    observation_raw = (directory / "observation.json").read_bytes()
    observation = scope.canonical_json(observation_raw, "draft observation")
    scope.require((observation["format"], observation["authority"], observation["status"],
                   observation["release_authorized"]) == (FORMAT, AUTHORITY, "PROPOSED", False),
                  "draft observation has invalid authority or status")
    scope.require(observation["members"].keys() == CATEGORIES, "draft observation categories differ")
    worklist = inherited.parse((directory / "review-worklist.json").read_bytes(), "review worklist")
    expected = build_worklist(observation, scope.SHA256(observation_raw))
    scope.require(all(worklist[key] == expected[key] for key in expected if key not in {"review", "selection"}),
                  "worklist binding or proposed status differs")
    scope.require(set(worklist) == set(expected), "unknown or missing worklist header")
    selection = worklist["selection"]
    scope.require(set(selection) == set(expected["selection"]) and
                  all(selection[key] == expected["selection"][key] for key in ("scope_epoch", "candidate_version")),
                  "selection skeleton identity or fields differ")
    edits = worklist["review"]
    scope.require(edits.keys() == expected["review"].keys(), "worklist categories differ")
    for category, rows in edits.items():
        reference = expected["review"][category]
        scope.require(rows.keys() == reference.keys(), f"missing or extra review input: {category}")
        for key, value in rows.items():
            scope.require(type(value) is dict and value.keys() == reference[key].keys(),
                          f"review row fields differ: {category} {key}")
    scope.require(set(observation["evidence_sha256"]) == ARTIFACTS, "draft artifact inventory differs")
    for name in sorted(ARTIFACTS):
        scope.require(scope.SHA256((directory / name).read_bytes()) == observation["evidence_sha256"][name],
                      f"draft evidence digest mismatch: {name}")
    return {"status": "PROPOSED", "release_authorized": False, "candidate": observation["candidate"],
            "counts": {name: len(rows) for name, rows in edits.items()}, "review_notes": observation["review_notes"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    collect = commands.add_parser("collect", help="observe a candidate and create a draft review directory")
    collect.add_argument("--repo", type=Path, default=ROOT)
    collect.add_argument("--base-commit", required=True)
    collect.add_argument("--candidate-commit", required=True)
    collect.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("check", help="verify draft artifact identities and edit coverage")
    check.add_argument("directory", type=Path)
    trace = commands.add_parser("_trace", help=argparse.SUPPRESS)
    trace.add_argument("checkout", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "_trace":
            result = trace_reference(args.checkout.resolve())
        elif args.command == "collect":
            scope.require(not args.out.exists(), "choose a new draft output directory")
            outputs = exact_outputs(args.repo.resolve(), args.base_commit, args.candidate_commit)
            args.out.mkdir()
            try:
                for name, raw in outputs.items():
                    (args.out / name).write_bytes(raw)
                result = check_draft(args.out)
            except BaseException:
                shutil.rmtree(args.out)
                raise
        else:
            result = check_draft(args.directory)
        sys.stdout.buffer.write(inherited.canonical(result))
    except (ValueError, KeyError, OSError, TypeError, ArithmeticError) as exc:
        print(f"PRODUCTION_DRAFT_REJECTED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
