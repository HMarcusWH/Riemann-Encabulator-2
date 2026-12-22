"""Synthetic controls only; no test fixture authenticates a real run."""
import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

import profile_reference_source as source_registry
import reconcile_evidence as e
import review_bundle as bundle
from legacy_test_fixture import checkout


class EvidenceControls(unittest.TestCase):
    def setUp(self):
        self.plan = e.expected_plan(
            [{"state": "implemented", "release_scope": True,
              "reference_cases": [{"id": "REF-A", "state": "implemented", "rust_test_path": "tests/a.rs", "rust_test_name": "shared"}]}],
            [{"id": "ev:C", "state": "implemented", "test_path": "tests/a.rs", "test_name": "control"}])
        self.source = {"repo": "fixture/fixture", "checked_commit": "a" * 40, "checked_tree": "b" * 40, "dirty": False}
        self.identity = (self.source, "c" * 64)
        self.outcomes = {"source": self.source, "graph_sha256_expected": self.identity[1],
                         "graph_sha256_reconstructed": self.identity[1], "run_id": 10, "run_attempt": 2,
                         "problems": [], "pr_head": None,
                         "prerequisite_results": {"test": "success", "reference-and-portability": "success", "traceability": "success"},
                         "jobs": [{"name": name, "id": i+1, "status": "completed", "conclusion": "success", "run_id": 10,
                                   "run_attempt": 2, "head_sha": self.source["checked_commit"]}
                                  for i, name in enumerate([*e.JOBS.values(), "reference-and-portability", "traceability"])]}
        self.rust = ("\nrunning 2 tests\ntest control ... ok\n"
                     "test shared ... RUST_REFERENCE_CASE REF-A: PASS\nok\n\n"
                     "test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n")
        self.records = {lane: self.record(lane) for lane in e.LANES}

    def record(self, lane):
        raw = "REFERENCE_CASE REF-A: PASS\n" if lane in e.PY_LANES else self.rust
        target, argv = e.commands_for(lane, self.plan)[0]
        host = {"linux": "x86_64-unknown-linux-gnu", "windows": "x86_64-pc-windows-msvc",
                "macos": "aarch64-apple-darwin", "reference": ""}[lane.split("-")[0]]
        return {"schema_version": 1, "source": self.source, "graph_sha256": self.identity[1],
                "run_id": 10, "run_attempt": 2, "lane": lane, "job_name": e.lane_job(lane),
                "toolchain": "Python 3.12.0" if lane in e.PY_LANES else f"rustc 1.100.1 (fixture)\nhost: {host}\nrelease: 1.100.1\n",
                "commands": [{"target": target, "argv": argv, "exit_code": 0, "stdout": raw, "stderr": "",
                              "stdout_sha256": e.sha256(raw.encode()), "stderr_sha256": e.sha256(b"")}]}

    def evaluate(self, records=None, outcomes=None):
        return e.reconcile(self.records if records is None else records, self.identity, 10, 2, self.plan,
                           self.outcomes if outcomes is None else outcomes)

    def test_complete_never_authenticates(self):
        out = self.evaluate()
        self.assertEqual(out["coverage"], "STRUCTURALLY_RECONCILED")
        self.assertEqual(out["authentication"], "NOT_AUTHENTICATED")
        self.assertEqual(out["release_state"], "BLOCKED")
        self.assertIs(out["publication_authorized"], False)
        self.assertEqual(len(out["lanes"]), 8)
        self.assertEqual(sum(len(x["control_ids"]) for x in out["lanes"]), 6)

    def test_missing_or_duplicate_lane_and_stale_identity(self):
        for mutate in (lambda d: d.pop("linux-debug"),
                       lambda d: d.update(extra=d["linux-debug"]),
                       lambda d: d["linux-debug"].update(run_attempt=1),
                       lambda d: d["linux-debug"].update(graph_sha256="d" * 64),
                       lambda d: d["linux-debug"].update(source={**self.source, "checked_tree": "e" * 40}),
                       lambda d: d.update({"windows-debug": d["linux-debug"]})):
            records = copy.deepcopy(self.records)
            mutate(records)
            with self.assertRaises(ValueError):
                self.evaluate(records)

    def test_wrong_or_ambiguous_toolchain(self):
        for lane, value in (
            ("linux-debug", "rustc 1.100.1 (fixture)\nhost: aarch64-apple-darwin\nrelease: 1.100.1\n"),
            ("windows-debug", "rustc 1.100.1 (fixture)\nrelease: 1.100.1\n"),
            ("macos-debug", self.records["macos-debug"]["toolchain"] + "host: x86_64-apple-darwin\n"),
            ("linux-debug", self.records["linux-debug"]["toolchain"].replace("release: 1.100.1", "release: 1.85.0")),
            ("reference-normal", "Python 3.11.9"),
        ):
            records = copy.deepcopy(self.records)
            records[lane]["toolchain"] = value
            with self.subTest(lane=lane, value=value), self.assertRaises(ValueError):
                self.evaluate(records)

    def test_command_failure_and_log_digest(self):
        for mutate in (lambda d: d.update(exit_code=1), lambda d: d.update(exit_code=False),
                       lambda d: d.update(stdout=d["stdout"]+"\n"),
                       lambda d: d.update(argv=["cargo", "test"]),
                       lambda d: d.update(target="tests/b.rs")):
            records = copy.deepcopy(self.records)
            mutate(records["linux-debug"]["commands"][0])
            with self.assertRaises(ValueError):
                self.evaluate(records)

    def test_exact_reference_inventory(self):
        for raw in ("", "REFERENCE_CASE REF-A: PASS\nREFERENCE_CASE REF-A: PASS\n",
                    "REFERENCE_CASE REF-B: PASS\n", "RUST_REFERENCE_CASE REF-A: PASS\n", "REFERENCE_CASE REF-A: FAIL\n"):
            with self.assertRaises(ValueError):
                e.parse_reference(raw, self.plan[0])
        self.assertEqual(e.parse_reference("REFERENCE_CASE REF-A: PASS\n", self.plan[0]), {"REF-A"})

    def test_rust_marker_ownership_and_completion(self):
        for raw in (self.rust.replace("REF-A: PASS", "REF-B: PASS"),
                    self.rust.replace("REF-A: PASS", "REF-A: PASS\nRUST_REFERENCE_CASE REF-A: PASS"),
                    self.rust.replace("test control ... ok\n", ""),
                    self.rust.replace("test shared ...", "test control ..."),
                    self.rust.replace("\nok\n", "\nFAILED\n"),
                    self.rust.replace("0 ignored", "1 ignored"),
                    self.rust.replace("0 filtered out", "1 filtered out"),
                    self.rust.split("test result:")[0],
                    self.rust.replace("test control ... ok", "test control ... RUST_REFERENCE_CASE REF-A: PASS\nok")):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                e.parse_rust(raw, self.plan[2]["tests/a.rs"])
        self.assertEqual(e.parse_rust(self.rust, self.plan[2]["tests/a.rs"]), {"shared", "control"})

    def test_outcome_failure_duplicate_stale(self):
        for mutate in (lambda d: d.update(run_id=11), lambda d: d.update(run_attempt=1),
                       lambda d: d.update(problems=["BROKEN"]),
                       lambda d: d["jobs"][0].update(conclusion="failure"),
                       lambda d: d["jobs"][0].update(run_attempt=1),
                       lambda d: d["jobs"][0].update(head_sha="f"*40),
                       lambda d: d["jobs"].append(d["jobs"][0]),
                       lambda d: d["jobs"][1].update(id=d["jobs"][0]["id"]),
                       lambda d: d["jobs"].pop()):
            outcomes = copy.deepcopy(self.outcomes)
            mutate(outcomes)
            with self.assertRaises(ValueError):
                self.evaluate(outcomes=outcomes)

    def test_plan_rejects_ambiguous_or_unselected_rows(self):
        case = {"id": "REF-A", "state": "implemented", "rust_test_path": "tests/a.rs", "rust_test_name": "shared"}
        control = {"id": "ev:C", "state": "implemented", "test_path": "tests/a.rs", "test_name": "control"}
        for row in ({"state": "planned", "release_scope": True, "reference_cases": [case]},
                    {"state": "implemented", "release_scope": False, "reference_cases": [case]},
                    {"state": "implemented", "release_scope": True, "reference_cases": [case, case]},
                    {"state": "implemented", "release_scope": True, "reference_cases": [{**case, "rust_test_path": "../a.rs"}]}):
            with self.assertRaises(ValueError):
                e.expected_plan([row], [control])


class FrozenCheckoutControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = cls.enterClassContext(checkout())

    def test_frozen_bytes_survive_autocrlf_checkout(self):
        """Exercise the inherited frozen inventory under Windows-style checkout."""
        import check_graph as graph

        scope = json.loads((self.root / "verification/release_scope.json").read_text(encoding="utf-8"))
        frozen = e.transitioned_frozen_files(scope["frozen_files"], graph.Checkout(self.root))
        self.assertTrue(frozen)
        self.assertIn("LICENSE", frozen)
        self.assertIn("NOTICE", frozen)
        with tempfile.TemporaryDirectory(prefix="encabulator-eol-") as directory:
            sandbox = Path(directory)
            root = sandbox / "checkout"
            root.mkdir()
            global_config = sandbox / "gitconfig"
            global_config.touch()
            env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1",
                       GIT_CONFIG_GLOBAL=str(global_config), GIT_ATTR_NOSYSTEM="1")

            def git(*args):
                return subprocess.run(["git", "-c", "core.autocrlf=true", *args],
                                      cwd=root, env=env, check=True, capture_output=True)

            git("init", "--quiet", "--template=")
            # The bytes and inventory belong to the inherited scope, but the
            # current checkout policy must still preserve them on Windows.
            (root / ".gitattributes").write_bytes((e.ROOT / ".gitattributes").read_bytes())
            for path, blob in sorted(frozen.items()):
                data = (self.root / path).read_bytes()
                self.assertEqual(e.blob_sha(data), blob, path)
                fixture = root / path
                fixture.parent.mkdir(parents=True, exist_ok=True)
                fixture.write_bytes(data)
            git("add", "--", ".gitattributes", *sorted(frozen))
            # Force Git to materialize the indexed bytes again; simply adding
            # files would not exercise checkout-time end-of-line conversion.
            for path in frozen:
                (root / path).unlink()
            git("checkout-index", "--force", "--all")
            for path, blob in sorted(frozen.items()):
                with self.subTest(path=path):
                    self.assertEqual(e.blob_sha((root / path).read_bytes()), blob)

    def test_infrastructure_delta_cannot_change_arithmetic(self):
        import check_graph as graph
        from unittest.mock import Mock

        scope = json.loads((self.root / "verification/release_scope.json").read_text(encoding="utf-8"))
        transition = graph.parse((self.root / e.TRANSITION).read_bytes(), e.TRANSITION)
        transition["changed_paths"]["src/rational.rs"] = {"old_blob": "a" * 40, "new_blob": "b" * 40}
        checkout = Mock()
        checkout.regular.return_value.read_bytes.return_value = graph.canonical(transition)
        with self.assertRaisesRegex(ValueError, "qualification infrastructure paths"):
            e.transitioned_frozen_files(scope["frozen_files"], checkout)


class ProfileSourceRegistryControls(unittest.TestCase):
    """The profile registry carries the sources the bounded core cannot own.

    ``docs/BUILD_PLAN.md`` states that a source row of the core theorem map
    gives no coverage unless a binding references it, and the production scope
    admits a new row there only when a selected core contract anchors it. The
    B-series contracts live in an optional profile and have neither, so their
    sources are registered here instead. These controls keep the two registries
    disjoint and keep every registered row cited.
    """

    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parent.parent
        cls.records = sorted((cls.root / "verification/profile_evidence").glob("*.json"))

    def contracts(self):
        for path in self.records:
            for contract in json.loads(path.read_bytes())["contracts"]:
                yield path.name, contract

    def test_every_registered_profile_source_is_cited(self):
        registry = source_registry.profile_sources(self.root)
        self.assertTrue(registry)
        cited = {anchor for _, contract in self.contracts()
                  for anchor in contract.get("anchors", [])}
        self.assertEqual(set(registry), cited, "unbound or unregistered profile source")

    def test_profile_sources_stay_out_of_the_core_registry(self):
        registry = source_registry.profile_sources(self.root)
        core = json.loads((self.root / "verification/theorem_map.json").read_bytes())
        self.assertFalse(set(registry) & {row["id"] for row in core["sources"]},
                         "a profile source entered the core theorem map")

    def test_every_record_resolves_against_the_registry(self):
        for name, contract in self.contracts():
            with self.subTest(record=name, contract=contract["id"]):
                source_registry.check_profile_anchors(self.root, [contract])

    def test_alpha6_profile_snapshots_match_the_candidate(self):
        # A historical snapshot can be internally valid even after its source
        # changes. Compare only the five records selected for this release.
        git = ["git", "--no-replace-objects", "-C", str(self.root)]
        head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        for number in range(1, 6):
            name = f"b{number:02d}-integer-lattice.json"
            with self.subTest(record=name):
                record = json.loads((self.root / "verification/profile_evidence" / name).read_bytes())
                snapshot = record["code_snapshot"]
                paths = [entry["path"] for entry in snapshot["sources"]]
                self.assertTrue(paths)
                source_registry.check_profile_snapshot(self.root, snapshot, paths)
                subprocess.run([*git, "merge-base", "--is-ancestor", snapshot["commit"], head],
                               check=True)
                source_registry.check_profile_snapshot(self.root, dict(snapshot, commit=head), paths)

    def test_an_unregistered_anchor_is_refused(self):
        contract = {"id": "ctr:FIXTURE", "anchors": ["src:NOT-REGISTERED"]}
        with self.assertRaisesRegex(ValueError, "Unregistered source anchor"):
            source_registry.check_profile_anchors(self.root, [contract])

    def test_a_repeated_anchor_is_refused(self):
        registry = source_registry.profile_sources(self.root)
        repeated = sorted(registry)[0]
        contract = {"id": "ctr:FIXTURE", "anchors": [repeated, repeated]}
        with self.assertRaisesRegex(ValueError, "Repeated source anchor"):
            source_registry.check_profile_anchors(self.root, [contract])

    def test_a_malformed_registry_row_is_refused(self):
        document = json.loads((self.root / source_registry.PROFILE_SOURCES).read_bytes())
        cases = {
            "Formal profile source without a declaration":
                lambda row: row.update(kind="lean_declaration", declaration=" "),
            "Context profile source asserts a declaration":
                lambda row: row.update(kind="paper", declaration="Fixture.decl"),
            "Malformed commit on profile source": lambda row: row.update(commit="abc"),
            "Malformed profile source ID": lambda row: row.update(id="src:lower"),
            # A misspelled kind with a null declaration passed both of the
            # declaration branches until the kind was checked against the set
            # docs/BUILD_PLAN.md fixes.
            "Unsupported profile source kind":
                lambda row: row.update(kind="lean_declaraton", declaration=None),
            # str(None) is the nonempty string "None", so a formal row with a
            # JSON null declaration passed the emptiness test until the value
            # was required to be a string.
            "Profile source field repo must be a nonempty string":
                lambda row: row.update(repo=" "),
        }
        for message, mutate in cases.items():
            with self.subTest(message=message):
                altered = copy.deepcopy(document)
                mutate(altered["sources"][0])
                with tempfile.TemporaryDirectory(prefix="encabulator-registry-") as directory:
                    sandbox = Path(directory)
                    (sandbox / "verification").mkdir()
                    (sandbox / source_registry.PROFILE_SOURCES).write_text(
                        json.dumps(altered), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, message):
                        source_registry.profile_sources(sandbox)

    def test_a_field_of_the_wrong_type_is_refused_and_never_coerced(self):
        """BUILD_PLAN fixes every field of a source row as a string.

        The validator used to coerce with ``str()``, which accepted what the
        schema forbids and crashed on what it cannot hash. A JSON null
        declaration on a formal row stringified to ``"None"`` and passed the
        emptiness test; a number or a boolean passed it too; a list or an
        object reached the identity tuple unhashable and raised ``TypeError``
        instead of refusing the row. Every JSON type is swept here against
        every field, and each one must raise ``ValueError``.
        """
        document = json.loads((self.root / source_registry.PROFILE_SOURCES).read_bytes())
        formal = next(index for index, row in enumerate(document["sources"])
                      if row["kind"] == "lean_declaration")
        values = {
            "null": None,
            "integer": 7,
            "float": 1.5,
            "true": True,
            "false": False,
            "empty list": [],
            "list": ["Fixture.decl"],
            "empty object": {},
            "object": {"declaration": "Fixture.decl"},
            "empty string": "",
            "whitespace": "   ",
        }
        fields = ("id", "kind", "repo", "path", "locator", "commit", "blob_sha1", "declaration")
        for field in fields:
            for label, value in values.items():
                with self.subTest(field=field, value=label):
                    altered = copy.deepcopy(document)
                    altered["sources"][formal][field] = value
                    with tempfile.TemporaryDirectory(prefix="encabulator-registry-") as directory:
                        sandbox = Path(directory)
                        (sandbox / "verification").mkdir()
                        (sandbox / source_registry.PROFILE_SOURCES).write_text(
                            json.dumps(altered), encoding="utf-8")
                        with self.assertRaises(ValueError):
                            source_registry.profile_sources(sandbox)
        # A context row's declaration is null by the same schema, so the type
        # requirement must not reach it.
        self.assertTrue(
            any(row["declaration"] is None for row in document["sources"]),
            "the registry must still hold a context row with a null declaration",
        )
        source_registry.profile_sources(self.root)

    def test_every_declared_kind_is_one_of_the_three(self):
        rows = source_registry.profile_sources(self.root)
        self.assertEqual(
            set(source_registry.SOURCE_KINDS),
            {"lean_declaration", "paper", "research_record"},
        )
        for identifier, row in rows.items():
            with self.subTest(source=identifier):
                self.assertIn(row["kind"], source_registry.SOURCE_KINDS)

    def test_a_repeated_source_identity_is_refused(self):
        """BUILD_PLAN defines identity as the tuple, not the ID."""
        document = json.loads((self.root / source_registry.PROFILE_SOURCES).read_bytes())
        rows = document["sources"]
        self.assertGreater(len(rows), 1)
        twin = copy.deepcopy(rows[0])
        twin["id"] = "src:FIXTURE-TWIN"
        document["sources"] = rows + [twin]
        with tempfile.TemporaryDirectory(prefix="encabulator-registry-") as directory:
            sandbox = Path(directory)
            (sandbox / "verification").mkdir()
            (sandbox / source_registry.PROFILE_SOURCES).write_text(
                json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Repeated profile source identity"):
                source_registry.profile_sources(sandbox)



class ArchiveControls(unittest.TestCase):
    def test_strict_json(self):
        for data in (b'{"a": 1, "a": 2}', b'{"a": NaN}', b'{"a": Infinity}'):
            with self.assertRaises(ValueError):
                bundle.parse(data)

    def test_archive_inventory_and_digest(self):
        with tempfile.TemporaryDirectory(prefix="encabulator-archive-") as d:
            directory = Path(d)
            metadata = {"total_count": 7, "artifacts": []}
            expected = bundle.expected_members(10, 2)
            for aid, (name, members) in enumerate(sorted(expected.items()), 1):
                p = directory / f"github-actions-artifact-{aid}.zip"
                with zipfile.ZipFile(p, "w") as archive:
                    for member in sorted(members):
                        archive.writestr(member, b"fixture")
                metadata["artifacts"].append({"id": aid, "name": name, "expired": False,
                                              "workflow_run": {"id": 10, "head_sha": "a" * 40},
                                              "digest": "sha256:" + bundle.sha256(p.read_bytes())})
            members, digests, head = bundle.read_archives(metadata, directory, 10, 2)
            self.assertEqual(set(members), set().union(*expected.values()))
            self.assertEqual(len(digests), 7)
            self.assertEqual(head, "a" * 40)
            for mutate in (
                lambda x: x["artifacts"].pop(),
                lambda x: x["artifacts"][0].update(expired=True),
                lambda x: x["artifacts"][0]["workflow_run"].update(id=11),
                lambda x: x["artifacts"][0]["workflow_run"].update(head_sha="b" * 40),
                lambda x: x["artifacts"][0].update(digest="sha256:" + "0" * 64),
                lambda x: x["artifacts"][0].update(name=x["artifacts"][1]["name"]),
                lambda x: x["artifacts"][0].update(id=x["artifacts"][1]["id"]),
            ):
                bad = copy.deepcopy(metadata)
                mutate(bad)
                with self.assertRaises(ValueError):
                    bundle.read_archives(bad, directory, 10, 2)
            with self.assertRaises(ValueError):
                bundle.read_archives(metadata, directory, 10, 3)
            # Even a matching archive digest cannot admit a path traversal
            # or an unexpected member.
            p = directory / "github-actions-artifact-1.zip"
            with zipfile.ZipFile(p, "w") as archive:
                archive.writestr("../outside", b"fixture")
            metadata["artifacts"][0]["digest"] = "sha256:" + bundle.sha256(p.read_bytes())
            with self.assertRaises(ValueError):
                bundle.read_archives(metadata, directory, 10, 2)

            name = metadata["artifacts"][0]["name"]
            members = sorted(expected[name])
            with zipfile.ZipFile(p, "w") as archive:
                link = zipfile.ZipInfo(members[0])
                link.external_attr = 0o120777 << 16
                archive.writestr(link, b"link target")
                for member in members[1:]:
                    archive.writestr(member, b"fixture")
            metadata["artifacts"][0]["digest"] = "sha256:" + bundle.sha256(p.read_bytes())
            with self.assertRaisesRegex(ValueError, "unsafe ZIP member"):
                bundle.read_archives(metadata, directory, 10, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
