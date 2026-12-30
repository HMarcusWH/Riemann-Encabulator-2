"""Rehearse the eight linked paths, then replay without a producer.

python -IB companions/solver/tests/test_linked_workflow.py /path/to/encabulator-solver
"""
from copy import deepcopy
import argparse
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT/"companions/solver/examples"
CASES = ROOT/"qa/integration/research-capabilities/cases"
SPEC = spec_from_file_location("linked", ROOT/"verification/check_linked_workflow.py")
linked = module_from_spec(SPEC)
SPEC.loader.exec_module(linked)
v = linked.v
c = linked.module(ROOT/"companions/discovery/composition.py")
ARCHIVE = None


def need(test, message):
    if not test:
        raise AssertionError(message)


def rejects(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError("an unsupported transition was accepted")


def question(journey, **goals):
    return dict(format="encabulator/linked-question-v1", journey=journey,
                goals=goals, max_evidence_bytes=8 << 20)


def example(kind):
    return linked.read(EXAMPLES/("composition/"+kind+".json"))


def replay(q, e, *, saved=None):
    """Use only the original expectation and supplied artifacts in a new interpreter."""
    with tempfile.TemporaryDirectory() as work:
        d = Path(work)
        (d/"question").write_bytes(v.raw(q))
        (d/"evidence").write_bytes(v.raw(e))
        command = [sys.executable, "-IB", linked.__file__, "--question", d/"question",
                   "--evidence", d/"evidence"]
        if saved:
            (d/"prefix").write_bytes(v.raw(saved))
            command.extend(["--resume", d/"prefix"])
        receipt = json.loads(subprocess.check_output(command))
    need(receipt["request_sha256"] == v.digest(q) and receipt["evidence_sha256"] == v.digest(e)
         and all(row["formal"] is False for row in receipt["records"]), "source or formal status")
    if ARCHIVE is not None:
        folder = ARCHIVE/(q["journey"]+"-"+receipt["evidence_sha256"][:12])
        folder.mkdir()
        for key, value in (("question", q), ("evidence", e), ("review", receipt), ("prefix", saved)):
            if value is not None:
                (folder/(key+".json")).write_bytes(v.raw(value))
    print(q["journey"], receipt["status"], [row["id"] for row in receipt["records"]],
          receipt["obligations"], flush=True)
    return receipt


def panels(native):
    repaired = linked.read(EXAMPLES/"composition.json")
    repaired["policy"]["version"] = 2
    original = deepcopy(repaired)
    original["objects"]["panels"]["rows"][1].update(coefficients=["1", "1"], rhs="2")
    original["objective"]["required_rule"] = "q_sparse"
    repaired["objective"]["required_rule"] = "same_coefficients_v1"
    q = question("J01", original=original, repair=repaired)
    e = dict(original=c.solve(original, native)["proof"])
    stop = replay(q, e)
    need(stop["pending"] == ["repair"] and not stop["records"][0]["claim"]["member"],
         "no original obstruction")
    e["repair"] = c.solve(repaired, native)["proof"]
    result = replay(q, e, saved=stop)
    need(result["status"] == "replayed" and result["records"][1]["parents"][0]["role"] == "hint",
         "a repair cannot prove the original")
    bad = deepcopy(result)
    bad["records"][1]["parents"][0]["role"] = "inference"
    rejects(linked.resume, q, e, bad)
    changed = deepcopy(q)
    changed["goals"]["repair"]["limits"]["max_attempts"] += 1
    rejects(linked.resume, changed, e, stop)
    changed = deepcopy(q)
    changed["goals"]["repair"]["objects"]["panels"]["rows"][0]["id"] = "unrelated"
    rejects(linked.review, changed, e)
    changed = deepcopy(e)
    nodes = changed["repair"]["candidate"]["nodes"]
    nodes[0]["evidence"]["leaf"]["certificate"]["solution"] = [[0, "1"]]
    nodes[-1]["parents"][0]["receipt_sha256"] = v.digest(nodes[0])
    rejects(linked.review, q, changed)


def pilots(native):
    req = example("model_orbit")
    q = question("J02", orbit=req)
    e = dict(orbit=c.solve(req, native)["proof"])
    row, = replay(q, e)["records"]
    need(row["claim"]["window"] == ["0","0"] and row["claim"]["scope"] == "given_initial_state",
         "wrong tail")
    changed = deepcopy(q)
    changed["goals"]["orbit"]["objects"]["subject"]["start"] = 1
    rejects(linked.review, changed, e)
    need(c.solve(changed["goals"]["orbit"], native)["proof"] is None, "proved nonzero window")
    req = example("weil_export")
    q = question("J03", weil=req)
    e = dict(weil=c.solve(req, native)["proof"])
    row, = replay(q, e)["records"]
    need(row["claim"]["type"] == "finite_positivity" and row["scope"] == "rational_matrix",
         "matrix positivity is a finite claim")
    changed = deepcopy(q)
    changed["goals"]["weil"]["objects"]["subject"]["source"]["aperture"] = "12"
    rejects(linked.review, changed, e)
    e["weil"]["candidate"]["nodes"][-1]["parents"][0]["receipt_sha256"] = "0"*64
    rejects(linked.review, q, e)


def energy():
    graph = linked.case._analysis()
    plan = linked.read(ROOT/"companions/discovery/analysis/examples/graph-moment.goal.json")
    q = question("J04", moment=plan)
    e = dict(moment=graph.construct(plan)[0])
    row, = replay(q, e)["records"]
    need(row["claim"]["subject"]["density"] == "dx/x^2"
         and row["claim"]["conclusion"]["strict_upper"] == "1/25", "measure or strictness")
    changed = deepcopy(q)
    changed["goals"]["moment"]["nodes"][1]["goal"]["lower"] += 1
    rejects(linked.review, changed, e)
    changed = deepcopy(q)
    changed["goals"]["moment"]["nodes"][-1]["parameters"]["strict_upper"] = "1/100"
    rejects(linked.review, changed, e)


def flags():
    goals, evidence = {}, {}
    plan = CASES/"plans/bs10-11.json"
    slots = {"discovery":"projection", "lift":"lift", "coverage-5":"coverage"}
    for node in linked.read(plan)["nodes"]:
        if node["id"] in slots:
            slot = slots[node["id"]]
            goals[slot] = node["goal"]
            evidence[slot] = dict(files={k:linked.read(plan.parent/path)
                                         for k, path in node["evidence"]["files"].items()})
    flag = ROOT/"qa/integration/beilinson-soule/flag-descent"
    goals["flags"] = linked.read(flag/"joint.goal.json")
    evidence["flags"] = linked.read(flag/"joint.evidence.json")
    q = question("J05", **goals)
    receipt = replay(q, evidence)
    rows = receipt["records"]
    need(rows[1]["parents"][0]["rule"] == "signed_lift" and rows[1]["claim"]["terms"] == 557
         and rows[2]["claim"]["missing"] == 0 and rows[3]["claim"]["status"] == "filled"
         and "global_vanishing" in receipt["obligations"], "lost comparison hypotheses")
    changed = deepcopy(evidence)
    del changed["coverage"]["files"]["A_out.json"]
    rejects(linked.review, q, changed)
    changed = deepcopy(evidence)
    changed["flags"]["solve"]["certificate"]["solution"][0][1] = "1/2"
    rejects(linked.review, q, changed)


def diagnoses(native):
    goals = {slot:example(linked.COMPOSITIONS[slot]) for slot in linked.PATHS["J06"]}
    q = question("J06", **goals)
    e = {k:c.solve(req, native)["proof"] for k, req in goals.items()}
    rows = replay(q, e)["records"]
    need(all(not row["parents"] for row in rows) and rows[0]["claim"]["derived_zero"]
         and rows[1]["claim"]["type"] == "filtered_integral_equivalence"
         and rows[2]["claim"]["compression"] and rows[3]["claim"]["strong_convergence"],
         "unlicensed transport")
    stopped = linked.review(dict(q, requested_link="contraction_to_couple"), e)
    need(stopped["status"] == "stopped" and stopped["obligations"] == ["contraction_to_couple"],
         "transport needs a checked comparison")
    for slot in goals:
        changed = deepcopy(q)
        req = changed["goals"][slot]
        s = req["objects"][req["subject"]]
        if slot == "tower":
            s["period"][0] = "-2"
        elif slot == "compression":
            s["weights"][0][0] += 1
        elif slot == "causal":
            s["assembly"] = "direct_sum"
            new = c.solve(req, native)["proof"]
            single = linked.review(question("J06", causal=req), dict(causal=new))
            claim = single["records"][0]["claim"]
            need(claim["status"] == "obstructed" and not claim["compression"], "support matters")
        else:
            s["target"] = "limit"
        rejects(linked.review, changed, e)


def support():
    def lp(name):
        return linked.read(CASES/("inputs/lp-12"+name+".json"))
    goal = dict(matrix=dict(rows=2, columns=3,
                entries=[[0,0,"1"], [0,1,"-1"], [1,1,"1"], [1,2,"-1"]]),
                labels=["first","second","third"], target=["1","0","0"], max_visits=30)
    proof = dict(witness=[[0,"1"],[1,"1"],[2,"1"]],
                 exclusion=dict(format="encabulator/support-exclusion-v1", through_size=2,
                                levels=[dict(size=1, eligible=1, span_exceptions=[]),
                                        dict(size=2, eligible=2, span_exceptions=[])]))
    q = question("J07", lp=lp(".goal"), export=lp("-portable.goal"), support=goal)
    e = dict(lp=lp(".cert"), export=lp("-portable.proof"), support=proof)
    rows = replay(q, e)["records"]
    need(rows[1]["parents"][0]["rule"] == "lp_export" and rows[2]["parents"][0]["role"] == "schedule"
         and rows[2]["claim"]["minimum_proved"], "LP cannot replace support exhaustion")
    stopped = linked.review(dict(q, requested_link="lp_to_support"), e)
    need(stopped["obligations"] == ["lp_to_support"], "missing LP translation")
    limited = deepcopy(q)
    limited["goals"]["support"]["max_visits"] = 1
    stopped = linked.review(limited, e)
    need("support_visit_budget" in stopped["obligations"]
         and not stopped["records"][-1]["claim"]["minimum_proved"], "visited over budget")
    # v2 derives the signed LP and its portable statement from the same goal.
    bundle=linked.read(ROOT/"companions/solver/examples/linked/J07.json")
    question2,proof2=bundle["question"],bundle["proof"]
    prefix=linked.review(question2,proof2)
    need(prefix["conclusion"]["feasible"] and not prefix["conclusion"]["minimum_proved"],"LP promoted to minimal")
    full=dict(proof2,exclusion=proof["exclusion"])
    need(linked.resume(question2,full,prefix)["conclusion"]["minimum_proved"],"missing support minimum")
    rejects(linked.review,question2,dict(full,labels=list(reversed(full["labels"]))))
    rejects(linked.review,question2,dict(full,lp=lp(".cert")))
    rejects(linked.review,question2,dict(full,export=lp("-portable.proof")))
    changed=deepcopy(question2)
    changed["goals"]["support"]["target"][0]="-1"
    rejects(linked.review,changed,full)
    proof["exclusion"]["through_size"] = 1
    proof["exclusion"]["levels"].pop()
    stopped = replay(q, e)
    bound = stopped["records"][-1]["claim"]
    need(bound["feasible"] and not bound["minimum_proved"] and
         stopped["obligations"] == ["remaining_support_exclusions"], "incomplete minimality")
    e["lp"]["certificate"]["primal"] = []
    rejects(linked.review, q, e)


def family(native):
    req = example("parametric")
    q = question("J08", family=req, instance={"a":0,"b":41})
    answer = c.solve(req, native)
    proof = answer["proof"]
    claim = answer["verification"]["conclusion"]
    subject = req["objects"]["family"]
    def apply():
        return v.load("check_composition_conditions").specialize(subject, claim, q["goals"]["instance"],
                          req["limits"]["max_bits"], req["limits"]["replay_work"])
    first = linked.review(q, dict(family=proof))
    e = dict(family=proof, instance=apply())
    need(replay(q, e, saved=first)["records"][-1]["claim"]["status"] == "satisfied", "application")
    changed = deepcopy(q)
    changed["goals"]["family"]["objects"]["family"]["law"]["weights"][1] = "a"
    rejects(linked.review, changed, e)
    q["goals"]["instance"]["a"] = 5
    rejects(linked.review, q, e)
    e["instance"] = apply()
    need(replay(q, e)["records"][-1]["claim"]["status"] == "refuted", "changed instance")


def main(solver):
    native = c.backend(Path(solver).resolve())
    panels(native)
    pilots(native)
    energy()
    flags()
    diagnoses(native)
    support()
    family(native)
    index = linked.read(ROOT/"companions/mcp/src/encabulator_mcp/workflows.json")
    need(set(index["journeys"]) == set(linked.PATHS) | set(linked.V3), "MCP journey drift")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver", type=Path)
    parser.add_argument("--out", type=Path, help="retain the rehearsal in a new directory")
    args = parser.parse_args()
    if args.out:
        ARCHIVE = args.out
        ARCHIVE.mkdir()
    main(args.solver)
