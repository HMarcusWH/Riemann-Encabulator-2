"""Reconcile PR #87 after merge, using GitHub's PR and Git commit APIs for missing run links."""
from pathlib import Path
import json
import subprocess
import sys

sys.path.insert(0, str(Path("verification").resolve()))
import ci_acceptance as ci

BASE = "08d6862a366b4cc8c85a58ada1241a7fe440f9f0"
HEAD = "5c4e03791cad843e6f18b8951cf81fc1973038b3"
TESTED = "a9732a0ce92951db1c8d836806f482acd4b0f4ad"
MERGED = "0d59ed87895fb329713e264f4d50cfa929e2a611"
TREE = "7cd4dc295933332635fdd459163e9eebe3398ff7"


def remote(path):
    raw = subprocess.check_output(["gh", "api", f"repos/{ci.REPO}/{path}"])
    return json.loads(raw)


pr = remote("pulls/87")
ci.require(pr["number"] == 87 and pr["merged"] and pr["merge_commit_sha"] == MERGED
           and pr["head"]["sha"] == HEAD and pr["base"]["sha"] == BASE
           and pr["base"]["ref"] == "main" and pr["head"]["ref"] == "codex/alpha14-mcp012"
           and all(pr[r]["repo"]["full_name"] == ci.REPO for r in ("base", "head")),
           "wrong merged PR or revision")
for sha in (TESTED, MERGED):
    obj = remote("git/commits/" + sha)
    ci.require(obj["sha"] == sha and obj["tree"]["sha"] == TREE
               and [p["sha"] for p in obj["parents"]] == [BASE, HEAD], "merge identities differ")
ci.require(subprocess.check_output(["git","rev-parse","HEAD","HEAD^{tree}"],text=True).splitlines()
           == [MERGED,TREE], "candidate moved")

links = {}


def read(path):
    page = ci.api(path)
    if "workflow_runs" not in page:
        return page
    results = []
    for run in ci.unique(page, "workflow_runs"):
        ci.require(run["head_sha"] == HEAD and run["head_branch"] == pr["head"]["ref"]
                   and run["head_repository"]["full_name"] == ci.REPO and run["event"] == "pull_request",
                   "wrong run source")
        associations = run["pull_requests"]
        if associations:
            ci.require(any(p["number"] == 87 and p["base"]["ref"] == "main" and
                           p["head"]["sha"] == HEAD for p in associations),
                       "conflicting PR association")
            links[run["id"]] = "workflow run"
            results.append(run)
        else:
            # Join the actual merged PR record by repository, branch and exact head.
            links[run["id"]] = "pulls/87 and both merge commits"
            results.append(dict(run, pull_requests=[pr]))
    return dict(page, workflow_runs=results)


record = ci.collect("pull_request", TESTED, HEAD, read=read)
record["merged_pr"] = dict(number=87, merged=MERGED, parents=[BASE,HEAD], tree=TREE, associations=links)
with Path(sys.argv[1]).open("x", encoding="utf-8") as out:
    json.dump(record, out, sort_keys=True, indent=2)
print("Reconciled", len(record["workflows"]), "PR workflows", links)
