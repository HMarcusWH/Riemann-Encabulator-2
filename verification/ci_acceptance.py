"""Reconcile a PR, main push or MCP dispatch against the reviewed job and artifact inventory.

Read-only. Requires gh with access to Actions. A pull request has two identities.
The provider indexes the head commit and jobs test the synthetic merge commit.
Use --sha for the latter and --head for the former. Supply --pr to retain or
reconstruct a two-parent PR receipt. A main push uses only --sha.
This is a technical observation. It cannot authorize publication or stand in for
protected production qualification and the staging-bound research dispatch.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import time

REPO = "HMarcusWH/Riemann-Encabulator-2"
INVENTORY = Path(__file__).parent / "measurements/alpha13/ci.json"
SCAN = "Complete lift scan, interrupted scan and relative image windows"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/actions/{path}"]))


def repository(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"]))


def pr_identity(number, head, sha, lookup):
    """Check the PR and actual test object. A merged PR must be a two-parent merge."""
    require(type(number) is int and number > 0, "positive PR number required")
    pr = lookup(f"pulls/{number}")
    base, branch = pr["base"], pr["head"]
    require(pr["number"] == number and base["ref"] == "main" and base["repo"]["full_name"] == REPO
            and branch["sha"] == head and branch["repo"]["full_name"] and branch["ref"],
            "wrong PR repository, base or head")
    require(re.fullmatch(r"[a-f0-9]{40}", base["sha"]), "invalid base identity")
    parents = [base["sha"], head]
    tested = lookup(f"git/commits/{sha}")
    tree = tested["tree"]["sha"]
    require(tested["sha"] == sha and re.fullmatch(r"[a-f0-9]{40}", tree)
            and [p["sha"] for p in tested["parents"]] == parents, "wrong test merge parents or tree")
    merge = pr["merge_commit_sha"]
    if pr["merged"] is True:
        require(pr["state"] == "closed" and pr["merged_at"] and re.fullmatch(r"[a-f0-9]{40}", merge),
                "missing merged PR identity")
        actual = lookup(f"git/commits/{merge}")
        require(actual["sha"] == merge and actual["tree"]["sha"] == tree
                and [p["sha"] for p in actual["parents"]] == parents, "merged PR parents or tree differ")
    else:
        require(pr["state"] == "open" and pr["merged"] is False and pr["merged_at"] is None
                and merge == sha, "PR does not point to this test merge")
    return dict(number=number, repository=branch["repo"]["full_name"], branch=branch["ref"],
                base=base["sha"], head=head, tree=tree, tested=sha, merged=merge if pr["merged"] else None,
                opened_at=pr["created_at"], merged_at=pr["merged_at"])


def check_pr_link(run, head, stem, identity):
    links = run["pull_requests"]
    require(type(links) is list, f"{stem} missing PR metadata")
    if identity:
        require(run["head_branch"] == identity["branch"] and run["head_repository"]["full_name"] == identity["repository"]
                and identity["head"] == head, f"{stem} wrong PR branch or repository")
    if links:
        require(any(pr["base"]["ref"] == "main" and pr["head"]["sha"] == head
                    and (not identity or pr["number"] == identity["number"]) for pr in links),
                f"{stem} wrong PR base or head")
        return "provider"
    # Never infer a PR from a shared SHA alone. Empty post-merge associations
    # require the independently bound PR, both commits and the original run window.
    require(identity and identity["merged"] and run["head_commit"]["id"] == head
            and datetime.fromisoformat(identity["opened_at"]) <= datetime.fromisoformat(run["created_at"])
            <= datetime.fromisoformat(identity["merged_at"]), f"{stem} missing PR association")
    return "verified-merge"


def unique(page, field):
    rows = page[field]
    require(len(rows) == page["total_count"] == len({row["id"] for row in rows}),
            f"incomplete or duplicate {field} response")
    return rows


def reconcile(stem, expected, event, head, sha, run, jobs, artifacts, identity=None):
    rid, attempt = run["id"], run["run_attempt"]
    require(type(rid) is int and rid > 0 and type(attempt) is int and attempt > 0, "missing run identity")
    require(run["repository"]["full_name"] == REPO and run["event"] == event and run["head_sha"] == head
            and run["path"] == f".github/workflows/{stem}.yml", f"{stem} run identity")
    require(run["status"] == "completed" and run["conclusion"] == "success", f"{stem} incomplete")
    if event != "pull_request":
        require(sha == head and run["head_branch"] == "main", f"{stem} must use main")
    else:
        association = check_pr_link(run, head, stem, identity)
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
    report = dict(id=rid, attempt=attempt, url=run["html_url"], jobs=observed, artifacts=found)
    if identity:
        report["association"] = association
    return report


def wait_for_validation(head, seconds, read=api):
    """Poll a single workflow listing without fetching every artifact on each poll."""
    expected = json.loads(INVENTORY.read_bytes())
    deadline = time.monotonic() + seconds
    while True:
        runs = unique(read(f"runs?head_sha={head}&event=pull_request&per_page=100"), "workflow_runs")
        pending = []
        for stem in expected:
            run = max((r for r in runs if r["path"] == f".github/workflows/{stem}.yml"),
                      key=lambda r: r["id"], default=None)
            if not run or run["status"] != "completed":
                pending.append(stem)
            else:
                require(run["conclusion"] == "success", f"{stem} ended with {run['conclusion']}")
        if not pending:
            return
        remaining = deadline - time.monotonic()
        require(remaining > 0, f"timed out waiting for {pending}")
        print("Waiting for", ", ".join(pending), flush=True)
        time.sleep(min(45, remaining))


def collect(event, sha, head, read=api, *, pr=None, lookup=repository):
    require(event in ("push", "pull_request", "workflow_dispatch"), "unsupported trigger")
    require(all(re.fullmatch(r"[a-f0-9]{40}", code) for code in (sha, head)), "exact SHA required")
    expected = json.loads(INVENTORY.read_bytes())
    if event == "workflow_dispatch":
        expected = {"mcp": expected["mcp"]}
    else:
        require(len(expected) == 13, "incomplete workflow inventory")
    require(pr is None or event == "pull_request", "PR number on non-PR event")
    identity = pr_identity(pr, head, sha, lookup) if pr is not None else None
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
        reports[stem] = reconcile(stem, policy, event, head, sha, run, jobs, artifacts, identity)
    receipt = dict(format="encabulator/ci-acceptance-v1", event=event, head=head, tested=sha, workflows=reports)
    if identity:
        receipt["pull_request"] = identity
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--event", required=True, choices=["push", "pull_request", "workflow_dispatch"])
    parser.add_argument("--sha", required=True)
    parser.add_argument("--head")
    parser.add_argument("--pr", type=int, help="verify this PR, including after merge")
    parser.add_argument("--wait", type=int, default=0, help="seconds to wait for the PR workflows")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if (args.event == "pull_request") != bool(args.head):
        parser.error("--head required only for a PR")
    if (args.pr is not None or args.wait) and args.event != "pull_request":
        parser.error("--pr and --wait require a PR")
    if args.wait < 0 or (args.wait and not re.fullmatch(r"[0-9a-f]{40}", args.head)):
        parser.error("nonnegative wait and exact head SHA required")
    if args.wait:
        wait_for_validation(args.head, args.wait)
    receipt = collect(args.event, args.sha, args.head or args.sha, pr=args.pr)
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(receipt, out, sort_keys=True, indent=2)
        out.write("\n")
    print("Reconciled", len(receipt["workflows"]), "workflows at", args.sha)
