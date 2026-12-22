"""Record and reconcile exact finite-mathematics replay logs.

Host-only tooling. Local files, even complete and internally consistent ones,
are not authenticated receipts. This module never authorizes a release.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
TRANSITION = "verification/epochs/p16a2-transition.json"
RUST_LANES = tuple(f"{os_name}-{profile}" for os_name in ("linux", "windows", "macos")
                   for profile in ("debug", "release"))
EXCLUSIONS = (
    "analytic_number_theory_and_infinite_limit_claims",
    "source_specific_operators_and_application_adapters",
    "automatic_solvers_and_factor_generation",
    "interval_matrix_certificates_and_persisted_verdicts",
    "general_constrained_optimization_and_analytic_approximation",
    "arbitrary_precision_complex_and_float_arithmetic",
    "optional_integer_charges_and_dag_or_adaptive_tree_extensions",
    "operational_signal_processing_and_hardware_certification",
)
PY_LANES = ("reference-normal", "reference-optimized")
LANES = RUST_LANES + PY_LANES
JOBS = {"linux": "test (ubuntu-latest)", "windows": "test (windows-latest)",
        "macos": "test (macos-latest)"}
MARKER = re.compile(r"(RUST_REFERENCE_CASE|REFERENCE_CASE) (REF-[A-Z0-9-]+): PASS")
TEST = re.compile(r"test ([A-Za-z0-9_:]+) \.\.\.(?: (.*))?")
SUMMARY = re.compile(r"test result: ok\. (\d+) passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in [0-9.]+s")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact_keys(obj, keys, label):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), label + " schema")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def blob_sha(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def expected_plan(contracts, controls, *, target_pattern=r"tests/[a-z_]+\.rs"):
    cases = {}
    targets = {}
    control_map = {}
    for c in contracts:
        require(c["state"] == "implemented" and c["release_scope"], "unselected contract")
        for row in c["reference_cases"]:
            rid = row["id"]
            require(row["state"] == "implemented" and rid not in cases, "duplicate or unimplemented case")
            path, name = row["rust_test_path"], row["rust_test_name"]
            require(re.fullmatch(target_pattern, path) and re.fullmatch(r"[a-z_][a-z_0-9]*", name), "unsupported test locator")
            cases[rid] = (path, name)
            targets.setdefault(path, {}).setdefault(name, set()).add(rid)
    for row in controls:
        path, name = row["test_path"], row["test_name"]
        require(row["state"] == "implemented" and row["id"] not in control_map, "duplicate or unimplemented control")
        require(re.fullmatch(target_pattern, path) and re.fullmatch(r"[a-z_][a-z_0-9]*", name), "unsupported control locator")
        control_map[row["id"]] = (path, name)
        targets.setdefault(path, {}).setdefault(name, set())
    require(cases and control_map, "empty execution plan")
    return cases, control_map, targets


def parse_reference(stdout, expected):
    seen = Counter()
    for raw in stdout.splitlines():
        line = raw.strip()
        if "REFERENCE_CASE" in line:
            m = MARKER.fullmatch(line)
            require(m is not None and m[1] == "REFERENCE_CASE", "malformed reference marker")
            seen[m[2]] += 1
    require(seen == Counter({rid: 1 for rid in expected}), "missing, duplicate or unexpected reference marker")
    return set(seen)


def parse_rust(stdout, mapped_tests):
    """Only sequential, isolated test-target stdout is accepted.

    A case marker must occur inside its owning test, and that test must end ok.
    The libtest totals must agree, with no failures, ignores or filters.
    """
    started = None
    totals = None
    active = None
    seen = {}
    records = {}
    for raw in stdout.splitlines():
        line = raw.strip()
        if not line:
            continue
        count = re.fullmatch(r"running (\d+) tests?", line)
        if count:
            require(started is None and not seen and active is None, "duplicate target header")
            started = int(count[1])
            continue
        require(started is not None and totals is None, "output outside target run")
        match = TEST.fullmatch(line)
        if match:
            require(active is None and match[1] not in seen, "duplicate or interleaved test")
            active = match[1]
            records[active] = Counter()
            line = (match[2] or "").strip()
            if not line:
                continue
        if line == "ok":
            require(active is not None, "orphan test result")
            seen[active] = records[active]
            active = None
        elif "REFERENCE_CASE" in line:
            marker = MARKER.fullmatch(line)
            require(active is not None and marker is not None and marker[1] == "RUST_REFERENCE_CASE", "unbound or malformed Rust case")
            records[active][marker[2]] += 1
        elif line.startswith("test result:"):
            match = SUMMARY.fullmatch(line)
            require(match is not None and active is None, "unsuccessful target result")
            totals = int(match[1])
        else:
            # Existing tests emit only case markers and libtest's own lines.
            # Reject unfamiliar output instead of guessing a test association.
            raise ValueError("unrecognized test output: " + line[:100])
    require(started is not None and totals == started == len(seen) and active is None, "incomplete target run")
    require(set(mapped_tests) <= set(seen), "missing mapped test")
    for name, markers in seen.items():
        require(markers == Counter({rid: 1 for rid in mapped_tests.get(name, set())}), "case coverage/ownership mismatch: " + name)
    return set(seen)


def lane_job(lane):
    require(lane in LANES, "unknown lane")
    return "reference-and-portability" if lane in PY_LANES else JOBS[lane.split("-")[0]]


def commands_for(lane, plan):
    _, _, targets = plan
    if lane in PY_LANES:
        return [("reference", ["python3", "-B"] + (["-O"] if lane.endswith("optimized") else []) + ["verification/reference.py"])]
    flags = ["--release"] if lane.endswith("release") else []
    return [(path, ["cargo", "test", "--offline", "--locked", *flags, "--test", Path(path).stem,
                    "--", "--nocapture", "--test-threads=1"]) for path in sorted(targets)]


def validate_toolchain(toolchain, lane):
    require(isinstance(toolchain, str), "missing toolchain")
    if lane in PY_LANES:
        version = re.fullmatch(r"Python 3\.(\d+)\.\d+\s*", toolchain)
        require(version is not None and int(version[1]) >= 12, "wrong Python toolchain")
        return
    require(toolchain.startswith("rustc 1.100.1 "), "wrong Rust toolchain")
    hosts = re.findall(r"^host: (\S+)$", toolchain, flags=re.MULTILINE)
    releases = re.findall(r"^release: (\S+)$", toolchain, flags=re.MULTILINE)
    allowed = {
        "linux": {"x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu"},
        "windows": {"x86_64-pc-windows-msvc", "aarch64-pc-windows-msvc"},
        "macos": {"x86_64-apple-darwin", "aarch64-apple-darwin"},
    }
    require(len(hosts) == 1 and hosts[0] in allowed[lane.split("-")[0]], "wrong or ambiguous Rust host")
    require(releases == ["1.100.1"], "wrong or ambiguous Rust release")


def validate_capture(record, lane, identity, run_id, attempt, plan):
    exact_keys(record, "schema_version source graph_sha256 run_id run_attempt lane job_name toolchain commands", "capture")
    source, graph = identity
    require(type(record["schema_version"]) is int and record["schema_version"] == 1, "capture version")
    require(record["source"] == source and record["graph_sha256"] == graph, "stale capture identity")
    require(type(record["run_id"]) is int and record["run_id"] == run_id and type(record["run_attempt"]) is int and record["run_attempt"] == attempt, "cross-run or cross-attempt capture")
    require(record["lane"] == lane and record["job_name"] == lane_job(lane), "wrong capture lane")
    validate_toolchain(record["toolchain"], lane)
    cases, controls, targets = plan
    expected = commands_for(lane, plan)
    require(isinstance(record["commands"], list) and len(record["commands"]) == len(expected), "incomplete command inventory")
    tests = set()
    for row, (target, argv) in zip(record["commands"], expected):
        exact_keys(row, "target argv exit_code stdout stderr stdout_sha256 stderr_sha256", "command")
        require(row["target"] == target and row["argv"] == argv, "command scope mismatch")
        require(type(row["exit_code"]) is int and row["exit_code"] == 0, "failed replay command")
        for key in ("stdout", "stderr"):
            require(isinstance(row[key], str) and sha256(row[key].encode()) == row[key + "_sha256"], "log digest mismatch")
        if lane in PY_LANES:
            parse_reference(row["stdout"], cases)
        else:
            tests.update((target, name) for name in parse_rust(row["stdout"], targets[target]))
    return {"lane": lane, "reference_ids": sorted(cases),
            "control_ids": sorted(rid for rid, key in controls.items() if key in tests),
            "executed_tests": [list(x) for x in sorted(tests)]}


def reconcile(records, identity, run_id, attempt, plan, outcomes):
    source, graph = identity
    require(set(records) == set(LANES), "missing or extra execution lane")
    require(outcomes["source"] == source and outcomes["graph_sha256_expected"] == graph == outcomes["graph_sha256_reconstructed"], "stale outcome inventory")
    require(type(outcomes["run_id"]) is int and outcomes["run_id"] == run_id and type(outcomes["run_attempt"]) is int and outcomes["run_attempt"] == attempt, "outcome run/attempt mismatch")
    require(outcomes["problems"] == [] and outcomes["prerequisite_results"] == {"test": "success", "reference-and-portability": "success", "traceability": "success"}, "unsuccessful prerequisite results")
    jobs = outcomes["jobs"]
    names = {j["name"] for j in jobs}
    require(names == {*JOBS.values(), "reference-and-portability", "traceability"} and len(jobs) == len(names), "outcome job inventory mismatch")
    require(len({j["id"] for j in jobs}) == len(jobs) and all(type(j["id"]) is int and j["id"] > 0 for j in jobs), "duplicate or invalid job id")
    require(all(j["status"] == "completed" and j["conclusion"] == "success" and j["run_id"] == run_id and j["run_attempt"] == attempt for j in jobs), "unsuccessful or mismatched job")
    heads = {source["checked_commit"]}
    if outcomes.get("pr_head"):
        heads.add(outcomes["pr_head"])
    require(all(j["head_sha"] in heads for j in jobs), "wrong job head")
    rows = [validate_capture(records[lane], lane, identity, run_id, attempt, plan) for lane in LANES]
    require(all(len(row["control_ids"]) == len(plan[1]) for row in rows if row["lane"] in RUST_LANES), "incomplete control reconciliation")
    return {"schema_version": 1, "source": source, "graph_sha256": graph, "run_id": run_id,
            "run_attempt": attempt, "lanes": rows, "job_context": jobs,
            "reference_case_count": len(plan[0]), "negative_control_count": len(plan[1]),
            "coverage": "STRUCTURALLY_RECONCILED", "authentication": "NOT_AUTHENTICATED",
            "release_state": "BLOCKED", "publication_authorized": False,
            "authority": "Local replay records and outcome metadata are internally consistent only. Authenticate the actual artifacts, complete independent review and authorize release separately."}


def load_context():
    import check_graph as g
    import check_api
    import generate_scope
    co = g.Checkout(ROOT)
    require(not co.source["dirty"], "dirty checkout")
    require(generate_scope.validate(ROOT) == co.source["scope_sha256"], "wrong successor scope digest")
    reg = g.Registry(co)
    check_api.validate(*check_api.load(ROOT))
    scope = g.parse(co.regular("verification/release_scope.json", "release scope").read_bytes(), "release scope")
    validate_scope(scope, reg, co)
    return co, reg, (co.source, g.digest(g.canonical(reg.graph))), expected_plan(reg.contracts.values(), reg.controls.values())


def transitioned_frozen_files(frozen, co):
    import check_graph as g

    raw = co.regular(TRANSITION, "qualification infrastructure delta").read_bytes()
    delta = g.parse(raw, TRANSITION)
    exact_keys(delta, "schema_version scope_epoch status changed_paths", "qualification infrastructure delta")
    require(raw == g.canonical(delta), "noncanonical qualification infrastructure delta")
    require(type(delta["schema_version"]) is int and delta["schema_version"] == 1
            and delta["scope_epoch"] == g.SCOPE_EPOCH and delta["status"] == "PROPOSED",
            "wrong qualification infrastructure delta identity")
    exact_keys(delta["changed_paths"], "verification/check_graph.py", "qualification infrastructure paths")
    path = "verification/check_graph.py"
    change = delta["changed_paths"][path]
    exact_keys(change, "old_blob new_blob", "qualification infrastructure change")
    require(change["old_blob"] == frozen[path] and change["new_blob"] != frozen[path]
            and re.fullmatch(r"[0-9a-f]{40}", change["new_blob"]) is not None,
            "wrong qualification infrastructure path identity")
    return {**frozen, path: change["new_blob"]}


def validate_scope(scope, reg, co):
    exact_keys(scope, "schema_version candidate_version basis_commit basis_tree frozen_files selected_contracts source_pins excluded_operations review_status", "release scope")
    require(type(scope["schema_version"]) is int and scope["schema_version"] == 1, "scope version")
    require(scope["candidate_version"] == "1.0.0-rc.1", "wrong candidate")
    require(all(re.fullmatch(r"[0-9a-f]{40}", scope[key]) for key in ("basis_commit", "basis_tree")), "basis identity")
    require(scope["review_status"] == "INDEPENDENT_REVIEW_PENDING", "release scope cannot authorize release")
    manifest = tomllib.loads(co.regular("Cargo.toml", "candidate").read_text(encoding="utf-8"))["package"]
    require(manifest["version"] == scope["candidate_version"] and manifest["publish"] is False, "candidate publication policy")
    require(scope["selected_contracts"] == sorted(reg.contracts) and all(c["state"] == "implemented" and c["release_scope"] for c in reg.contracts.values()), "changed release scope")
    require(scope["source_pins"] == {k: {"path": s["path"], "blob_sha1": s["blob_sha1"]} for k, s in reg.sources.items()}, "source pin inventory changed")
    frozen = scope["frozen_files"]
    mandatory = {p for p in co.tracked if p.startswith(("src/", "examples/", "verification/soundness/")) or p.startswith("tests/")}
    mandatory.update({"docs/BUILD_PLAN.md", "verification/module_contracts.json", "verification/theorem_map.json", "verification/counterexamples.json", "verification/api_inventory.json", "verification/check_graph.py", "verification/receipt_schema.json", "LICENSE", "NOTICE"})
    require(set(frozen) == mandatory, "frozen file inventory mismatch")
    for path, blob in transitioned_frozen_files(frozen, co).items():
        require(blob_sha(co.regular(path, "frozen scope").read_bytes()) == blob, "frozen bytes changed: " + path)
    require(scope["excluded_operations"] == list(EXCLUSIONS), "changed exclusion inventory")


def atomic_write(path, data):
    require(not path.is_symlink() and not path.exists(), "output already exists or unsafe; use a fresh attempt directory")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        require(not path.exists() and not path.is_symlink(), "output already exists")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def capture(lane):
    import check_graph as g
    co, _, identity, plan = load_context()
    env = os.environ
    run_id, attempt = int(env["GITHUB_RUN_ID"]), int(env["GITHUB_RUN_ATTEMPT"])
    require(run_id > 0 and attempt > 0 and env["GITHUB_REPOSITORY"] == identity[0]["repo"] and env["GITHUB_SHA"] == identity[0]["checked_commit"], "wrong CI identity")
    os_name = env["RUNNER_OS"].lower()
    require(lane in PY_LANES and env["GITHUB_JOB"] == "reference-and-portability" and os_name == "linux" or lane in RUST_LANES and env["GITHUB_JOB"] == "test" and lane.startswith(os_name + "-"), "wrong CI lane")
    commands = []
    toolchain = subprocess.run(["python3", "--version"] if lane in PY_LANES else ["rustc", "-vV"], cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8").stdout
    for target, argv in commands_for(lane, plan):
        p = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False,
                           env={**env, "CARGO_TERM_COLOR": "never", "RUST_TEST_NOCAPTURE": "1"})
        print(p.stdout, end="")
        print(p.stderr, end="", file=sys.stderr)
        commands.append({"target": target, "argv": argv, "exit_code": p.returncode, "stdout": p.stdout, "stderr": p.stderr,
                         "stdout_sha256": sha256(p.stdout.encode()), "stderr_sha256": sha256(p.stderr.encode())})
        require(p.returncode == 0, "replay failed: " + target)
    record = {"schema_version": 1, "source": identity[0], "graph_sha256": identity[1], "run_id": run_id,
              "run_attempt": attempt, "lane": lane, "job_name": lane_job(lane), "toolchain": toolchain, "commands": commands}
    summary = validate_capture(record, lane, identity, run_id, attempt, plan)
    require(co.identity() == co.source, "checkout changed during capture")
    directory = co.output_dir(f"target/release-evidence/{run_id}-{attempt}", "target/release-evidence")
    atomic_write(directory / (lane + ".json"), g.canonical(record))
    print(f"EXECUTION_REPLAY_OK: {lane}; {len(summary['reference_ids'])} cases; {len(summary['control_ids'])} controls; unauthenticated")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("scope")
    cap = sub.add_parser("capture")
    cap.add_argument("--lane", choices=LANES, required=True)
    rec = sub.add_parser("reconcile")
    rec.add_argument("--directory", type=Path, required=True)
    rec.add_argument("--run-id", type=int, required=True)
    rec.add_argument("--attempt", type=int, required=True)
    args = parser.parse_args()
    if args.command == "scope":
        _, reg, _, plan = load_context()
        print(f"RELEASE_SCOPE_OK: {len(reg.contracts)} contracts; {len(plan[0])} cases; {len(plan[1])} controls; independent review pending")
    elif args.command == "capture":
        capture(args.lane)
    else:
        import check_graph as g
        require(args.run_id > 0 and args.attempt > 0, "invalid run identity")
        co, _, identity, plan = load_context()
        directory = args.directory
        require(directory.is_dir() and not directory.is_symlink(), "invalid input directory")
        expected = {lane + ".json" for lane in LANES} | {"run-outcomes.json"}
        require({p.name for p in directory.iterdir()} == expected, "missing or unexpected replay file")
        def read(name):
            p = directory / name
            require(p.is_file() and not p.is_symlink(), "unsafe replay file")
            return g.parse(p.read_bytes(), name)
        records = {lane: read(lane + ".json") for lane in LANES}
        result = reconcile(records, identity, args.run_id, args.attempt, plan, read("run-outcomes.json"))
        require(co.identity() == co.source, "checkout changed during reconciliation")
        print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
