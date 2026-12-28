"""End-to-end Boardman composition audit with no Lean or network dependency.

python3 -IB companions/solver/tests/test_composition_boardman.py /path/to/encabulator-solver
"""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "companions/solver/examples"
B61, B71, B82 = "boardman_6_1_v1", "boardman_7_1_v1", "boardman_8_2_v1"
LIMIT = "boardman_whole_limit_v1"
CROSS, DIRECT = "whole_w_crossing_v1", "whole_w_direct_v1"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, ROOT / path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


composer = load(Path("companions/discovery/composition.py"))
# A second verifier instance receives only the question and the exported proof.
review = load(Path("verification/check_composition.py"))


def need(test, message):
    if not test:
        raise ValueError(message)


def rejects(f, *args):
    try:
        f(*args)
    except (ValueError, RuntimeError) as error:
        if isinstance(error, RuntimeError) and "error" not in str(error):
            raise
        return
    raise ValueError(f"{f.__name__} accepted an invalid derivation")


def bar(left, right, degree=(0, 0, 0)):
    return dict(module="Q", domain="N", degree=list(degree), left=left, right=right)


def request(item, target="colimit", rule=B82, strategies=(CROSS, DIRECT)):
    q = json.loads((EXAMPLES / "composition/indexed_couple.json").read_bytes())
    s = q["objects"]["subject"]
    if item is not None:
        s["couple"]["bars"] = [item]
    s["target"] = target
    q["objective"]["required_rule"] = rule
    q["policy"]["allowed_operations"] = [rule, *strategies] if rule == B82 else [rule]
    return q


def positive(native, q, strategy, theorem="8.2"):
    answer = composer.solve(q, native)
    need(answer["status"] == "checked" and answer["objective_met"], str(answer["missing"]))
    proof = json.loads(json.dumps(answer["proof"]))
    verdict = review.check(q, proof)
    need(verdict == answer["verification"] and verdict["formal"] is False, "independent replay")
    choice = proof["candidate"]
    other = native("composition", "check", dict(request=q, candidate=choice))
    need(other["strategy"] == choice["strategy"] == strategy, "wrong proof route")
    scope = q["objective"]["scope"]
    claim = verdict["conclusion"]
    need(other["conclusion"] == claim and verdict["scope"] == scope, "changed theorem result")
    need(claim["strong_convergence"] and claim["boardman_applied"] and claim["conditional"]
         and claim["theorem"] == theorem and claim["target"] == q["objects"]["subject"]["target"],
         "wrong theorem or target")
    premises = ["exact", "target"] + (["cycles"] if theorem != "6.1" else [])
    if theorem == "8.2":
        premises.append("w")
        need(claim["obstruction_route"] == strategy, "competing W route")
    nodes = choice["nodes"]
    need([n["id"] for n in nodes] == [*premises, "root"]
         and [edge["id"] for edge in nodes[-1]["parents"]] == premises, "wrong joint premises")
    return proof


def blocked(native, q, *reasons):
    answer = composer.solve(q, native)
    need(answer["status"] == "open" and not answer["objective_met"] and
         answer["proof"] is None and answer["verification"] is None, "false theorem closure")
    need(set(reasons) == set(answer["missing"]), f"wrong blockers {answer['missing']}")


def leaf(native, goal, scope, expected):
    req = dict(goal=goal, mode="auto", objective=dict(scope=scope, allowed_assumptions=[],
               conclusion=expected), limits=dict(max_attempts=2, max_bits=65536,
               construct_work=10000000, replay_work=100000))
    answer = native("solver", "solve", req)
    claim, _ = review.load("check_solver").check(goal, answer["evidence"], 65536)
    need(answer["objective_met"] and claim == answer["conclusion"], "legacy leaf replay")
    return answer["evidence"]


def diagnostic(native, item, expected):
    goal = dict(format="encabulator/solver-goal-v1", kind="convergence.whole_obstruction",
                method="convergence_whole_obstruction", data=dict(grading="cohomological", bars=[item]))
    return leaf(native, goal, "couple_obligation", {"W_zero": expected})["result"]["proof"]["facts"]


def countermodels(native):
    dying = bar([0, 0, 0], [0, 1, 0])
    diagonal = bar([0, -1, 0], [0, 1, 0])
    folded = dict(model="boardman_fold", completion="product")
    killed = diagnostic(native, dying, True)
    survives = diagnostic(native, diagonal, False)
    need(killed["rows"][0]["inner_lim1"] == survives["rows"][0]["inner_lim1"] == "product_mod_sum"
         and killed["rows"][0]["outer_map"] == "killed_at_lower_endpoint"
         and survives["rows"][0]["outer_map"] == "cofinal_isomorphisms", "inner versus outer W")
    # Vanishing W alone cannot settle the cycle condition.
    blocked(native, request(dying, "limit"), "RE_zero")
    blocked(native, request(diagonal, "limit"), "W_zero", "W_zero_by_crossing")
    blocked(native, request(dying, "limit", LIMIT), "RE_zero")
    blocked(native, request(diagonal, "colimit", LIMIT), "limit_target")
    q = request(diagonal, "limit", LIMIT)
    goal = dict(format="encabulator/solver-goal-v1", kind="convergence.strong",
                method="convergence_boardman",
                data=dict(couple=q["objects"]["subject"]["couple"],
                          target="limit", theorem="auto", obstruction="auto"))
    auto = leaf(native, goal, "presented_convergence",
                dict(strong_convergence=True, theorem="whole_limit"))
    need("RA_infty_zero" not in auto["result"]["conclusion"], "auto claimed the conjunction")
    proof = positive(native, q, "whole_limit", "whole_limit")
    result = proof["candidate"]["nodes"][-1]["evidence"]["result"]
    facts = result["proof"]["facts"]["couple"]
    need(facts["W_zero"] is False and facts["derived_limit_zero"] is False and
         "RA_infty_zero" not in result["conclusion"], "strong-only limit scope")
    wrong = deepcopy(q)
    wrong["objects"]["subject"]["target"] = "colimit"
    rejects(review.check, wrong, proof)
    rejects(native, "composition", "check", dict(request=wrong, candidate=proof["candidate"]))
    q["objective"]["required_rule"] = None
    q["policy"]["allowed_operations"] += [B61, B71, B82, CROSS, DIRECT]
    positive(native, q, "whole_limit", "whole_limit")
    facts = diagnostic(native, folded, False)
    need(facts["RE_zero"] and facts["derived_limit_zero"] and
         not facts["filtration"]["colimit"]["hausdorff"], "completed fold")
    blocked(native, request(folded), "W_zero", "W_zero_by_crossing")
    whole = bar(None, None)
    tail = bar(None, [0, 1, 0])
    need(not diagnostic(native, whole, True)["filtration"]["colimit"]["hausdorff"], "whole line")
    need(not diagnostic(native, tail, True)["filtration"]["colimit"]["complete"], "incomplete sum")
    blocked(native, request(whole), "A_infty_zero")
    blocked(native, request(tail), "RA_infty_zero")


def tamper(native, q, proof, others):
    def reject(copy):
        # Re-seal all inference edges after the mutation. Check the actual
        # premise, including the case of another valid certificate.
        nodes = copy["candidate"]["nodes"]
        pins = {n["id"]: review.digest(n) for n in nodes[:-1]}
        for edge in nodes[-1]["parents"]:
            edge["receipt_sha256"] = pins[edge["id"]]
        rejects(review.check, q, copy)
        rejects(native, "composition", "check", dict(request=q, candidate=copy["candidate"]))

    for i, ev in others:
        changed = deepcopy(proof)
        original = changed["candidate"]["nodes"][i]["evidence"]
        # Rebinding hashes must not convert a foreign tower into this one.
        changed["candidate"]["nodes"][i]["evidence"] = deepcopy(ev)
        resealed = changed["candidate"]["nodes"][i]["evidence"]
        resealed["goal_sha256"] = original["goal_sha256"]
        for key in ("subject_sha256", "couple_sha256"):
            if key in original["result"]["proof"]:
                resealed["result"]["proof"][key] = original["result"]["proof"][key]
        reject(changed)
    for action in ("drop", "reverse", "role", "swap"):
        changed = deepcopy(proof)
        edges = changed["candidate"]["nodes"][-1]["parents"]
        if action == "drop":
            edges.pop()
        elif action == "reverse":
            edges.reverse()
        elif action == "role":
            edges[0]["role"] = "hint"
        else:
            edges[1]["id"] = edges[0]["id"]
        reject(changed)


def qualify(binary):
    native = composer.backend(str(Path(binary).resolve()))
    exiting = bar(None, [-2, -1, 0])
    entering = bar([2, 1, 0], None)
    exit_goal = request(exiting, rule=B61)
    enter_goal = request(entering, "limit", B71)
    exit_proof = positive(native, exit_goal, "exiting", "6.1")
    enter_proof = positive(native, enter_goal, "entering", "7.1")
    blocked(native, request(exiting, rule=B71), "entering")
    blocked(native, request(entering, "limit", B61), "exiting")
    blocked(native, request(exiting, "limit"), "A_minus_infty_zero")
    blocked(native, request(entering, "colimit"), "A_infty_zero")
    # Both targets work on this grid, so a valid premise for the opposite
    # target is an especially important rejection test.
    crossing = request(None, strategies=[CROSS])
    direct = request(None, strategies=[DIRECT])
    first = positive(native, crossing, "crossing")
    second = positive(native, direct, "direct")
    opposite = positive(native, request(None, "limit"), "crossing")
    blocked(native, request(None, strategies=[]), CROSS, DIRECT)
    no_instance = request(None)
    no_instance["objective"]["formal"] = True
    blocked(native, no_instance, "formal_instance")
    # Failing support checks must leave the whole-plane choice available.
    auto = request(None)
    auto["objective"]["required_rule"] = None
    auto["policy"]["allowed_operations"] += [B61, B71]
    positive(native, auto, "crossing")
    auto["policy"]["preferred_strategies"] = ["entering", "direct"]
    positive(native, auto, "direct")
    # Force the indexed arithmetic well beyond finite filtered-lift pages.
    n = 10**6
    large = request(bar([0, -1, 0], [0, 0, 1], (0, 1, 0)))
    large["objects"]["subject"]["couple"]["probes"] = [
        dict(bar=0, n=n, s=-n-1, page=n*n+n+1, depth=n*n)]
    distant = positive(native, large, "crossing")
    evidence = distant["candidate"]["nodes"][0]["evidence"]
    probe = evidence["result"]["proof"]["facts"]["probes"][0]
    need(probe["d_r"] == 1 and not probe["E_next"], "failed distant differential")
    family = json.loads((EXAMPLES / "composition/filtered_family.json").read_bytes())
    blocked(native, family, "formal_checker")
    family["objective"]["formal"] = False
    for op, method in ((CROSS, "crossing"), (DIRECT, "direct")):
        family["policy"]["allowed_operations"] = [B82, op]
        positive(native, family, method)
    family["objects"]["subject"]["source"]["levels"][1][2] = 0
    rejects(composer.solve, family, native)
    countermodels(native)

    foreign = [n["evidence"] for n in distant["candidate"]["nodes"]]
    others = [(i, foreign[i]) for i in range(4)] + [
        (1, opposite["candidate"]["nodes"][1]["evidence"]),
        (3, second["candidate"]["nodes"][3]["evidence"])]
    # Existing direct translated answers remain narrower than a theorem.
    for method in ("boardman_half", "boardman_whole"):
        g = json.loads((EXAMPLES / "homological" / (method+".json")).read_bytes())
        if method == "boardman_whole":
            g["compute_W"] = True
        old = leaf(native, g, "tower_diagnostic",
                   {"translated_strong": True, "boardman_applied": False})
        others.append((-1, old))
    tamper(native, crossing, first, others)
    tamper(native, exit_goal, exit_proof, [(0, foreign[0])])
    tamper(native, enter_goal, enter_proof, [(2, foreign[2])])
    print("PASS Boardman composition 6.1, 7.1, 8.2, wholeLimit, both targets, alternative W proofs, "
          "countermodels, distant pages and independent adversarial replay")


if __name__ == "__main__":
    qualify(sys.argv[1])
