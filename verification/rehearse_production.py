"""Replay the proposed P24 scope on an exact candidate before independent review."""

import argparse
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import production_qualification as runner
import production_review as review
import production_scope as scope
import qualification_support as evidence


def context(commit, tree, selected, run_id, attempt):
    runner.require(run_id > 0 and attempt > 0, "positive run and attempt required")
    return {"schema_version": 1, "candidate_commit": commit, "candidate_tree": tree,
            "predecessor_commit": selected["base"]["commit"], "proposal_sha256": scope.SHA256(scope.CANONICAL(selected)),
            "run_id": run_id, "run_attempt": attempt, "scope_status": "PROPOSED",
            "release_state": "BLOCKED", "publication_authorized": False}


def collect(repo, commit, tree, selected, ctx, env):
    host = runner.HOSTS.get(sys.platform)
    runner.require(host in review.HOSTS, "unsupported rehearsal platform")
    inherited, observed = runner.observe_candidate(repo, commit, tree, selected, env, host)
    # These three fields are present in every approved production host report.
    # Their encoded size is a lower bound before external approval metadata.
    report_bytes = len(evidence.canonical({"approved_scope": selected, "inherited": inherited, "observed": observed}))
    print(f"Production host evidence occupies at least {report_bytes} bytes on {host}.")
    runner.require(report_bytes <= review.MAX_REPORT, "production report already exceeds the review intake limit")
    return {**ctx, "kind": "production-rehearsal-host", "host": host,
            "inherited": inherited, "observed": observed}


def join(directory, selected, ctx, inputs):
    runner.require(directory.is_dir() and not directory.is_symlink(), "invalid rehearsal directory")
    expected = {host + ".json" for host in review.HOSTS}
    runner.require({path.name for path in directory.iterdir()} == expected,
                   "expected precisely one report for each rehearsal platform")
    packages, digests = set(), {}
    for host in sorted(review.HOSTS):
        path = directory / (host + ".json")
        runner.require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= review.MAX_REPORT,
                       "invalid or oversized rehearsal input")
        raw = path.read_bytes()
        row = scope.canonical_json(raw, path.name)
        identity = {**ctx, "kind": "production-rehearsal-host", "host": host}
        runner.require(set(row) == set(identity) | {"inherited", "observed"}
                       and all(scope.CANONICAL(row[k]) == scope.CANONICAL(v) for k, v in identity.items()),
                       "rehearsal host, scope, revision or attempt differs")
        review.check_inherited(row["inherited"], host)
        packages.add(review.check_report(row, host, *inputs, selected))
        digests[host] = scope.SHA256(raw)
    runner.require(len(packages) == 1, "rehearsal package identity differs between platforms")
    digest, size = packages.pop()
    plan, _, _, recipes = inputs
    return {**ctx, "kind": "production-rehearsal-reconciliation", "host_reports_sha256": digests,
            "package_sha256": digest, "package_size_bytes": size,
            "reference_cases": len(plan[0]), "negative_controls": len(plan[1]), "recipes": len(recipes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["host", "join"])
    parser.add_argument("--candidate-commit", required=True)
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--reports", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        runner.require((args.command == "join") == bool(args.reports), "--reports is required only for join")
        repo, env = runner.ROOT, runner.launch_env()
        output = args.output.absolute()
        runner.require(not output.exists() and not output.is_symlink() and not output.parent.resolve().is_relative_to(repo),
                       "use a new rehearsal output outside the checkout")
        verifier = runner.verifier_identity(args.candidate_commit, env)
        # The inherited replay stays pinned. Scope transitions use the selected
        # immediate predecessor, checked for ancestry and regenerated below.
        selection = scope.canonical_json(scope.Tree(repo, verifier["tree"]).read(scope.SELECTION), scope.SELECTION)
        base = selection.get("base", {}).get("commit")
        tree = runner.candidate_identity(repo, args.candidate_commit, base, env)
        runner.require(tree == verifier["tree"], "rehearsal checkout differs from the candidate")
        selected = scope.proposal(repo, tree, base)
        ctx = context(args.candidate_commit, tree, selected, args.run_id, args.attempt)
        if args.command == "host":
            result = collect(repo, args.candidate_commit, tree, selected, ctx, env)
        else:
            inputs = review.replay_inputs(scope.Tree(repo, tree), selected)
            result = join(args.reports, selected, ctx, inputs)
        raw = scope.CANONICAL(result)
        runner.require(len(raw) <= review.MAX_REPORT, "oversized rehearsal output")
        with output.open("xb") as stream:
            stream.write(raw)
        print("P24_REHEARSAL_OK", result["kind"], args.candidate_commit, len(raw), "bytes")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f"P24_REHEARSAL_FAILED: {exc}\n")


if __name__ == "__main__":
    main()
