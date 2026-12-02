"""Controls for provider identities and final production report replay."""

import io
import json
import unittest
from unittest import mock
import zipfile

import production_hosted as hosted


def archive(member, data):
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as output:
        output.writestr(member, data)
    return raw.getvalue()


class HostedControls(unittest.TestCase):
    def setUp(self):
        self.ctx = hosted.run_context(91, 2, 15, "b" * 40)
        self.names = hosted.artifact_names(self.ctx)

    def jobs(self, running=False):
        jobs = []
        for job_id, name in enumerate([*hosted.HOST_JOBS, hosted.FINAL_JOB], start=1):
            active = running and name == hosted.FINAL_JOB
            jobs.append({"name": name, "id": job_id, "run_id": 91, "run_attempt": 2, "head_sha": "b" * 40,
                         "run_url": f"https://api.github.com/repos/{hosted.REPOSITORY}/actions/runs/91",
                         "status": "in_progress" if active else "completed", "conclusion": None if active else "success"})
        return {"total_count": len(jobs), "jobs": jobs}

    def test_exact_job_inventory_and_attempt(self):
        self.assertEqual(len(hosted.successful_jobs(self.ctx, self.jobs(), completed=True)), 4)
        hosted.successful_jobs(self.ctx, self.jobs(running=True), completed=False)
        with self.assertRaisesRegex(ValueError, "did not succeed"):
            hosted.successful_jobs(self.ctx, self.jobs(running=True), completed=True)
        raw = self.jobs()
        raw["jobs"][0]["run_attempt"] = 1
        with self.assertRaisesRegex(ValueError, "stale job"):
            hosted.successful_jobs(self.ctx, raw, completed=True)
        raw["jobs"][0] = raw["jobs"][1]
        with self.assertRaisesRegex(ValueError, "wrong production job inventory"):
            hosted.successful_jobs(self.ctx, raw, completed=True)

    def test_archive_has_one_exact_member(self):
        row = {"name": self.names["linux"], "id": 4, "digest": "sha256:" + "a" * 64}
        with mock.patch.object(hosted.actions, "download", return_value=archive("other.json", b"{}")):
            with self.assertRaisesRegex(ValueError, "unexpected production archive members"):
                hosted.archive_report(row, hosted.HOST_REPORT)
        with mock.patch.object(hosted.actions, "download", return_value=archive(hosted.HOST_REPORT, b"{}")):
            data, identity = hosted.archive_report(row, hosted.HOST_REPORT)
        self.assertEqual(data, b"{}")
        self.assertEqual(identity["report_sha256"], hosted.actions.sha256(data))

    def test_completed_replay_requires_actual_final_report(self):
        def artifact_rows(completed):
            rows = []
            for idx, (host, name) in enumerate(self.names.items(), start=1):
                if host == "final" and not completed:
                    continue
                rows.append({"id": idx, "name": name, "expired": False, "digest": "sha256:" + "a" * 64,
                             "workflow_run": {"id": 91, "head_sha": "b" * 40, "repository_id": 15, "head_repository_id": 15}})
            return {"total_count": len(rows), "artifacts": rows}

        def collect(completed, final_data):
            outcome = {"status": "completed", "conclusion": "success"} if completed else {
                "status": "in_progress", "conclusion": None,
            }
            replies = [self.jobs(running=not completed), artifact_rows(completed)]

            def download(row):
                if row["name"] == self.names["final"]:
                    return archive(hosted.FINAL_REPORT, final_data)
                return archive(hosted.HOST_REPORT, b"{}")

            def reconcile(repo, commit, tree, verifier, approved, reports):
                self.assertEqual(set(reports), {"linux", "macos", "windows"})
                for path, digest in reports.values():
                    self.assertEqual(hosted.actions.sha256(path.read_bytes()), digest)
                return {"release_state": "BLOCKED", "publication_authorized": False}

            with (mock.patch.object(hosted.actions, "verify_provider_run", return_value=outcome),
                  mock.patch.object(hosted.actions, "api_request", side_effect=[json.dumps(reply).encode() for reply in replies]),
                  mock.patch.object(hosted.actions, "download", side_effect=download),
                  mock.patch.object(hosted.review, "reconcile", side_effect=reconcile)):
                return hosted.collect(None, None, None, None, None, self.ctx, completed=completed)

        proposed = collect(False, b"")
        with self.assertRaisesRegex(ValueError, "final report differs"):
            collect(True, b"{}")
        result = collect(True, hosted.actions.canonical(proposed))
        self.assertEqual(result["provider_integrity"], "FINAL_AND_HOST_ARTIFACT_DIGESTS_VERIFIED")
        self.assertEqual(result["release_state"], "BLOCKED")
        self.assertFalse(result["publication_authorized"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
