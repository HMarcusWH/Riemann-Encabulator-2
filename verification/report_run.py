"""Report current GitHub job outcomes separately from REKG-Lite's graph.

This CI-only reporter reads the exact current run/attempt through GitHub's
read-only Actions API. The graph itself stays offline. The report is not a gate
receipt or an independent admission decision and does not attest its own job.
"""
import json
import os
from pathlib import Path
import sys

import check_graph as g
import qualification_support as qualification


def main():
    co = g.Checkout(Path.cwd())
    env = os.environ
    event = g.parse(Path(env["GITHUB_EVENT_PATH"]).read_bytes(), "workflow event")
    ctx = qualification.run_context(co.source, env, event)
    run_id, attempt = ctx["run_id"], ctx["run_attempt"]
    need_results = json.loads(env["REKG_NEEDS"])
    pr = event.get("pull_request")
    expected = need_results["traceability"]["outputs"].get("graph_sha256", "")
    actual = None
    problems = []
    try:
        reg = g.Registry(co)
        if co.source["dirty"]:
            raise g.Invalid("reporter dirty checkout")
        actual = g.digest(g.canonical(reg.graph))
        if expected != actual:
            problems.append("MISSING_OR_MISMATCHED_GRAPH_DIGEST")
    except (g.Invalid, g.EnvironmentErrorREKG, OSError, ValueError, KeyError, TypeError) as exc:
        problems.append("GRAPH_RECONSTRUCTION_FAILED")
        print(f"Graph reconstruction: {exc}", file=sys.stderr)
    jobs = []
    try:
        qualification.verify_provider_run(ctx)
        path = f"/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100"
        inventory = g.parse(qualification.api_request(path), "provider jobs")
        qualification.require(type(inventory["total_count"]) is int and isinstance(inventory["jobs"], list)
                              and inventory["total_count"] == len(inventory["jobs"]), "incomplete job inventory")
        # Keep the primary evidence bundle independent of downstream jobs.
        # They may already be visible as queued/waiting jobs in the Actions API.
        for job in inventory["jobs"]:
            name = job["name"]
            if name in {qualification.REPORT_JOB, qualification.FINAL_JOB, *qualification.DOWNSTREAM, "consumer"}:
                continue
            if name not in qualification.PRIMARY and name != "test":
                raise ValueError("unexpected job in primary report")
            qualification.verify_job_identity(ctx, job)
            jobs.append({k: job[k] for k in ("id","name","status","conclusion","head_sha","html_url","run_id","run_attempt")})
            observed = qualification.job_observation(job)
            if observed["classification"] != "SUCCESS":
                print("PRIMARY_JOB_BLOCKED:", json.dumps(observed, sort_keys=True))
        qualification.require(len({job["id"] for job in jobs}) == len(jobs), "duplicate primary job id")
        diff = qualification.name_differences([job["name"] for job in jobs], qualification.PRIMARY)
        if any(diff.values()):
            problems.append("PRIMARY_JOB_INVENTORY_MISMATCH")
            print("PRIMARY_JOB_INVENTORY_BLOCKED:", json.dumps({
                **diff, "collapsed_matrices": {"test": qualification.COLLAPSED_MATRICES["test"]}
                if "test" in diff["unexpected"] else {},
            }, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        # Never print authentication headers or exception bodies containing credentials.
        problems.append("JOB_INVENTORY_UNAVAILABLE")
        print(f"Job inventory unavailable: {type(exc).__name__}", file=sys.stderr)
    report = {"schema_version":1, "source":co.source, "run_id":run_id, "run_attempt":attempt,
              "pr_head":pr["head"]["sha"] if pr else None, "pr_base":pr["base"]["sha"] if pr else None,
              "workflow_commit":ctx["workflow"]["commit"], "graph_sha256_expected":expected or None,
              "graph_sha256_reconstructed":actual,
              "prerequisite_results":{k:v["result"] for k,v in sorted(need_results.items())},
              "jobs":sorted(jobs,key=lambda j:j["id"]), "problems":problems,
              "authority":"CI outcome inventory only; not a gate receipt, mathematical proof, or authenticated qualification. Individual case/check scopes require independent reconciliation."}
    d=co.output_dir("target/traceability/evidence-report","target/traceability")
    d.mkdir(parents=True,exist_ok=True)
    out=d/"run-outcomes.json"
    if out.is_symlink():
        raise RuntimeError("unsafe report output")
    qualification.require(co.identity() == co.source, "checkout changed during outcome collection")
    out.write_bytes(g.canonical(report))
    for name, result in report["prerequisite_results"].items():
        if result != "success":
            print("PRIMARY_PREREQUISITE_BLOCKED:", name, result,
                  "(provider status only; inspect actual job/runner logs)")
    print("EVIDENCE_REPORT:", report["prerequisite_results"], problems)
    return 1 if problems else 0


if __name__=="__main__":
    sys.exit(main())
