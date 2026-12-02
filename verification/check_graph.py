"""REKG-Lite v1: offline structural traceability, never proof admission.

See docs/BUILD_PLAN.md section 6.1. All commands operate on a Git checkout;
registry text is data, never executable instructions. Python 3.12+.
"""
from __future__ import annotations

import argparse
from collections import defaultdict, deque
from contextlib import contextmanager
import hashlib
import html
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile

REPO = "HMarcusWH/Riemann-Encabulator"
EVIDENCE_REPO = "HMarcusWH/Riemann-Encabulator-2"
SCOPE_EPOCH = "successor-initial"
SCOPE_SELECTION = "verification/epochs/p16a2-selection.json"
UPSTREAM = "HMarcusWH/zeta-23-lean"
PIN = "d649f57310bb05a306d3d488ba019e4ab45b0b20"
INPUTS = tuple(sorted("verification/" + x for x in (
    "theorem_map.json", "module_contracts.json", "acceptance_gates.json",
    "counterexamples.json", "receipt_schema.json", "check_graph.py",
)))
ID = r"[A-Z][A-Z0-9]*(?:[-_][A-Z0-9]+)*"
SHA1 = r"[0-9a-f]{40}"
SHA256 = r"[0-9a-f]{64}"
STATES = {"planned", "implemented", "deferred"}
LEVELS = {f"E{i}" for i in range(7)}
OUTCOMES = {"PASS", "FAIL", "SKIPPED", "CANCELED", "QUEUED", "IN_PROGRESS"}
RECEIPT_FIELDS = "schema_version id gate_id repo checked_commit checked_tree pr_head pr_base graph_sha256 kind workflow_path workflow_commit run_id run_attempt reviewer review_ref covered_contract_ids global_scope covered_reference_ids covered_control_ids checks".split()
CHECK_FIELDS = "check_id outcome evidence_ref artifact_sha256 job_ids toolchain target".split()
SCHEMA = {"schema_version": 1, "receipt_fields": sorted(RECEIPT_FIELDS),
          "check_fields": sorted(CHECK_FIELDS), "outcomes": sorted(OUTCOMES),
          "authority": "offline shape and scope only; never authenticated PASS"}
EDGE_TYPES = {
    "IMPLEMENTS": ("module", "contract"), "ANCHOR_PRIMARY": ("contract", "source"),
    "ANCHOR_CONTEXT": ("contract", "source"), "ANCHOR_CONSUMER": ("contract", "source"),
    "DEPENDS_ON": ("module", "module"), "REQUIRES": ("contract", "gate"),
    "CONTROL_FOR": ("evidence", "contract"), "CHECKED_BY": ("evidence", "gate"),
    "RECEIPT_FOR": ("evidence", "gate"),
}


class Invalid(ValueError):
    """Malformed inputs or inconsistent structural/evidence claims."""


class EnvironmentErrorREKG(RuntimeError):
    """Invocation, Git or I/O failure."""


def need(condition, code, where):
    if not condition:
        raise Invalid(f"{code}: {where}")


def keys(value, names, where):
    expected = set(names.split() if isinstance(names, str) else names)
    need(type(value) is dict and set(value) == expected, "FIELDS", where)


def string(value, where):
    need(isinstance(value, str) and bool(value) and value == value.strip(), "TEXT", where)
    return value


def choice(value, values, where):
    need(isinstance(value, str) and value in values, "ENUM", where)


def pattern(value, regex, where):
    need(isinstance(value, str) and re.fullmatch(regex, value) is not None, "PATTERN", where)


def typed_id(value, prefix, where):
    pattern(value, re.escape(prefix) + ":" + ID, where)


def array(value, where, nonempty=False):
    need(type(value) is list and (not nonempty or bool(value)), "ARRAY", where)
    return value


def boolean(value, where):
    need(type(value) is bool, "BOOL", where)


def version(value, where):
    need(type(value) is int and value == 1, "SCHEMA_VERSION", where)


def positive_int(value, where):
    need(type(value) is int and value > 0, "INTEGER", where)


def unique(values, where):
    need(len(values) == len(set(values)), "DUPLICATE", where)


def strings(value, where, nonempty=False):
    for v in array(value, where, nonempty):
        string(v, where)
    unique(value, where)


def index(rows, prefix, where):
    result = {}
    for row in array(rows, where):
        need(type(row) is dict, "OBJECT", where)
        v = row.get("id")
        typed_id(v, prefix, where)
        need(v not in result, "DUPLICATE_ID", v)
        result[v] = row
    return result


def reference(v, collection, where):
    need(isinstance(v, str) and v in collection, "DANGLING", where)
    return collection[v]


def refs(vs, collection, where, nonempty=False):
    strings(vs, where, nonempty)
    for v in vs:
        reference(v, collection, where + ": " + v)


def path_text(value, where):
    string(value, where)
    need(not value.startswith("/") and not re.match(r"^[A-Za-z]:", value)
         and "\\" not in value and ":" not in value and not any(ord(c) < 32 or ord(c) == 127 for c in value)
         and all(p not in {"", ".", ".."} for p in value.split("/")), "PATH", where)
    return value


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def parse(data, where):
    def pairs(items):
        out = {}
        for k, v in items:
            need(k not in out, "DUPLICATE_KEY", f"{where}: {k}")
            out[k] = v
        return out

    def constant(v):
        raise Invalid(f"NONFINITE: {where}: {v}")

    try:
        result = json.loads(data.decode("utf-8"), object_pairs_hook=pairs,
                            parse_constant=constant)
        # Reject surrogate code points (including escaped ones) and nonfinite floats.
        canonical(result)
        return result
    except (UnicodeError, json.JSONDecodeError, OverflowError, ValueError) as exc:
        if isinstance(exc, Invalid):
            raise
        raise Invalid(f"JSON: {where}: {exc}") from exc


def git(root, *args, allowed=(0,)):
    proc = subprocess.run(["git", *args], cwd=root, capture_output=True, check=False)
    if proc.returncode not in allowed:
        raise EnvironmentErrorREKG(f"GIT: {args[0]} returned {proc.returncode}: "
                                   + proc.stderr.decode("utf-8", "replace").strip())
    return proc


class Checkout:
    def __init__(self, root):
        self.root = Path(root).resolve()
        top = git(self.root, "rev-parse", "--show-toplevel").stdout.decode().strip()
        if Path(top).resolve() != self.root:
            raise EnvironmentErrorREKG("Run from the repository root")
        self.tracked = {}
        for item in git(self.root, "ls-files", "--stage", "-z").stdout.split(b"\0"):
            if item:
                meta, name = item.split(b"\t", 1)
                mode, blob, stage = meta.decode("ascii").split()
                name = name.decode("utf-8")
                need(stage == "0" and name not in self.tracked, "INDEX_CONFLICT", name)
                self.tracked[name] = (mode, blob)
        self.source = self.identity()

    def identity(self):
        root = self.root
        selection = self.regular(SCOPE_SELECTION, "successor scope").read_bytes()
        return {"repo": EVIDENCE_REPO, "scope_epoch": SCOPE_EPOCH,
                "scope_sha256": digest(selection),
                "checked_commit": git(root, "rev-parse", "HEAD").stdout.decode().strip(),
                "checked_tree": git(root, "rev-parse", "HEAD^{tree}").stdout.decode().strip(),
                "dirty": bool(git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all").stdout)}

    def regular(self, path, where):
        path_text(path, where)
        need(path in self.tracked and self.tracked[path][0] in {"100644", "100755"}, "UNTRACKED", path)
        candidate = self.root
        for part in path.split("/"):
            candidate /= part
            need(not candidate.is_symlink(), "SYMLINK", path)
        need(candidate.is_file(), "MISSING_FILE", path)
        return candidate

    def raw_inputs(self):
        out = {}
        for name in INPUTS:
            data = self.regular(name, name).read_bytes()
            if not self.source["dirty"]:
                committed = git(self.root, "cat-file", "blob", "HEAD:" + name).stdout
                need(data == committed, "CHECKOUT_BYTES", name)
            out[name] = data
        return out

    def output_dir(self, name, root_name):
        path_text(name, "generated directory")
        relative = PurePosixPath(name)
        prefix = PurePosixPath(root_name)
        need(relative == prefix or prefix in relative.parents, "OUTPUT_SCOPE", name)
        need(not any(p == name or p.startswith(name + "/") or name.startswith(p + "/")
                     for p in self.tracked), "OUTPUT_TRACKED", name)
        candidate = self.root
        for part in relative.parts:
            candidate /= part
            need(not candidate.is_symlink(), "SYMLINK", name)
            need(not candidate.exists() or candidate.is_dir(), "OUTPUT_NOT_DIRECTORY", name)
        need(git(self.root, "check-ignore", "-q", "--", name + "/", allowed=(0, 1)).returncode == 0,
             "OUTPUT_NOT_IGNORED", name)
        return candidate


def top(doc, names, where):
    keys(doc, "schema_version " + names, where)
    version(doc["schema_version"], where)
    for name in names.split():
        array(doc[name], where + ":" + name)


def normalize(record, *sets):
    result = dict(record)
    for field in sets:
        result[field] = sorted(result[field])
    return result


class Registry:
    def __init__(self, checkout, raw=None):
        self.co = checkout
        self.raw = checkout.raw_inputs() if raw is None else raw
        def load(name):
            path = "verification/" + name + ".json"
            return parse(self.raw[path], path)
        t, m, g, n = (load(name) for name in ("theorem_map", "module_contracts", "acceptance_gates", "counterexamples"))
        receipt_schema = load("receipt_schema")
        keys(receipt_schema, SCHEMA, "receipt_schema.json")
        version(receipt_schema["schema_version"], "receipt_schema.json")
        need(receipt_schema == SCHEMA, "RECEIPT_SCHEMA", "receipt_schema.json")
        top(t, "sources bindings", "theorem_map")
        top(m, "modules contracts", "module_contracts")
        top(g, "checks gates release_gates", "acceptance_gates")
        top(n, "controls", "counterexamples")
        self.sources = index(t["sources"], "src", "sources")
        self.modules = index(m["modules"], "mod", "modules")
        self.contracts = index(m["contracts"], "ctr", "contracts")
        self.gates = index(g["gates"], "gate", "gates")
        self.controls = index(n["controls"], "ev", "controls")
        self.checks = {}
        for c in g["checks"]:
            keys(c, "id kind state procedure_path procedure_locator description", "check")
            k = c["id"]
            pattern(k, ID, "check ID")
            need(k not in self.checks, "DUPLICATE_CHECK", k)
            choice(c["kind"], {"automated", "review"}, k)
            choice(c["state"], {"planned", "implemented"}, k)
            self.file(c["procedure_path"], c["state"], k)
            string(c["procedure_locator"], k)
            string(c["description"], k)
            self.checks[k] = c
        for k, v in self.gates.items():
            keys(v, "id label level kind check_ids description", k)
            string(v["label"], k)
            string(v["description"], k)
            choice(v["level"], LEVELS, k)
            choice(v["kind"], {"automated", "review"}, k)
            refs(v["check_ids"], self.checks, k, True)
            need(all(self.checks[c]["kind"] == v["kind"] for c in v["check_ids"]), "CHECK_KIND", k)
        refs(g["release_gates"], self.gates, "release_gates", True)
        self.release_gates = set(g["release_gates"])
        # Mandatory catalogue from v1.3: it cannot be silently reduced.
        mandatory = {"gate:CURRENT-CI", "gate:REPOSITORY-POLICY", "gate:RELEASE-REVIEW"}
        need(mandatory <= self.release_gates, "RELEASE_GLOBALS", "release_gates")
        baseline = {
            "SPEC-REVIEW": ("E0", "review", "DOMAIN-SPEC"),
            "MATH-REVIEW": ("E1", "review", "SOURCE-AND-SPECIALIZATION"),
            "IMPLEMENTATION-REVIEW": ("E2", "review", "REPRESENTATION-AND-RESOURCE"),
            "EXACT-REFERENCE": ("E3", "automated", "REFERENCE-NORMAL REFERENCE-OPTIMIZED RUST-FIXTURES"),
            "NEGATIVE-CONTROLS": ("E4", "automated", "RUST-NEGATIVE-CONTROLS"),
            "CURRENT-CI": ("E5", "automated", "LINUX-TEST WINDOWS-TEST MACOS-TEST BARE-METAL-CHECK MSRV-CHECK"),
            "INDEPENDENT-REVIEW": ("E6", "review", "INDEPENDENT-REPRODUCTION"),
            "REPOSITORY-POLICY": ("E5", "automated", "DEPENDENCY-POLICY FORMAT CLIPPY DOCS GRAPH-VALIDATION GRAPH-REPRODUCIBILITY PACKAGE-CHECK"),
            "RELEASE-REVIEW": ("E6", "review", "API-COVERAGE LICENSE-PROVENANCE RELEASE-AUTHORIZATION"),
        }
        for name, (level, kind, required) in baseline.items():
            v = reference("gate:" + name, self.gates, name)
            need(v["level"] == level and v["kind"] == kind and set(required.split()) <= set(v["check_ids"]), "MANDATORY_GATE", name)
        self.validate_sources()
        self.validate_modules()
        self.cases = {}
        self.validate_contracts()
        self.bindings = {}
        used = set()
        for binding in t["bindings"]:
            keys(binding, "contract_id relation anchors rationale bridge_obligations", "binding")
            k = binding["contract_id"]
            contract = reference(k, self.contracts, "binding")
            need(k not in self.bindings, "DUPLICATE_BINDING", k)
            relation = binding["relation"]
            choice(relation, {"DIRECT", "ADAPTED", "SUPPORT", "DEFERRED"}, k)
            need((relation == "DEFERRED") == (contract["state"] == "deferred"), "DEFERRED_STATE", k)
            string(binding["rationale"], k)
            strings(binding["bridge_obligations"], k, relation != "SUPPORT")
            roles = {"DIRECT": {"primary", "context"}, "ADAPTED": {"context"},
                     "SUPPORT": {"consumer", "context"}, "DEFERRED": {"consumer", "context"}}[relation]
            seen = set()
            primary = False
            for anchor in array(binding["anchors"], k):
                keys(anchor, "source_id role", k)
                sid, role = anchor["source_id"], anchor["role"]
                source = reference(sid, self.sources, k)
                choice(role, roles, k)
                need(sid not in seen, "ANCHOR_ROLE", k)
                seen.add(sid)
                if role == "primary":
                    need(source["kind"] == "lean_declaration", "PRIMARY_NOT_LEAN", k)
                    primary = True
            need(relation != "DIRECT" or primary, "NO_PRIMARY", k)
            need(relation != "ADAPTED" or bool(seen), "NO_CONTEXT", k)
            used.update(seen)
            self.bindings[k] = binding
        need(set(self.bindings) == set(self.contracts), "BINDING_COVERAGE", "contracts")
        need(used == set(self.sources), "UNBOUND_SOURCE", "sources")
        self.controls_by = defaultdict(list)
        for k, v in self.controls.items():
            keys(v, "id contract_id gate_id state description expected test_path test_name fixture_paths", k)
            c = reference(v["contract_id"], self.contracts, k)
            gate = reference(v["gate_id"], self.gates, k)
            need(v["gate_id"] in c["required_gates"] and gate["level"] == "E4", "CONTROL_GATE", k)
            choice(v["state"], {"planned", "implemented"}, k)
            need(v["state"] != "implemented" or c["state"] == "implemented", "CONTROL_STATE", k)
            for name in ("description", "expected", "test_name"):
                string(v[name], k + ":" + name)
            self.file(v["test_path"], v["state"], k)
            self.files(v["fixture_paths"], v["state"], k)
            self.controls_by[(v["gate_id"], v["contract_id"])].append(v)
        for k, c in self.contracts.items():
            if c["release_scope"]:
                for gid in c["required_gates"]:
                    if self.gates[gid]["level"] == "E4":
                        need(any(v["state"] == "implemented" for v in self.controls_by[gid, k]), "NO_CONTROL", k)
        self.graph = self.materialize()

    def file(self, path, state, where):
        path_text(path, where)
        if state == "implemented":
            self.co.regular(path, where)

    def files(self, paths, state, where, nonempty=False):
        strings(paths, where, nonempty)
        for p in paths:
            self.file(p, state, where)

    def validate_sources(self):
        seen = set()
        for k, s in self.sources.items():
            keys(s, "id kind repo commit path blob_sha1 declaration locator", k)
            choice(s["kind"], {"lean_declaration", "paper", "research_record"}, k)
            need(s["repo"] == UPSTREAM and s["commit"] == PIN, "SOURCE_PIN", k)
            pattern(s["commit"], SHA1, k)
            pattern(s["blob_sha1"], SHA1, k)
            path_text(s["path"], k)
            string(s["locator"], k)
            if s["kind"] == "lean_declaration":
                pattern(s["declaration"], r"[A-Za-z_][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_']*)+", k)
                need(s["path"].endswith(".lean"), "LEAN_PATH", k)
            else:
                need(s["declaration"] is None, "CONTEXT_DECLARATION", k)
            identity = tuple(s[f] for f in ("kind", "repo", "commit", "path", "blob_sha1", "declaration", "locator"))
            need(identity not in seen, "DUPLICATE_SOURCE", k)
            seen.add(identity)

    def validate_modules(self):
        paths = set()
        implemented = set()
        for k, m in self.modules.items():
            keys(m, "id path state depends_on description", k)
            choice(m["state"], STATES, k)
            path = path_text(m["path"], k)
            need(path.startswith("src/") and path.endswith(".rs") and path not in paths, "MODULE_PATH", k)
            paths.add(path)
            if m["state"] == "implemented":
                implemented.add(path)
            self.file(path, m["state"], k)
            refs(m["depends_on"], self.modules, k)
            need(k not in m["depends_on"], "SELF_DEPENDENCY", k)
            if m["state"] == "implemented":
                need(all(self.modules[d]["state"] == "implemented" for d in m["depends_on"]), "DEPENDENCY_STATE", k)
            string(m["description"], k)
        tracked = {p for p in self.co.tracked if p.startswith("src/") and p.endswith(".rs")}
        need(implemented == tracked, "MODULE_INVENTORY", str(sorted(implemented ^ tracked)))

    def validate_contracts(self):
        symbols = set()
        for k, c in self.contracts.items():
            keys(c, "id module_id rust_symbol aliases state release_scope spec_path spec_locator domain claim representation errors resources mutation required_gates reference_cases", k)
            owner = reference(c["module_id"], self.modules, k)
            choice(c["state"], STATES, k)
            boolean(c["release_scope"], k)
            need(c["state"] != "implemented" or owner["state"] == "implemented", "OWNER_STATE", k)
            need(not c["release_scope"] or c["state"] == "implemented", "RELEASE_STATE", k)
            if owner["state"] == "deferred":
                need(c["state"] == "deferred", "DEFERRED_OWNER", k)
            for name in ("rust_symbol", "spec_locator", "domain", "claim", "representation", "errors", "resources", "mutation"):
                string(c[name], k + ":" + name)
            strings(c["aliases"], k)
            for sym in [c["rust_symbol"], *c["aliases"]]:
                need(sym.startswith("riemann_encabulator::") and sym not in symbols, "SYMBOL", sym)
                symbols.add(sym)
            self.file(c["spec_path"], c["state"], k)
            refs(c["required_gates"], self.gates, k)
            for v in array(c["reference_cases"], k):
                keys(v, "id state fixture_paths reference_path reference_case rust_test_path rust_test_name expected", k)
                rid = v["id"]
                pattern(rid, r"REF-" + ID, k)
                need(rid not in self.cases, "DUPLICATE_CASE", rid)
                choice(v["state"], {"planned", "implemented"}, rid)
                need(v["state"] != "implemented" or c["state"] == "implemented", "CASE_STATE", rid)
                self.files(v["fixture_paths"], v["state"], rid, True)
                for name in ("reference_path", "rust_test_path"):
                    self.file(v[name], v["state"], rid)
                for name in ("reference_case", "rust_test_name", "expected"):
                    string(v[name], rid)
                self.cases[rid] = (k, v)
            if c["release_scope"]:
                need({self.gates[g]["level"] for g in c["required_gates"]} == LEVELS, "LEVEL_COVERAGE", k)
                need(any(v["state"] == "implemented" for v in c["reference_cases"]), "NO_REFERENCE_CASE", k)

    def materialize(self):
        nodes, edges, kinds, seen = [], [], {}, set()
        def node(k, kind, data):
            need(k not in kinds, "NODE_ID", k)
            kinds[k] = kind
            nodes.append({"id": k, "kind": kind, "data": data})
        def edge(a, typ, b):
            key = (a, typ, b)
            need(key not in seen and (kinds.get(a), kinds.get(b)) == EDGE_TYPES[typ], "EDGE", str(key))
            seen.add(key)
            edges.append({"from": a, "type": typ, "to": b})
        for k, v in self.sources.items():
            node(k, "source", v)
        for k, v in self.modules.items():
            node(k, "module", normalize(v, "depends_on"))
        for k, v in self.contracts.items():
            c = normalize(v, "aliases", "required_gates")
            c["reference_cases"] = sorted((normalize(x, "fixture_paths") for x in v["reference_cases"]), key=lambda x: x["id"])
            b = dict(self.bindings[k])
            b["anchors"] = sorted(b["anchors"], key=lambda x: (x["source_id"], x["role"]))
            node(k, "contract", {"contract": c, "binding": b})
        for k, v in self.gates.items():
            node(k, "gate", {"gate": normalize(v, "check_ids"), "checks": [self.checks[x] for x in sorted(v["check_ids"])], "release_global": k in self.release_gates})
        for k, v in self.controls.items():
            node(k, "evidence", normalize(v, "fixture_paths"))
        for k, v in self.modules.items():
            for d in v["depends_on"]:
                edge(k, "DEPENDS_ON", d)
        for k, v in self.contracts.items():
            edge(v["module_id"], "IMPLEMENTS", k)
            for anchor in self.bindings[k]["anchors"]:
                edge(k, "ANCHOR_" + anchor["role"].upper(), anchor["source_id"])
            for g in v["required_gates"]:
                edge(k, "REQUIRES", g)
        for k, v in self.controls.items():
            edge(k, "CONTROL_FOR", v["contract_id"])
            edge(k, "CHECKED_BY", v["gate_id"])
        return {"schema_version": 1, "source": self.co.source,
                "inputs": [{"path": p, "sha256": digest(self.raw[p])} for p in INPUTS],
                "nodes": sorted(nodes, key=lambda n: n["id"]),
                "edges": sorted(edges, key=lambda e: (e["from"], e["type"], e["to"]))}

    def cycles(self):
        # Kahn's residual is a bounded conservative warning, not an SCC proof.
        indegree = dict.fromkeys(self.modules, 0)
        for m in self.modules.values():
            for d in m["depends_on"]:
                indegree[d] += 1
        q = deque(sorted(k for k, n in indegree.items() if n == 0))
        while q:
            for d in self.modules[q.popleft()]["depends_on"]:
                indegree[d] -= 1
                if indegree[d] == 0:
                    q.append(d)
        return sorted(k for k, n in indegree.items() if n)

    def summary(self):
        def esc(s):
            # Escape Markdown punctuation as entities; never render registry HTML.
            s = "".join(c if ord(c) >= 32 and ord(c) != 127 else f"\\u{ord(c):04x}" for c in str(s))
            return "".join(f"&#{ord(c)};" if c in "&<>|`*_[]\\" else html.escape(c, quote=False) for c in s)
        src = self.co.source
        lines = ["# REKG-Lite structural traceability", "", "Structure only; no execution or theorem qualification.", "",
                 f"Checked commit: `{src['checked_commit']}`; tree: `{src['checked_tree']}`; dirty: `{src['dirty']}`.", "",
                 "| Contract | Module | Relation | State | Release scope |", "| --- | --- | --- | --- | --- |"]
        for k, c in sorted(self.contracts.items()):
            lines.append("| " + " | ".join(esc(v) for v in (k, c["module_id"], self.bindings[k]["relation"], c["state"], c["release_scope"])) + " |")
        lines += ["", "| Source | Kind | Pinned location |", "| --- | --- | --- |"]
        for k, s in sorted(self.sources.items()):
            loc = f"{s['repo']}@{s['commit']}:{s['path']} — {s['locator']}"
            lines.append("| " + " | ".join(esc(v) for v in (k, s["kind"], loc)) + " |")
        lines += ["", f"Nodes: {len(self.graph['nodes'])}; edges: {len(self.graph['edges'])}."]
        if self.cycles():
            lines += ["", "Dependency-cycle review required (conservative residual): " + ", ".join(map(esc, self.cycles()))]
        if len(self.graph["nodes"]) > 500 or len(self.graph["edges"]) > 2000:
            lines += ["", "Size guardrail: maintenance review requested; nothing truncated."]
        return ("\n".join(lines) + "\n").encode()

    def trace(self, cid):
        c = reference(cid, self.contracts, "trace")
        b = self.bindings[cid]
        return {"contract": c, "owner": self.modules[c["module_id"]], "binding": b,
                "sources": [self.sources[a["source_id"]] for a in b["anchors"]],
                "gates": [self.gates[g] for g in c["required_gates"]],
                "controls": [v for v in self.controls.values() if v["contract_id"] == cid]}

    def impact(self, path):
        path_text(path, "impact")
        direct = {k for k, m in self.modules.items() if m["path"] == path}
        if direct:
            reverse = defaultdict(set)
            for k, m in self.modules.items():
                for dep in m["depends_on"]:
                    reverse[dep].add(k)
            seen, todo = set(direct), list(direct)
            while todo:
                for k in sorted(reverse[todo.pop()] - seen):
                    seen.add(k)
                    todo.append(k)
            affected = {k for k, c in self.contracts.items() if c["module_id"] in seen}
            return {"path": path, "status": "REVIEW_REQUIRED", "modules": sorted(seen), "contracts": sorted(affected)}
        affected = set()
        for k, c in self.contracts.items():
            if path == c["spec_path"] or any(path in [v["reference_path"], v["rust_test_path"], *v["fixture_paths"]] for v in c["reference_cases"]):
                affected.add(k)
        for v in self.controls.values():
            if path in [v["test_path"], *v["fixture_paths"]]:
                affected.add(v["contract_id"])
        shared = path in INPUTS or path.startswith(".github/") or path in {"Cargo.toml", "Cargo.lock", ".gitattributes", "rust-toolchain.toml", "verification/test_graph.py"}
        if shared or any(path == c["procedure_path"] for c in self.checks.values()):
            affected = set(self.contracts)
        return {"path": path, "status": "REVIEW_REQUIRED" if affected else "UNMAPPED_REVIEW_REQUIRED",
                "modules": sorted({self.contracts[c]["module_id"] for c in affected}), "contracts": sorted(affected)}


def check_receipt(reg, receipt, where):
    keys(receipt, RECEIPT_FIELDS, where)
    version(receipt["schema_version"], where)
    rid = receipt["id"]
    typed_id(rid, "ev", where)
    need(rid not in reg.controls, "RECEIPT_ID_COLLISION", rid)
    gate = reference(receipt["gate_id"], reg.gates, rid)
    need(receipt["repo"] == reg.co.source["repo"], "RECEIPT_REPO", rid)
    for name in ("checked_commit", "checked_tree"):
        pattern(receipt[name], SHA1, rid)
    pattern(receipt["graph_sha256"], SHA256, rid)
    need((receipt["pr_head"] is None) == (receipt["pr_base"] is None), "PR_IDENTITY", rid)
    for name in ("pr_head", "pr_base"):
        if receipt[name] is not None:
            pattern(receipt[name], SHA1, rid)
    need(receipt["kind"] == gate["kind"], "RECEIPT_KIND", rid)
    automated = receipt["kind"] == "automated"
    workflow = [receipt[k] for k in ("workflow_path", "workflow_commit", "run_id", "run_attempt")]
    need(all(v is not None for v in workflow) or (not automated and all(v is None for v in workflow)), "WORKFLOW_IDENTITY", rid)
    if workflow[0] is not None:
        path_text(workflow[0], rid)
        need(workflow[0].startswith(".github/workflows/"), "WORKFLOW_PATH", rid)
        pattern(workflow[1], SHA1, rid)
        positive_int(workflow[2], rid)
        positive_int(workflow[3], rid)
    if automated:
        need(receipt["reviewer"] is None and receipt["review_ref"] is None, "AUTOMATED_REVIEW", rid)
    else:
        string(receipt["reviewer"], rid)
        string(receipt["review_ref"], rid)
    covered = receipt["covered_contract_ids"]
    refs(covered, reg.contracts, rid)
    boolean(receipt["global_scope"], rid)
    need(covered or receipt["global_scope"], "EMPTY_COVERAGE", rid)
    gid = receipt["gate_id"]
    need(not receipt["global_scope"] or gid in reg.release_gates, "GLOBAL_SCOPE", rid)
    for cid in covered:
        need(gid in reg.contracts[cid]["required_gates"], "GATE_COVERAGE", rid)
        need(reg.contracts[cid]["state"] == "implemented", "CONTRACT_NOT_IMPLEMENTED", rid)
    refs(receipt["covered_reference_ids"], reg.cases, rid)
    refs(receipt["covered_control_ids"], reg.controls, rid)
    cases = {v["id"] for cid in covered for v in reg.contracts[cid]["reference_cases"] if v["state"] == "implemented"} if gate["level"] == "E3" else set()
    controls = {v["id"] for cid in covered for v in reg.controls_by[gid, cid] if v["state"] == "implemented"} if gate["level"] == "E4" else set()
    need(set(receipt["covered_reference_ids"]) == cases, "REFERENCE_SCOPE", rid)
    need(set(receipt["covered_control_ids"]) == controls, "CONTROL_SCOPE", rid)
    check_ids = []
    for row in array(receipt["checks"], rid, True):
        keys(row, CHECK_FIELDS, rid)
        check = reference(row["check_id"], reg.checks, rid)
        check_ids.append(row["check_id"])
        need(check["kind"] == receipt["kind"], "CHECK_KIND", rid)
        choice(row["outcome"], OUTCOMES, rid)
        for name in ("evidence_ref", "toolchain", "target"):
            string(row[name], rid + ":" + name)
        if row["artifact_sha256"] is not None:
            pattern(row["artifact_sha256"], SHA256, rid)
        for j in array(row["job_ids"], rid):
            positive_int(j, rid)
        unique(row["job_ids"], rid)
        if workflow[0] is None:
            need(not row["job_ids"], "MANUAL_JOB_ID", rid)
        if automated and row["outcome"] == "PASS":
            need(bool(row["job_ids"]) and row["toolchain"] != "not_run" and row["target"] != "not_run", "PASS_SCOPE", rid)
    unique(check_ids, rid)
    need(set(check_ids) == set(gate["check_ids"]), "CHECK_COVERAGE", rid)
    result = normalize(receipt, "covered_contract_ids", "covered_reference_ids", "covered_control_ids")
    result["checks"] = sorted((normalize(v, "job_ids") for v in receipt["checks"]), key=lambda v: v["check_id"])
    return result


def overlay(reg, receipts, receipt_inputs):
    need(not reg.co.source["dirty"], "DIRTY_EVIDENCE", "status")
    graph_hash = digest(canonical(reg.graph))
    by_id, current, stale = {}, {}, defaultdict(list)
    for receipt in receipts:
        r = check_receipt(reg, receipt, "receipt")
        rid, gid = r["id"], r["gate_id"]
        need(rid not in by_id, "DUPLICATE_RECEIPT", rid)
        by_id[rid] = r
        is_current = all(r[name] == reg.co.source[name] for name in ("repo", "checked_commit", "checked_tree")) and r["graph_sha256"] == graph_hash
        covered = [(gid, c) for c in r["covered_contract_ids"]]
        if r["global_scope"]:
            covered.append((gid, None))
        for unit in covered:
            if is_current:
                need(unit not in current, "OVERLAPPING_RECEIPTS", str(unit))
                current[unit] = r
            else:
                stale[unit].append(rid)
    unit_ids = [(gid, cid) for cid, c in reg.contracts.items() for gid in c["required_gates"]]
    unit_ids += [(gid, None) for gid in reg.release_gates]
    selected = {cid for cid, c in reg.contracts.items() if c["release_scope"]}
    blocked = not selected
    units = []
    for gid, cid in sorted(unit_ids, key=lambda v: (v[0], v[1] or "")):
        g, c = reg.gates[gid], reg.contracts.get(cid)
        blockers = []
        if any(reg.checks[k]["state"] != "implemented" for k in g["check_ids"]):
            blockers.append("PLANNED_CHECK")
        if c is not None:
            if c["state"] != "implemented":
                blockers.append("UNIMPLEMENTED_CONTRACT")
            if g["level"] == "E3" and (not c["reference_cases"] or any(v["state"] != "implemented" for v in c["reference_cases"])):
                blockers.append("PLANNED_OR_MISSING_REFERENCE")
            controls = reg.controls_by[gid, cid]
            if g["level"] == "E4" and (not controls or any(v["state"] != "implemented" for v in controls)):
                blockers.append("PLANNED_OR_MISSING_CONTROL")
        unit = (gid, cid)
        r = current.get(unit)
        stale_ids = sorted(stale[unit])
        if r is None:
            status = "STALE" if stale_ids else "NOT_RUN"
        elif any(v["outcome"] == "FAIL" for v in r["checks"]):
            status = "FAIL"
        elif blockers:
            status = "NOT_RUN"
        elif any(v["outcome"] != "PASS" for v in r["checks"]):
            status = "INCOMPLETE"
        else:
            status = "UNVERIFIED"
        if (cid is None or cid in selected) and (status != "UNVERIFIED" or blockers):
            blocked = True
        units.append({"gate_id": gid, "contract_id": cid, "receipt_id": r["id"] if r else None,
                      "status": status, "stale_receipt_ids": stale_ids, "checks": r["checks"] if r else [], "blockers": sorted(set(blockers))})
    return {"schema_version": 1, "source": reg.co.source, "graph_sha256": graph_hash,
            "receipt_inputs": sorted(receipt_inputs, key=lambda v: v["path"]),
            "receipts": [by_id[k] for k in sorted(by_id)],
            "edges": [{"from": k, "type": "RECEIPT_FOR", "to": by_id[k]["gate_id"]} for k in sorted(by_id)],
            "units": units, "release_state": "BLOCKED" if blocked else "NOT_AUTHENTICATED"}


PRODUCTS = ("graph.json", "summary.md", "complete.json", "qualification.json")


def safe_product(directory, name):
    need(name in PRODUCTS, "PRODUCT_NAME", name)
    p = directory / name
    need(not p.is_symlink() and (not p.exists() or p.is_file()), "UNSAFE_PRODUCT", str(p))
    return p


@contextmanager
def writer(directory):
    directory.mkdir(parents=True, exist_ok=True)
    # Exclusive creation fails closed for a concurrent or interrupted writer.
    lock = directory / ".rekg-writer.lock"
    try:
        with lock.open("x", encoding="utf-8") as f:
            f.write("REKG-Lite single writer\n")
    except FileExistsError as exc:
        raise EnvironmentErrorREKG(f"WRITER_BUSY: {lock.name}; inspect before removing a stale lock") from exc
    try:
        for name in PRODUCTS:
            safe_product(directory, name)
        yield
    finally:
        lock.unlink()


def atomic_file(directory, name, data):
    target = safe_product(directory, name)
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".rekg-", delete=False) as f:
        staged = Path(f.name)
        try:
            f.write(data)
            f.flush()
        except BaseException:
            f.close()
            staged.unlink(missing_ok=True)
            raise
    try:
        staged.replace(target)
    finally:
        staged.unlink(missing_ok=True)


def unchanged(reg):
    # A second clean identity and input check prevents knowingly publishing stale content.
    co = Checkout(reg.co.root)
    need(co.source == reg.co.source and co.raw_inputs() == reg.raw, "INPUT_CHANGED", "checkout")


def build(reg, directory):
    graph, summary = canonical(reg.graph), reg.summary()
    marker = canonical({"schema_version": 1, "graph_sha256": digest(graph), "summary_sha256": digest(summary)})
    with writer(directory):
        unchanged(reg)
        safe_product(directory, "complete.json").unlink(missing_ok=True)
        safe_product(directory, "qualification.json").unlink(missing_ok=True)
        atomic_file(directory, "graph.json", graph)
        atomic_file(directory, "summary.md", summary)
        unchanged(reg)
        atomic_file(directory, "complete.json", marker)
    return digest(graph)


def read_completed(reg, directory):
    marker_path = safe_product(directory, "complete.json")
    need(marker_path.is_file(), "INCOMPLETE_GRAPH", "complete.json")
    before = marker_path.read_bytes()
    marker = parse(before, "complete.json")
    keys(marker, "schema_version graph_sha256 summary_sha256", "complete.json")
    version(marker["schema_version"], "complete.json")
    for k in ("graph_sha256", "summary_sha256"):
        pattern(marker[k], SHA256, "complete.json")
    need(before == canonical(marker), "NONCANONICAL_MARKER", "complete.json")
    gp, sp = (safe_product(directory, x) for x in ("graph.json", "summary.md"))
    need(gp.is_file() and sp.is_file(), "INCOMPLETE_GRAPH", "structural products")
    graph, summary = gp.read_bytes(), sp.read_bytes()
    need(digest(graph) == marker["graph_sha256"] and digest(summary) == marker["summary_sha256"], "PRODUCT_DIGEST", "complete.json")
    need(graph == canonical(reg.graph) and summary == reg.summary(), "STALE_GRAPH", "current checkout")
    need(marker_path.is_file() and marker_path.read_bytes() == before, "MARKER_CHANGED", "complete.json")
    unchanged(reg)
    return marker["graph_sha256"]


def load_receipts(co, name):
    if name is None:
        return [], []
    directory = co.output_dir(name, "target/receipts")
    if not directory.exists():
        return [], []
    receipts, inputs = [], []
    for path in sorted(directory.iterdir()):
        need(not path.is_symlink() and path.is_file() and path.suffix == ".json", "RECEIPT_FILE", path.name)
        relative = path.relative_to(co.root).as_posix()
        path_text(relative, "receipt path")
        data = path.read_bytes()
        receipts.append(parse(data, relative))
        inputs.append({"path": relative, "sha256": digest(data)})
    return receipts, inputs


def status(reg, directory, receipt_dir):
    with writer(directory):
        # Invalidate any prior overlay before attempting current status.
        safe_product(directory, "qualification.json").unlink(missing_ok=True)
        need(not reg.co.source["dirty"], "DIRTY_EVIDENCE", "status")
        graph_hash = read_completed(reg, directory)
        receipts, inputs = load_receipts(reg.co, receipt_dir)
        report = overlay(reg, receipts, inputs)
        need(report["graph_sha256"] == graph_hash, "GRAPH_IDENTITY", "status")
        need(read_completed(reg, directory) == graph_hash, "GRAPH_CHANGED", "status")
        # Reject a changed selected receipt set before writing the report.
        _, final_inputs = load_receipts(reg.co, receipt_dir)
        need(final_inputs == inputs, "RECEIPTS_CHANGED", "status")
        atomic_file(directory, "qualification.json", canonical(report))
        return report["release_state"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    b = sub.add_parser("build")
    b.add_argument("--out", default="target/traceability")
    sub.add_parser("trace").add_argument("contract")
    sub.add_parser("impact").add_argument("path")
    s = sub.add_parser("status")
    s.add_argument("--out", default="target/traceability")
    s.add_argument("--receipts")
    args = parser.parse_args(argv)
    try:
        co = Checkout(Path.cwd())
        if args.command == "status":
            directory = co.output_dir(args.out, "target/traceability")
            try:
                reg = Registry(co)
            except (Invalid, TypeError, KeyError, UnicodeError, RecursionError):
                if directory.exists():
                    with writer(directory):
                        safe_product(directory, "qualification.json").unlink(missing_ok=True)
                raise
        else:
            reg = Registry(co)
        if args.command == "validate":
            print(f"STRUCTURE_OK: {len(reg.graph['nodes'])} nodes; {len(reg.graph['edges'])} edges; dirty={co.source['dirty']}")
        elif args.command == "build":
            print("STRUCTURAL_DIGEST:", build(reg, co.output_dir(args.out, "target/traceability")))
        elif args.command == "trace":
            print(canonical(reg.trace(args.contract)).decode(), end="")
        elif args.command == "impact":
            print(canonical(reg.impact(args.path)).decode(), end="")
        elif args.command == "status":
            print("EVIDENCE_REPORT:", status(reg, co.output_dir(args.out, "target/traceability"), args.receipts))
        return 0
    except (Invalid, TypeError, KeyError, UnicodeError, RecursionError) as exc:
        # Wrong JSON types must fail closed even before a more specific diagnostic.
        print(f"INVALID: {exc}", file=sys.stderr)
        return 1
    except (EnvironmentErrorREKG, OSError, subprocess.SubprocessError) as exc:
        print(f"ENVIRONMENT: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
