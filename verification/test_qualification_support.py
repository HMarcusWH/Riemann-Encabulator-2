"""Synthetic negative controls for exact-run transport and downstream joining."""
from contextlib import contextmanager
import copy
import io
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
import zipfile

import final_qualification as final
import check_docs as documentation
import check_graph as g
import qualification_support as q
import reconcile_evidence as replay
import review_bundle as bundle
from legacy_test_fixture import checkout


class ArchiveTransportControls(unittest.TestCase):
    api_url = f"https://api.github.com/repos/{g.EVIDENCE_REPO}/actions/artifacts/42/zip"
    signed_url = "https://archive.example.invalid/file.zip?signature=first-fixture"
    fresh_url = "https://archive.example.invalid/file.zip?signature=second-fixture"
    raw = b"archive contents"

    def setUp(self):
        patcher = patch.dict(q.os.environ, {"GITHUB_REPOSITORY": g.EVIDENCE_REPO,
                                          "REKG_READ_TOKEN": "fixture-token"}, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.row = {"id": 42, "digest": "sha256:" + q.sha256(self.raw)}

    @staticmethod
    def http_error(url, status, location=None):
        headers = {} if location is None else {"Location": location}
        return HTTPError(url, status, "fixture", headers, io.BytesIO())

    @contextmanager
    def transport(self, responses):
        with patch.object(q, "build_opener") as factory, patch.object(q, "sleep") as pause:
            request = factory.return_value.open
            request.side_effect = responses
            yield request, pause

    def test_signed_download_retry_gets_fresh_redirect_without_credentials(self):
        with self.transport([
            self.http_error(self.api_url, 302, self.signed_url), self.http_error(self.signed_url, 503),
            self.http_error(self.api_url, 302, self.fresh_url), io.BytesIO(self.raw),
        ]) as (request, pause):
            self.assertEqual(q.download(self.row), self.raw)
            sent = [call.args[0] for call in request.call_args_list]
            self.assertEqual([r.full_url for r in sent], [self.api_url, self.signed_url, self.api_url, self.fresh_url])
            self.assertEqual([r.get_header("Authorization") for r in sent],
                             ["Bearer fixture-token", None, "Bearer fixture-token", None])
            pause.assert_called_once_with(1)

    def test_archive_transport_retries_network_errors_and_transient_api_status(self):
        with self.transport([
            URLError("fixture timeout"), self.http_error(self.api_url, 429),
            self.http_error(self.api_url, 302, self.signed_url), io.BytesIO(self.raw),
        ]) as (request, pause):
            self.assertEqual(q.download(self.row), self.raw)
            self.assertEqual([c.args[0].full_url for c in request.call_args_list], [self.api_url] * 3 + [self.signed_url])
            self.assertEqual([c.args for c in pause.call_args_list], [(1,), (2,)])

    def test_persistent_archive_error_has_bounded_safe_diagnostic(self):
        responses = []
        for _ in range(q.ARCHIVE_ATTEMPTS):
            responses.extend([self.http_error(self.api_url, 302, self.signed_url),
                              self.http_error(self.signed_url, 408)])
        with self.transport(responses) as (request, pause):
            with self.assertRaisesRegex(ValueError, "artifact 42 .*3 attempt.*Signed artifact download HTTP 408") as err:
                q.download(self.row)
            self.assertNotIn("fixture-token", str(err.exception))
            self.assertNotIn(self.signed_url, str(err.exception))
            self.assertEqual(request.call_count, 2 * q.ARCHIVE_ATTEMPTS)
            self.assertEqual(pause.call_count, q.ARCHIVE_ATTEMPTS - 1)

    def test_archive_rejects_nontransient_http_errors_and_secondary_redirects(self):
        for status in (403, 404, 307):
            with self.subTest(status=status), self.transport([
                self.http_error(self.api_url, 302, self.signed_url),
                self.http_error(self.signed_url, status, self.fresh_url),
            ]) as (request, pause):
                with self.assertRaisesRegex(ValueError, f"Signed artifact download HTTP {status}"):
                    q.download(self.row)
                self.assertEqual(request.call_count, 2)
                pause.assert_not_called()

    def test_archive_rejects_unsafe_redirect_without_making_signed_request(self):
        unsafe_url = "https://archive.example.invalid/\tfile.zip?signature=unsafe-fixture"
        with self.transport([self.http_error(self.api_url, 302, unsafe_url)]) as (request, pause):
            with self.assertRaisesRegex(ValueError, "unsafe signed archive URL") as err:
                q.download(self.row)
            self.assertNotIn("unsafe-fixture", str(err.exception))
            self.assertEqual(request.call_count, 1)
            pause.assert_not_called()

    def test_missing_archive_member_is_terminal(self):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w") as archive:
            archive.writestr("other.json", "{}")
        row = {**self.row, "digest": "sha256:" + q.sha256(raw.getvalue())}
        with self.transport([
            self.http_error(self.api_url, 302, self.signed_url), io.BytesIO(raw.getvalue()),
        ]) as (request, pause):
            with self.assertRaisesRegex(ValueError, "qualification ZIP scope"):
                q.read_single(row, "archive.json")
            self.assertEqual(request.call_count, 2)
            pause.assert_not_called()

    def test_artifact_digest_and_archive_format_errors_are_terminal(self):
        for invalid_digest in (False, True):
            row = {**self.row, "digest": "sha256:" + "a" * 64} if invalid_digest else self.row
            with self.subTest(invalid_digest=invalid_digest), self.transport([
                self.http_error(self.api_url, 302, self.signed_url), io.BytesIO(self.raw),
            ]) as (request, pause):
                if invalid_digest:
                    with self.assertRaisesRegex(ValueError, "provider ZIP digest mismatch: artifact 42"):
                        q.read_single(row, "archive.json")
                else:
                    with self.assertRaises(zipfile.BadZipFile):
                        q.read_single(row, "archive.json")
                self.assertEqual(request.call_count, 2)
                pause.assert_not_called()


class RunControls(unittest.TestCase):
    def setUp(self):
        self.source = {"repo": g.EVIDENCE_REPO, "scope_epoch": g.SCOPE_EPOCH, "scope_sha256": "c" * 64,
                       "checked_commit": "a" * 40, "checked_tree": "b" * 40, "dirty": False}
        ref = "refs/pull/42/merge"
        self.env = {"GITHUB_REPOSITORY": g.EVIDENCE_REPO, "GITHUB_REPOSITORY_ID": "10",
                    "GITHUB_RUN_ID": "12", "GITHUB_RUN_ATTEMPT": "2", "GITHUB_SHA": "a" * 40,
                    "GITHUB_EVENT_NAME": "pull_request", "GITHUB_WORKFLOW_SHA": "a" * 40,
                    "GITHUB_WORKFLOW_REF": f"{g.EVIDENCE_REPO}/{q.WORKFLOW_PATH}@{ref}", "GITHUB_REF": ref}
        self.event = {"repository": {"id": 10, "full_name": g.EVIDENCE_REPO},
                      "pull_request": {"base": {"sha": "b" * 40,
                                               "repo": {"id": 10, "full_name": g.EVIDENCE_REPO}},
                                       "head": {"sha": "d" * 40, "repo": {"id": 11}}}}
        self.ctx = {**q.run_context(self.source, self.env, self.event), "graph_sha256": "c" * 64}
        self.run_url = f"https://api.github.com/repos/{g.EVIDENCE_REPO}/actions/runs/12"
        self.run = {"id": 12, "run_attempt": 2, "head_sha": self.ctx["head_sha"],
                    "repository": self.event["repository"], "head_repository": {"id": 11},
                    "event": "pull_request", "path": q.WORKFLOW_PATH}
        self.names = bundle.expected_members(12, 2)
        self.artifacts = {"total_count": len(self.names), "artifacts": [
            {"id": i + 1, "name": name, "expired": False, "digest": "sha256:" + "e" * 64,
             "workflow_run": {"id": 12, "head_sha": self.ctx["head_sha"],
                              "repository_id": 10, "head_repository_id": 11}}
            for i, name in enumerate(sorted(self.names))]}
        self.expected_jobs = q.PRIMARY | {q.REPORT_JOB} | set(q.DOWNSTREAM)
        self.jobs = {"total_count": len(self.expected_jobs) + 1, "jobs": [
            {"name": name, "id": i + 1, "status": "in_progress" if name == q.FINAL_JOB else "completed",
             "conclusion": None if name == q.FINAL_JOB else "success",
             "run_id": 12, "run_attempt": 2, "head_sha": self.ctx["head_sha"], "run_url": self.run_url}
            for i, name in enumerate(sorted(self.expected_jobs | {q.FINAL_JOB}))]}

    def test_checkout_and_workflow_context(self):
        self.assertEqual(self.ctx["head_sha"], self.event["pull_request"]["head"]["sha"])
        self.assertEqual(self.ctx["workflow"]["head_repository_id"], 11)
        ref = "refs/heads/main"
        for event_name in ("push", "workflow_dispatch"):
            env = {**self.env, "GITHUB_REF": ref, "GITHUB_EVENT_NAME": event_name,
                   "GITHUB_WORKFLOW_REF": f"{g.EVIDENCE_REPO}/{q.WORKFLOW_PATH}@{ref}"}
            ctx = q.run_context(self.source, env, {"repository": self.event["repository"]})
            self.assertEqual(ctx["head_sha"], self.source["checked_commit"])
            self.assertEqual(ctx["workflow"]["head_repository_id"], 10)
        for change in ({"GITHUB_REPOSITORY": g.REPO}, {"GITHUB_SHA": "0" * 40},
                       {"GITHUB_RUN_ATTEMPT": "0"}, {"GITHUB_EVENT_NAME": "push"},
                       {"GITHUB_REPOSITORY_ID": "99"}, {"GITHUB_WORKFLOW_SHA": "0" * 40},
                       {"GITHUB_WORKFLOW_REF": "unexpected workflow reference"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                q.run_context(self.source, {**self.env, **change}, self.event)
        with self.assertRaisesRegex(ValueError, "wrong checkout/run identity"):
            q.run_context({**self.source, "repo": g.REPO},
                          {**self.env, "GITHUB_REPOSITORY": g.REPO}, self.event)
        with patch.dict(q.os.environ, {"GITHUB_REPOSITORY": g.REPO}, clear=True):
            with self.assertRaisesRegex(ValueError, "unexpected repository"):
                q.api_request("/actions/runs/12/attempts/2")

    def metadata_response(self, artifacts):
        return patch.object(q, "api_request", side_effect=[q.canonical(self.run), q.canonical(artifacts)])

    def test_provider_run_identity(self):
        with patch.object(q, "api_request", return_value=q.canonical(self.run)) as request:
            q.verify_provider_run(self.ctx)
            request.assert_called_once_with("/actions/runs/12/attempts/2")
        for change in ({"repository": {"id": 10, "full_name": g.REPO}}, {"head_repository": {"id": 99}},
                       {"id": 99}, {"run_attempt": 1}, {"path": ".github/workflows/other.yml"},
                       {"head_sha": "f" * 40}, {"event": "push"}):
            response = q.canonical({**self.run, **change})
            with self.subTest(change=change), patch.object(q, "api_request", return_value=response):
                with self.assertRaisesRegex(ValueError, "provider workflow identity mismatch"):
                    q.verify_provider_run(self.ctx)

    def test_artifact_inventory(self):
        with self.metadata_response(self.artifacts):
            self.assertEqual(q.metadata(self.ctx, self.names), self.artifacts)
        for mutate in (
            lambda d: d["artifacts"].pop(),
            lambda d: d["artifacts"][0].update(expired=True),
            lambda d: d["artifacts"][0].update(digest="sha256:" + "x" * 64),
            lambda d: d["artifacts"][0]["workflow_run"].update(id=13),
            lambda d: d["artifacts"][0]["workflow_run"].update(head_sha="f" * 40),
            lambda d: d["artifacts"][0]["workflow_run"].update(repository_id=99),
            lambda d: d["artifacts"][0]["workflow_run"].update(head_repository_id=99),
            lambda d: d["artifacts"][0].update(id=d["artifacts"][1]["id"]),
            lambda d: d["artifacts"][0].update(name=d["artifacts"][1]["name"]),
            lambda d: d["artifacts"][0].update(name=d["artifacts"][0]["name"][:-1] + "1"),
        ):
            d = copy.deepcopy(self.artifacts)
            mutate(d)
            with self.metadata_response(d), self.assertRaises(ValueError):
                q.metadata(self.ctx, self.names)

    def test_completed_job_inventory(self):
        with patch.object(q, "api_request", return_value=q.canonical(self.jobs)):
            self.assertEqual(set(q.provider_jobs(self.ctx, self.expected_jobs)), self.expected_jobs)
        for change in ({"conclusion": "failure"}, {"status": "in_progress"}, {"run_attempt": 1},
                       {"run_id": 99}, {"head_sha": "f" * 40},
                       {"run_url": f"https://api.github.com/repos/{g.REPO}/actions/runs/12"}):
            d = copy.deepcopy(self.jobs)
            first = next(j for j in d["jobs"] if j["name"] != q.FINAL_JOB)
            first.update(change)
            with patch.object(q, "api_request", return_value=q.canonical(d)), self.assertRaises(ValueError):
                q.provider_jobs(self.ctx, self.expected_jobs)

    def test_record_identity_and_authority(self):
        valid = q.record(self.ctx, "archive", {"ok": True})
        self.assertEqual(q.validate_record(valid, self.ctx, "archive"), {"ok": True})
        for change in ({"run_attempt": 1}, {"graph_sha256": "f" * 64}, {"kind": "consumer-linux"},
                       {"source": {**self.source, "checked_commit": "f" * 40}},
                       {"source": {**self.source, "scope_sha256": "f" * 64}},
                       {"workflow": {**self.ctx["workflow"], "commit": "f" * 40}},
                       {"authentication": "AUTHENTICATED"}, {"release_state": "ADMITTED"},
                       {"publication_authorized": True}, {"extra": True}):
            with self.assertRaises(ValueError):
                q.validate_record({**valid, **change}, self.ctx, "archive")

    def test_downstream_zip_member_must_be_regular(self):
        for mode, valid in ((stat.S_IFREG | 0o644, True), (stat.S_IFLNK | 0o777, False)):
            data = io.BytesIO()
            member = zipfile.ZipInfo("archive.json")
            member.create_system = 3
            member.external_attr = mode << 16
            with zipfile.ZipFile(data, "w") as archive:
                archive.writestr(member, q.canonical({"ok": True}))
            with self.subTest(mode=mode), patch.object(q, "download", return_value=data.getvalue()):
                if valid:
                    self.assertEqual(q.read_single({}, "archive.json"), {"ok": True})
                else:
                    with self.assertRaisesRegex(ValueError, "qualification ZIP scope"):
                        q.read_single({}, "archive.json")

    def test_final_join_rejects_missing_or_mismatched_evidence(self):
        # This joiner predates the additive production scope. Keep its exact
        # package, recipes and registries together instead of mixing epochs.
        root = self.enterContext(checkout())
        self.enterContext(patch.object(q, "ROOT", root))
        registry = bundle.parse((q.ROOT / "verification/module_contracts.json").read_bytes())
        negative = bundle.parse((q.ROOT / "verification/counterexamples.json").read_bytes())
        inventory = bundle.parse((q.ROOT / "verification/api_inventory.json").read_bytes())["items"]
        spec = bundle.parse((q.ROOT / "verification/compiler_api_contract.json").read_bytes())
        reg = SimpleNamespace(contracts={c["id"]: c for c in registry["contracts"]})
        plan = replay.expected_plan(reg.contracts.values(), negative["controls"])
        cases, controls, _ = plan
        tests = [list(t) for t in sorted(set(cases.values()) | set(controls.values()))]
        probe_tests = [list(t) for t in sorted({tuple(t) for t in tests} |
            {("tests/api_probe.rs", name) for name in ("exported_signatures", "exported_traits",
             "exported_fields_and_variants", "non_static_borrows")})]
        rows = {name: {"artifact_id": i + 1, "sha256": "a" * 64} for i, name in enumerate(sorted(self.names))}
        lanes = [{"lane": lane, "reference_ids": sorted(cases),
                  "control_ids": sorted(controls) if lane in replay.RUST_LANES else [],
                  "executed_tests": tests if lane in replay.RUST_LANES else []} for lane in replay.LANES]
        result = {"source": self.ctx["source"], "graph_sha256": self.ctx["graph_sha256"],
                  "run_id": 12, "run_attempt": 2, "coverage": "STRUCTURALLY_RECONCILED",
                  "reference_case_count": len(cases), "negative_control_count": len(controls),
                  "authentication": "NOT_AUTHENTICATED", "release_state": "BLOCKED",
                  "publication_authorized": False, "lanes": lanes}
        details = {"archive": {"python_modes": ["normal", "optimized"],
                   "negative_controls": ["digest", "missing", "attempt", "corrupt-bytes"],
                   "review": {"reconciliation": result, "archive_digests": rows, "benchmark_batches": 30,
                   "authentication": "NOT_AUTHENTICATED", "release_state": "BLOCKED", "publication_authorized": False}},
                   "compiler-api": {"entries": [{"kind": k, "symbol": s} for k, s in sorted(
                     (x["kind"], x["symbol"]) for x in inventory)], "function_shapes": spec["functions"],
                     "field_types": spec["fields"], "constant_types": spec["constants"],
                     "variant_shapes": spec["variants"], "format_version": spec["rustdoc_format_version"], "nightly": spec["nightly"]}}
        package_paths = sorted(documentation.package_paths(q.ROOT, documentation.inventory(q.ROOT)))
        recipe_records = documentation.recipe_records(q.ROOT)
        compiler = details["compiler-api"]
        compiler.update({key: spec[key] for key in ("nightly", "compiler_commit", "compiler_release", "compiler_commit_date")})
        compiler.update(includes_private=False, rustdoc_sha256="b" * 64)
        for binary, key in (("rustc", "toolchain"), ("rustdoc", "rustdoc_toolchain")):
            compiler[key] = (f"{binary} {spec['compiler_release']} (fixture)\n"
                             f"binary: {binary}\ncommit-hash: {spec['compiler_commit']}\n"
                             f"commit-date: {spec['compiler_commit_date']}\nhost: x86_64-unknown-linux-gnu\n"
                             f"release: {spec['compiler_release']}\n")
        hosts = {"linux": "x86_64-unknown-linux-gnu", "windows": "x86_64-pc-windows-msvc", "macos": "aarch64-apple-darwin"}
        for host, triple in hosts.items():
            details["consumer-" + host] = {
                "rustc": f"rustc 1.100.1 (fixture)\nhost: {triple}\nrelease: 1.100.1\n",
                "signature_probes": sorted(x["symbol"] for x in inventory if x["kind"] in {"function", "method"}),
                "trait_probes": sorted(x["symbol"] for x in inventory if x["kind"] == "trait"),
                "package_paths": package_paths,
                "package_archive": {"paths": package_paths, "archive_paths": sorted(package_paths + ["Cargo.toml.orig", ".cargo_vcs_info.json"]), "sha256": "a" * 64, "size_bytes": 100},
                "dependency_packages": 2, "privacy_controls": [
                    {"probe": "private-module", "diagnostic": "E0603"}, {"probe": "private-fields", "diagnostic": "E0451"}],
                "profiles": [{"profile": profile, "contract_ids": sorted(reg.contracts), "reference_ids": sorted(cases),
                              "control_ids": sorted(controls), "tests": probe_tests, "recipes": recipe_records} for profile in ("debug", "release")]}
        details["reproduction"] = {"rustc": details["consumer-linux"]["rustc"],
            "reference_modes": ["normal", "optimized"], "graph_sha256": self.ctx["graph_sha256"],
            "checks": ["api", "graph", "source", "package", "library", "doctests", "scope", "legacy"],
            "profiles": [{"profile": profile, "cases": sorted(cases), "controls": sorted(controls),
                          "tests": tests} for profile in ("debug", "release")]}
        final.verify_details(details, self.ctx, reg, plan, rows)
        for mutate in (
            lambda d: d["archive"]["review"]["reconciliation"]["lanes"].pop(),
            lambda d: d["compiler-api"]["entries"].pop(),
            lambda d: d["compiler-api"].update(format_version=41),
            lambda d: d["compiler-api"].update(compiler_commit="0" * 40),
            lambda d: d["compiler-api"].update(compiler_release="1.88.0-nightly"),
            lambda d: d["compiler-api"].update(includes_private=True),
            lambda d: d["compiler-api"].pop("rustdoc_sha256"),
            lambda d: d["compiler-api"].update(rustdoc_toolchain=d["compiler-api"]["rustdoc_toolchain"].replace(spec["compiler_commit"], "0" * 40)),
            lambda d: d["consumer-windows"]["profiles"].pop(),
            lambda d: d["consumer-linux"]["profiles"][0]["contract_ids"].pop(),
            lambda d: d["consumer-macos"].update(privacy_controls=[]),
            lambda d: d["consumer-linux"]["profiles"][0]["recipes"].pop(),
            lambda d: d["consumer-windows"]["package_archive"]["archive_paths"].append("verification/internal.py"),
            lambda d: d["consumer-macos"]["profiles"][1]["recipes"][0].update(stdout_sha256="b" * 64),
            lambda d: d["reproduction"].update(graph_sha256="0" * 64),
        ):
            bad = copy.deepcopy(details)
            mutate(bad)
            with self.assertRaises(ValueError):
                final.verify_details(bad, self.ctx, reg, plan, rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)
