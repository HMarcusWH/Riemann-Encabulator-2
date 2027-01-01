"""Generate and validate an additive scope from exact Git objects.

Use a trusted checkout of this program. Proposal generation establishes technical
consistency. Admission requires a separately authenticated review of the exact
candidate, including the review digest supplied to the validation command.
"""

import argparse
from copy import copy
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys
import tomllib

# Isolated invocation ignores candidate working directories and PYTHONPATH.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_scope as inherited


SELECTION = "verification/epochs/production-selection.json"
PREFIX = "verification/scope_fragments/"
INITIAL = "f9c3d7afac9c94215509c7768f016b300a28c037"
ID = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
OID = r"[a-f0-9]{40}"
DIGEST = r"[a-f0-9]{64}"
SCHEMA = 1
SHAPES = ("constants", "fields", "functions", "variants")
PROTECTED_ROOTS = ("src/", "tests/", "examples/", "verification/soundness/")
MANDATORY_CONTRACT_GATES = frozenset(f"gate:{name}" for name in (
    "SPEC-REVIEW", "MATH-REVIEW", "IMPLEMENTATION-REVIEW", "EXACT-REFERENCE",
    "NEGATIVE-CONTROLS", "CURRENT-CI", "INDEPENDENT-REVIEW",
))
REGISTRIES = {
    "acceptance_gates": {"checks": "id", "gates": "id", "release_gates": None},
    "api_inventory": {"items": ("kind", "symbol")},
    "compiler_api_contract": {},
    "counterexamples": {"controls": "id"},
    "module_contracts": {"modules": "id", "contracts": "id"},
    "theorem_map": {"sources": "id", "bindings": "contract_id"},
}
RELEASE_SCOPE = "verification/release_scope.json"
REPOSITORY = "HMarcusWH/Riemann-Encabulator-2"
LEGACY_PACKAGE = "riemann-encabulator"
CORE_PACKAGE = "riemann-encabulator-2"
CORE_LIB = "riemann_encabulator"
CANONICAL = inherited.canonical
SHA256 = inherited.sha256
TREE_CACHE_BYTES = 8 * 1024 * 1024
TREE_INPUT_BYTES = 16 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(value, expected, label):
    require(type(value) is dict and set(value) == set(expected.split()), f"invalid fields for {label}")


def match(value, pattern, label):
    require(type(value) is str and re.fullmatch(pattern, value) is not None, f"invalid {label}")
    return value


def text(value, label):
    require(type(value) is str and bool(value) and value == value.strip(), f"invalid {label}")
    return value


def sequence(value, label):
    require(type(value) is list, f"expected a list for {label}")
    return value


def path(value):
    match(value, r"[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)*", "portable path")
    require(all(p.casefold() not in {".", "..", ".git"} and not p.endswith(".") for p in value.split("/")),
            f"noncanonical path: {value}")
    return value


def version(record, label):
    require(type(record) is dict and type(record.get("schema_version")) is int
            and record["schema_version"] == SCHEMA, f"invalid schema version for {label}")


def canonical_json(raw, label):
    value = inherited.parse(raw, label)
    require(raw == CANONICAL(value), f"noncanonical JSON: {label}")
    return value


def unique(rows, key, label):
    found = {}
    for row in rows:
        value = key(row)
        require(value not in found, f"duplicate {label}: {value!r}")
        found[value] = row
    return found


def ordered_ids(rows, label, pattern=ID):
    result = [match(v, pattern, label) for v in sequence(rows, label)]
    require(result == sorted(set(result)), f"unordered or duplicate {label}")
    return result


def git_tree(repo, oid):
    match(oid, OID, "exact tree object")
    require(inherited.git(repo, "cat-file", "-t", oid) == b"tree\n", f"expected a tree: {oid}")
    files = {}
    directories = set()
    paths = set()
    for row in inherited.git(repo, "ls-tree", "-rtz", "--full-tree", oid).split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        name = path(name.decode("utf-8"))
        mode, kind, blob = meta.decode("ascii").split()
        require(name.casefold() not in paths, f"duplicate tree path: {name}")
        paths.add(name.casefold())
        if kind == "tree":
            require(mode == "040000", f"wrong directory mode: {name}")
            directories.add(name)
        else:
            require(kind == "blob" and mode in {"100644", "100755"}, f"nonregular file: {name}")
            files[name] = (mode, match(blob, OID, "file blob"))
    implied = {str(parent) for name in files for parent in PurePosixPath(name).parents
               if parent != PurePosixPath(".")}
    require(directories == implied, "empty or unexpected directory in tree")
    return files


class Tree:
    def __init__(self, repo, oid):
        self.repo = repo
        self.files = git_tree(repo, oid)
        self.cache = {}
        self.digests = {}
        self.cache_bytes = 0

    def read(self, name):
        require(name in self.files, f"missing tree path: {name}")
        blob = self.files[name][1]
        if blob not in self.cache:
            raw, digest = inherited.batch_blobs(
                self.repo, [blob], retain=[blob], retention_limit=TREE_INPUT_BYTES,
            )[blob]
            require(raw is not None, f"tree input exceeds the parsing byte limit: {name}")
            self.digests[blob] = digest
            if len(raw) > TREE_CACHE_BYTES - self.cache_bytes:
                return raw
            self.cache[blob] = raw
            self.cache_bytes += len(raw)
        return self.cache[blob]

    def prefetch(self, names, *, retain=()):
        """Verify all requested objects and cache a bounded set needed for parsing."""
        retained = {self.files[name][1] for name in retain} - self.cache.keys()
        objects = ({self.files[name][1] for name in names} - self.digests.keys()) | retained
        for oid, (raw, digest) in inherited.batch_blobs(
            self.repo, objects, retain=retained, retention_limit=TREE_CACHE_BYTES - self.cache_bytes,
        ).items():
            self.digests[oid] = digest
            if raw is not None:
                self.cache[oid] = raw
                self.cache_bytes += len(raw)

    def digest(self, name):
        require(name in self.files, f"missing tree path: {name}")
        oid = self.files[name][1]
        if oid not in self.digests:
            self.prefetch([name])
        return self.digests[oid]

    def identity(self, name):
        if name not in self.files:
            return None
        mode, blob = self.files[name]
        return {"mode": mode, "blob": blob, "sha256": self.digest(name)}


def registry(name):
    return f"verification/{name}.json"


def row_key(identity):
    if identity is None:
        return lambda row: text(row, "registry ID")
    if type(identity) is tuple:
        return lambda row: tuple(text(row[k], f"registry {k}") for k in identity)
    return lambda row: text(row[identity], f"registry {identity}")


def append_rows(target, additions, field, identity, label):
    key = row_key(identity)
    previous = unique(target[field], key, label)
    new = unique(sequence(additions, label), key, label)
    require(not set(previous) & set(new), f"additions redefine existing {label}")
    target[field].extend(new[k] for k in sorted(new))


def append_map(target, additions, label):
    require(type(additions) is dict, f"expected an object for {label}")
    require(not set(additions) & set(target), f"additions redefine existing {label}")
    target.update(additions)


def check_cycle(graph, label):
    active = set()
    done = set()

    def visit(name):
        require(name in graph, f"unknown {label} prerequisite: {name}")
        require(name not in active, f"cyclic {label} prerequisites: {name}")
        if name in done:
            return
        active.add(name)
        for dependency in graph[name]:
            visit(dependency)
        active.remove(name)
        done.add(name)

    for name in graph:
        visit(name)


def authored_recipe_paths(tree):
    records = {}
    for name in tree.files:
        if name == "README.md" or name.startswith("docs/guide/") and name.endswith(".md"):
            raw = tree.read(name).decode("utf-8")
            for recipe in re.findall(r"^<!-- recipe: ([a-z][a-z0-9-]*) -->$", raw, re.MULTILINE):
                require(recipe not in records, f"duplicate recipe: {recipe}")
                records[recipe] = name
    return records


def parsed_inputs(tree):
    fixed = {*inherited.REGISTRY_PATHS, "README.md", "Cargo.toml", SELECTION}
    return {name for name in tree.files if name in fixed
            or name.startswith(PREFIX) or name.startswith("docs/guide/") and name.endswith(".md")}


def check_inherited_floor(repo, before, documents, scope):
    legacy_bytes = inherited.materialize(repo)
    legacy = {name: inherited.parse(legacy_bytes[registry(name)], registry(name)) for name in REGISTRIES}
    for name, sections in REGISTRIES.items():
        current = documents[name]
        # An approved successor can inherit this exact replacement catalogue.
        if name == "acceptance_gates" and SHA256(CANONICAL(current)) == PRODUCTION_GATES:
            continue
        for field, identity in sections.items():
            key = row_key(identity)
            actual = unique(current[field], key, f"base {name}.{field}")
            require(all(actual.get(key(row)) == row for row in legacy[name][field]),
                    f"base changes inherited members in {name}.{field}")
        if name == "compiler_api_contract":
            for field, old in legacy[name].items():
                if field in SHAPES:
                    require(old.items() <= current[field].items(), f"base changes inherited compiler {field}")
                else:
                    require(old == current[field], f"base changes pinned compiler metadata: {field}")
    for file, entry in legacy["api_inventory"]["files"].items():
        require(documents["api_inventory"]["files"].get(file, {}).get("module_id") == entry["module_id"],
                f"base changes inherited API file ownership: {file}")
    legacy_scope = inherited.parse(legacy_bytes[RELEASE_SCOPE], RELEASE_SCOPE)
    require(legacy_scope["frozen_files"].keys() <= scope["frozen_files"].keys(),
            "base removes inherited protected paths")
    require(all(scope[key] == legacy_scope[key] for key in ("basis_commit", "basis_tree", "review_status")),
            "base changes inherited scope identity")
    schema = registry("receipt_schema")
    require(before.read(schema) == legacy_bytes[schema], "base changes inherited receipt schema")
    baseline_recipes = inherited.members(legacy_bytes, inherited.recipe_inputs(repo))["recipes"]
    current_recipes = authored_recipe_paths(before)
    require(all(current_recipes.get(row["id"]) == row["path"] for row in baseline_recipes),
            "base changes inherited recipe ownership")


def check_predecessor_bytes(repo, before, scope):
    protected = set(scope["frozen_files"])
    protected.update(name for name in before.files if name.startswith(PROTECTED_ROOTS))
    if SELECTION in before.files:
        expected = scope["frozen_files"]
        actual = {name: before.files[name][1] for name in protected if name in before.files}
        require(actual == expected, "base differs from its selected protected paths")
    else:
        initial_tree = inherited.git(repo, "rev-parse", f"{INITIAL}^{{tree}}").decode("ascii").strip()
        original = git_tree(repo, initial_tree)
        expected = {name: original[name] for name in protected if name in original}
        actual = {name: before.files[name] for name in protected if name in before.files}
        require(actual == expected, "base changes protected files before the first production selection")


def historical_fragments(tree):
    authorities, profiles, algorithms = {}, set(), set()
    for file in sorted(tree.files):
        if not file.startswith(PREFIX):
            continue
        record = canonical_json(tree.read(file), file)
        if re.fullmatch(r"production-[1-9][0-9]*", record["scope_epoch"]) is None:
            continue
        append_map(authorities, record["source_authority"], "retained source authority")
        for key, target in (("profile_ids", profiles), ("algorithm_ids", algorithms)):
            add = set(ordered_ids(record[key], key))
            require(not add & target, f"duplicate retained {key}")
            target.update(add)
    return authorities, profiles, algorithms


def check_package_identity(manifest, *, successor, normalized=False):
    pkg = manifest["package"]
    if successor:
        require(pkg["name"] == CORE_PACKAGE and pkg.get("publish") == ["crates-io"]
                and manifest.get("lib", {}).get("name") == CORE_LIB,
                "successor package name, library target or registry policy changed")
    else:
        publish = pkg.get("publish")
        require(pkg["name"] == LEGACY_PACKAGE and (publish is False or normalized and publish == []),
                "historical package name or publication policy changed")


def package_policy(tree, *, predecessor=False):
    manifest = tomllib.loads(tree.read("Cargo.toml").decode("utf-8"))
    pkg = manifest["package"]
    check_package_identity(manifest, successor=not (predecessor and pkg["name"] == LEGACY_PACKAGE))
    require("exclude" not in pkg, "unexpected Cargo package excludes")
    paths = set()
    for pattern in sequence(pkg["include"], "Cargo include rules"):
        require(type(pattern) is str and pattern.startswith("/"), "Cargo include rules must use rooted paths")
        if pattern.endswith("/**"):
            prefix = path(pattern[1:-3]) + "/"
            matched = {name for name in tree.files if name.startswith(prefix)}
        else:
            name = path(pattern[1:])
            matched = {name} if name in tree.files else set()
        require(matched and not matched & paths, f"empty or overlapping Cargo include rule: {pattern}")
        paths.update(matched)
    return pkg, paths


def open_base(repo, base_commit):
    match(base_commit, OID, "exact reviewed base commit")
    require(inherited.git(repo, "cat-file", "-t", base_commit) == b"commit\n", "base is not a commit")
    inherited.git(repo, "merge-base", "--is-ancestor", INITIAL, base_commit)
    base_oid = inherited.git(repo, "rev-parse", "--verify", f"{base_commit}^{{tree}}").decode("ascii").strip()
    tree = Tree(repo, base_oid)
    base = {"commit": base_commit, "tree": base_oid, "scope_sha256": SHA256(tree.read(RELEASE_SCOPE))}
    return base, tree


def next_epoch(base_tree):
    if SELECTION not in base_tree.files:
        return "production-1"
    previous = canonical_json(base_tree.read(SELECTION), SELECTION)["scope_epoch"]
    match(previous, r"production-[1-9][0-9]*", "predecessor production epoch")
    return f"production-{int(previous.rsplit('-', 1)[1]) + 1}"


def prepare(repo, candidate_tree, base_commit, fragment_ids):
    """Prepare a proposal selection from named, already authored Git objects."""
    base, before = open_base(repo, base_commit)
    tree = Tree(repo, candidate_tree)
    candidate, _ = package_policy(tree)
    fragments = []
    for name in ordered_ids(sorted(fragment_ids), "fragment IDs"):
        file = f"{PREFIX}{name}.json"
        raw = tree.read(file)
        canonical_json(raw, file)
        fragments.append({"id": name, "path": file, "sha256": SHA256(raw)})
    require(fragments, "select at least one additive fragment")
    return {"schema_version": SCHEMA, "scope_epoch": next_epoch(before), "status": "PROPOSED",
            "base": base, "candidate_version": candidate["version"], "fragments": fragments}


def choose(tree, base_tree, base):
    selection = canonical_json(tree.read(SELECTION), SELECTION)
    version(selection, SELECTION)
    fields(selection, "schema_version scope_epoch status base candidate_version fragments", SELECTION)
    epoch = match(selection["scope_epoch"], r"production-[1-9][0-9]*", "production epoch")
    require(selection["status"] == "PROPOSED", "candidate selection cannot establish its own approval")
    require(selection["base"] == base, "selection is bound to a different or stale base")
    require(epoch == next_epoch(base_tree), "production epoch must advance sequentially")
    match(selection["candidate_version"], r"2\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-[a-zA-Z0-9]+(?:[.-][a-zA-Z0-9]+)*)?",
          "production candidate version")
    selected = sequence(selection["fragments"], "selected fragments")
    require(selected, "select at least one additive fragment")
    found = {}
    for row in selected:
        fields(row, "id path sha256", "selected fragment")
        name = match(row["id"], ID, "fragment ID")
        require(name not in found, f"duplicate selected fragment: {name}")
        file = f"{PREFIX}{name}.json"
        require(row["path"] == file, f"fragment path escapes its declared location: {name}")
        raw = tree.read(file)
        require(SHA256(raw) == match(row["sha256"], DIGEST, "fragment digest"), f"fragment digest mismatch: {name}")
        fragment = canonical_json(raw, file)
        version(fragment, file)
        fields(fragment, "schema_version scope_epoch package_id base_scope_digest prerequisites registries recipes "
               "package_additions protected_paths source_authority profile_ids algorithm_ids exclusion_removals", file)
        require((fragment["scope_epoch"], fragment["package_id"], fragment["base_scope_digest"])
                == (epoch, name, base["scope_sha256"]), f"stale or wrongly owned fragment: {name}")
        found[name] = fragment
    require(list(found) == sorted(found), "selected fragments are out of order")
    check_cycle({name: ordered_ids(fragment["prerequisites"], "fragment prerequisites")
                 for name, fragment in found.items()}, "fragment")
    newly_tracked = {file for file in tree.files.keys() - base_tree.files.keys() if file.startswith(PREFIX)}
    require(newly_tracked == {row["path"] for row in selected}, "unselected or missing new fragment")
    return selection, found


# Only these five display fields have errata in production-3. Pin the entire
# before/after list independently of the candidate selection. No fragment
# may choose a new proposition, gate, source, implementation or arithmetic range.
SUMMARY_ERRATA_SHA256 = "daa135f513d5bfc653d0b47dca13831f07bbcc7358a487121b78598cea92abff"


def apply_summary_errata(contracts, corrections):
    require(SHA256(CANONICAL(corrections)) == SUMMARY_ERRATA_SHA256,
            "unexpected contract summary errata")
    positions = {row["id"]: i for i, row in enumerate(contracts)}
    for entry in corrections:
        key, field = entry["id"], entry["field"]
        require(key in positions and field in ("claim", "domain", "errors"),
                "unknown contract summary field")
        i = positions[key]
        require(contracts[i][field] == entry["previous"], f"stale contract summary: {key}.{field}")
        # The predecessor and candidate lists initially share their rows.
        contracts[i] = {**contracts[i], field: entry["replacement"]}


# This transition applies only to the production-3 successor. Pin both complete
# registries, including every human check and the unmodified release gates.
LEGACY_GATES = "802da2c93b4827ec411d6285825fb3f66826c12e8a0fc7319b4869616f9f7575"
PRODUCTION_GATES = "e2647579d7f897c28f2012a491113d72686aded62c1df5a53f4a87e5bc0f3086"


def production_procedures(original, revision, tree):
    require(SHA256(CANONICAL(original)) == LEGACY_GATES, "unexpected procedure predecessor")
    fields(revision, "checks current_ci", "production procedures")
    checks = iter(sequence(revision["checks"], "automated procedures"))
    updated = []
    for row in original["checks"]:
        if row["kind"] == "review":
            updated.append(row)
            continue
        entry = next(checks, None)
        fields(entry, "id procedure_path procedure_locator description", "production procedure")
        updated.append({**row, **entry})
    require(next(checks, None) is None, "extra production procedure")
    gates = [revision["current_ci"] if g["id"] == "gate:CURRENT-CI" else g for g in original["gates"]]
    result = {**original, "checks": updated, "gates": gates}
    require(SHA256(CANONICAL(result)) == PRODUCTION_GATES, "unexpected production procedure revision")
    # Resolve locators against the candidate tree without importing candidate code.
    for row in revision["checks"]:
        job, module, function = row["procedure_locator"].split(" / ")
        workflow = tree.read(row["procedure_path"]).decode("utf-8")
        require(f"\n  {job}:\n" in workflow and f"\ndef {function}(" in tree.read(module).decode("utf-8"),
                f"missing production procedure: {row['id']}")
    return result


def merge_fragment(fragment, documents, templates, tree, recipes, package_additions, protected,
                   authorities, profiles, algorithms, exclusions):
    patches = fragment["registries"]
    require(type(patches) is dict and set(patches) <= REGISTRIES.keys(), "unknown fragment registry")
    for name, additions in patches.items():
        if (name == "acceptance_gates" and fragment["package_id"] == "production-procedures"
                and fragment["scope_epoch"] == "production-3"):
            fields(additions, "production_procedures", "procedure transition")
            documents[name] = production_procedures(documents[name], additions["production_procedures"], tree)
            continue
        supported = set(REGISTRIES[name])
        if (name == "module_contracts" and fragment["package_id"] == "math-review-corrections"
                and fragment["scope_epoch"] == "production-3"):
            supported.add("summary_errata")
            require("summary_errata" in additions, "missing contract summary errata")
        if name == "api_inventory":
            supported.add("files")
        if name == "compiler_api_contract":
            supported.update(SHAPES)
        require(type(additions) is dict and set(additions) <= supported, f"unknown fragment field in {name}")
        for field, add in additions.items():
            if field in REGISTRIES[name]:
                identity = REGISTRIES[name][field]
                for row in sequence(add, f"{name}.{field}"):
                    if identity is not None:
                        fields(row, templates[name, field], f"{name}.{field} row")
                append_rows(documents[name], add, field, identity, f"{name}.{field}")
            elif name == "module_contracts" and field == "summary_errata":
                apply_summary_errata(documents[name]["contracts"], add)
            elif name == "api_inventory":
                require(type(add) is dict, "invalid file delta")
                for file, entry in add.items():
                    path(file)
                    fields(entry, "blob_sha1 module_id", f"API file {file}")
                    match(entry["blob_sha1"], OID, "API file blob")
                    previous = documents[name][field].get(file)
                    require(file.startswith("src/") and file.endswith(".rs") and file in tree.files
                            and tree.files[file][1] == entry["blob_sha1"], f"API file does not match candidate: {file}")
                    require(previous is None or (previous != entry and previous["module_id"] == entry["module_id"]),
                            f"stale entry or changed file ownership: {file}")
                    documents[name][field][file] = entry
            else:
                append_map(documents[name][field], add, f"{name}.{field}")

    for row in sequence(fragment["recipes"], "recipe additions"):
        fields(row, "id path", "recipe addition")
        name = match(row["id"], ID, "recipe ID")
        file = path(row["path"])
        require(name not in recipes, f"recipe IDs cannot be replaced: {name}")
        recipes[name] = file
    for file in sequence(fragment["package_additions"], "package additions"):
        path(file)
        require(file not in package_additions, f"duplicate package addition: {file}")
        package_additions.add(file)
    for row in sequence(fragment["protected_paths"], "protected paths"):
        fields(row, "path old_blob new_blob contracts rationale", "protected path")
        file = path(row["path"])
        require(file not in protected, f"multiple fragment owners for protected path: {file}")
        require(row["old_blob"] is None or match(row["old_blob"], OID, "old protected blob"), "wrong old blob")
        match(row["new_blob"], OID, "new protected blob")
        text(row["rationale"], "protected path rationale")
        require(ordered_ids(row["contracts"], "affected contract IDs", r"ctr:[A-Z][A-Z0-9]*(?:[-_][A-Z0-9]+)*"),
                f"protected path has no affected contract: {file}")
        protected[file] = row
    append_map(authorities, fragment["source_authority"], "source authority")
    for key, target in (("profile_ids", profiles), ("algorithm_ids", algorithms)):
        add = set(ordered_ids(fragment[key], key))
        require(not add & target, f"duplicate {key}")
        target.update(add)
    for exclusion in sequence(fragment["exclusion_removals"], "exclusion removals"):
        text(exclusion, "excluded operation")
        require(exclusion in exclusions, f"unknown or duplicate exclusion removal: {exclusion}")
        exclusions.remove(exclusion)


def validate_registries(documents, originals, new_authorities, retained_authorities, tree):
    module_table = documents["module_contracts"]
    modules = unique(module_table["modules"], row_key("id"), "module")
    contracts = unique(module_table["contracts"], row_key("id"), "contract")
    previous_contract_ids = {row["id"] for row in originals["module_contracts"]["contracts"]}
    new_contract_ids = contracts.keys() - previous_contract_ids
    require(new_contract_ids, "successor epoch adds no contract")
    check_cycle({name: row["depends_on"] for name, row in modules.items()}, "module")
    files = documents["api_inventory"]["files"]
    expected_file_owners = {row["path"]: name for name, row in modules.items() if row["state"] == "implemented"}
    require(len(expected_file_owners) == sum(row["state"] == "implemented" for row in modules.values()),
            "multiple modules own one source path")
    require(set(files) == {name for name in tree.files if name.startswith("src/") and name.endswith(".rs")}
            and {name: row["module_id"] for name, row in files.items()} == expected_file_owners,
            "incomplete or conflicting source ownership")
    require(all(row["blob_sha1"] == tree.files[name][1] for name, row in files.items()), "stale source blob in API inventory")
    previous_sources = {row["id"] for row in originals["theorem_map"]["sources"]}
    sources = unique(documents["theorem_map"]["sources"], row_key("id"), "source")
    require(set(new_authorities) == sources.keys() - previous_sources,
            "source authority must cover each new source exactly")
    classifications = {"FORMAL_SOURCE": "lean_declaration", "PAPER_DERIVATION": "paper",
                       "CLASSICAL_INHERITED": "research_record", "NEW_LOCAL_JUSTIFICATION": "research_record"}
    authorities = {**retained_authorities, **new_authorities}
    for sid, classification in authorities.items():
        require(classification in classifications and sources[sid]["kind"] == classifications[classification],
                f"wrong authority for {sid}")
        source = sources[sid]
        text(source["repo"], "source repository")
        text(source["locator"], "source locator")
        match(source["commit"], OID, "source commit")
        match(source["blob_sha1"], OID, "source blob")
        path(source["path"])
        if classification == "FORMAL_SOURCE":
            text(source["declaration"], "formal declaration")
        else:
            require(source["declaration"] is None, "context source cannot assert a formal declaration")
        if classification == "NEW_LOCAL_JUSTIFICATION":
            require(source["repo"] == REPOSITORY and source["path"] in tree.files
                    and source["blob_sha1"] == tree.files[source["path"]][1],
                    f"local justification differs from its candidate source blob: {sid}")
    bindings = unique(documents["theorem_map"]["bindings"], row_key("contract_id"), "binding")
    require(bindings.keys() == contracts.keys(), "expected one source binding per contract")
    gates = {row["id"]: row for row in documents["acceptance_gates"]["gates"]}
    selected_sources = set()
    for name, entry in contracts.items():
        require(entry["module_id"] in modules and entry["release_scope"] is True and entry["state"] == "implemented",
                f"contract is not selected and implemented: {name}")
        if name not in new_contract_ids:
            continue
        bind = bindings[name]
        require(bind["relation"] in {"DIRECT", "ADAPTED", "SUPPORT"} and bind["anchors"], f"missing precise source basis: {name}")
        allowed_roles = {"DIRECT": {"primary", "context"}, "ADAPTED": {"context"},
                         "SUPPORT": {"consumer", "context"}}[bind["relation"]]
        used_sources = set()
        has_primary = False
        for anchor in sequence(bind["anchors"], "source anchors"):
            fields(anchor, "source_id role", "source anchor")
            sid = anchor["source_id"]
            require(sid in sources and sid not in used_sources and anchor["role"] in allowed_roles,
                    f"invalid or repeated source anchor in {name}: {sid}")
            used_sources.add(sid)
            if anchor["role"] == "primary":
                require(sources[sid]["kind"] == "lean_declaration", f"nonformal primary source in {name}: {sid}")
                has_primary = True
        require(bind["relation"] != "DIRECT" or has_primary, f"no formal primary source in {name}")
        selected_sources.update(used_sources)
        require(entry["spec_path"] in tree.files, f"missing exact specification for {name}")
        gate_ids = sequence(entry["required_gates"], f"required gates of {name}")
        require(MANDATORY_CONTRACT_GATES <= set(gate_ids) <= gates.keys()
                and len(gate_ids) == len(set(gate_ids)), f"mandatory gate coverage for {name}")
        require(entry["reference_cases"], f"missing reference case for {name}")
        for case in entry["reference_cases"]:
            fields(case, "id state fixture_paths reference_path reference_case rust_test_path rust_test_name expected", "reference case")
            require(case["state"] == "implemented" and case["fixture_paths"]
                    and all(path(file) in tree.files for file in [case["reference_path"], case["rust_test_path"], *case["fixture_paths"]]),
                    f"missing executed oracle source, test or fixture for {case['id']}")
    require(new_authorities.keys() <= selected_sources, "new source without selected contract ownership")
    control_owners = set()
    for row in documents["counterexamples"]["controls"]:
        if row["contract_id"] in new_contract_ids:
            require(row["state"] == "implemented" and gates[row["gate_id"]]["level"] == "E4"
                    and row["gate_id"] in contracts[row["contract_id"]]["required_gates"]
                    and all(path(file) in tree.files for file in [row["test_path"], *row["fixture_paths"]]),
                    f"missing implemented negative control: {row['id']}")
        require(row["contract_id"] in contracts, f"unknown control owner: {row['id']}")
        control_owners.add(row["contract_id"])
    require(new_contract_ids <= control_owners, "new contracts require negative controls")
    return sorted(contracts)


def derived_graph(inventory):
    """Derive exact scope relationships from the selected registry members."""
    catalog = {key: [row["id"] for row in inventory[key]]
               for key in ("modules", "contracts", "sources", "cases", "controls", "recipes", "checks", "gates")}
    edges = {
        "module_dependency": [[row["id"], target] for row in inventory["modules"] for target in row["depends_on"]],
        "contract_module": [[row["id"], row["module_id"]] for row in inventory["contracts"]],
        "contract_source": [[row["contract_id"], anchor["source_id"], row["relation"], anchor["role"]]
                            for row in inventory["bindings"] for anchor in row["anchors"]],
        "contract_gate": [[row["id"], gate] for row in inventory["contracts"] for gate in row["required_gates"]],
        "contract_case": [[row["contract_id"], row["id"]] for row in inventory["cases"]],
        "contract_control": [[row["contract_id"], row["id"]] for row in inventory["controls"]],
        "gate_control": [[row["gate_id"], row["id"]] for row in inventory["controls"]],
        "gate_check": [[row["id"], key] for row in inventory["gates"] for key in row["check_ids"]],
        "api_owner": [[row["kind"], row["symbol"], row["module_id"], row["contract_id"], row["path"]]
                      for row in inventory["api"]],
        "recipe_owner": [[row["id"], row["path"]] for row in inventory["recipes"]],
    }
    return {"schema_version": SCHEMA, "nodes": {key: sorted(ids) for key, ids in catalog.items()},
            "edges": {key: sorted(rows, key=CANONICAL) for key, rows in edges.items()}}


def actual_changes(before, after):
    return {name: {"old": before.identity(name), "new": after.identity(name)}
            for name in sorted(before.files.keys() | after.files.keys())
            if before.files.get(name) != after.files.get(name)}


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def materialize(repo, candidate_tree, base_commit, *, check=False):
    """Return expected registry bytes and proposal metadata without running candidate code."""
    base, before = open_base(repo, base_commit)
    after = Tree(repo, candidate_tree)
    after.prefetch(after.files, retain=parsed_inputs(after))
    before_inputs = parsed_inputs(before)
    before_changed = {name for name in before.files if before.files[name] != after.files.get(name)}
    before.prefetch(before_inputs | before_changed, retain=before_inputs)
    selection, fragments = choose(after, before, base)
    require(before.files.keys() <= after.files.keys(), "additive transition removes tracked files")
    require(all(after.files[name][0] == before.files[name][0] for name in before.files),
            "additive transition changes tracked file mode")
    require(all(after.files[name] == before.files[name] for name in before.files if name.startswith(PREFIX)),
            "additive transition changes an inherited fragment")
    original_raw = {name: before.read(name) for name in inherited.REGISTRY_PATHS}
    decoded = inherited.decode_registries(original_raw)
    originals = {name: decoded[name] for name in REGISTRIES}
    # Fragment application appends rows or entries at the registry section level.
    documents = {name: {section: copy(value) for section, value in doc.items()}
                 for name, doc in originals.items()}
    scope = decoded["release_scope"]
    check_inherited_floor(repo, before, originals, scope)
    check_predecessor_bytes(repo, before, scope)
    templates = {(name, field): " ".join(originals[name][field][0])
                 for name, sections in REGISTRIES.items() for field, identity in sections.items() if identity is not None}
    recipes = authored_recipe_paths(before)
    package_additions, profiles, algorithms = set(), set(), set()
    protected, authorities = {}, {}
    exclusions = list(scope["excluded_operations"])
    for fragment in fragments.values():
        merge_fragment(fragment, documents, templates, after, recipes, package_additions, protected,
                       authorities, profiles, algorithms, exclusions)
    if selection["scope_epoch"] == "production-3" and base["commit"] == "ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee":
        pin = re.fullmatch(r"2\.0\.0-alpha\.([0-9]+)", selection["candidate_version"])
        if not pin or int(pin[1]) >= 15:
            require(SHA256(CANONICAL(documents["acceptance_gates"])) == PRODUCTION_GATES,
                    "production-3 requires the reconciled acceptance procedures")
    previous_authorities, previous_profiles, previous_algorithms = historical_fragments(before)
    selected_contracts = validate_registries(documents, originals, authorities, previous_authorities, after)
    append_map(previous_authorities, authorities, "source authority")
    require(not previous_profiles & profiles and not previous_algorithms & algorithms,
            "successor repeats an inherited profile or algorithm ID")
    actual_recipes = authored_recipe_paths(after)
    require(recipes == actual_recipes, "recipe additions or ownership differ from authored selection")
    base_pkg, base_paths = package_policy(before, predecessor=True)
    candidate_pkg, candidate_paths = package_policy(after)
    require(candidate_pkg["version"] == selection["candidate_version"], "Cargo version differs from candidate scope")
    require(not base_paths & package_additions and base_paths | package_additions == candidate_paths,
            "package path additions or inherited package differ from reviews")
    require(all(candidate_pkg.get(k) == base_pkg.get(k) for k in ("license", "edition", "rust-version")),
            "additive transition changes license, edition or MSRV")
    generated = {registry(name): (original_raw[registry(name)] if documents[name] == originals[name]
                                  else CANONICAL(documents[name])) for name in REGISTRIES}
    schema = registry("receipt_schema")
    generated[schema] = original_raw[schema]
    changes = actual_changes(before, after)
    frozen_paths = set(scope["frozen_files"]) | generated.keys() | {
        name for name in after.files if name.startswith(PROTECTED_ROOTS)}
    require(set(protected) == (changes.keys() & frozen_paths) - generated.keys(), "protected path ledger is incomplete or overbroad")
    for name, entry in protected.items():
        change = changes[name]
        require(entry["old_blob"] == (change["old"] or {}).get("blob") and entry["new_blob"] == change["new"]["blob"],
                f"stale protected blob identity: {name}")
        require(set(entry["contracts"]) <= set(selected_contracts), f"unknown affected contract: {name}")

    # Keep historical identity in Git. For the successor, derive the exact
    # frozen inventory without making release_scope.json self-referential.
    scope["frozen_files"] = {name: git_blob(generated[name]) if name in generated else after.files[name][1]
                             for name in sorted(frozen_paths)}
    scope["candidate_version"] = selection["candidate_version"]
    scope["selected_contracts"] = selected_contracts
    scope["excluded_operations"] = exclusions
    scope["source_pins"] = {row["id"]: {"path": row["path"], "blob_sha1": row["blob_sha1"]}
                            for row in documents["theorem_map"]["sources"]}
    require(scope["review_status"] == "INDEPENDENT_REVIEW_PENDING", "successor scope cannot claim independent review")
    generated[RELEASE_SCOPE] = CANONICAL(scope)
    if check:
        for name, raw in generated.items():
            require(after.read(name) == raw, f"candidate registry differs from generated expectation: {name}")
    recipe_bytes = {name: after.read(name) for name in set(recipes.values())}
    inventory = inherited.decoded_members({**decoded, **documents}, recipe_bytes)
    inventory.update({
        "modules": sorted(documents["module_contracts"]["modules"], key=row_key("id")),
        "checks": sorted(documents["acceptance_gates"]["checks"], key=row_key("id")),
        "gates": sorted(documents["acceptance_gates"]["gates"], key=row_key("id")),
        "release_gates": sorted(documents["acceptance_gates"]["release_gates"]),
        "source_authority": previous_authorities,
        "profiles": sorted(previous_profiles | profiles),
        "algorithms": sorted(previous_algorithms | algorithms),
        "exclusions": sorted(exclusions),
    })
    graph_inventory = {**inventory, "contracts": documents["module_contracts"]["contracts"]}
    graph = derived_graph(graph_inventory)
    metadata = {
        "schema_version": SCHEMA,
        "scope_epoch": selection["scope_epoch"],
        "candidate_version": selection["candidate_version"],
        "base": selection["base"],
        "candidate_tree": candidate_tree,
        "selection_sha256": SHA256(after.read(SELECTION)),
        "fragments": selection["fragments"],
        "membership": inventory,
        "graph_sha256": SHA256(CANONICAL(graph)),
        "graph": graph,
        "registry_sha256": {name: SHA256(raw) for name, raw in generated.items()},
        "package_paths": sorted(candidate_paths),
        "candidate_inputs_sha256": {name: after.digest(name) for name in sorted(after.files)
                                    if name not in generated},
        "changed_paths": changes,
    }
    return generated, metadata


def proposal(repo, candidate_tree, base_commit):
    """Check a proposed technical input, without any authenticated review claim."""
    return materialize(repo, candidate_tree, base_commit, check=True)[1]


def verifier_digests():
    root = Path(__file__).resolve().parent
    return {"verification/" + name: SHA256((root / name).read_bytes())
            for name in ("generate_scope.py", "production_scope.py")}


def validate(repo, candidate_tree, base_commit, approval_raw, approval_sha256):
    """Match an independently supplied and authenticated expectation digest."""
    require(SHA256(approval_raw) == match(approval_sha256, DIGEST, "external approval digest"),
            "external approval digest mismatch")
    approval = canonical_json(approval_raw, "external approval")
    version(approval, "external approval")
    fields(approval, "schema_version review_ref trusted_verifier_sha256 expected", "external approval")
    review = text(approval["review_ref"], "external review reference")
    require(approval["trusted_verifier_sha256"] == verifier_digests(), "trusted verifier digest mismatch")
    actual = proposal(repo, candidate_tree, base_commit)
    require(approval["expected"] == actual, "candidate differs from independently pinned expected scope")
    return {**actual, "review_ref": review, "approval_sha256": approval_sha256,
            "release_authorized": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "proposal", "generate", "prepare"))
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--base-commit", required=True)
    parser.add_argument("--candidate-tree", required=True)
    parser.add_argument("--approval", type=Path)
    parser.add_argument("--approval-sha256")
    parser.add_argument("--fragment", action="append", default=[], help="authored fragment ID for prepare")
    parser.add_argument("--output-dir", type=Path, help="new directory in which generate writes exact registry bytes")
    args = parser.parse_args(argv)
    try:
        repo = args.repo.resolve()
        require(args.command == "prepare" or not args.fragment, "fragment selection applies only to prepare")
        require(args.command == "generate" or args.output_dir is None, "output directory applies only to generate")
        if args.command == "check":
            require(args.approval is not None and args.approval_sha256 is not None,
                    "check requires an external approval file and its independently supplied digest")
            require(not args.approval.resolve().is_relative_to(repo), "approval file must be outside the candidate repository")
            result = validate(repo, args.candidate_tree, args.base_commit, args.approval.read_bytes(), args.approval_sha256)
        else:
            require(args.approval is None and args.approval_sha256 is None, "approval applies only to check")
            if args.command == "prepare":
                result = prepare(repo, args.candidate_tree, args.base_commit, args.fragment)
            elif args.command == "generate":
                outputs, _ = materialize(repo, args.candidate_tree, args.base_commit)
                if args.output_dir is None:
                    result = {name: raw.decode("utf-8") for name, raw in outputs.items()}
                else:
                    args.output_dir.mkdir()
                    (args.output_dir / "verification").mkdir()
                    for name, raw in outputs.items():
                        (args.output_dir / name).write_bytes(raw)
                    result = {name: SHA256(raw) for name, raw in outputs.items()}
            else:
                result = proposal(repo, args.candidate_tree, args.base_commit)
        sys.stdout.buffer.write(CANONICAL(result))
    except (ValueError, KeyError, TypeError, OSError, UnicodeError, RecursionError) as exc:
        print(f"PRODUCTION_SCOPE_REJECTED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
