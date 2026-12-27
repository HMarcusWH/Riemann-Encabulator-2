"""Regenerate the U7 research-case fixtures (issue #52): the two bridges and their changed variants.

Run from the repository root with the MCP environment (SciPy proposes the LP basis):

    ENCABULATOR_PYTHON=.venv/bin/python
    $ENCABULATOR_PYTHON -B qa/integration/research-capabilities/cases/make.py --out DIR

It writes inputs/, plans/, expected/ and manifest.json into DIR, which must be new. The
committed copy is qa/integration/research-capabilities/cases/; compare a fresh DIR with it
byte for byte. Proposers run here; verification/test_research_case.py only replays.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "companions" / "discovery" / "analysis"))
sys.path.insert(0, str(ROOT / "companions" / "mcp" / "src"))
REVISION = "84209d3f89c94b6f01807579053f6351557de556"  # the commit the fixtures were generated from
UPPER = "27743/10000000000000000000000000000000"
LOWER = {"base": "277429/100000000000000000000000000000000", "lowered": "277427/100000000000000000000000000000000"}
SLACK = "1/1000000000000000000000000000000000"


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def weil(lower):
    import proof_graph as pg
    plan = {"format": pg.GRAPH, "target": "floor",
            "nodes": [{"id": "source", "goal": {"kind": "canonical-weil-source", "aperture": "49/4"}},
                      {"id": "floor", "rule": "weil-spectrum-bracket", "parents": ["source"],
                       "parameters": {"lower": lower, "upper": UPPER}}]}
    evidence, _ = pg.construct(plan)
    pg.verify(plan, evidence)
    statement, proof = pg.export_portable(plan, evidence, SLACK)
    alone = {"format": pg.GRAPH, "target": "source", "nodes": plan["nodes"][:1]}
    source, _ = pg.construct(alone)
    assert source["proofs"]["source"] == evidence["proofs"]["source"], "the source proof depends on its consumer"
    return source, {"floor": evidence["proofs"]["floor"]}, {"statement": statement}, proof


def lp(objective):
    from encabulator_mcp import linear
    constraints = {"rows": 1, "columns": 2, "entries": [[0, 0, 1], [0, 1, 1]]}
    out = linear.linear_program(objective, constraints, [1], detail=True)
    goal = {"constraints": constraints, "rhs": [1], "objective": objective}
    return goal, out["certificate"]


def translate():
    matrix = lambda cols: {"format": "encabulator/sparse-matrix-v1", "rows": 3, "columns": len(cols),  # noqa: E731
                           "entries": sorted([i, j, "1"] for j, c in enumerate(cols) for i in c)}
    goal = {"format": "encabulator/translate-rank-case-v1", "mode": "rank_only", "n": 2, "inputs": 1,
            "A": matrix([[0]]), "T": matrix([[0], [0]]), "allow_conditional": True}
    return goal, {"witness": {"X": [[[0, "1"]], [[0, "1"]]], "L": matrix([]), "Y": [[], []]}}


def node(nid, adapter, goal, evidence, parents=(), policy=None, scope="", allowed=(), parameters=None):
    return {"id": nid, "adapter": adapter, "adapter_version": 1, "goal": goal, "evidence": evidence,
            "policy": policy or {}, "scope": scope, "allowed_assumptions": list(allowed),
            "parents": [{"id": p, "conclusion": c, "transformation": t} for p, c, t in parents],
            "parameters": parameters or {}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--revision", default=REVISION)
    args = ap.parse_args()
    out = args.out
    out.mkdir()
    files = {}

    def put(name, value):
        data = canonical(value)
        files[name] = data
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_bytes(data)
        return {"file": "../" + name}

    w = {k: weil(v) for k, v in LOWER.items()}
    source = put("inputs/weil-source.proof.json", w["base"][0])
    corrupt = copy.deepcopy(w["base"][0])
    record = next(iter(corrupt["proofs"]["source"]["proofs"].values()))
    low, _ = record["channels"]["archScalar"][0]
    record["channels"]["archScalar"][0] = [low, low]  # the scalar channel's interval collapsed to its lower end
    assert corrupt != w["base"][0], "the source mutation changed nothing"
    corrupt_ref = put("inputs/weil-source-corrupt.proof.json", corrupt)
    floor = {k: put(f"inputs/weil-floor-{k}.proof.json", w[k][1]) for k in LOWER}
    child = {k: put(f"inputs/weil-matrix-{k}.goal.json", w[k][2]) for k in LOWER}
    child_proof = {k: put(f"inputs/weil-matrix-{k}.proof.json", w[k][3]) for k in LOWER}

    lp_goal, lp_cert = {}, {}
    for key, cost in (("12", [1, 2]), ("21", [2, 1])):
        g, c = lp(cost)
        lp_goal[key], lp_cert[key] = put(f"inputs/lp-{key}.goal.json", g), put(f"inputs/lp-{key}.cert.json", c)
    stale = json.loads(files["inputs/lp-12.cert.json"])
    fresh = json.loads(files["inputs/lp-21.cert.json"])
    stale["objective_sha256"] = fresh["objective_sha256"]  # old point, digests refreshed for the new costs
    lp_stale = put("inputs/lp-12-refreshed.cert.json", stale)
    t_goal, t_evidence = translate()
    t_goal_ref, t_evidence_ref = put("inputs/translate.goal.json", t_goal), put("inputs/translate.evidence.json", t_evidence)

    def lp_proof(key):
        sys.path.insert(0, str(ROOT / "companions" / "discovery"))
        import research_case as rc
        parent = {"goal": json.loads(files[f"inputs/lp-{key}.goal.json"]),
                  "evidence": json.loads(files[f"inputs/lp-{key}.cert.json"])}
        parent["conclusion"] = rc.ADAPTERS["linear_program"].check(parent["goal"], parent["evidence"], {}, {}, {})[0]
        goal = rc.ADAPTERS["linear_program_portable"].derive({"lp": parent}, {})
        return goal, rc.ADAPTERS["linear_program_portable"].propose(goal, {"lp": parent}, {})
    lp_child = {}
    for key in ("12", "21"):
        g, pr = lp_proof(key)
        lp_child[key] = (put(f"inputs/lp-{key}-portable.goal.json", g), put(f"inputs/lp-{key}-portable.proof.json", pr))

    weil_scope = "finite canonical centered Weil matrix at aperture 49/4"

    def plan(variant, *, src=source, lower="base", floor_key="base", child_key="base", lp_key="12", cert=None,
             lp_child_key="12", lp_policy=None, t_allowed=("closure-comparison-hypotheses",)):
        nodes = [
            node("source", "weil_source", {"kind": "canonical-weil-source", "aperture": "49/4"}, src, scope=weil_scope),
            node("bracket", "weil_bracket", {"lower": LOWER[lower], "upper": UPPER}, floor[floor_key],
                 [("source", "canonical-weil-source", "weil-spectrum-bracket")], scope=weil_scope),
            node("matrix", "weil_portable", child[child_key], child_proof[child_key],
                 [("bracket", "weil-spectrum-bracket", "shifted-matrix-child")], scope="rational positiveDefinite child",
                 parameters={"slack": SLACK}),
            node("lp", "linear_program", lp_goal[lp_key], cert or lp_cert[lp_key], policy=lp_policy,
                 scope="exact standard-form LP"),
            node("lp-proof", "linear_program_portable", lp_child[lp_child_key][0], lp_child[lp_child_key][1],
                 [("lp", "lp", "portable-proof-v1")], scope="proof-v1 optimum"),
            node("translate", "disjoint_translate_rank", t_goal_ref, t_evidence_ref, allowed=t_allowed,
                 scope="rank_only translate test; class conclusions conditional"),
        ]
        return put(f"plans/{variant}.json", {"format": "encabulator/research-case-plan-v1",
                                              "source_revision": args.revision,
                                              "roots": ["matrix", "lp-proof", "translate"], "nodes": nodes})

    plan("base")
    plan("threshold-carried", lower="lowered")
    plan("threshold-regenerated", lower="lowered", floor_key="lowered", child_key="lowered")
    plan("corrupt-source", src=corrupt_ref)
    plan("objective-stale", lp_key="21", cert=lp_stale)
    plan("objective-regenerated", lp_key="21", lp_child_key="21")
    plan("policy-tight", lp_policy={"max_columns": 1})
    plan("assumption-removed", t_allowed=())

    bs = "../../../../../verification/fixtures/bs10_11/"
    bs_expected = json.loads((ROOT / "verification/fixtures/bs10_11/expected.json").read_bytes())
    projected = ["candidates.json", "projected/matrix.json", "projected/target.json", "projected/solve.json"]
    full = ["chain.json", "matrix.json", "target.json", "solve.json"]
    files_of = lambda folder, names: {"files": {n: bs + folder + n for n in names}}  # noqa: E731
    joint_goal = {"H": {"c1": {"p1:r": 1}, "c2": {"p2:r": 1}}, "G": {"p1:r": {"face": 1}, "p2:r": {"face": 1}},
                  "x": {"c1": 1, "c2": -1}}
    obligations = ["defect4_prepend", "defect3_local", "reflection_acts_by_minus_one", "defect_two_image_vanishes",
                   "general_cross_pencil_cancellation"]
    bs_goals = {
        "discovery": {"enumerator": "cubic_pencils_221_v1", "parameters": {"radius": 4, "w": 5},
                      "target": "corrected-nine-sum-v1", "projection": "four-times-block-totals"},
        "lift": {"source_cycle": "corrected-nine-sum-v1", "cone_mark": 0, "claim": "reconstruction"},
        "winner": {"source_cycle": "corrected-nine-sum-v1", "cone_mark": 0, "claim": "direct_witness"},
        "cost": {"expected": bs_expected, "cost_order": ["terms", "rows", "marks"]},
        "coverage-5": {"adapter": "all_sums_interval_v1", "n": 5},
        "coverage-6": {"adapter": "all_sums_interval_v1", "n": 6},
        "joint": joint_goal,
    }

    def bs_plan(variant, cost_policy, coverage_policy):
        lift = node("lift", "signed_full_lift", bs_goals["lift"], files_of("discovery/", full),
                    scope="one signed chain with dY = z")
        lift["parents"] = [{"id": "discovery", "conclusion": "projected-solution", "transformation": "signed-lift",
                            "role": "inference", "rule": "signed_lift"}]
        nodes = [
            node("discovery", "generator_enlargement", bs_goals["discovery"], files_of("discovery/", projected),
                 scope="38 pencils at radius 4, w = 5; projected system only"),
            lift,
            node("winner", "signed_full_lift", bs_goals["winner"], files_of("winner/", full),
                 scope="one signed chain with dY = z"),
            node("cost", "lift_cost_search", bs_goals["cost"],
                 {"files": {"support.json": bs + "projected/support.json", "scan.json": bs + "scan/scan.json"}},
                 policy=cost_policy, scope="the 38 projected columns; the fixed solution and its mark domain"),
            node("coverage-5", "relative_image_coverage", bs_goals["coverage-5"],
                 files_of("coverage/window-5/", ["W.json", "A.json", "A_out.json"]), policy=coverage_policy,
                 scope="this finite window only"),
            node("coverage-6", "relative_image_coverage", bs_goals["coverage-6"],
                 files_of("coverage/window-6/", ["W.json", "A.json", "A_out.json"]), policy=coverage_policy,
                 scope="this finite window only"),
            node("joint", "joint_face_cancellation", joint_goal, {}, allowed=obligations,
                 parameters={"reading": "geometric"}, scope="H = I2, G = [1, 1]; classes only under open premises"),
            node("translate", "disjoint_translate_rank", t_goal_ref, t_evidence_ref,
                 allowed=("closure-comparison-hypotheses",), scope="rank_only translate test"),
        ]
        return put(f"plans/{variant}.json", {"format": "encabulator/research-case-plan-v1",
                                              "source_revision": args.revision,
                                              "roots": ["lift", "winner", "cost", "coverage-6", "joint", "translate"],
                                              "nodes": nodes})
    bs_plan("bs10-11", {}, {})
    bs_plan("bs10-11-quick", {"scan_limit": 25}, {})

    def digest_of(name):
        return hashlib.sha256(files[name]).hexdigest()

    def expected(variant, *, lower="base", lp_key="12", t_allowed=("closure-comparison-hypotheses",)):
        bracket_goal = hashlib.sha256(canonical({"lower": LOWER[lower], "upper": UPPER})).hexdigest()
        put(f"expected/{variant}.json", {
            "format": "encabulator/research-case-expected-v1",
            "requested": ["bracket", "matrix", "lp", "lp-proof", "translate"],
            "nodes": {
                "source": {"adapter": "weil_source", "allowed_assumptions": [],
                           "goal_sha256": hashlib.sha256(canonical({"kind": "canonical-weil-source",
                                                                     "aperture": "49/4"})).hexdigest()},
                "bracket": {"adapter": "weil_bracket", "allowed_assumptions": [], "goal_sha256": bracket_goal},
                "matrix": {"adapter": "weil_portable", "allowed_assumptions": [], "goal_sha256": "derived"},
                "lp": {"adapter": "linear_program", "allowed_assumptions": [],
                       "goal_sha256": digest_of(f"inputs/lp-{lp_key}.goal.json"),
                       "conclusion": {"status": "optimal", "value": "1"}},
                "lp-proof": {"adapter": "linear_program_portable", "allowed_assumptions": [], "goal_sha256": "derived"},
                "translate": {"adapter": "disjoint_translate_rank", "allowed_assumptions": list(t_allowed),
                              "goal_sha256": digest_of("inputs/translate.goal.json")}}})
    expected("base")
    expected("threshold", lower="lowered")
    expected("objective", lp_key="21")
    expected("assumption-removed", t_allowed=())
    adapters = {"discovery": "generator_enlargement", "lift": "signed_full_lift", "winner": "signed_full_lift",
                "cost": "lift_cost_search", "coverage-5": "relative_image_coverage",
                "coverage-6": "relative_image_coverage", "joint": "joint_face_cancellation"}
    conclusions = {"discovery": {"selected": [[0, "-2"], [1, "1"], [4, "-2"], [5, "1"], [18, "-1"]]},
                   "lift": {"terms": 557, "rows": 1796}, "winner": {"terms": 398, "rows": 1339},
                   "cost": {"projected_minimum": 4}, "coverage-5": {"missing": 0, "covered": 3},
                   "coverage-6": {"missing": 0, "covered": 16},
                   "joint": {"status": "joint_cancellation_only", "extra_directions": 1}}
    nodes = {nid: {"adapter": adapters[nid], "goal_sha256": hashlib.sha256(canonical(bs_goals[nid])).hexdigest(),
                   "allowed_assumptions": obligations if nid == "joint" else [], "conclusion": conclusions[nid]}
             for nid in adapters}
    # Bind the original reconstruction independently of the plan and the direct winner.
    nodes["lift"]["parents"] = [{"id": "discovery", "conclusion": "projected-solution", "transformation": "signed-lift",
                                 "role": "inference", "rule": "signed_lift"}]
    nodes["lift"]["objective"] = {"scope": "exact_goal", "allowed_assumptions": [],
                                  "conclusion": {"claim": "reconstruction",
                                                 "chain_sha256": bs_expected["lifts"]["archive"]["chain_sha256"]}}
    nodes["translate"] = {"adapter": "disjoint_translate_rank", "allowed_assumptions": ["closure-comparison-hypotheses"],
                          "goal_sha256": digest_of("inputs/translate.goal.json")}
    put("expected/bs10-11.json", {"format": "encabulator/research-case-expected-v1",
                                  "requested": ["discovery", "lift", "winner", "cost", "coverage-5", "coverage-6",
                                                "joint", "translate"], "nodes": nodes})
    manifest = {"format": "encabulator/fixture-manifest-v1", "id": "U7-research-cases", "source_revision": args.revision,
                "command": "python -B qa/integration/research-capabilities/cases/make.py --out DIR",
                "files": {name: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
                          for name, data in sorted(files.items())}}
    (out / "manifest.json").write_bytes(canonical(manifest))
    print(json.dumps({"files": len(files), "out": str(out)}))


if __name__ == "__main__":
    main()
