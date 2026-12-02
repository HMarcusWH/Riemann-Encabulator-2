"""Join the primary and downstream technical evidence; never authorize release."""
import os
import re

import check_docs as documentation

import qualification_support as q
import check_compiler_api as api
import reconcile_evidence as replay
import review_bundle as bundle


def verify_details(details, ctx, reg, plan, primary_rows):
    cases, controls, targets = plan
    archive = details["archive"]
    review = archive["review"]
    r = review["reconciliation"]
    q.require(archive["python_modes"] == ["normal", "optimized"] and
              archive["negative_controls"] == ["digest", "missing", "attempt", "corrupt-bytes"], "archive modes/controls")
    q.require(review["authentication"] == "NOT_AUTHENTICATED" and review["release_state"] == "BLOCKED"
              and review["publication_authorized"] is False, "archive authority")
    q.require(review["archive_digests"] == primary_rows and review["benchmark_batches"] == 30, "primary artifact reconciliation")
    q.require(r["source"] == ctx["source"] and r["graph_sha256"] == ctx["graph_sha256"]
              and r["run_id"] == ctx["run_id"] and r["run_attempt"] == ctx["run_attempt"]
              and r["coverage"] == "STRUCTURALLY_RECONCILED"
              and r["authentication"] == "NOT_AUTHENTICATED" and r["release_state"] == "BLOCKED"
              and r["publication_authorized"] is False, "archive context")
    q.require(r["reference_case_count"] == len(cases) and r["negative_control_count"] == len(controls),
              "primary reference/control scope")
    q.require([x["lane"] for x in r["lanes"]] == list(replay.LANES), "wrong lane order or inventory")
    for row in r["lanes"]:
        q.require(row["reference_ids"] == sorted(cases) and row["control_ids"] ==
                  (sorted(controls) if row["lane"] in replay.RUST_LANES else []), "primary lane coverage")
    inventory = bundle.parse((q.ROOT / "verification/api_inventory.json").read_bytes())["items"]
    spec = bundle.parse((q.ROOT / "verification/compiler_api_contract.json").read_bytes())
    expected_api = sorted((x["kind"], x["symbol"]) for x in inventory)
    compiler = details["compiler-api"]
    api.validate_evidence_identity(compiler, spec)
    q.require([(x["kind"], x["symbol"]) for x in compiler["entries"]] == expected_api
              and compiler["function_shapes"] == spec["functions"]
              and compiler["field_types"] == spec["fields"] and compiler["constant_types"] == spec["constants"]
              and compiler["variant_shapes"] == spec["variants"] and compiler["format_version"] == spec["rustdoc_format_version"]
              and compiler["nightly"] == spec["nightly"], "compiler API scope")
    signatures = sorted(x["symbol"] for x in inventory if x["kind"] in {"function", "method"})
    traits = sorted(x["symbol"] for x in inventory if x["kind"] == "trait")
    expected_package = documentation.package_paths(q.ROOT, documentation.inventory(q.ROOT))
    expected_recipes = documentation.recipe_records(q.ROOT)
    for host in ("linux", "windows", "macos"):
        c = details["consumer-" + host]
        replay.validate_toolchain(c["rustc"], host + "-debug")
        package = c["package_archive"]
        q.require(c["package_paths"] == package["paths"] == sorted(expected_package)
                  and type(package["size_bytes"]) is int and 0 < package["size_bytes"] <= 16 * 1024 * 1024
                  and re.fullmatch(r"[0-9a-f]{64}", package["sha256"]), "consumer package evidence")
        documentation.check_package_list(package["archive_paths"], expected_package)
        q.require(c["signature_probes"] == signatures and c["trait_probes"] == traits
                  and c["dependency_packages"] == 2
                  and c["privacy_controls"] == [{"probe": "private-module", "diagnostic": "E0603"},
                                                {"probe": "private-fields", "diagnostic": "E0451"}], "consumer API or privacy coverage")
        q.require([x["profile"] for x in c["profiles"]] == ["debug", "release"], "consumer profiles")
        for p in c["profiles"]:
            q.require(p["recipes"] == expected_recipes, "consumer documentation recipe evidence differs")
            q.require(p["contract_ids"] == sorted(reg.contracts)
                      and p["reference_ids"] == sorted(cases) and p["control_ids"] == sorted(controls),
                      "consumer case/contract coverage")
            tests = {tuple(t) for t in p["tests"]}
            q.require(len(tests) == len(p["tests"]) and set(cases.values()) | set(controls.values()) <= tests,
                      "consumer test inventory")
            q.require({("tests/api_probe.rs", name) for name in ("exported_signatures", "exported_traits",
                      "exported_fields_and_variants", "non_static_borrows")} <= tests, "consumer probes absent")
    reproduction = details["reproduction"]
    replay.validate_toolchain(reproduction["rustc"], "linux-debug")
    q.require(reproduction["reference_modes"] == ["normal", "optimized"] and
              reproduction["graph_sha256"] == ctx["graph_sha256"]
              and reproduction["checks"] == ["api", "graph", "source", "package", "library", "doctests", "scope", "legacy"]
              and [x["profile"] for x in reproduction["profiles"]] == ["debug", "release"], "reproduction scope")
    for p in reproduction["profiles"]:
        original = next(row for row in r["lanes"] if row["lane"] == "linux-" + p["profile"])
        q.require(p["cases"] == sorted(cases) and p["controls"] == sorted(controls)
                  and p["tests"] == original["executed_tests"], "reproduction differs from primary Linux replay")


def main():
    co, reg, plan, ctx = q.context()
    expected_jobs = q.PRIMARY | {q.REPORT_JOB} | set(q.DOWNSTREAM)
    primary = bundle.expected_members(ctx["run_id"], ctx["run_attempt"])
    downstream = q.artifact_names(ctx)
    jobs, metadata = q.final_inputs(ctx, expected_jobs, set(primary) | set(downstream))
    by_name = {r["name"]: r for r in metadata["artifacts"]}
    primary_rows = {name: {"artifact_id": by_name[name]["id"], "sha256": by_name[name]["digest"][7:]}
                    for name in primary}
    records = {}
    for job, kind in q.DOWNSTREAM.items():
        name = f"qualification-{kind}-{ctx['run_id']}-{ctx['run_attempt']}"
        obj = q.read_single(by_name[name], downstream[name])
        records[kind] = q.validate_record(obj, ctx, kind)
    verify_details(records, ctx, reg, plan, primary_rows)
    # Bind the derived API rows to the actual compiler JSON carried in the
    # compiler record, not just a separately asserted digest or inventory.
    api.verify_raw_evidence(records["compiler-api"],
                            bundle.parse((q.ROOT / "verification/api_inventory.json").read_bytes()),
                            bundle.parse((q.ROOT / "verification/compiler_api_contract.json").read_bytes()))
    # Verify the original report's job IDs against provider results, not just
    # aggregate status. The final job does not attest its own completion.
    for row in records["archive"]["review"]["reconciliation"]["job_context"]:
        actual = jobs[row["name"]]
        q.require(all(row[key] == actual[key] for key in actual), "primary job context changed")
    q.require(set(q.CHECK_JOBS) <= set(reg.checks) and all(reg.checks[k]["kind"] == "automated"
              for k in q.CHECK_JOBS), "downstream acceptance registry incomplete")
    check_rows = {cid: {"state": "TECHNICAL_CHECK_COMPLETED", "jobs": {name: jobs[name] for name in names}}
                  for cid, names in q.CHECK_JOBS.items()}
    q.save(co, ctx, "final", {"technical_status": "TECHNICALLY_QUALIFIED",
           "preceding_jobs": jobs, "checks": check_rows,
           "artifacts": {name: {"id": row["id"], "digest": row["digest"]} for name, row in sorted(by_name.items())},
           "authority": "CI technical evidence only; final reporter's own completion and independent E0-E6 review must be verified separately."})
    print("FINAL_TECHNICAL_QUALIFICATION_OK: 12 preceding jobs; 13 input ZIPs; release remains BLOCKED")


if __name__ == "__main__":
    main()
