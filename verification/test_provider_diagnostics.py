"""Regression controls for interrupted workflow and absent evidence diagnostics."""
import copy
import unittest
from unittest.mock import patch

import check_graph as g
import qualification_support as q
import report_run as reporter
import review_bundle as bundle


class ProviderDiagnostics(unittest.TestCase):
    def setUp(self):
        self.ctx = {"source": {"repo": g.EVIDENCE_REPO, "checked_commit": "a" * 40},
                    "head_sha": "b" * 40, "run_id": 123, "run_attempt": 1,
                    "workflow": {"path": q.WORKFLOW_PATH, "event": "pull_request",
                                 "repository_id": 12, "head_repository_id": 13}}
        self.run_url = f"https://api.github.com/repos/{g.EVIDENCE_REPO}/actions/runs/123"
        self.run = {"id": 123, "run_attempt": 1, "head_sha": self.ctx["head_sha"],
                    "repository": {"id": 12, "full_name": g.EVIDENCE_REPO},
                    "head_repository": {"id": 13}, "event": "pull_request", "path": q.WORKFLOW_PATH}
        self.expected_jobs = q.PRIMARY | {q.REPORT_JOB} | set(q.DOWNSTREAM)
        names = sorted(self.expected_jobs | {q.FINAL_JOB})
        self.jobs = {"total_count": len(names), "jobs": [
            {"name": name, "id": index + 1, "status": "in_progress" if name == q.FINAL_JOB else "completed",
             "conclusion": None if name == q.FINAL_JOB else "success",
             "run_id": 123, "run_attempt": 1, "head_sha": self.ctx["head_sha"], "run_url": self.run_url,
             "html_url": f"https://github.com/{g.EVIDENCE_REPO}/actions/runs/123/job/{index + 1}"}
            for index, name in enumerate(names)]}
        self.needs = {name: {"result": "success"} for name in reporter.PRIMARY_NEEDS}
        self.primary = bundle.expected_members(123, 1)
        self.expected_artifacts = set(self.primary) | set(q.artifact_names(self.ctx))
        self.artifacts = {"total_count": len(self.expected_artifacts), "artifacts": [
            {"name": name, "id": index + 1, "expired": False, "digest": "sha256:" + "c" * 64,
             "workflow_run": {"id": 123, "head_sha": self.ctx["head_sha"],
                              "repository_id": 12, "head_repository_id": 13}}
            for index, name in enumerate(sorted(self.expected_artifacts))]}

    def job(self, raw, name):
        return next(j for j in raw["jobs"] if j["name"] == name)

    def interrupted(self):
        # Actual observed shape of the failed PR #13 attempt: one cancelled
        # primary host and a single skipped placeholder for the consumer matrix.
        raw = copy.deepcopy(self.jobs)
        self.job(raw, "test (macos-latest)").update(conclusion="cancelled")
        raw["jobs"] = [j for j in raw["jobs"] if j["name"] not in q.CONSUMERS]
        raw["jobs"].append({"name": "consumer", "id": 100, "status": "completed", "conclusion": "skipped",
                            "run_id": 123, "run_attempt": 1, "head_sha": self.ctx["head_sha"],
                            "run_url": self.run_url})
        for name in ("Archive reconciliation", "Compiler API audit", "Clean reproduction"):
            self.job(raw, name).update(conclusion="skipped")
        raw["total_count"] = len(raw["jobs"])
        return raw

    def missing_macos(self):
        raw = copy.deepcopy(self.artifacts)
        raw["artifacts"] = [a for a in raw["artifacts"] if a["name"] != "rekg-replay-macOS-123-1"]
        raw["total_count"] = len(raw["artifacts"])
        return raw

    def pending_primary(self):
        raw = copy.deepcopy(self.jobs)
        self.job(raw, "reference-and-portability").update(status="in_progress", conclusion=None)
        self.job(raw, "test (windows-latest)").update(status="queued", conclusion=None)
        return raw

    def test_primary_report_retries_stale_pending_provider_status(self):
        ready = {**self.jobs, "jobs": list(reversed(self.jobs["jobs"]))}
        snapshots = [q.canonical(self.pending_primary()), q.canonical(ready)]
        with patch.object(q, "api_request", side_effect=snapshots) as read, patch.object(reporter, "sleep") as pause:
            jobs, problems = reporter.primary_jobs(self.ctx, self.needs)
        self.assertEqual(problems, [])
        self.assertEqual({job["name"] for job in jobs}, q.PRIMARY)
        self.assertEqual([call.args for call in read.call_args_list],
                         [("/actions/runs/123/attempts/1/jobs?per_page=100",)] * 2)
        pause.assert_called_once_with(reporter.STATUS_RETRY_DELAYS[0])

    def test_primary_report_timeout_has_no_final_sleep(self):
        pending = q.canonical(self.pending_primary())
        with patch.object(reporter, "STATUS_RETRY_DELAYS", (2, 5)), \
                patch.object(q, "api_request", return_value=pending) as read, patch.object(reporter, "sleep") as pause:
            _, problems = reporter.primary_jobs(self.ctx, self.needs)
        self.assertEqual(problems, ["PRIMARY_JOB_STATUS_TIMEOUT"])
        self.assertEqual(read.call_count, 3)
        self.assertEqual([call.args for call in pause.call_args_list], [(2,), (5,)])

    def test_primary_report_rejects_ineligible_retries(self):
        pending = self.pending_primary()
        failed = copy.deepcopy(pending)
        self.job(failed, "test (windows-latest)").update(status="completed", conclusion="failure")
        incomplete = copy.deepcopy(pending)
        incomplete["jobs"].remove(self.job(incomplete, "traceability"))
        incomplete["total_count"] -= 1
        unsuccessful_needs = {**self.needs, "test": {"result": "failure"}}
        for raw, needs, expected in (
            (pending, unsuccessful_needs, ["PRIMARY_PREREQUISITE_NOT_SUCCESSFUL", "PRIMARY_JOB_NOT_SUCCESSFUL"]),
            (pending, {"test": self.needs["test"]}, ["PRIMARY_PREREQUISITE_NOT_SUCCESSFUL", "PRIMARY_JOB_NOT_SUCCESSFUL"]),
            (failed, self.needs, ["PRIMARY_JOB_NOT_SUCCESSFUL"]),
            (incomplete, self.needs, ["PRIMARY_JOB_INVENTORY_MISMATCH"]),
        ):
            with self.subTest(expected=expected), patch.object(q, "api_request", return_value=q.canonical(raw)) as read, \
                    patch.object(reporter, "sleep") as pause:
                _, problems = reporter.primary_jobs(self.ctx, needs)
            self.assertEqual(problems, expected)
            self.assertEqual(read.call_count, 1)
            pause.assert_not_called()

    def test_primary_report_rejects_job_identity_changes(self):
        for replacement in ({"id": 99}, {"head_sha": self.ctx["source"]["checked_commit"]}):
            changed = copy.deepcopy(self.jobs)
            self.job(changed, "reference-and-portability").update(replacement)
            snapshots = [q.canonical(self.pending_primary()), q.canonical(changed)]
            with self.subTest(replacement=replacement), patch.object(q, "api_request", side_effect=snapshots) as read, \
                    patch.object(reporter, "sleep") as pause:
                _, problems = reporter.primary_jobs(self.ctx, self.needs)
            self.assertEqual(problems, ["PRIMARY_JOB_IDENTITY_CHANGED"])
            self.assertEqual(read.call_count, 2)
            pause.assert_called_once()

    def test_primary_report_rejects_wrong_attempt_before_retry(self):
        pending = self.pending_primary()
        self.job(pending, "reference-and-portability").update(run_attempt=2)
        with patch.object(q, "api_request", return_value=q.canonical(pending)), patch.object(reporter, "sleep") as pause:
            with self.assertRaisesRegex(ValueError, "stale job"):
                reporter.primary_jobs(self.ctx, self.needs)
        pause.assert_not_called()

    def test_exact_complete_inventories(self):
        result = q.validate_provider_jobs(self.ctx, self.expected_jobs, self.jobs)
        self.assertEqual(set(result), self.expected_jobs)
        self.assertEqual(q.validate_metadata(self.ctx, self.expected_artifacts, self.artifacts), self.artifacts)

    def test_cancelled_and_collapsed_consumer(self):
        with self.assertRaises(q.QualificationBlocked) as cm:
            q.validate_provider_jobs(self.ctx, self.expected_jobs, self.interrupted())
        d = cm.exception.details
        self.assertEqual(cm.exception.code, "JOB_QUALIFICATION_BLOCKED")
        self.assertEqual(d["missing"], sorted(q.CONSUMERS))
        self.assertEqual(d["unexpected"], ["consumer"])
        self.assertEqual(d["collapsed_matrices"], {"consumer": sorted(q.CONSUMERS)})
        rows = {r["name"]: r for r in d["non_success_jobs"]}
        self.assertEqual(rows["test (macos-latest)"]["classification"], "EXECUTION_INTERRUPTED_CAUSE_UNDETERMINED")
        self.assertEqual(rows["test (macos-latest)"]["failed_steps"], [])
        self.assertEqual(rows["consumer"]["classification"], "NOT_EXECUTED")
        self.assertNotIn(q.FINAL_JOB, rows)

    def test_collapsed_primary_never_qualifies(self):
        for conclusion in ("skipped", "abandoned", "success"):
            raw = copy.deepcopy(self.jobs)
            raw["jobs"] = [j for j in raw["jobs"] if j["name"] not in q.COLLAPSED_MATRICES["test"]]
            raw["jobs"].append({"name": "test", "id": 100, "status": "completed",
                                "conclusion": conclusion, "run_id": 123, "run_attempt": 1,
                                "head_sha": self.ctx["head_sha"], "run_url": self.run_url})
            raw["total_count"] = len(raw["jobs"])
            with self.subTest(conclusion=conclusion), self.assertRaises(q.QualificationBlocked) as cm:
                q.validate_provider_jobs(self.ctx, self.expected_jobs, raw)
            self.assertEqual(cm.exception.details["collapsed_matrices"], {"test": q.COLLAPSED_MATRICES["test"]})

    def test_failure_is_not_an_assumed_runner_or_math_fault(self):
        raw = copy.deepcopy(self.jobs)
        job = self.job(raw, "test (ubuntu-latest)")
        job.update(conclusion="failure", steps=[{"name": "Install pinned toolchain", "conclusion": "failure"}])
        with self.assertRaises(q.QualificationBlocked) as cm:
            q.validate_provider_jobs(self.ctx, self.expected_jobs, raw)
        row = cm.exception.details["non_success_jobs"][0]
        self.assertEqual(row["classification"], "JOB_FAILED_CAUSE_UNDETERMINED")
        self.assertEqual(row["failed_steps"], ["Install pinned toolchain"])
        for conclusion in ("abandoned", "timed_out", "startup_failure"):
            job["conclusion"] = conclusion
            self.assertEqual(q.job_observation(job)["classification"], "EXECUTION_INTERRUPTED_CAUSE_UNDETERMINED")
        job.update(status="queued", conclusion=None)
        self.assertEqual(q.job_observation(job)["classification"], "NOT_COMPLETED")

    def test_missing_platform_archive_names_both_lanes(self):
        with self.assertRaises(q.QualificationBlocked) as cm:
            q.validate_metadata(self.ctx, self.expected_artifacts, self.missing_macos())
        self.assertEqual(cm.exception.code, "ARTIFACT_INVENTORY_BLOCKED")
        self.assertEqual(cm.exception.details["missing_members"],
                         {"rekg-replay-macOS-123-1": ["macos-debug.json", "macos-release.json"]})

    def test_mixed_attempt_and_duplicate_name_rejected(self):
        for mutate in (
            lambda raw: raw["artifacts"][0].update(name=raw["artifacts"][0]["name"][:-1] + "2"),
            lambda raw: raw["artifacts"][0].update(name=raw["artifacts"][1]["name"]),
        ):
            raw = copy.deepcopy(self.artifacts)
            mutate(raw)
            with self.assertRaises(q.QualificationBlocked):
                q.validate_metadata(self.ctx, self.expected_artifacts, raw)
        raw = copy.deepcopy(self.jobs)
        raw["jobs"][0]["run_attempt"] = 2
        with self.assertRaisesRegex(ValueError, "stale job"):
            q.validate_provider_jobs(self.ctx, self.expected_jobs, raw)

    def test_final_reports_both_blockers_without_download(self):
        raw_jobs, raw_artifacts = self.interrupted(), self.missing_macos()
        def api(path, archive=False):
            self.assertFalse(archive)
            if "/jobs?" in path:
                return q.canonical(raw_jobs)
            if "/artifacts?" in path:
                return q.canonical(raw_artifacts)
            self.assertEqual(path, "/actions/runs/123/attempts/1")
            return q.canonical(self.run)
        with patch.object(q, "api_request", side_effect=api) as mock, self.assertRaises(q.QualificationBlocked) as cm:
            q.final_inputs(self.ctx, self.expected_jobs, self.expected_artifacts)
        self.assertEqual(mock.call_count, 3)
        d = cm.exception.details
        self.assertEqual(cm.exception.code, "FINAL_QUALIFICATION_BLOCKED")
        self.assertEqual([x["code"] for x in d["blockers"]],
                         ["JOB_QUALIFICATION_BLOCKED", "ARTIFACT_INVENTORY_BLOCKED"])
        self.assertEqual(d["release_state"], "BLOCKED")
        self.assertEqual(d["authentication"], "NOT_AUTHENTICATED")
        self.assertIs(d["publication_authorized"], False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
