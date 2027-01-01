"""Offline publisher controls. No registry, GitHub or publication commands are executed."""

import hashlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tomllib
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import zipfile

from production_hosted import run_context
import publish_crates as publisher
from release_identity import DRY_FORMAT, DRY_RUN
from reconcile_profile_packages import HOSTS
from replay_profile_packages import RELEASE, digest, release_members


class ReleaseGate(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        self.bundle = root / "packages"
        self.bundle.mkdir()
        (root / "qualification").mkdir()
        (root / "integration").mkdir()
        self.commit, self.tree, self.verifier = "a" * 40, "b" * 40, "c" * 40
        self.args = SimpleNamespace(candidate=self.commit, staging="123", staging_attempt="2",
                                    qualification="456", qualification_attempt="3", integration="678",
                                    integration_attempt="4", evidence=root)
        repo = {"id": 789, "full_name": publisher.REPOSITORY}
        run = {"repository": repo, "head_repository": repo, "head_branch": "main",
               "status": "completed", "conclusion": "success"}
        self.stage = dict(run, id=123, run_attempt=2, event="push", head_sha=self.commit,
                          path=".github/workflows/profile-packages.yml")
        self.qualification = dict(run, id=456, run_attempt=3, event="workflow_dispatch", head_sha=self.verifier,
                                  path=".github/workflows/production-qualification.yml")
        self.integration = dict(run, id=678, run_attempt=4, event="workflow_dispatch", head_sha=self.commit,
                                path=".github/workflows/research-integration.yml")
        rows = []
        for name in publisher.PACKAGES:
            path = self.bundle / f"{name}-{publisher.VERSION}.crate"
            path.write_bytes(name.encode())
            rows.append({"name": name, "version": publisher.VERSION, "file": path.name,
                         "bytes": path.stat().st_size, "sha256": digest(path)})
        self.summary = {"format": "encabulator-profile-package-reconciliation-v1", "status": "technical-preview",
                        "commit": self.commit, "run": "123", "attempt": "2", "hosts": sorted(HOSTS),
                        "archives": rows}
        self.summary_path = self.bundle / "profile-package-summary.json"
        self.summary_path.write_text(json.dumps(self.summary))
        # The archive internals have their own tests. Keep the real hosted identity and file checks here.
        self.inspection = {"version": publisher.VERSION, "publicationAuthorized": False, "commit": self.commit,
                           "tree": self.tree, "summarySha256": digest(self.summary_path),
                           "releaseManifestSha256": digest(RELEASE), "order": rows}
        self.dry_run = {"format": DRY_FORMAT, "run": "123", "attempt": "2", **self.inspection}
        core = next(row for row in rows if row["name"] == publisher.CORE)
        self.review = {"kind": "production-hosted-technical-reconciliation",
                       "provider_run": run_context(456, 3, 789, self.verifier),
                       "trusted_verifier": {"commit": self.verifier}, "candidate_commit": self.commit,
                       "candidate_tree": self.tree, "provider_integrity": "HOST_ARTIFACT_DIGESTS_VERIFIED",
                       "raw_compiler_rechecked": True, "package_sha256": core["sha256"],
                       "package_size_bytes": core["bytes"]}
        self.receipt = {"format": "encabulator-research-integration-v1", "status": "success",
                        "candidate": self.commit, "tree": self.tree, "run": "678", "attempt": "4",
                        "staging_run": "123", "staging_attempt": "2",
                        "archives": [{k: row[k] for k in ("name", "bytes", "sha256")} for row in rows]}
        self.validate_candidate = Mock()

    def gate(self, command=publisher.gate, tip=None):
        (self.bundle / DRY_RUN).write_bytes((json.dumps(self.dry_run, indent=2) + "\n").encode())
        (self.args.evidence / "qualification/production-final.json").write_text(json.dumps(self.review))
        (self.args.evidence / "integration/integration.json").write_text(json.dumps(self.receipt))
        env = {"GITHUB_SHA": self.commit, "GITHUB_REF": "refs/heads/main", "GITHUB_REPOSITORY": publisher.REPOSITORY,
               "GITHUB_REPOSITORY_ID": "789"}
        responses = [self.commit, json.dumps(self.stage), json.dumps(self.qualification), json.dumps(self.integration), tip if tip is not None else self.commit]
        with patch.object(publisher, "os", SimpleNamespace(environ=env)), \
                patch.object(publisher, "verify_tag"), patch.object(publisher, "capture", side_effect=responses), \
                patch.object(publisher, "download_evidence") as download, \
                patch("rehearse_alpha2.inspect_archives", return_value=self.inspection), \
                patch.dict(sys.modules, {"replay_integration": SimpleNamespace(validate_candidate=self.validate_candidate)}):
            command(self.args)
        return [call.args[1] for call in download.call_args_list]

    def test_new_publication_requires_current_main_and_retry_requires_exact_core(self):
        with patch.object(publisher, "indexed", return_value=False) as indexed:
            with self.assertRaisesRegex(ValueError, "main advanced"):
                self.gate(tip=self.tree)
            indexed.assert_called_once_with(publisher.CORE, self.review["package_sha256"])
            indexed.return_value = True
            self.gate(tip=self.tree)
            with self.assertRaisesRegex(ValueError, "cannot determine"):
                self.gate(tip="")

    def test_summary_lists_every_versioned_registry_page_and_digest(self):
        path = self.args.evidence / "summary.md"
        rows = [dict(row, registryReadmeSha256=digest(publisher.PACKAGES[row["name"]] / "CRATE.md"))
                for row in self.inspection["order"]]
        with patch.object(publisher.os, "environ", dict(publisher.os.environ, GITHUB_STEP_SUMMARY=str(path))):
            publisher.record_pages(dict(self.inspection, order=rows))
        summary = path.read_text()
        self.assertIn(self.commit, summary)
        self.assertEqual(summary.count("https://crates.io/crates/"), 12)
        for row in rows:
            self.assertIn(f"https://crates.io/crates/{row['name']}/{publisher.VERSION})", summary)
            self.assertIn(row["registryReadmeSha256"], summary)

    def test_artifacts_for_separately_pinned_verifier(self):
        self.assertEqual(self.gate(), [f"optional-profile-summary-{self.commit}-123-2", "production-v1-final-456-3",
                                       f"research-integration-{self.commit}-678-4"])
        self.validate_candidate.assert_called_once_with(self.receipt, self.commit, self.tree, self.bundle, "678", "4")

    def test_release_and_research_checker_agree_on_complete_receipt(self):
        import replay_integration as integration
        rows = publisher.archives(self.args.evidence)
        detail = integration.read(integration.FILTER_RECEIPTS)
        detail.update(archiveSha256=rows[integration.VERIFIER]["sha256"], nativeSha256="1" * 64,
                      wasiSha256="2" * 64, wheelSha256="3" * 64,
                      panelReplay=dict(count=63, generatorSha256="4"*64, consumersSha256="5"*64))
        details = {"spectral": integration.SPECTRAL, "delivery": detail}
        lanes = [integration.lane(shard, host, details.get(shard, {}), self.commit, self.tree, "678", "4", self.commit)
                 for shard, host in integration.LANES]
        receipt = integration.reconcile(lanes, self.commit, self.tree, self.bundle, "678", "4", self.commit)
        path = self.args.evidence / "integration/integration.json"
        path.write_bytes(integration.wire(receipt))
        publisher.verify_integration(self.args, self.tree, rows)
        detail = next(row["detail"] for row in receipt["lanes"] if row["shard"] == "delivery")
        for field, altered in (("archiveSha256", "0" * 64), ("defaultRefusals", 0), ("panelReplay", None)):
            with self.subTest(field=field), patch.dict(detail, {field: altered}), self.assertRaises(ValueError):
                path.write_bytes(integration.wire(receipt))
                publisher.verify_integration(self.args, self.tree, rows)
        receipt["lanes"][0]["cases"].pop()
        path.write_bytes(integration.wire(receipt))
        with self.assertRaises(ValueError):
            publisher.verify_integration(self.args, self.tree, rows)

    def test_rejects_wrong_provider_or_attempt(self):
        for run, key, wrong in [(self.stage, "head_branch", "feature"), (self.stage, "head_sha", self.verifier),
                                (self.stage, "run_attempt", 3), (self.qualification, "run_attempt", 4),
                                (self.qualification, "event", "push"), (self.qualification, "conclusion", "failure"),
                                (self.integration, "event", "schedule"), (self.integration, "run_attempt", 5),
                                (self.integration, "path", "another.yml"), (self.integration, "status", "queued"),
                                (self.integration, "conclusion", "skipped"), (self.integration, "head_sha", self.tree),
                                (self.integration, "repository", {"id": 890, "full_name": publisher.REPOSITORY})]:
            with self.subTest(key=key, wrong=wrong), patch.dict(run, {key: wrong}), self.assertRaises(ValueError):
                self.gate()

    def test_integration_receipt_failures_block_publication_and_tag(self):
        packages = self.receipt["archives"]
        for command in (publisher.gate, publisher.release):
            for key, wrong in [("candidate", self.tree), ("tree", self.verifier), ("status", "skipped"),
                               ("format", "unknown"), ("staging_run", "111"), ("staging_attempt", "1"),
                               ("run", "123"), ("attempt", "5"), ("archives", packages[:-1]),
                               ("archives", packages[:-1] + [packages[0]]),
                               ("archives", [dict(packages[0], sha256="0" * 64)] + packages[1:]),
                               ("archives", [dict(packages[0], bytes=1)] + packages[1:])]:
                with self.subTest(command=command.__name__, key=key), patch.dict(self.receipt, {key: wrong}), \
                        self.assertRaisesRegex(ValueError, "integration"):
                    self.gate(command)
            self.validate_candidate.side_effect = ValueError("case coverage changed")
            with self.assertRaisesRegex(ValueError, "case coverage changed"):
                self.gate(command)

    def test_attempt_jobs_and_artifact_digest(self):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w") as archive:
            archive.writestr("integration.json", b"{}")
        payload = raw.getvalue()
        run = self.integration
        job = {"id": 101, "name": "Verify staged research candidate", "head_sha": self.commit,
               "run_id": 678, "run_attempt": 4, "status": "completed", "conclusion": "success",
               "run_url": f"https://api.github.com/repos/{publisher.REPOSITORY}/actions/runs/678"}
        artifact = {"name": "receipt-678-4", "id": 103, "expired": False,
                    "workflow_run": {"id": 678, "head_sha": self.commit, "repository_id": 789,
                                     "head_repository_id": 789}, "digest": "sha256:" + hashlib.sha256(payload).hexdigest()}
        def verify(*others, missing=0):
            artifacts = [artifact, *others]
            replies = [json.dumps({"total_count": 1, "jobs": [job]}),
                       json.dumps({"total_count": len(artifacts) + missing, "artifacts": artifacts}), payload]
            with patch.object(publisher.actions, "api_request", side_effect=replies):
                publisher.download_evidence(run, "receipt-678-4", self.args.evidence / "fresh",
                                            {"integration.json"}, {"Verify staged research candidate"})
        for row, key, wrong in [(job, "conclusion", "skipped"), (job, "run_attempt", 3), (job, "head_sha", self.tree),
                                (job, "name", "different"), (artifact, "name", "receipt-678-3"),
                                (artifact, "expired", True), (artifact["workflow_run"], "repository_id", 654),
                                (artifact, "digest", "sha256:" + "0" * 64)]:
            with self.subTest(key=key, wrong=wrong), patch.dict(row, {key: wrong}), self.assertRaises(ValueError):
                verify()
        with self.assertRaisesRegex(ValueError, "incomplete"):
            verify(missing=1)
        with self.assertRaises(ValueError):
            verify(dict(artifact, id=104))
        verify(dict(artifact, name="receipt-678-3", id=104))
        self.assertEqual((self.args.evidence / "fresh/integration.json").read_bytes(), b"{}")

    def test_registry_retry_preserves_prior_publication(self):
        row = self.summary["archives"][0]
        for checksum in [row["sha256"], "0" * 64]:
            record = {"name": row["name"], "vers": publisher.VERSION, "yanked": False, "cksum": checksum}
            with patch.object(publisher, "fetch", return_value=("index", json.dumps(record).encode())):
                if checksum == row["sha256"]:
                    self.assertTrue(publisher.indexed(row["name"], row["sha256"]))
                else:
                    with self.assertRaisesRegex(ValueError, "different bytes"):
                        publisher.indexed(row["name"], row["sha256"])

    def replay_partial_release(self, layout):
        """Publish the second package after the first is already public, with Cargo's dry run in layout."""
        first, second = self.summary["archives"][:2]
        selected = {row["name"]: publisher.PACKAGES[row["name"]] for row in (first, second)}
        rows = {row["name"]: row for row in (first, second)}

        def simulate(command, *, env, **kwargs):
            self.assertIn(str(selected[second["name"]] / "Cargo.toml"), command)
            if "--dry-run" in command:
                self.assertNotIn("CARGO_REGISTRY_TOKEN", env)
                for folder, raw in layout(Path(env["CARGO_TARGET_DIR"]) / "package",
                                          (self.bundle / second["file"]).read_bytes()):
                    folder.mkdir(parents=True, exist_ok=True)
                    (folder / second["file"]).write_bytes(raw)
            else:
                self.assertIn("CARGO_REGISTRY_TOKEN", env)
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        with patch.object(publisher, "PACKAGES", selected), patch.object(publisher, "archives", return_value=rows), \
                patch.object(publisher, "indexed", side_effect=[True, False, True]) as indexed, \
                patch.object(publisher.os, "environ", dict(publisher.os.environ, CARGO_REGISTRY_TOKEN="fixture")), \
                patch.object(publisher.subprocess, "run", side_effect=simulate) as run, patch("builtins.print"):
            publisher.publish(self.args.evidence)
        self.assertEqual([call.args for call in indexed.call_args_list],
                         [(row["name"], row["sha256"]) for row in (first, second, second)])
        self.assertEqual(["--dry-run" in call.args[0] for call in run.call_args_list], [True, False])

    def test_partial_registry_replay_dry_runs_only_unpublished_crates(self):
        # Cargo 1.85 leaves the dry-run archive in package/, Cargo 1.100 in package/tmp-crate/.
        for name, layout in [("package", lambda root, raw: [(root, raw)]),
                             ("tmp-crate", lambda root, raw: [(root / "tmp-crate", raw)]),
                             ("both", lambda root, raw: [(root, raw), (root / "tmp-crate", raw)])]:
            with self.subTest(layout=name):
                self.replay_partial_release(layout)

    def test_registry_dry_run_must_leave_the_reviewed_archive(self):
        for name, layout, message in [
                ("missing", lambda root, raw: [], "left no archive"),
                ("changed", lambda root, raw: [(root / "tmp-crate", raw + b"x")], "differs from reviewed bytes"),
                ("one copy changed", lambda root, raw: [(root, raw), (root / "tmp-crate", raw[:-1])],
                 "differs from reviewed bytes")]:
            with self.subTest(layout=name), self.assertRaisesRegex(ValueError, message):
                self.replay_partial_release(layout)

    def test_existing_tag_must_match_candidate(self):
        with patch.object(publisher, "capture", return_value=self.tree + "\trefs/tags/v" + publisher.VERSION), \
                self.assertRaisesRegex(ValueError, "release tag"):
            publisher.verify_tag(self.commit)

    def test_prerelease_notes_link_candidate_proof_installation_and_archives(self):
        def gh(command, **kwargs):
            if command[:3] == ["gh", "release", "view"]:
                return SimpleNamespace(returncode=1)
            self.assertEqual(command[:4], ["gh", "release", "create", "v" + publisher.VERSION])
            self.assertIn("--prerelease", command)
            self.assertEqual(command[command.index("--title") + 1],
                             f"Riemann Encabulator {publisher.VERSION} and MCP 0.13.0")
            notes = Path(command[command.index("--notes-file") + 1]).read_text(encoding="utf-8")
            self.assertIn("coefficient budgets", notes)
            self.assertIn("rebuild", notes)
            self.assertIn("$B_8(81)=5$", notes)
            self.assertIn("native worker 0.6.1 and solver 0.3.1", notes)
            self.assertIn("Python proof SDK 2.0.0a5", notes)
            for path in ["docs/ISSUE-84.md", "companions/mcp/README.md", "companions/python-sdk/README.md",
                         "verification/" + RELEASE.name]:
                self.assertIn(f"/blob/{self.commit}/{path}", notes)
            for row in self.summary["archives"]:
                self.assertIn(f"https://crates.io/crates/{row['name']}/{publisher.VERSION})", notes)
                self.assertIn(row["sha256"], notes)

        with patch.object(publisher, "gate") as gate, patch.object(publisher, "verify_tag", return_value=True), \
                patch.object(publisher, "capture", return_value=self.commit), \
                patch.dict(publisher.os.environ, GITHUB_SHA=self.commit), \
                patch.object(publisher.subprocess, "run", side_effect=gh) as commands:
            publisher.release(self.args)
        gate.assert_called_once_with(self.args, tagging=True)
        self.assertEqual(commands.call_count, 2)

    def test_rejects_wrong_staging_identity(self):
        for key, wrong in [("run", "456"), ("attempt", "1"), ("commit", self.verifier), ("hosts", ["ubuntu-latest"])]:
            self.summary_path.write_text(json.dumps(dict(self.summary, **{key: wrong})))
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "reconciliation identity"):
                self.gate()

    def test_rejects_changed_hosted_rehearsal(self):
        for key, wrong in [("tree", self.verifier), ("summarySha256", "0" * 64), ("publicationAuthorized", True),
                           ("attempt", "1"), ("order", self.dry_run["order"][:-1])]:
            with self.subTest(key=key), patch.dict(self.dry_run, {key: wrong}), self.assertRaisesRegex(ValueError, "dry run"):
                self.gate()

    def test_rejects_wrong_qualification_or_core(self):
        for key, wrong in [("candidate_tree", self.verifier), ("candidate_commit", self.verifier),
                           ("provider_run", run_context(456, 2, 789, self.verifier)), ("raw_compiler_rechecked", False),
                           ("package_sha256", "0" * 64), ("package_size_bytes", 0)]:
            with self.subTest(key=key), patch.dict(self.review, {key: wrong}), self.assertRaises(ValueError):
                self.gate()

    def test_rejects_changed_candidate_archives(self):
        for row in self.summary["archives"][8:]:
            path = self.bundle / row["file"]
            original = path.read_bytes()
            with self.subTest(package=row["name"]):
                path.write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "candidate package mismatch"):
                    self.gate()
                path.write_bytes(original)


class RegistryConsumer(unittest.TestCase):
    def test_all_twelve_exact_packages_and_legacy(self):
        version, members = release_members()
        self.assertEqual(list(publisher.PACKAGES), [name for _, name, _ in members])
        deps = tomllib.loads(publisher.registry_manifest())["dependencies"]
        self.assertEqual(deps.pop("legacy"), {"package": "riemann-encabulator", "version": "=1.0.0-rc.1"})
        self.assertEqual(deps["analytic_core"]["package"], publisher.CORE + "-analytic-core")
        for suffix in ("discovery", "theorems", "accumulation"):
            self.assertEqual(deps["riemann_encabulator_" + suffix]["package"], publisher.CORE + "-" + suffix)
        self.assertEqual(list(deps.values()), [{"package": name, "version": "=" + version} for _, name, _ in members])

    def test_installed_commands_and_analytic_boundaries(self):
        with patch.object(publisher.subprocess, "run") as run, \
                patch.object(publisher, "capture", side_effect=["3", "1", "1", "0", "3", "-1"]) as probe:
            publisher.installed_clis(Path("app"), Path("prefix"), {})
        self.assertEqual([call.args[0][-1] for call in run.call_args_list[:2]],
                         [publisher.CORE + "-proof-verifier", publisher.CORE + "-analytic-core"])
        self.assertTrue(all(call.args[0] == str(Path("prefix/bin/analytic-core")) for call in probe.call_args_list))
        self.assertEqual([call.args[1] for call in probe.call_args_list],
                         ["trace-rank", "psd-budget", "signed-comb", "signed-comb", "hidden-rank", "hidden-rank"])
        with patch.object(publisher.subprocess, "run"), patch.object(publisher, "capture", return_value="wrong"), \
                self.assertRaisesRegex(ValueError, "analytic decision"):
            publisher.installed_clis(Path("app"), Path("prefix"), {})


if __name__ == "__main__":
    unittest.main()
