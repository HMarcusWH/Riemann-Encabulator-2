"""Reconcile a complete Alpha 13 PR or main push against the reviewed job and artifact inventory.

Read-only. Requires gh with access to Actions. A pull request has two identities.
The provider indexes the head commit and jobs test the synthetic merge commit.
Use --sha for the latter and --head for the former. A main push uses only --sha.
This is a technical observation. It cannot authorize publication or stand in for
protected production qualification and the staging-bound research dispatch.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess

REPO = "HMarcusWH/Riemann-Encabulator-2"
INVENTORY = Path(__file__).parent / "measurements/alpha13/ci.json"
SCAN = "Complete lift scan, interrupted scan and relative image windows"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/{path}"]))


def unique(page, field):
    rows = page[field]
    require(len(rows) == page["total_count"] == len({row["id"] for row in rows}),
            f"incomplete or duplicate {field} response")
    return rows


def reconcile(stem, expected, event, head, sha, run, jobs, artifacts):
    rid, attempt = run["id"], run["run_attempt"]
    require(type(rid) is int and rid > 0 and type(attempt) is int and attempt > 0, "missing run identity")
    require(run["repository"]["full_name"] == REPO and run["event"] == event and run["head_sha"] == head
            and run["path"] == f".github/workflows/{stem}.yml", f"{stem} run identity")
    require(run["status"] == "completed" and run["conclusion"] == "success", f"{stem} incomplete")
    if event != "pull_request":
        require(sha == head and run["head_branch"] == "main", f"{stem} must use main")
    else:
        require(any(pr["base"]["ref"] == "main" and pr["head"]["sha"] == head
                    for pr in run["pull_requests"]), f"{stem} wrong PR base or head")
    observed = {}
    for job in unique(jobs, "jobs"):
        name = job["name"]
        required = "skipped" if name == SCAN and event != "workflow_dispatch" else "success"
        require(name not in observed and job["run_id"] == rid and job["run_attempt"] == attempt
                and job["head_sha"] == head and job["status"] == "completed" and job["conclusion"] == required,
                f"{stem} failed, incomplete, duplicate or stale job {name}")
        observed[name] = dict(id=job["id"], conclusion=required)
    require(set(observed) == expected.keys(), f"{stem} job discrepancy {set(observed) ^ expected.keys()}")
    templates = [a for names in expected.values() for a in names]
    required = {a.format(sha=sha, run=rid, attempt=attempt) for a in templates}
    require(len(required) == len(templates) and any(sha in name for name in required), f"{stem} ambiguous inventory")
    found = {}
    for row in unique(artifacts, "artifacts"):
        name = row["name"]
        if name not in required:
            # GitHub keeps older attempts listed under this run.
            continue
        require(name not in found and row["workflow_run"]["id"] == rid
                and row["workflow_run"]["head_sha"] == head
                and datetime.fromisoformat(row["created_at"]) >= datetime.fromisoformat(run["run_started_at"])
                and not row["expired"] and row["size_in_bytes"] > 0
                and re.fullmatch("sha256:[0-9a-f]{64}", row["digest"] or ""),
                f"{stem} invalid, duplicate, or stale artifact {name}")
        found[name] = dict(id=row["id"], digest=row["digest"], bytes=row["size_in_bytes"])
    require(found.keys() == required, f"{stem} missing artifacts {sorted(required - found.keys())}")
    return dict(id=rid, attempt=attempt, url=run["html_url"], jobs=observed, artifacts=found)


def collect(event, sha, head, read=api):
    require(event in ("push", "pull_request", "workflow_dispatch"), "unsupported trigger")
    require(all(re.fullmatch(r"[a-f0-9]{40}", code) for code in (sha, head)), "exact SHA required")
    expected = json.loads(INVENTORY.read_bytes())
    if event == "workflow_dispatch":
        expected = {"mcp": expected["mcp"]}
    else:
        require(len(expected) == 13, "incomplete workflow inventory")
    page = read(f"runs?head_sha={head}&event={event}&per_page=100")
    runs = unique(page, "workflow_runs")
    reports = {}
    for stem, policy in expected.items():
        candidates = [r for r in runs if r["path"] == f".github/workflows/{stem}.yml"]
        require(candidates, f"missing workflow {stem}")
        run = max(candidates, key=lambda row: row["id"])
        prefix = f'runs/{run["id"]}'
        jobs = read(f'{prefix}/attempts/{run["run_attempt"]}/jobs?per_page=100')
        artifacts = read(f"{prefix}/artifacts?per_page=100")
        reports[stem] = reconcile(stem, policy, event, head, sha, run, jobs, artifacts)
    return dict(format="encabulator/ci-acceptance-v1", event=event, head=head, tested=sha, workflows=reports)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", required=True, choices=["push", "pull_request", "workflow_dispatch"])
    parser.add_argument("--sha", required=True)
    parser.add_argument("--head")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if (args.event == "pull_request") != bool(args.head):
        parser.error("--head required only for a PR")
    receipt = collect(args.event, args.sha, args.head or args.sha)
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(receipt, out, sort_keys=True, indent=2)
        out.write("\n")
    print("Reconciled", len(receipt["workflows"]), "workflows at", args.sha)
