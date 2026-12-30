"""Audit the recorded producer and reviewer runs against separate requirements.

The full inventory and dependency graph are independent of the smoke projection.
Keep the 17-item exact smoke problem and independently certify the full six-family minimum.
"""

import itertools
from hashlib import sha256
import json
import subprocess
import sys
import tempfile
from copy import deepcopy
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
sys.path.insert(0, str(ROOT / "verification"))
import check_solver

if not __debug__:
    raise RuntimeError("Enable assertions for qualification")

FAMILIES = {"calculus", "boardman", "relation", "homological", "elliptic", "zeta"}
COMMON = {
    "verification/check_solver.py",
    "verification/check_linear.py",
    "companions/solver/data/catalogue.json",
}
BACKENDS = {"backend.cli", "backend.native_mcp", "backend.base_python"}
TRUST = {
    "trust.external_goal",
    "trust.producer_free_replay",
    "trust.proof_mutation",
    "trust.portable_handoff",
    "trust.objective_mutation",
}
OUTCOMES = {"outcome.member", "outcome.separator", "outcome.exact", "outcome.gap"}


CALCULUS_HELPERS = {"witness.synchronize": ("witness", "energy", "range", "green", "green_identity", "projection",),
                   "green.quotient": ("green", "range", "moment", "arithmetic", "energy", "projection", "green_identity",),
                   "contour.perron": ("contour", "range", "arithmetic",),
                   "arithmetic.weighted_transfer": ("arithmetic", "range", "energy", "moment",),
                   "analytic.obstruction": ("obstruction",),
                   "series.euler_maclaurin": ("series", "range",), "tail.bound": ("series",),
                   "transform.apply": ("transform", "moment",), "analytic.poles": ("transform",),
                   "structured.operator": ("operator",),
                   "spectral.flow": ("operator",), "spectral.pair": ("operator",),
                   "energy.moment": ("moment", "energy",), "growth.bound": ("moment",),
                   "energy.literal_window": ("energy",)}


def read(path):
    return json.loads(path.read_bytes())


def expected_checkers(family, goal):
    files = COMMON.copy()
    if family != "relation":
        files.add(f"verification/check_solver_{family}.py")
    if family == "calculus":
        files.add("companions/solver/data/calculus.json")
        files.update("verification/check_solver_calculus_"+k+".py" for k in CALCULUS_HELPERS.get(goal,()))
    if goal in ("flag.joint", "spectral.page_ranks"):
        files.add("verification/check_solver_shtuka.py")
    elif family == "homological":
        files.update(
            {
                "companions/solver/lean/FilteredTowers.lean",
                "companions/solver/lean/KCoordinates.lean",
            }
        )
    if family == "boardman":
        files.update({"verification/check_boardman_couples.py", "verification/check_boardman_towers.py",
                      "companions/boardman/data/boardman-claims.json","companions/boardman/lean/Boardman.lean"})
    return files


def corrupt(row, evidence):
    altered = deepcopy(evidence)
    # Keep the original question and evidence envelope. Break the row binding
    # or remove an actual proof component before running the independent checker.
    if row["family"] == "relation":
        altered["row_keys_sha256"] = "0" * 64
    else:
        proof = altered["result"]["proof"]
        assert isinstance(proof, dict) and proof, row["id"]
        del proof[min(proof)]
    return altered


def observe(row, goal, answer, moved):
    """Call only after actual CLI, installed native MCP and base MCP checks."""
    assert check_solver.provider(goal) == row
    assert moved, row["id"]
    evidence = answer["evidence"]
    verified, _ = check_solver.check(goal, evidence)
    assert check_solver.raw(verified) == check_solver.raw(answer["conclusion"])
    altered = corrupt(row, evidence)
    try:
        check_solver.check(goal, altered)
    except ValueError:
        pass
    else:
        raise AssertionError("checker ignored changed evidence on " + row["id"])
    hits = BACKENDS | {
        "trust.external_goal",
        "trust.producer_free_replay",
        "trust.proof_mutation",
        "family." + row["family"],
    }
    if moved:
        hits.update({"trust.portable_handoff", "trust.objective_mutation"})
    for member in verified.get("members", [verified.get("member")]):
        if type(member) is bool:
            hits.add("outcome.member" if member else "outcome.separator")
    if type(verified.get("exact")) is bool:
        hits.add("outcome.exact" if verified["exact"] else "outcome.gap")
    return hits


def dependencies(rows, producer, reviewer):
    """Read actual checker edges and producer availability from both MCP profiles."""
    manifest = {}
    for answer in (producer, reviewer):
        adapters = answer["adapters"]
        mapping = {entry["adapter"]: entry for entry in adapters}
        assert len(mapping) == len(adapters) == answer["count"]
        solver = {k: v for k, v in mapping.items() if v["generator"] == "goal_solve"}
        assert set(solver) == {row["adapter"] for row in rows}
        for row in rows:
            name = row["adapter"]
            entry = solver[name]
            assert name == row["goal"].replace(".", "_")
            assert entry["goal"] == row["goal"] and entry["adapter_version"] == 1
            assert not entry["missing"] and entry["generator_requires"] == [
                "ENCABULATOR_NATIVE"
            ]
            assert entry["generator_missing"] == (
                [] if answer is producer else ["ENCABULATOR_NATIVE"]
            )
            assert set(entry["methods"]) == {
                r["id"] for r in rows if r["adapter"] == name
            }
            checkers = set(entry["checkers"])
            assert len(checkers) == len(entry["checkers"])
            assert checkers == set.union(*(
                expected_checkers(r["family"], r["goal"]) for r in rows if r["adapter"] == name
            ))
            assert manifest.setdefault(name, checkers) == checkers
    return manifest


def reachable(rows, manifest, unavailable):
    """An adapter needs every declared checker. A route also needs a producer and example."""
    available = {
        name for name, files in manifest.items() if files.isdisjoint(unavailable)
    }
    return {
        r["id"]
        for r in rows
        if r["adapter"] in available
        and {
            f"companions/solver/src/{r['family']}.rs",
            f"companions/solver/examples/{r['family']}/{r['id']}.json",
            "companions/solver/data/expected.json",
        }.isdisjoint(unavailable)
    }


def verify_cover(binary, name, wanted, hits, missing, *, minimum=False):
    goal = {
        "kind": "audit.coverage",
        "format": "encabulator/solver-goal-v1",
        "requirements": sorted(wanted),
        "fixtures": [{"id": k, "covers": sorted(v)} for k, v in sorted(hits.items())],
    }
    objective = {
        "complete": not missing,
        "missing": sorted(missing),
        "minimum_certified": minimum,
    }
    req = {
        "goal": goal,
        "mode": "auto",
        "objective": {
            "scope": "declared_requirements",
            "conclusion": objective,
            "allowed_assumptions": [],
        },
        "limits": {
            "construct_work": 10_000_000,
            "replay_work": 10_000_000,
            "max_bits": 65536,
            "max_attempts": 1,
        },
    }
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "coverage.json"
        path.write_text(json.dumps(req))
        data = subprocess.check_output([binary, "solve", "--request", path], timeout=45)
    reply = json.loads(data)
    assert reply["status"] == "checked" and reply["objective_met"] is True, name
    proof = reply["evidence"]
    conclusion, _ = check_solver.check(goal, proof)
    assert all(conclusion[k] == v for k, v in objective.items())
    chosen = proof["result"]["proof"]["fixtures"]
    assert set.union(*(hits[k] for k in chosen)) == wanted - missing
    if minimum:
        # A larger minimum needs review before attempting exponential enumeration.
        assert 1 <= len(chosen) <= 6, chosen
        # Independent of the Rust and Python mask recurrences. Exhaust all
        # smaller supports directly, including those outside the selected set.
        for size in range(1, len(chosen)):
            assert all(
                set().union(*subset) != wanted
                for subset in itertools.combinations(set(map(frozenset, hits.values())), size)
            )
    print(
        "COVER",
        name,
        "missing",
        sorted(missing),
        "selected",
        chosen if minimum else len(chosen),
        flush=True,
    )


def audit(binary, rows, observed, producer, reviewer):
    by_id = {r["id"]: r for r in rows}
    assert observed.keys() == by_id.keys() == read(BASE / "data/expected.json").keys()
    manifest = dependencies(rows, producer, reviewer)
    audit_inventory(binary, rows, manifest)
    # Smoke requirements are fixed independently of what the campaign saw.
    wanted = BACKENDS | TRUST | OUTCOMES | {"family." + f for f in FAMILIES}
    assert len(wanted) == 18
    original = read(BASE / "data/catalogue.json")
    original.update(route_count=54, goal_count=41, routes=original["routes"][:54])
    # Canonical Alpha 12 catalogue from 312cd70, including all method metadata.
    assert sha256(check_solver.raw(original)).hexdigest() == "a456015854afb76d22188754a087c764ee0181e6f0498513aff9ed827445bf9e"
    inherited = {r["id"]:observed[r["id"]] for r in original["routes"]}
    assert set(inherited) == {key for key,h in observed.items() if "family.calculus" not in h}
    verify_cover(binary, "minimum-legacy-smoke", wanted-{"family.calculus"}, inherited, set(), minimum=True)
    verify_cover(binary, "expanded-smoke", wanted, observed, set())
    # No fixture covers two families. Construct a six-fixture upper witness
    # independently of the large solver's greedy choice, meeting that lower bound.
    families = {"family."+f for f in FAMILIES}
    assert all(len(h & families)==1 for h in observed.values())
    grouped = {f:{} for f in sorted(families)}
    for name,h in sorted(observed.items()):
        family, = h & families
        grouped[family].setdefault(frozenset(h),name)
    candidate = ("exact_couple_verify", "fixture_cover", "gap_witness", "integral_transform",
                 "joint_terminal_flags", "calc_scale_certify")
    selected = candidate
    if set.union(*(observed[k] for k in candidate)) != wanted:
        selected = next(group for group in itertools.product(*(t.values() for t in grouped.values()))
                        if set.union(*(observed[k] for k in group)) == wanted)
    assert set.union(*(observed[k] for k in selected)) == wanted
    assert len(selected) == 6 and all("trust.portable_handoff" in observed[k] for k in selected)
    print("COVER independent minimum", selected, flush=True)
    print("COVER observations", check_solver.raw({
        "selected": selected, "requirements":sorted(wanted),
        "hits":{k:sorted(h) for k,h in observed.items()}
    }).decode(), flush=True)
    # A recorded backend invocation alone must not count as an independent
    # replay. Drop each class of observation without deleting the other.
    for label in ("backend.native_mcp", "trust.producer_free_replay"):
        partial = {method: hits - {label} for method, hits in observed.items()}
        verify_cover(binary, "without-" + label, wanted, partial, {label})


def audit_inventory(binary, rows, manifest):
    by_id = {r["id"]: r for r in rows}
    files = set.union(*manifest.values())
    for r in rows:
        assert r["negative_control"].strip() and r["scope"] and r["prerequisites"]
        files.update(
            {
                f"companions/solver/src/{r['family']}.rs",
                f"companions/solver/examples/{r['family']}/{r['id']}.json",
                "companions/solver/data/expected.json",
            }
        )
    absent = {path for path in files if not (ROOT / path).is_file()}
    assert not absent, sorted(absent)
    ids = set(by_id)
    assert reachable(rows, manifest, absent) == ids
    # A full check requires every registered method and adapter. Missing
    # requirements are derived from the unmodified inventory, never the survivors.
    # Retain independent replay fixtures even when the producer is missing.
    full = {k: {"method." + k} for k in by_id}
    replay = {"replay." + a: {"adapter." + a} for a in manifest}
    full.update(replay)
    wanted = set.union(*full.values())
    verify_cover(binary, "all-methods", wanted, full, set())

    def mutation(name, registry, removed, expected, *, replay_only=False):
        survivors = reachable(rows, registry, removed)
        assert ids - survivors == expected, (name, ids - survivors)
        kept = {k: full[k] for k in survivors}
        for adapter, files in registry.items():
            if files.isdisjoint(removed):
                kept["replay." + adapter] = replay["replay." + adapter]
        missing = {"method." + k for k in expected}
        if not replay_only:
            missing.update(
                "adapter." + a
                for a in manifest
                if all(r["id"] in expected for r in rows if r["adapter"] == a)
            )
        verify_cover(binary, name, wanted, kept, missing)

    cut = dict(manifest)
    del cut["relation_member"]
    mutation(
        "missing-adapter",
        cut,
        set(),
        {k for k, r in by_id.items() if r["goal"] == "relation.member"},
    )
    verifier = "verification/check_solver_zeta.py"
    affected = {k for k, r in by_id.items() if r["family"] == "zeta"}
    mutation("missing-verifier", manifest, {verifier}, affected)
    mutation(
        "missing-flag-verifier",
        manifest,
        {"verification/check_solver_shtuka.py"},
        {"flag_joint", "filtered_page_ranks"},
    )
    mutation("missing-calculus-verifier", manifest, {"verification/check_solver_calculus.py"},
             {k for k, r in by_id.items() if r["family"] == "calculus"})
    mutation("missing-projection", manifest, {"verification/check_solver_calculus_projection.py"},
             {"calc_witness_synchronize","calc_green_quotient"})
    mutation("missing-calculus-producer", manifest, {"companions/solver/src/calculus.rs"},
             {k for k, r in by_id.items() if r["family"] == "calculus"}, replay_only=True)
    # An unexpected cross-family verifier edge must increase the affected set.
    shared = deepcopy(manifest)
    shared["relation_member"].add(verifier)
    mutation(
        "shared-verifier",
        shared,
        {verifier},
        affected | {k for k, r in by_id.items() if r["goal"] == "relation.member"},
    )
    # Even independent families share the outer checker and catalogue.
    for path in COMMON:
        assert not reachable(rows, manifest, {path})
    mutation(
        "missing-producer",
        manifest,
        {"companions/solver/src/zeta.rs"},
        affected,
        replay_only=True,
    )
