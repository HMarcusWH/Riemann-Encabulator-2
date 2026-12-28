"""Verify the completion-first policy and measure a separate challenge set.

python -IB companions/solver/tests/completion_campaign.py /path/to/encabulator-solver

The bounded reference tries each admissible first strategy with its own full
allocation. It compares verified completions, then attempts, replay work and
proof bytes. Its time includes every try. No comparison changes the subject,
objective, allowed operations or limits. There is no global optimality claim.
"""
from collections import Counter
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "companions/solver/examples"
SPEC = spec_from_file_location("composition", ROOT / "companions/discovery/composition.py")
c = module_from_spec(SPEC)
SPEC.loader.exec_module(c)
v = c.v
ARMS = ("incumbent", "direct_when_available", "completion_first", "bounded_reference")


def need(test, why):
    if not test:
        raise AssertionError(why)


def rejects(function, *args):
    try:
        function(*args)
    except (ValueError, RuntimeError) as exc:
        need("panicked" not in str(exc), exc)
        return
    raise AssertionError("an invalid change was accepted")


def budget_probe(native):
    # Construct this proof directly from u+v=1, v=1. In particular no native
    # hint, rewritten request, or widened limit explains v1's missed proof.
    q = c.read(BASE/"composition.json")
    q["limits"]["max_attempts"] = 2
    s = v.validate(q)
    joint, direct = c.plan(q, native)["alternatives"]
    need(joint["strategy"] == "joint" and direct["nodes"] == 1, "v1 order")
    goal = v.questions(q, s, direct)["root"]
    keys, mat, (rhs,), _ = v.load("check_solver").compile_rows(goal)
    lin = v.load("check_linear")
    leaf = dict(format="encabulator/linear-certificate-v1", kind="solve",
                certificate=dict(solution=[[1, "1"]], witness=None),
                matrix_sha256=lin.Matrix(mat).digest(),
                rhs_sha256=lin.sha256(lin.sparse_text(lin.vector(rhs, mat["rows"]))))
    ev = dict(format="encabulator/relation-member-v1", goal_sha256=v.digest(goal),
              row_keys_sha256=v.digest(keys), leaf=leaf)
    node = dict(id="root", method="q_sparse", goal_sha256=v.digest(goal), parents=[], evidence=ev)
    proof = dict(format="encabulator/composition-proof-v1", request_sha256=v.digest(q),
                 subject_sha256=v.digest(s), registry_sha256=v.digest(v.REGISTRY),
                 checker_sha256=v.checker_identity(s["kind"]), plan_sha256=v.digest(direct),
                 formal_receipt=None, candidate=dict(rule="q_sparse", strategy="direct", nodes=[node]))
    need(v.check(q, proof)["objective_met"], "independent direct proof")
    need(c.solve(q, native)["status"] == "open", "v1 checkpoint")
    q["policy"]["version"] = 2
    answer = c.solve(q, native)
    good = answer["proof"]
    need(good["candidate"] == proof["candidate"] and answer["work"]["attempts"] == 1, "v2 direct")
    rejects(v.check, q, proof)
    for pin in (key for key in good if key.endswith("_sha256")):
        rejects(v.check, q, dict(good, **{pin: "0"*64}))
    bad = deepcopy(good)
    bad["candidate"]["nodes"][0]["evidence"]["leaf"]["certificate"]["solution"] = [[0, "1"]]
    rejects(v.check, q, bad)
    rejects(native, "composition", "check", dict(request=q, candidate=bad["candidate"]))
    forced = deepcopy(q)
    forced["objective"]["required_rule"] = "same_coefficients_v1"
    rejects(v.check, forced, dict(good, request_sha256=v.digest(forced)))
    rejects(native, "composition", "check", dict(request=forced, candidate=good["candidate"]))
    for member in (True, False):
        item = deepcopy(q)
        if not member:
            item["objects"]["panels"]["rows"][1].update(coefficients=["1", "1"], rhs="2")
        for rule in (None, "q_sparse", "same_coefficients_v1"):
            item["objective"]["required_rule"] = rule
            for cap in range(1, 5):
                item["limits"]["max_attempts"] = cap
                result, state = c.run(item, native, None)
                forced = rule == "same_coefficients_v1"
                if forced and cap == 2:
                    need(len(state["leaves"]) == 2, "joint checkpoint")
                    larger = deepcopy(item)
                    larger["limits"]["max_attempts"] = 4
                    again, _ = c.run(larger, native, None, state)
                    fresh = c.solve(larger, native)
                    need(again["proof"] == fresh["proof"] and again["missing"] == fresh["missing"],
                         "resume disagrees with fresh search")
                if forced and (cap < 4 or not member):
                    need(result["status"] == "open" and result["proof"] is None, "joint required")
                else:
                    check = result["verification"]
                    need(check["conclusion"]["member"] is member and rule in (None, check["rule"]),
                         "wrong decision or rule")
    for key, limit in (("construct_work", 40), ("replay_work", 60), ("max_result_bytes", 3000)):
        tight = deepcopy(q)
        tight["limits"].update(max_attempts=8, **{key:limit})
        tight["policy"]["preferred_strategies"] = ["joint"]
        result = c.solve(tight, native)
        need(result["verification"]["rule"] == "q_sparse" and len(v.raw(result)) <=
             tight["limits"]["max_result_bytes"], "lost the affordable full-system proof")
    for name in ("indexed_couple", "filtered_family"):
        question = c.read(BASE/("composition/"+name+".json"))
        question["policy"]["version"] = 2
        c.plan(question, native)  # Requires exact native and independent agreement.


def challenges():
    # Keep these synthetic out-of-fixture questions separate from the 48.
    for cap in (1, 2, 3, 5):
        for conflict in (False, True):
            req = c.read(BASE/"composition.json")
            req["limits"]["max_attempts"] = cap
            rows = req["objects"]["panels"]["rows"]
            rows[0].update(coefficients=["-7", "3"], rhs="11")
            rows[1].update(coefficients=["14", "-6" if conflict else "-5"], rhs="-17")
            yield f"panels-{cap}-{conflict}", req, "obstruction" if conflict else "proof"
    req = c.read(BASE/"composition.json")
    req["objects"]["panels"].update(variables=["v", "u"], rows=[
        dict(id="left", coefficients=["3", "-7"], rhs="11"),
        dict(id="right", coefficients=["-5", "14"], rhs="-17")])
    yield "basis-permutation", req, "proof"
    yield "repeat", deepcopy(req), "proof"
    for rhs in ("-3", "-4"):
        req = c.read(BASE/"composition/presented_map.json")
        req["objects"]["subject"]["rhs"] = ["1", rhs]
        yield "signed"+rhs, req, "proof" if rhs == "-3" else "obstruction"
    for support in ("sum", "product"):
        req = c.read(BASE/"composition/parametric.json")
        req["objects"]["family"].update(assembly=support, variables=[],
            law=dict(type="shift", successor=[1, 2, 1], weights=[0, -2, 5],
                     q=[1, 7, 11], d=[10, 4, 17], block="pivot"))
        yield "shift-"+support, req, "obstruction" if support == "sum" else "proof"
    req = c.read(BASE/"conditions/shear_squares.json")
    req["objects"]["family"].update(variables=["rate"], law=dict(type="shear", zeros=dict(kind="squares"),
        shear=[[17, ["n", "rate"]], [-4, []]]))
    yield "unbounded-gaps", req, "proof"
    req = c.read(BASE/"conditions/block_n.json")
    polynomial = [[3, ["p"]], [-30001, []], [1, ["n", "q"]], [-9234, ["n"]]]
    req["objects"]["family"].update(variables=["p", "q"],
        law=dict(type="polynomial", head=[], tails=[[[polynomial]]]))
    yield "remote-linear-witness", req, "proof"
    unavailable = deepcopy(req)
    unavailable["objective"]["formal"] = True
    yield "absent-theorem", unavailable, "withheld"
    invalid = deepcopy(req)
    invalid["objects"]["family"]["variables"].append("p")
    yield "duplicate-variable", invalid, "invalid"
    req = deepcopy(req)
    req["objects"]["family"]["law"]["tails"][0][0][0][1][0] = -30000
    yield "no-found-witness", req, "unknown"
    req = c.read(BASE/"conditions/crossing.json")
    req["objects"]["family"]["law"]["successors"] = [[2], [2], [3], []]
    yield "missing-coverage", req, "withheld"
    req = deepcopy(req)
    req["objects"]["family"]["law"]["successors"][3] = [1]
    yield "no-strict-potential", req, "unknown"


def run_case(name, request, arm, native):
    if name == "duplicate-variable":
        rejects(v.validate, request)
        rejects(native, "composition", "plan", request)
        return "invalid", 0, 0, 0, False
    options = [a for a in v.options(request, v.validate(request)) if not a["missing"]]
    strategies = [a["strategy"] for a in options]
    hints = [None]
    if arm == "bounded_reference":
        hints = strategies or hints
    elif arm == "direct_when_available" and "direct" in strategies:
        hints = ["direct"]
    choices = []
    for hint in hints:
        q = deepcopy(request)
        if hint:
            q["policy"]["preferred_strategies"] = [hint]
        if arm == "completion_first":
            q["policy"]["version"] = 2
        answer = c.solve(q, native)
        need(answer["request_sha256"] == v.digest(q) and
             len(v.raw(answer)) <= q["limits"]["max_result_bytes"], name)
        proof = answer["proof"]
        if proof:
            checked = v.check(q, proof)
            need(checked == answer["verification"] and checked["scope"] == request["objective"]["scope"]
                 and checked["assumptions"] == [] and checked["formal"] == request["objective"].get("formal", False),
                 "silent scope change "+name)
            claim = checked["conclusion"]
            status = "proof" if checked["objective_met"] else "obstruction"
            if claim.get("status") == "empty":
                status = "obstruction"
            if claim.get("obligations"):
                need(claim["obligations"] == ["differential_coverage"], name)
                status = "withheld"
            if name == "remote-linear-witness":
                need(claim["satisfying"] == {"p":10000, "q":9234}, "wrong linear witness")
            need(status in ("withheld", "proof", "obstruction"), name)
        else:
            need(answer["status"] == "open" and not answer["objective_met"], name)
            status = "withheld" if "formal_instance" in answer["missing"] else "unknown"
        w = answer["work"]
        cost = (not proof, w["attempts"], w["replay"] + w.get("structural_replay", 0), len(v.raw(proof)))
        choices.append((cost, status, bool(proof and checked["formal"])))
    (_, trials, review, size), outcome, formal = min(choices)
    return outcome, trials, review, size, formal


def peak():
    try:
        import resource
    except ImportError:
        return None
    scale = 1024 if sys.platform == "darwin" else 1
    return dict(driver=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//scale,
                child=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss//scale)


def measure(arm, binary):
    native = c.backend(Path(binary).resolve())
    times, outcomes = [], {}
    reviews = trials = proofs = formal = 0
    for name, q, expected in challenges():
        start = perf_counter_ns()
        status, attempts, replay, size, lean = run_case(name, q, arm, native)
        times.append((perf_counter_ns()-start)/1e6)
        need(status == expected or (status == "unknown" and expected in ("proof", "obstruction")),
             f"{name}: got {status}, expected {expected}")
        trials += attempts
        reviews += replay
        proofs += size
        formal += int(lean)
        outcomes[name] = status
    return dict(counts=dict(Counter(outcomes.values())), outcomes=outcomes, formal_checks=formal,
                attempts=trials, native_and_structural_replay=reviews, proof_bytes=proofs,
                median_ms=round(median(times), 3), p95_ms=round(sorted(times)[(95*len(times)-1)//100], 3),
                peak_kib=peak())


def main(binary):
    budget_probe(c.backend(Path(binary).resolve()))
    runs = {arm:json.loads(subprocess.check_output([sys.executable, "-IB", __file__, binary, arm]))
            for arm in ARMS}
    reference = runs["bounded_reference"]["outcomes"]
    for row in runs.values():
        row["missed_affordable"] = sum(row["outcomes"][k] == "unknown" and v in ("proof", "obstruction")
                                        for k, v in reference.items())
    need(runs["completion_first"]["missed_affordable"] == 0, "lost a bounded completion")
    need(runs["incumbent"]["missed_affordable"] > 0, "budget probe ceased to distinguish policies")
    return dict(format="encabulator/completion-campaign-v1", cases=len(reference),
                false_claims=0, scope_changes=0, offline_only=0, arms=runs,
                scope="Offline CLI, no formal or MCP-only comparisons. Bounded costs refer to the selected run.")


if __name__ == "__main__":
    print(json.dumps(measure(sys.argv[2], sys.argv[1]) if len(sys.argv) == 3 else main(sys.argv[1]),
                     sort_keys=True))
