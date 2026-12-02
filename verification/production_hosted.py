"""Reconcile completed production qualification jobs and their exact GitHub artifacts."""

import argparse
import io
import os
from pathlib import Path
import sys
import tempfile
import zipfile

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import production_qualification as runner
import production_review as review
import production_scope as scope
import qualification_support as actions
import review_bundle


REPOSITORY = "HMarcusWH/Riemann-Encabulator-2"
WORKFLOW = ".github/workflows/production-qualification.yml"
FINAL_JOB = "Final production technical qualification"
HOST_JOBS = {f"Production qualification ({host})": host for host in sorted(review.HOSTS)}
HOST_REPORT = "production-host.json"
FINAL_REPORT = "production-final.json"


def run_context(run_id, attempt, repository_id, trusted_commit):
    actions.require(all(type(number) is int and number > 0 for number in (run_id, attempt, repository_id)),
                    "invalid run, attempt or repository ID")
    actions.require(runner.SHA1.fullmatch(trusted_commit) is not None, "full trusted commit ID required")
    return {"run_id": run_id, "run_attempt": attempt, "head_sha": trusted_commit,
            "source": {"repo": REPOSITORY, "checked_commit": trusted_commit},
            "workflow": {"repository_id": repository_id, "head_repository_id": repository_id,
                         "path": WORKFLOW, "commit": trusted_commit, "event": "workflow_dispatch"}}


def artifact_names(ctx):
    suffix = f"-{ctx['run_id']}-{ctx['run_attempt']}"
    return {host: f"production-v1-{host}{suffix}" for host in (*sorted(review.HOSTS), "final")}


def successful_jobs(ctx, raw, *, completed):
    rows = raw["jobs"]
    expected = set(HOST_JOBS) | {FINAL_JOB}
    actions.require(type(raw["total_count"]) is int and raw["total_count"] == len(rows)
                    and not any(actions.name_differences([row["name"] for row in rows], expected).values()),
                    "wrong production job inventory")
    actions.require(len({row["id"] for row in rows}) == len(rows), "duplicate production job ID")
    jobs = {}
    for row in rows:
        actions.verify_job_identity(ctx, row)
        name = row["name"]
        if name == FINAL_JOB and not completed:
            actions.require(row["status"] == "in_progress" and row["conclusion"] is None,
                            "final job is not running for the expected attempt")
        else:
            actions.require(row["status"] == "completed" and row["conclusion"] == "success",
                            "production job did not succeed: " + name)
        jobs[name] = {key: row[key] for key in ("id", "status", "conclusion", "run_id", "run_attempt", "head_sha")}
    return jobs


def archive_report(row, member):
    raw = actions.download(row)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        actions.require(len(entries) == 1 and entries[0].filename == member
                        and review_bundle.safe_zip_member(entries[0], review.MAX_REPORT),
                        "unexpected production archive members")
        data = archive.read(entries[0])
    return data, {"name": row["name"], "id": row["id"], "zip_sha256": row["digest"][7:],
                  "report_sha256": actions.sha256(data)}


def collect(repo, commit, tree, verifier, approved, ctx, *, completed):
    run, attempt = ctx["run_id"], ctx["run_attempt"]
    run_path = f"/actions/runs/{run}/attempts/{attempt}"
    attempt_row = actions.verify_provider_run(ctx)
    expected_state = ("completed", "success") if completed else ("in_progress", None)
    actions.require((attempt_row["status"], attempt_row["conclusion"]) == expected_state,
                    "unexpected production workflow state: " + repr(attempt_row["status"]))
    jobs = successful_jobs(ctx, review_bundle.parse(actions.api_request(run_path + "/jobs?per_page=100")),
                           completed=completed)
    names = artifact_names(ctx)
    expected = set(names.values()) if completed else {names[host] for host in review.HOSTS}
    raw = review_bundle.parse(actions.api_request(f"/actions/runs/{run}/artifacts?per_page=100"))
    artifacts = {row["name"]: row for row in actions.validate_metadata(ctx, expected, raw)["artifacts"]}
    reports = {}
    with tempfile.TemporaryDirectory(prefix="encabulator-hosted-reports-") as name:
        directory = Path(name)
        receipts = {}
        for host in sorted(review.HOSTS):
            data, reports[host] = archive_report(artifacts[names[host]], HOST_REPORT)
            filename = directory / (host + ".json")
            filename.write_bytes(data)
            receipts[host] = (filename, reports[host]["report_sha256"])
        technical = review.reconcile(repo, commit, tree, verifier, approved, receipts)
    technical.update(kind="production-hosted-technical-reconciliation", provider_integrity="HOST_ARTIFACT_DIGESTS_VERIFIED",
                     provider_run=ctx, jobs={name: jobs[name] for name in sorted(HOST_JOBS)}, artifacts=reports)
    if completed:
        data, final = archive_report(artifacts[names["final"]], FINAL_REPORT)
        actions.require(data == actions.canonical(technical), "final report differs from independently replayed reports")
        technical.update(provider_integrity="FINAL_AND_HOST_ARTIFACT_DIGESTS_VERIFIED",
                         final_job=jobs[FINAL_JOB], final_artifact=final)
    return technical


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("report", "verify"))
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--candidate-commit", required=True)
    parser.add_argument("--base-commit", required=True)
    parser.add_argument("--trusted-commit", required=True)
    parser.add_argument("--approval-file", required=True, type=Path)
    parser.add_argument("--approval-sha256", required=True)
    parser.add_argument("--run-id", required=True, type=int)
    parser.add_argument("--run-attempt", required=True, type=int)
    parser.add_argument("--repository-id", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        repo, output = args.repo.resolve(), args.output.absolute()
        actions.require(not output.exists() and not output.is_symlink()
                        and not any(output.parent.resolve().is_relative_to(root) for root in (repo, runner.ROOT)),
                        "output must be a new external file")
        ctx = run_context(args.run_id, args.run_attempt, args.repository_id, args.trusted_commit)
        actions.require(os.environ.get("GITHUB_REPOSITORY") == REPOSITORY and os.environ.get("REKG_READ_TOKEN"),
                        "expected successor repository and a read-only Actions token")
        if args.command == "report":
            actions.require(os.environ.get("GITHUB_RUN_ID") == str(args.run_id)
                            and os.environ.get("GITHUB_RUN_ATTEMPT") == str(args.run_attempt)
                            and os.environ.get("GITHUB_REPOSITORY_ID") == str(args.repository_id)
                            and os.environ.get("GITHUB_WORKFLOW_SHA") == args.trusted_commit,
                            "report process must run in the pinned qualification workflow")
        env = runner.launch_env()
        verifier = runner.verifier_identity(args.trusted_commit, env)
        tree = runner.candidate_identity(repo, args.candidate_commit, args.base_commit, env)
        raw = runner.load_approval(args.approval_file, args.approval_sha256, repo)
        approved = scope.validate(repo, tree, args.base_commit, raw, args.approval_sha256)
        technical = collect(repo, args.candidate_commit, tree, verifier, approved, ctx, completed=args.command == "verify")
        with output.open("xb") as stream:
            stream.write(actions.canonical(technical))
        print("PRODUCTION_HOSTED_TECHNICAL_OK: release remains BLOCKED")
    except (ValueError, KeyError, TypeError, OSError, UnicodeError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"PRODUCTION_HOSTED_TECHNICAL_BLOCKED: {exc}\n")


if __name__ == "__main__":
    main()
