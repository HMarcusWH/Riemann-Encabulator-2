"""Audit one installed MCP provider report against the same 513 Alpha 12 tests by name."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

BASELINE = Path(__file__).with_name("alpha12-tests.json")
PIN = "f0939d1124ba021ef514518d165a7359849ff1a6680ccdbe49b7367f1076ab1a"
ADDED = frozenset("""
test_algebra.StoredReplies.test_coprime_certification_covers_each_unordered_pair
test_calculus_workflows.Completions.test_complete_by_prefix
test_calculus_workflows.LinkedReview.test_prefix_replay_and_strict_pairs
test_calculus_workflows.LinkedReview.test_registry_rejects_misdirection
test_calculus_workflows.LinkedReview.test_selector_uses_exact_installed_contract
test_installer.InstallTests.test_build_controls_are_opt_in_and_fail_closed
test_installer.InstallTests.test_build_resource_and_interruption
test_installer.InstallTests.test_independent_comparison_rejects_changed_or_missing_programs
test_installer.InstallTests.test_private_workspaces_use_original_locks_and_profiles
test_linear_options.LinearOptions.test_cli
test_linear_options.LinearOptions.test_wire
test_outputs_and_profiles.OutputSchemas.test_both_factorization_modes_and_unchecked_claims
test_protocol.ProtocolTests.test_optional_queue_cancellation_order_overflow_and_drain
test_readings.Readings.test_scoped_graph_from_isolated_worker
test_solver.Solver.test_negotiation_precedes_construction
test_solver_composition.Installed.test_prime_field_transgression
test_transport_framing.Framing.test_legacy_rejects_all_modern_selectors
test_w68_identity.W68.test_profile_and_legacy_default
test_w68_identity.W68.test_selected_support
""".split())
# These new cases exercise native providers available in the Linux and Apple silicon jobs.
WINDOWS = {
    "test_linear_options.LinearOptions.test_cli":"needs encabulator-linear",
    "test_linear_options.LinearOptions.test_wire":"needs encabulator-mcp-native",
    "test_solver.Solver.test_negotiation_precedes_construction":"needs a matching native bridge",
    "test_solver_composition.Installed.test_prime_field_transgression":"requires matching installed producer",
}
PROVIDERS = {
    "macos-15":("macOS","darwin","arm64","3.13"),
    "windows-latest":("Windows","win32","AMD64","3.11"),
    "ubuntu-latest":("Linux","linux","x86_64","3.12"),
}


def require(ok, label):
    if not ok:
        raise ValueError(str(label)[:500])


def compare(report,provider,commit,attempt):
    data = BASELINE.read_bytes()
    require(sha256(data).hexdigest()==PIN,"changed Alpha 12 observations")
    baseline = json.loads(data)
    reference = "macos-latest" if provider == "macos-15" else provider
    expected = baseline["providers"][reference]
    original = baseline["names"]
    require(len(original)==len(set(original))==513 and not set(original)&ADDED,"reference collision")
    require((report["host"],report["platform"],report["machine"],report["python"].rsplit(".",1)[0])
            ==PROVIDERS[provider], "wrong runtime or host architecture")
    require(report["commit"]==commit and re.fullmatch("[0-9a-f]{40}",commit)
            and report["attempt"]==attempt and attempt.isdigit() and int(attempt)>0
            and report["shard"]=="joined" and report["success"] is True,"incomplete or foreign suite")
    rows = report["records"]
    names = set(original)|ADDED
    digest = sha256(("\n".join(sorted(names))+"\n").encode()).hexdigest()
    require(set(rows)==names and report["total"]==len(names)
            and report["discovered"]==report["included"]==digest,("changed tests",names^rows.keys()))
    statuses = Counter(v["status"] for v in rows.values())
    require(dict(statuses)==report["counts"] and set(statuses)<={"complete","partial","skipped"},"counts or errors")
    old_skips = {original[int(i)]:reason for i,reason in expected["skipped"].items()}
    old_partial = {original[int(i)]:{original[int(i)]+" "+part for part in parts}
                   for i,parts in expected["partial"].items()}
    skipped, partial, restored = {}, {}, []
    for name in sorted(rows):
        result = rows[name]
        status = result["status"]
        omissions = result["skipped"]
        require(not result["failures"] and (status=="complete")== (not omissions)
                and all(o["reason"] for o in omissions),("inconsistent evidence",name))
        if status=="complete":
            if name in old_skips or name in old_partial:
                restored.append(name)
        elif status=="skipped":
            require(name in old_skips or (provider=="windows-latest" and name in WINDOWS
                    and omissions[0]["reason"]==WINDOWS[name]),("unexpected skip",name))
            require(len(omissions)==1 and omissions[0]["id"]==name,("missing skip identity",name))
            skipped[name] = omissions[0]["reason"]
        else:
            require(result["subtests"]>0 and name in old_partial
                    and {entry["id"] for entry in omissions}<=old_partial[name],("unexpected subtest skip",name))
            partial[name] = omissions
    return dict(provider=provider,commit=commit,attempt=attempt,prior_provider=reference,prior_job=expected["job"],
                baseline=baseline["commit"],prior_count=len(original),current_count=len(names),
                ids_sha256=digest,counts=report["counts"],restored=restored,
                added={name:rows[name]["status"] for name in sorted(ADDED)},skipped=skipped,partial=partial)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("--provider",choices=PROVIDERS,required=True)
    parser.add_argument("--sha",required=True)
    parser.add_argument("--attempt",required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    result = compare(json.loads(args.report.read_bytes()),args.provider,args.sha,args.attempt)
    with args.out.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(result,file,indent=2,sort_keys=True)
        file.write("\n")
    print(args.provider,result["counts"],len(result["restored"]),"previously skipped tests now complete")


if __name__=="__main__":
    main()
