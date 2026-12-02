"""Fail-closed REKG-Lite tests. Fixtures are isolated from actual receipts."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import check_graph as g

ROOT = Path(__file__).resolve().parents[1]


def run_git(root, *args):
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, check=False)
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf-8", "replace"))
    return p.stdout


class GraphControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="rekg-isolated-")
        cls.root = Path(cls.tmp.name)
        # Copy only tracked bytes into a disposable Git repository. No fake
        # receipt or malformed fixture can touch the production checkout.
        for raw in run_git(ROOT, "ls-files", "-z").split(b"\0"):
            if not raw:
                continue
            path = raw.decode("utf-8")
            source = ROOT / path
            if not source.is_file() or source.is_symlink():
                raise RuntimeError("fixture input not regular: " + path)
            target = cls.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        run_git(cls.root, "init", "-q")
        run_git(cls.root, "config", "user.name", "REKG test fixture")
        run_git(cls.root, "config", "user.email", "rekg-fixture@example.invalid")
        run_git(cls.root, "config", "core.autocrlf", "false")
        run_git(cls.root, "add", ".")
        run_git(cls.root, "commit", "-qm", "isolated structural fixture")
        cls.co = g.Checkout(cls.root)
        cls.raw = cls.co.raw_inputs()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def reg(self, changes=None):
        raw = dict(self.raw)
        for name, fn in (changes or {}).items():
            p = "verification/" + name + ".json"
            doc = json.loads(raw[p])
            fn(doc)
            raw[p] = g.canonical(doc)
        return g.Registry(self.co, raw)

    def reject(self, name, mutate, code):
        with self.assertRaisesRegex(g.Invalid, code):
            self.reg({name: mutate})

    @staticmethod
    def contract(doc, cid="ctr:CERT-INT-PD-001"):
        return next(c for c in doc["contracts"] if c["id"] == cid)

    @staticmethod
    def gate(doc, gid="gate:CURRENT-CI"):
        return next(c for c in doc["gates"] if c["id"] == gid)

    def receipt(self, reg, gid="gate:EXACT-REFERENCE", contracts=("ctr:CERT-INT-PD-001",), rid="ev:TEST-RECEIPT", global_scope=False):
        gate = reg.gates[gid]
        automated = gate["kind"] == "automated"
        r = {"schema_version": 1, "id": rid, "gate_id": gid, **{k: reg.co.source[k] for k in ("repo", "checked_commit", "checked_tree")},
             "pr_head": None, "pr_base": None, "graph_sha256": g.digest(g.canonical(reg.graph)), "kind": gate["kind"],
             "workflow_path": ".github/workflows/ci.yml" if automated else None, "workflow_commit": reg.co.source["checked_commit"] if automated else None,
             "run_id": 1 if automated else None, "run_attempt": 1 if automated else None,
             "reviewer": None if automated else "synthetic fixture", "review_ref": None if automated else "synthetic review, not actual evidence",
             "covered_contract_ids": list(contracts), "global_scope": global_scope,
             "covered_reference_ids": [c["id"] for cid in contracts for c in reg.contracts[cid]["reference_cases"] if c["state"] == "implemented"] if gate["level"] == "E3" else [],
             "covered_control_ids": [v["id"] for cid in contracts for v in reg.controls_by[gid,cid] if v["state"] == "implemented"] if gate["level"] == "E4" else [],
             "checks": [{"check_id": k, "outcome": "PASS", "evidence_ref": "synthetic fixture, not actual evidence", "artifact_sha256": None,
                         "job_ids": [42] if automated else [], "toolchain": "synthetic", "target": "synthetic"} for k in gate["check_ids"]]}
        return r

    def unit(self, report, gid="gate:EXACT-REFERENCE", cid="ctr:CERT-INT-PD-001"):
        return next(u for u in report["units"] if u["gate_id"] == gid and u["contract_id"] == cid)

    def test_legacy_receipt_cannot_bind_successor_graph(self):
        reg = self.reg()
        legacy = self.receipt(reg)
        legacy["repo"] = g.REPO
        with self.assertRaisesRegex(g.Invalid, "RECEIPT_REPO"):
            g.overlay(reg, [legacy], [])

    def test_actual_seed_migration_and_inventory(self):
        r = self.reg()
        self.assertEqual(len([m for m in r.modules.values() if m["state"]=="implemented"]), 14)
        self.assertEqual(len([c for c in r.contracts.values() if c["state"]=="implemented"]), 63)
        for cid in ("ctr:GRAM-WEIGHTED", "ctr:ENERGY-POSITIVE", "ctr:CERT-INT-PD-001", "ctr:CERT-INT-WITNESS"):
            self.assertIn(cid, r.bindings)
        self.assertEqual(r.bindings["ctr:ENERGY-POSITIVE"]["relation"], "ADAPTED")
        self.assertEqual(r.bindings["ctr:CERT-INT-WITNESS"]["relation"], "DIRECT")
        self.assertEqual({m["state"] for m in r.modules.values()}, {"implemented"})
        self.assertEqual({n["kind"] for n in r.graph["nodes"]}, set(["source","module","contract","gate","evidence"]))
        self.assertFalse(any(e["type"]=="RECEIPT_FOR" for e in r.graph["edges"]))
        self.assertEqual(g.overlay(r,[],[])["release_state"],"BLOCKED")

    def test_extended_algebra_inventory_and_anchors(self):
        r = self.reg()
        ids = {
            "ctr:RAT-DOT", "ctr:RAT-MATRIX-VIEW", "ctr:RAT-MATRIX-SYM",
            "ctr:RAT-MATRIX-QUAD", "ctr:RAT-MATRIX-MUL", "ctr:RAT-GRAM-TYPE",
            "ctr:RAT-GRAM-DET", "ctr:RAT-GRAM-CROSS", "ctr:RAT-GRAM-WEIGHTED",
            "ctr:RAT-GRAM-MINORS", "ctr:RAT-GRAM-NONNEG", "ctr:RAT-ENERGY-SQUARE",
            "ctr:RAT-ENERGY-POSITIVE", "ctr:RAT-ENERGY-SIGNED",
        }
        self.assertEqual(
            {c["id"] for c in r.contracts.values()
             if c["spec_path"] == "verification/soundness/extended_algebra.md"},
            ids,
        )
        for cid in ids:
            self.assertEqual(r.contracts[cid]["state"], "implemented")
            self.assertTrue(r.contracts[cid]["release_scope"])
            self.assertTrue(r.controls_by["gate:NEGATIVE-CONTROLS", cid])
        ref_ids = {v["id"] for cid in ids for v in r.contracts[cid]["reference_cases"]}
        self.assertEqual(len(ref_ids), 53)
        self.assertEqual(
            sum(len(c["reference_cases"]) for c in r.contracts.values()
                if c["state"] == "implemented"
                and c["spec_path"] in {
                    "verification/soundness/core.md",
                    "verification/soundness/extended_algebra.md",
                }), 96,
        )
        for cid, source in [
            ("ctr:RAT-GRAM-MINORS", "src:WEIGHTED-MINORS"),
            ("ctr:RAT-GRAM-NONNEG", "src:WEIGHTED-DET-NONNEG"),
            ("ctr:RAT-ENERGY-SIGNED", "src:WEIGHTED-SIGNED-ENERGY"),
        ]:
            self.assertEqual(r.bindings[cid]["relation"], "DIRECT")
            self.assertIn({"role": "primary", "source_id": source}, r.bindings[cid]["anchors"])
        self.assertEqual(r.bindings["ctr:RAT-ENERGY-POSITIVE"]["relation"], "ADAPTED")
        self.assertEqual(r.bindings["ctr:RAT-MATRIX-MUL"]["relation"], "SUPPORT")
        self.assertIn("ctr:RAT-MATRIX-MUL", r.impact("src/rational.rs")["contracts"])

    def test_rational_certificate_inventory_and_anchors(self):
        r = self.reg()
        ids = {"ctr:CERT-RAT-PD-001", "ctr:CERT-RAT-WITNESS"}
        self.assertEqual(
            {c["id"] for c in r.contracts.values()
             if c["spec_path"] == "verification/soundness/rational_certificates.md"},
            ids,
        )
        for cid, source, count in [
            ("ctr:CERT-RAT-PD-001", "src:FINITE-POSDEF-SHIFT", 22),
            ("ctr:CERT-RAT-WITNESS", "src:FINITE-QUAD", 16),
        ]:
            contract = r.contracts[cid]
            self.assertEqual(contract["state"], "implemented")
            self.assertTrue(contract["release_scope"])
            self.assertEqual(len(contract["reference_cases"]), count)
            self.assertEqual(len(r.controls_by["gate:NEGATIVE-CONTROLS", cid]), 2)
            self.assertEqual(r.bindings[cid]["relation"], "DIRECT")
            self.assertIn(
                {"role": "primary", "source_id": source},
                r.bindings[cid]["anchors"],
            )
            self.assertIn(cid, r.impact("src/rational.rs")["contracts"])
        self.assertEqual(
            sum(len(c["reference_cases"]) for c in r.contracts.values()
                if c["state"] == "implemented"
                and c["spec_path"] in {
                    "verification/soundness/core.md",
                    "verification/soundness/extended_algebra.md",
                    "verification/soundness/rational_certificates.md",
                }), 134,
        )
        self.assertEqual(
            len([node for node in r.graph["nodes"] if node["kind"] == "source"
                 and node["id"] not in {
                     "src:OBS-TREE-NODE", "src:OBS-TREE-VALUE", "src:OBS-TREE-COVER",
                     "src:OBS-TREE-HIGH", "src:STOPPING-HIGH", "src:STOPPING-NO-COVER",
                 }]), 25,
        )

    def test_polynomial_inventory_and_anchors(self):
        r = self.reg()
        ids = {
            "ctr:POLY-DEGREE", "ctr:PLANNED-POLYNOMIAL", "ctr:POLY-DERIV-AT",
            "ctr:POLY-DERIV", "ctr:POLY-ADD", "ctr:POLY-MUL",
            "ctr:POLY-INTERPOLATE", "ctr:PLANNED-BASIS", "ctr:POLY-COORD-NORM",
        }
        self.assertEqual(
            {c["id"] for c in r.contracts.values()
             if c["spec_path"] == "verification/soundness/polynomial.md"},
            ids,
        )
        for cid in ids:
            contract = r.contracts[cid]
            self.assertEqual(contract["state"], "implemented")
            self.assertTrue(contract["release_scope"])
            self.assertEqual(len(r.controls_by["gate:NEGATIVE-CONTROLS", cid]), 1)
            self.assertNotEqual(r.bindings[cid]["relation"], "DIRECT")
            self.assertIn(cid, r.impact("src/rational.rs")["contracts"])
        self.assertEqual(
            r.contracts["ctr:PLANNED-POLYNOMIAL"]["rust_symbol"],
            "riemann_encabulator::polynomial::evaluate",
        )
        self.assertEqual(
            r.contracts["ctr:PLANNED-BASIS"]["rust_symbol"],
            "riemann_encabulator::basis::check_polynomial_constraints",
        )
        self.assertEqual(
            len({v["id"] for cid in ids for v in r.contracts[cid]["reference_cases"]}),
            55,
        )
        self.assertEqual(
            sum(len(c["reference_cases"]) for c in r.contracts.values()
                if c["state"] == "implemented"
                and c["spec_path"] in {
                    "verification/soundness/core.md",
                    "verification/soundness/extended_algebra.md",
                    "verification/soundness/rational_certificates.md",
                    "verification/soundness/polynomial.md",
                }), 189,
        )
        self.assertIn(
            {"role": "context", "source_id": "src:MOMENT-METRIC"},
            r.bindings["ctr:POLY-COORD-NORM"]["anchors"],
        )
        self.assertEqual(
            {m["id"] for m in r.modules.values() if m["state"] == "planned"},
            set(),
        )

    def test_block_schur_inventory_and_anchors(self):
        r = self.reg()
        ids = {
            "ctr:PLANNED-BLOCK": "block::assemble",
            "ctr:BLOCK-EXTRACT": "block::extract_into",
            "ctr:PLANNED-SCHUR": "schur::check_response",
            "ctr:SCHUR-CHECK": "schur::check_schur_complement",
        }
        self.assertEqual(
            {c["id"] for c in r.contracts.values()
             if c["spec_path"] == "verification/soundness/block_schur.md"},
            set(ids),
        )
        for cid, symbol in ids.items():
            contract = r.contracts[cid]
            self.assertEqual(contract["state"], "implemented")
            self.assertTrue(contract["release_scope"])
            self.assertEqual(contract["rust_symbol"], "riemann_encabulator::" + symbol)
            self.assertEqual(len(contract["reference_cases"]), 10)
            self.assertEqual(len(r.controls_by["gate:NEGATIVE-CONTROLS", cid]), 1)
            self.assertNotEqual(r.bindings[cid]["relation"], "DIRECT")
            self.assertIn(cid, r.impact("src/rational.rs")["contracts"])
        self.assertEqual(
            r.bindings["ctr:BLOCK-EXTRACT"]["relation"], "SUPPORT",
        )
        for cid in ("ctr:PLANNED-SCHUR", "ctr:SCHUR-CHECK"):
            self.assertIn(
                {"role": "context", "source_id": "src:KERNEL-SAFE"},
                r.bindings[cid]["anchors"],
            )
        self.assertEqual(
            sum(len(c["reference_cases"]) for c in r.contracts.values()
                if c["state"] == "implemented"
                and c["spec_path"] in {
                    "verification/soundness/core.md",
                    "verification/soundness/extended_algebra.md",
                    "verification/soundness/rational_certificates.md",
                    "verification/soundness/polynomial.md",
                    "verification/soundness/block_schur.md",
                }), 229,
        )
        self.assertEqual(
            {m["id"] for m in r.modules.values() if m["state"] == "planned"},
            set(),
        )

    def test_tree_inventory_and_anchors(self):
        r = self.reg()
        ids = {
            "ctr:TREE-NODE": "Node",
            "ctr:TREE-VALIDATE": "validate",
            "ctr:PLANNED-TREE": "value",
            "ctr:TREE-COVER": "can_cover",
            "ctr:TREE-HIGH-PATH": "has_high_path",
        }
        self.assertEqual(
            {c["id"] for c in r.contracts.values()
             if c["spec_path"] == "verification/soundness/tree.md"},
            set(ids),
        )
        for cid, symbol in ids.items():
            contract = r.contracts[cid]
            self.assertEqual(contract["state"], "implemented")
            self.assertTrue(contract["release_scope"])
            self.assertEqual(contract["module_id"], "mod:TREE")
            self.assertEqual(contract["rust_symbol"], "riemann_encabulator::tree::" + symbol)
            self.assertEqual(len(contract["reference_cases"]), 10)
            self.assertEqual(len(r.controls_by["gate:NEGATIVE-CONTROLS", cid]), 1)
            self.assertIn(cid, r.impact("src/rational.rs")["contracts"])
        for cid in ("ctr:TREE-NODE", "ctr:TREE-VALIDATE"):
            self.assertEqual(r.bindings[cid]["relation"], "SUPPORT")
        for cid, source in [
            ("ctr:PLANNED-TREE", "src:OBS-TREE-VALUE"),
            ("ctr:TREE-COVER", "src:STOPPING-COVER"),
            ("ctr:TREE-HIGH-PATH", "src:STOPPING-HIGH"),
        ]:
            self.assertEqual(r.bindings[cid]["relation"], "DIRECT")
            self.assertIn({"role": "primary", "source_id": source}, r.bindings[cid]["anchors"])
        self.assertIn(
            {"role": "context", "source_id": "src:STOPPING-NO-COVER"},
            r.bindings["ctr:TREE-HIGH-PATH"]["anchors"],
        )
        self.assertEqual(len(r.sources), 31)
        self.assertEqual(len(r.modules), 14)
        self.assertEqual(len(r.contracts), 63)
        self.assertTrue(all(c["state"] == "implemented" for c in r.contracts.values()))
        self.assertEqual(
            sum(len(c["reference_cases"]) for c in r.contracts.values()), 279,
        )

    def test_duplicate_json_key_nonfinite_surrogate_bom(self):
        for data in [b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}', b'{"x":"\\ud800"}', b'\xef\xbb\xbf{}', b'\xff']:
            with self.subTest(data=data), self.assertRaises(g.Invalid):
                g.parse(data,"malformed")

    def test_wrong_schema_type_and_fields(self):
        self.reject("theorem_map", lambda d: d.update(schema_version=True), "SCHEMA_VERSION")
        self.reject("module_contracts", lambda d: d.update(extra=1), "FIELDS")
        self.reject("receipt_schema", lambda d: d.update(schema_version=True), "SCHEMA_VERSION")
        self.reject("module_contracts", lambda d: self.contract(d).update(release_scope=1), "BOOL")
        self.reject("module_contracts", lambda d: self.contract(d).update(state="done"), "ENUM")
        self.reject("theorem_map",lambda d:d["sources"][0].update(blob_sha1="a"*39),"PATTERN")

    def test_duplicate_and_dangling_identity(self):
        self.reject("module_contracts", lambda d: d["modules"].append(copy.deepcopy(d["modules"][0])), "DUPLICATE_ID")
        self.reject("module_contracts", lambda d: d["modules"].append(dict(d["modules"][0],id="mod:NEW")), "MODULE_PATH")
        self.reject("theorem_map", lambda d: d["sources"].append(dict(d["sources"][0],id="src:NEW")), "DUPLICATE_SOURCE")
        self.reject("module_contracts", lambda d: self.contract(d).update(module_id="mod:MISSING"), "DANGLING")
        self.reject("theorem_map", lambda d: d["bindings"].pop(), "BINDING_COVERAGE")
        self.reject("theorem_map", lambda d: d["bindings"][0]["anchors"][0].update(source_id="src:MISSING"), "DANGLING")
        self.reject("counterexamples", lambda d: d["controls"][0].update(contract_id="ctr:MISSING"), "DANGLING")

    def test_anchor_role_and_lifecycle(self):
        def duplicated(d):
            b=next(x for x in d["bindings"] if x["contract_id"]=="ctr:CERT-INT-PD-001")
            b["anchors"].append(dict(b["anchors"][0],role="context"))
        self.reject("theorem_map",duplicated,"ANCHOR_ROLE")
        self.reject("theorem_map",lambda d: d["bindings"][0].update(relation="DEFERRED"),"DEFERRED_STATE")
        self.reject("theorem_map",lambda d: next(x for x in d["bindings"] if x["contract_id"]=="ctr:CERT-INT-PD-001")["anchors"][0].update(role="context"),"NO_PRIMARY")
        # The selected module inventory is complete. Future lifecycle controls
        # remain meaningful on explicitly synthetic, non-exported registry rows.
        def future(d, state="planned", selected=False):
            d["modules"].append({
                "id": "mod:SYNTHETIC-FUTURE",
                "path": "src/synthetic_future.rs",
                "state": state,
                "depends_on": ["mod:RATIONAL"],
                "description": "Isolated lifecycle control, not a real module.",
            })
            contract = copy.deepcopy(self.contract(d, "ctr:PLANNED-TREE"))
            contract.update(
                id="ctr:SYNTHETIC-FUTURE",
                module_id="mod:SYNTHETIC-FUTURE",
                rust_symbol="riemann_encabulator::synthetic_future::fixture",
                state=state,
                release_scope=selected,
                required_gates=[],
                reference_cases=[],
                spec_path="docs/BUILD_PLAN.md",
                spec_locator="Isolated synthetic lifecycle fixture",
                claim="No implemented or exported operation.",
            )
            d["contracts"].append(contract)

        def future_map(d, state="planned"):
            d["bindings"].append({
                "contract_id": "ctr:SYNTHETIC-FUTURE",
                "relation": "DEFERRED" if state == "deferred" else "ADAPTED",
                "anchors": [{"source_id": "src:STOPPING-COVER", "role": "context"}],
                "rationale": "Synthetic lifecycle control only.",
                "bridge_obligations": ["Not an admitted implementation."],
            })

        planned = self.reg({"module_contracts": future, "theorem_map": future_map})
        self.assertEqual(planned.contracts["ctr:SYNTHETIC-FUTURE"]["state"], "planned")
        self.assertFalse(planned.contracts["ctr:SYNTHETIC-FUTURE"]["release_scope"])
        with self.assertRaisesRegex(g.Invalid, "RELEASE_STATE"):
            self.reg({
                "module_contracts": lambda d: future(d, selected=True),
                "theorem_map": future_map,
            })
        deferred = self.reg({
            "module_contracts": lambda d: future(d, "deferred"),
            "theorem_map": lambda d: future_map(d, "deferred"),
        })
        self.assertEqual(deferred.contracts["ctr:SYNTHETIC-FUTURE"]["state"], "deferred")
        self.assertFalse(deferred.contracts["ctr:SYNTHETIC-FUTURE"]["release_scope"])
        with self.assertRaisesRegex(g.Invalid, "DEFERRED_STATE"):
            self.reg({
                "module_contracts": lambda d: future(d, "deferred"),
                "theorem_map": future_map,
            })
        def bad_dependency(d):
            future(d)
            next(m for m in d["modules"] if m["id"] == "mod:LIB")["depends_on"].append(
                "mod:SYNTHETIC-FUTURE"
            )
        with self.assertRaisesRegex(g.Invalid, "DEPENDENCY_STATE"):
            self.reg({"module_contracts": bad_dependency, "theorem_map": future_map})

    def test_missing_checks_and_cases(self):
        self.reject("acceptance_gates",lambda d:self.gate(d)["check_ids"].pop(),"MANDATORY_GATE")
        self.reject("acceptance_gates",lambda d:self.gate(d)["check_ids"].append("UNKNOWN"),"DANGLING")
        self.reject("acceptance_gates",lambda d:self.gate(d)["check_ids"].append("DOMAIN-SPEC"),"CHECK_KIND")
        self.reject("module_contracts",lambda d:self.contract(d)["required_gates"].pop(),"LEVEL_COVERAGE")
        self.reject("module_contracts",lambda d:self.contract(d).update(reference_cases=[]),"NO_REFERENCE_CASE")
        self.reject("counterexamples",lambda d:d.update(controls=[v for v in d["controls"] if v["contract_id"]!="ctr:CERT-INT-PD-001"]),"NO_CONTROL")

    def test_paths_and_self_dependency(self):
        self.reject("module_contracts",lambda d:self.contract(d).update(spec_path="../outside"),"PATH")
        self.reject("module_contracts",lambda d:self.contract(d).update(spec_path="docs/missing.md"),"UNTRACKED")
        self.reject("module_contracts",lambda d:d["modules"][0]["depends_on"].append(d["modules"][0]["id"]),"SELF_DEPENDENCY")
        self.reject("module_contracts",lambda d:d["modules"][0]["depends_on"].append("mod:UNKNOWN"),"DANGLING")
        for path in ("docs", "target/traceability/../x", "target/receipts", "/tmp/x"):
            with self.subTest(path=path), self.assertRaises(g.Invalid):
                self.co.output_dir(path,"target/traceability")

    def test_trace_impact_cycles(self):
        r=self.reg()
        self.assertEqual(r.trace("ctr:CERT-INT-PD-001")["binding"]["relation"],"DIRECT")
        with self.assertRaises(g.Invalid): r.trace("ctr:UNKNOWN")
        self.assertIn("ctr:CERT-INT-PD-001",r.impact("src/numeric.rs")["contracts"])
        self.assertEqual(set(r.impact("verification/theorem_map.json")["contracts"]),set(r.contracts))
        self.assertEqual(r.impact("unknown.md")["status"],"UNMAPPED_REVIEW_REQUIRED")
        def cycle(d):
            next(m for m in d["modules"] if m["id"]=="mod:ERROR")["depends_on"].append("mod:NUMERIC")
        cyc=self.reg({"module_contracts":cycle})
        self.assertTrue(cyc.cycles())
        self.assertIn("mod:ERROR",cyc.impact("src/numeric.rs")["modules"])

    def test_no_receipt_and_stale_receipt(self):
        r=self.reg()
        x=self.receipt(r)
        self.assertEqual(self.unit(g.overlay(r,[],[]))["status"],"NOT_RUN")
        stale=dict(x,checked_commit="0"*40,id="ev:STALE")
        self.assertEqual(self.unit(g.overlay(r,[stale],[]))["status"],"STALE")
        out=g.overlay(r,[stale,x],[])
        self.assertEqual(self.unit(out)["status"],"UNVERIFIED")
        self.assertEqual(self.unit(out)["stale_receipt_ids"],["ev:STALE"])
        self.assertEqual(out["release_state"],"BLOCKED")
        self.assertNotIn("QUALIFIED", {u["status"] for u in out["units"]})

    def test_receipt_overlap_and_disjoint(self):
        r=self.reg()
        a=self.receipt(r,rid="ev:A")
        b=self.receipt(r,contracts=("ctr:CERT-INT-WITNESS",),rid="ev:B")
        self.assertEqual(self.unit(g.overlay(r,[a,b],[]))["status"],"UNVERIFIED")
        with self.assertRaisesRegex(g.Invalid,"OVERLAPPING_RECEIPTS"):
            g.overlay(r,[a,dict(a,id="ev:C")],[])
        with self.assertRaisesRegex(g.Invalid,"DUPLICATE_RECEIPT"):
            g.overlay(r,[a,a],[])

    def test_receipt_scope_and_outcome(self):
        r=self.reg()
        x=self.receipt(r)
        for bad,code in [(dict(x,covered_reference_ids=[]),"REFERENCE_SCOPE"),(dict(x,covered_control_ids=["ev:CERT-INT-PD-001-CONTROL"]),"CONTROL_SCOPE"),(dict(x,run_attempt=True),"INTEGER"),(dict(x,pr_head="a"*40),"PR_IDENTITY"),(dict(x,checks=x["checks"][:-1]),"CHECK_COVERAGE"),(dict(x,global_scope=True),"GLOBAL_SCOPE")]:
            with self.subTest(code=code),self.assertRaisesRegex(g.Invalid,code):g.overlay(r,[bad],[])
        for raw,want in [("FAIL","FAIL"),("SKIPPED","INCOMPLETE"),("CANCELED","INCOMPLETE"),("QUEUED","INCOMPLETE"),("IN_PROGRESS","INCOMPLETE"),("PASS","UNVERIFIED")]:
            a=copy.deepcopy(x);a["checks"][0]["outcome"]=raw
            self.assertEqual(self.unit(g.overlay(r,[a],[]))["status"],want)
        a=copy.deepcopy(x);a["checks"][0]["job_ids"]=[]
        with self.assertRaisesRegex(g.Invalid,"PASS_SCOPE"):g.overlay(r,[a],[])
        a=self.receipt(r,"gate:NEGATIVE-CONTROLS")
        a["covered_control_ids"]=[]
        with self.assertRaisesRegex(g.Invalid,"CONTROL_SCOPE"):g.overlay(r,[a],[])
        review=self.receipt(r,"gate:SPEC-REVIEW")
        self.assertEqual(self.unit(g.overlay(r,[review],[]),"gate:SPEC-REVIEW")["status"],"UNVERIFIED")

    def test_planned_blocker_and_complete_unauthenticated(self):
        def planned(d):
            next(c for c in d["checks"] if c["id"]=="REFERENCE-NORMAL").update(state="planned")
        p=self.reg({"acceptance_gates":planned})
        out=g.overlay(p,[self.receipt(p)],[])
        self.assertEqual(self.unit(out)["status"],"NOT_RUN")
        self.assertIn("PLANNED_CHECK",self.unit(out)["blockers"])
        r=self.reg()
        # Even a complete set of synthetically successful receipts is never PASS.
        receipts=[]
        for idx,(gid,gate) in enumerate(sorted(r.gates.items())):
            covered=tuple(cid for cid,c in r.contracts.items() if c["release_scope"] and gid in c["required_gates"])
            if covered or gid in r.release_gates:
                receipts.append(self.receipt(r,gid,covered,f"ev:ALL-{idx}",gid in r.release_gates))
        out=g.overlay(r,receipts,[])
        self.assertEqual(out["release_state"],"NOT_AUTHENTICATED")
        self.assertEqual({u["status"] for u in out["units"]},{"UNVERIFIED"})
        empty=self.reg({"module_contracts":lambda d:[c.update(release_scope=False) for c in d["contracts"]]})
        self.assertEqual(g.overlay(empty,[],[])["release_state"],"BLOCKED")

    def test_materialization_reproducibility_corruption_and_dirty(self):
        r=self.reg();d=self.co.output_dir("target/traceability/test-a","target/traceability")
        e=self.co.output_dir("target/traceability/test-b","target/traceability")
        self.assertEqual(g.build(r,d),g.build(r,e))
        for file in ("graph.json","summary.md","complete.json"):
            self.assertEqual((d/file).read_bytes(),(e/file).read_bytes())
        self.assertEqual(g.status(r,d,None),"BLOCKED")
        self.assertTrue((d/"qualification.json").is_file())
        (d/"graph.json").write_bytes(b"{}\n")
        with self.assertRaisesRegex(g.Invalid,"PRODUCT_DIGEST"):g.status(r,d,None)
        self.assertFalse((d/"qualification.json").exists())
        g.build(r,d)
        (d/"complete.json").unlink()
        with self.assertRaisesRegex(g.Invalid,"INCOMPLETE_GRAPH"):g.status(r,d,None)
        g.build(r,d)
        marker=(d/"complete.json").read_bytes()
        (d/".rekg-writer.lock").write_text("synthetic interrupted writer")
        try:
            with self.assertRaisesRegex(g.EnvironmentErrorREKG,"WRITER_BUSY"):g.build(r,d)
            self.assertEqual((d/"complete.json").read_bytes(),marker)
        finally:(d/".rekg-writer.lock").unlink()
        changed=self.root/"untracked-control"
        try:
            changed.write_text("dirty")
            dirty=g.Registry(g.Checkout(self.root))
            self.assertTrue(dirty.co.source["dirty"])
            with self.assertRaisesRegex(g.Invalid,"DIRTY_EVIDENCE"):g.overlay(dirty,[],[])
            with self.assertRaisesRegex(g.Invalid,"STALE_GRAPH"):g.read_completed(dirty,d)
        finally:changed.unlink(missing_ok=True)

    def test_symlink_and_lf_byte_control(self):
        r=self.reg();d=self.co.output_dir("target/traceability/test-link","target/traceability")
        g.build(r,d)
        original=self.root/"src/lib.rs"
        before=original.read_bytes()
        (d/"graph.json").unlink()
        try:
            (d/"graph.json").symlink_to(original)
            with self.assertRaisesRegex(g.Invalid,"UNSAFE_PRODUCT"):g.build(r,d)
            self.assertEqual(original.read_bytes(),before)
        finally:(d/"graph.json").unlink(missing_ok=True)
        # Exercise a genuinely normalized-clean but wrong-byte checkout in a
        # separate disposable clone with an explicit CRLF attribute. On some
        # Git versions CRLF under the production eol=lf policy is itself dirty.
        with tempfile.TemporaryDirectory(prefix="rekg-crlf-") as t:
            clone = Path(t) / "checkout"
            run_git(Path(t), "clone", "-q", str(self.root), str(clone))
            run_git(clone, "config", "user.name", "REKG fixture")
            run_git(clone, "config", "user.email", "fixture@example.invalid")
            attr = clone / ".gitattributes"
            attr.write_bytes(attr.read_bytes() + b"verification/theorem_map.json text eol=crlf\n")
            run_git(clone, "add", ".gitattributes")
            run_git(clone, "commit", "-qm", "isolated CRLF policy control")
            clean_clone = Path(t) / "crlf-checkout"
            run_git(Path(t), "clone", "-q", str(clone), str(clean_clone))
            co = g.Checkout(clean_clone)
            self.assertIn(b"\r\n", (clean_clone / "verification/theorem_map.json").read_bytes())
            self.assertFalse(co.source["dirty"])
            with self.assertRaisesRegex(g.Invalid, "CHECKOUT_BYTES"):
                g.Registry(co)



if __name__=="__main__":
    unittest.main(verbosity=2)
