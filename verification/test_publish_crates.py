"""Offline publisher controls. No registry, GitHub or publication commands are executed."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import tomllib
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from production_hosted import run_context
import publish_crates as publisher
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
        self.commit, self.tree, self.verifier = "a" * 40, "b" * 40, "c" * 40
        self.args = SimpleNamespace(candidate=self.commit, staging="123", staging_attempt="2",
                                    qualification="456", qualification_attempt="3", evidence=root)
        repo = {"id": 789, "full_name": publisher.REPOSITORY}
        run = {"repository": repo, "head_repository": repo, "head_branch": "main",
               "status": "completed", "conclusion": "success"}
        self.stage = dict(run, id=123, run_attempt=2, event="push", head_sha=self.commit,
                          path=".github/workflows/profile-packages.yml")
        self.qualification = dict(run, id=456, run_attempt=3, event="workflow_dispatch", head_sha=self.verifier,
                                  path=".github/workflows/production-qualification.yml")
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
        self.dry_run = {"format": "encabulator-alpha3-dry-run-v1", "run": "123", "attempt": "2", **self.inspection}
        core = next(row for row in rows if row["name"] == publisher.CORE)
        self.review = {"kind": "production-hosted-technical-reconciliation",
                       "provider_run": run_context(456, 3, 789, self.verifier),
                       "trusted_verifier": {"commit": self.verifier}, "candidate_commit": self.commit,
                       "candidate_tree": self.tree, "provider_integrity": "HOST_ARTIFACT_DIGESTS_VERIFIED",
                       "raw_compiler_rechecked": True, "package_sha256": core["sha256"],
                       "package_size_bytes": core["bytes"]}

    def gate(self):
        (self.bundle / "alpha3-dry-run.json").write_bytes((json.dumps(self.dry_run, indent=2) + "\n").encode())
        (self.args.evidence / "qualification/production-final.json").write_text(json.dumps(self.review))
        env = {"GITHUB_SHA": self.commit, "GITHUB_REF": "refs/heads/main", "GITHUB_REPOSITORY": publisher.REPOSITORY}
        responses = [self.commit, json.dumps(self.stage), json.dumps(self.qualification)]
        with patch.object(publisher, "os", SimpleNamespace(environ=env)), \
                patch.object(publisher, "verify_tag"), patch.object(publisher, "capture", side_effect=responses), \
                patch.object(publisher.subprocess, "run") as download, \
                patch("rehearse_alpha2.inspect_archives", return_value=self.inspection):
            publisher.gate(self.args)
        return [call.args[0][7] for call in download.call_args_list]

    def test_artifacts_for_separately_pinned_verifier(self):
        self.assertEqual(self.gate(), [f"optional-profile-summary-{self.commit}-123-2", "production-v1-final-456-3"])

    def test_rejects_wrong_provider_or_attempt(self):
        for run, key, wrong in [(self.stage, "head_branch", "feature"), (self.stage, "head_sha", self.verifier),
                                (self.stage, "run_attempt", 3), (self.qualification, "run_attempt", 4),
                                (self.qualification, "event", "push"), (self.qualification, "conclusion", "failure")]:
            with self.subTest(key=key, wrong=wrong), patch.dict(run, {key: wrong}), self.assertRaises(ValueError):
                self.gate()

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
