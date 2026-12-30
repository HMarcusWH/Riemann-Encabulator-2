"""COMP00. Run python3 -IB companions/solver/tests/test_composition_baselines.py.

Requires the installed wheel and ENCABULATOR_NATIVE. Uses only local Git objects.
The installed and source reviewers must replay the frozen corpus without native
execution. Historical code runs separately when the commits are available.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import importlib.util
import io
import csv
import json
import os
import runpy
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from typing import get_args
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = HERE / "composition_baselines"
OLD = "44533be79585ba3bffae23d3e767a6ac1b4ba25b"
BASE = "4d2b484016c0b91f51779bf3d3c8978fce12ab06"
PIN = "084b0ba272e661286932f872cd1bb3d87017105fe79a4d969bc408eba038efd9"
COUNTS = {OLD: (37, 27, 68, 7), BASE: (52, 39, 80, 12)}


def read(path):
    return json.loads(path.read_bytes())


def fixture(rev, name):
    return read(DATA / rev[:7] / (name + ".json"))


def frozen():
    bundle = {p.relative_to(DATA).as_posix(): read(p) for p in DATA.glob("**/*.json")}
    wire = json.dumps(bundle, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert sha256(wire.encode()).hexdigest() == PIN, "frozen COMP00 corpus changed"
    for rev, counts in COUNTS.items():
        doc, catalog = fixture(rev, "inventory"), fixture(rev, "native")
        assert doc["revision"] == rev
        methods = doc["solver"]
        by_id = {r["id"]: r for r in methods}
        rows = catalog["adapters"]
        assert (len(by_id), len({r["goal"] for r in methods}), len(rows),
                len(doc["case_rules"])) == counts
        assert len(doc["analytical_graph_rules"]) == 8 and len(doc["direct"]) == 19
        assert catalog["count"] == len({row["adapter"] for row in rows}) == len(rows)
        assert Counter(r["generator"] for r in rows) == {
            "goal_solve": counts[1], "case_propose": 19, "linear_program": 2, None: 20}
        assert sorted(m for r in rows for m in r.get("methods", [])) == sorted(by_id)
        for row in rows:
            for m in row.get("methods", []):
                assert (row["goal"], row["adapter"]) == (by_id[m]["goal"], by_id[m]["adapter"])
            if "ENCABULATOR_NATIVE" in row.get("generator_requires", []):
                assert not row["generator_missing"]
                row["generator_missing"] = ["ENCABULATOR_NATIVE"]
        assert catalog == fixture(rev, "reviewer"), "losing a producer must preserve all replayers"
    old, new = (fixture(r, "inventory") for r in COUNTS)
    assert new["solver"][:37] == old["solver"]
    assert all(r["family"] == "boardman" for r in new["solver"][37:])
    assert old["case_rules"].items() <= new["case_rules"].items()
    assert len(new["adapter_propose"]) == 12
    assert len(set(new["direct"]).union(new["adapter_propose"])) == 23
    entries = lambda rev: {r["adapter"]: r for r in fixture(rev, "native")["adapters"]}
    before, after = entries(OLD), entries(BASE)
    for name, old_entry in before.items():
        newer = deepcopy(after[name])
        if name == "convergence_strong":
            for key in ("methods", "checkers"):
                assert set(old_entry[key]) <= set(newer[key])
                newer[key] = old_entry[key]
            assert len(newer["inference_rules"]) == 5
            newer["inference_rules"] = {}
        assert old_entry == newer, name


def cases():
    f = read(DATA / "replay.json")
    joint, tower = f["joint"], f["tower"]
    yield joint, f["shared"], "replayed", True, ""
    different = deepcopy(joint)
    different[1]["evidence"]["leaf"]["certificate"]["solution"] = [[1, "1"]]
    yield different, f["shared"], "own_claim_only", False, "incompatible local coefficients"
    detached = deepcopy(joint)
    detached[-1]["parents"].pop()
    yield detached, f["shared"], "own_claim_only", False, "parent relationships differ"
    yield tower, f["translated"], "replayed", True, ""
    yield tower, f["stronger"], "replayed", False, ""
    altered = deepcopy(tower)
    altered[0]["evidence"]["result"]["proof"]["obligations"].remove("W")
    yield altered, f["translated"], "rejected", False, "solver replay"


def replay(rc, api, solver, revision):
    for nodes, expected, status, complete, reason in cases():
        with tempfile.TemporaryDirectory() as work:
            path, case = Path(work) / "plan.json", Path(work) / "case"
            plan = dict(format=rc.PLAN, source_revision=revision, nodes=nodes,
                        roots=expected["requested"])
            path.write_bytes(rc.canonical(plan))
            rc.pack(path, case)
            on_disk = rc.check_case(case, expected)
        inline = deepcopy(nodes)
        for node in inline:
            spec = expected["nodes"][node["id"]]
            node.update(expected_goal_sha256=spec["goal_sha256"], expected_parents=spec["parents"])
            if "objective" in spec:
                node["objective"] = spec["objective"]
        received = api.case_replay(inline, requested=expected["requested"])
        for report in (on_disk, received):
            assert all(p["status"] == "replayed" for p in report["nodes"][:-1])
            root = report["nodes"][-1]
            assert root["status"] == status and report["objectives"]["complete"] is complete, root
            assert not reason or reason in root.get("first_failure", ""), root

    blocks = iter(read(DATA / "replay.json")["blocks"])
    pages = 0
    for n in (-8, -2, -1, 0, 1, 2, 7):
        delay, previous = abs(n) + 1, None
        for r in range(1, delay + 2):
            record = next(blocks)
            g, e = record["goal"], record["evidence"]
            got, _ = solver.check(g, e)
            proof = e["result"]["proof"]
            assert g["filtration"] == [n, n + delay, n]
            assert g["complex"]["degrees"] == [2*n, 2*n+1, 2*n+1]
            if r <= delay:
                assert got["page"] == r and got["d_rank"] == int(r == delay)
                assert previous is None or previous == proof["source"]
                previous = proof["target"]
                pages += 1
            else:
                assert got["strong"] and got["stable_by"] == r and got["target_dimension"] == 1
                assert previous == proof["stable"] and proof["comparison"] == [["1"]]
    assert pages == 28 and next(blocks, None) is None


def environment_manifest(revision, enabled, source):
    """Adapt only documented optional dependencies and source vs wheel commands."""
    expected = fixture(revision, "native" if enabled else "reviewer")
    if source:
        expected["offline"] = expected["offline"].replace(
            "-m encabulator_mcp._engine.companions.discovery.research_case",
            "companions/discovery/research_case.py")
    for item in expected["adapters"]:
        if source and "offline_proposal" in item:
            item["offline_proposal"] = item["offline_proposal"].replace(
                "-m encabulator_mcp._engine.companions.discovery.case_producers",
                "companions/discovery/case_producers.py")
        if "generator_optional" in item:
            optional = item["generator_optional"]
            optional["missing"] = [k for k in optional["highs"] if not importlib.util.find_spec(k)]
        if item["adapter"] == "substitution":
            try:
                from flint import fmpq_poly, nmod_poly  # noqa: F401
            except (ImportError, OSError):
                item["missing"] = ["python-flint"]
    return expected


def calculus_routes():
    with (ROOT/"qa/calculus/variants.csv").open(newline="",encoding="utf-8") as file:
        variants = list(csv.DictReader(file))
    methods = list(dict.fromkeys((r["kind"],r["route"],r["scope"]) for r in variants))
    assert len(variants)==62 and len(methods)==16
    return [dict(goal=k,id=r,family="calculus",scope=s,adapter=k.replace(".","_")) for k,r,s in methods]


def probe_manifest(api, revision, enabled, source, historical):
    expected = environment_manifest(revision, enabled, source)
    current = api.case_adapters()
    entries = {item["adapter"]: item for item in current["adapters"]}
    assert len(entries) == current["count"] == len(current["adapters"])
    assert current["count"] == expected["count"] + (0 if historical else 20)
    if not historical:
        assert set(entries) - {x["adapter"] for x in expected["adapters"]} == {
            "flag_joint", "spectral_page_ranks", "trace_recurrence", "shtuka"
        } | {row["adapter"] for row in calculus_routes()}
    for entry in expected["adapters"]:
        name = entry["adapter"]
        actual = deepcopy(entries[name])
        if not historical:
            # Added case edges are separate contracts. Every legacy edge
            # must still attach to the same adapter with the same premise.
            edges = actual["inference_rules"]
            actual["inference_rules"] = {k: edges[k] for k in entry["inference_rules"]}
        assert actual == entry, (name, actual, entry)
    for field in ("limits", "kind", "offline"):
        assert expected[field] == current[field]


def probe_disabled(api, root):
    from encabulator_mcp.failures import Code, ToolFailure
    from encabulator_mcp.solver import goal_solve
    try:
        goal_solve(**read(root / "companions/solver/examples/request.json"))
    except ToolFailure as failure:
        assert failure.code == Code.UNAVAILABLE, failure
    else:
        raise AssertionError("a disabled native solver answered")
    # Simulate incomplete installations without moving any checkout files.
    original = Path.is_file
    for missing, reviewable in (("companions/discovery/recurrence_route.py", True),
                                ("verification/check_recurrence_route.py", False)):
        with patch.object(Path, "is_file", lambda p: p != root/missing and original(p)):
            entry, = api.case_adapters("recurrence_route")["adapters"]
            assert (entry["missing"] == []) is reviewable
            assert entry["generator_missing"] == [missing]


def evaluate(revision, checkout, historical):
    source = checkout != "installed"
    if source:
        sys.path.insert(0, str(Path(checkout) / "companions/mcp/src"))
    from encabulator_mcp import research_math as api
    from encabulator_mcp.case_proposals import Adapter
    root = api.ROOT.resolve()
    if source:
        assert root == Path(checkout).resolve()
    else:
        assert root.name == "_engine" and root != ROOT
    sys.path[:0] = [str(root/name) for name in
                    ("verification", "companions/discovery", "companions/discovery/analysis")]
    import check_case_contract as rules
    import check_solver as solver
    import proof_graph
    import research_case as rc

    inventory = fixture(revision, "inventory")
    rows = [{k: r[k] for k in ("goal", "id", "family", "scope", "adapter")} for r in solver.ROUTES]
    additions = [] if historical else [
        dict(goal="flag.joint", id="flag_joint", family="homological",
             scope="finite_flags", adapter="flag_joint"),
        dict(goal="spectral.page_ranks", id="filtered_page_ranks", family="homological",
             scope="finite_page_ranks", adapter="spectral_page_ranks"),
    ]
    if not historical:
        additions.extend(calculus_routes())
    assert rows == inventory["solver"] + additions
    expected_direct = inventory["direct"] + ([] if historical else ["trace_recurrence"])
    assert sorted(get_args(Adapter)) == sorted(expected_direct)
    added_rules = {} if historical else {"compare-literal-energy": 1}
    assert proof_graph.RULES == {**inventory["analytical_graph_rules"], **added_rules}
    active = {k: list(v[:2]) for k, v in rules.RULES.items()}
    constructors = sorted(k for k, v in rc.ADAPTERS.items() if hasattr(v, "propose"))
    assert inventory["case_rules"].items() <= active.items()
    assert set(inventory["adapter_propose"]) <= set(constructors)
    if historical:
        assert active == inventory["case_rules"] and constructors == inventory["adapter_propose"]
    else:
        probe_manifest(api, revision, True, source, historical)
    os.environ.pop("ENCABULATOR_NATIVE", None)
    probe_manifest(api, revision, False, source, historical)
    probe_disabled(api, root)
    replay(rc, api, solver, revision)
    label = revision[:7] if historical else "worktree" if source else "installed"
    print(f"{label} passed {len(rows)} methods, {len(rc.ADAPTERS)} adapters, "
          "disabled providers, six disk and inline cases, 28 pages and seven bounded targets")


def archived_proofs():
    """Only the fixed alpha.11 proofs may retain the prior checker identity."""
    panel = ROOT / "verification/measurements/alpha11"
    campaign = runpy.run_path(str(panel / "qualify.py"))
    verifier = campaign["verifier"]()
    expected = verifier.load("check_composition_archived").ALPHA11
    seen = set()
    for name in ("development", "holdout"):
        rows = (panel / (name + ".jsonl")).read_bytes().splitlines()
        archive = (panel / "results" / (name + ".proofs.jsonl")).read_bytes().splitlines()
        for row, receipt in zip(rows, archive, strict=True):
            proof = json.loads(receipt)["result"]["proof"]
            if not proof:
                continue
            request = json.loads(row)["request"]
            kind = request["objects"][request["subject"]]["kind"]
            assert proof["request_sha256"] == verifier.digest(request)
            seen.add(verifier.digest(proof))
            # A different pin or candidate must lose the historical exception.
            for field in ("registry_sha256", "checker_sha256"):
                try:
                    verifier.check(request, dict(proof, **{field: "0" * 64}))
                except ValueError as exc:
                    assert "changed request, scope, checker or selected plan" in str(exc)
                else:
                    raise AssertionError("altered archive metadata was accepted")
            # Exercise the algebra under the live pin too. A changed historical
            # identity alone must not account for a rejected arithmetic control.
            current = dict(proof, registry_sha256=verifier.digest(verifier.REGISTRY),
                           checker_sha256=verifier.checker_identity(kind))
            question, altered = campaign["mutate"](verifier, request, current, "arithmetic")
            try:
                verifier.check(question, altered)
            except ValueError as exc:
                assert "changed request, scope, checker" not in str(exc)
                assert "unavailable" not in str(exc)
            else:
                raise AssertionError("changed arithmetic was accepted")
    assert len(seen) == 192 and seen == expected


def main():
    frozen()
    archived_proofs()
    print("Verified 37- and 52-method inventories, paired adapter manifests and corpus pin", flush=True)
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1")
    for revision in COUNTS:
        commit = ["git", "-C", str(ROOT)]
        exists = subprocess.run(commit+["cat-file", "-e", revision+"^{commit}"],
                                stderr=subprocess.DEVNULL, env=env)
        if exists.returncode:
            if "--require-history" in sys.argv:
                raise RuntimeError(f"missing historical commit {revision}")
            print(f"{revision[:7]} local Git object absent, archived data only", flush=True)
            continue
        tree = subprocess.check_output(commit+["rev-parse", revision+"^{tree}"], env=env, text=True)
        assert tree.strip() == fixture(revision, "inventory")["tree"]
        # Extract the pinned object, never switch or clean the caller's checkout.
        archive = subprocess.check_output(commit+["archive", revision, "companions", "verification", "qa"],
                                          env=env)
        with tempfile.TemporaryDirectory() as work:
            with tarfile.open(fileobj=io.BytesIO(archive)) as files:
                files.extractall(work, filter="data")
            child(revision, work, "historical")
    child(BASE, str(ROOT), "current")
    child(BASE, "installed", "current")


def child(revision, checkout, mode):
    subprocess.run([sys.executable, "-IB", __file__, "--evaluate", revision, checkout, mode],
                   check=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for the baseline checks")
    if sys.argv[1:2] == ["--evaluate"]:
        evaluate(sys.argv[2], sys.argv[3], sys.argv[4] == "historical")
    else:
        main()
