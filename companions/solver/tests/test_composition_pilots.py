"""Run with python3 -IB companions/solver/tests/test_composition_pilots.py SOLVER."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "companions/solver/data/pilots"
DISCOVERY = ROOT / "companions/discovery"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(obj):
    s = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256((s + "\n").encode()).hexdigest()


review = load(ROOT / "verification/check_composition_pilots.py")
solver = load(ROOT / "verification/check_solver.py")
outer = load(ROOT / "verification/check_composition.py")


def subject(name):
    return json.loads((DATA / (name + ".json")).read_bytes())


def reject(f, *args):
    try:
        f(*args)
    except ValueError:
        return
    raise AssertionError(f"{f.__name__} accepted a negative control")


def mutate(obj, path, value):
    out = deepcopy(obj)
    p = out
    for part in path[:-1]:
        p = p[part]
    p[path[-1]] = value
    return out


def native(goal, scope="finite_complex", conclusion=None):
    req = dict(goal=goal, mode="auto",
               objective=dict(scope=scope, conclusion=conclusion or {"type": goal["method"]},
                              allowed_assumptions=[]),
               limits=dict(construct_work=100000, replay_work=100000, max_bits=4096, max_attempts=1))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "request.json"
        path.write_text(json.dumps(req))
        result = json.loads(subprocess.check_output([sys.argv[1], "solve", "--request", path]))
    solver.check(goal, result["evidence"])
    return result["evidence"]


def run(cli_producer):
    records = []
    api = load(DISCOVERY / "composition.py")
    backend = api.backend(str(Path(sys.argv[1]).resolve()))

    def make(s, predicate, **limits):
        path = ROOT / "companions/solver/examples/composition" / (s["kind"] + ".json")
        request = json.loads(path.read_bytes())
        assert request["objects"]["subject"] == subject(s["kind"])
        request["objects"]["subject"] = s
        request["limits"].update(limits)
        answer = api.solve(request, backend)
        assert answer["status"] == "checked" and answer["objective_met"] is True, answer
        proof, result = answer["proof"], answer["verification"]["conclusion"]
        nodes = proof["candidate"]["nodes"]
        assert nodes[-1]["id"] == "root" and nodes[-1]["evidence"] == result
        evidence = {n["id"]: n["evidence"] for n in nodes[:-1]}
        assert list(evidence) == list(review.goals(s))
        assert result["type"] == predicate and result["subject_sha256"] == digest(s)
        assert result["inherited_assumptions"] == []
        reject(review.check, s, dict(evidence, extra={}))
        for key in evidence:
            reject(review.check, s, {k: v for k, v in evidence.items() if k != key})
        reject(review.validate, dict(s, assumptions=["unproved"]))
        reject(outer.check, mutate(request, ["objective", "scope"], "global"), proof)
        reject(outer.check, request, mutate(proof, ["candidate", "nodes", -1, "parents"], []))
        reject(outer.check, request, mutate(proof, ["candidate", "nodes", 0, "method"], "foreign"))
        records.append([request, proof, answer["verification"]])
        return evidence, result

    # Direct independent solver questions and the hand-wired adjacent pair.
    s = subject("filtered_pages")
    ev, result = make(s, "page_target")
    # Invalid evidence from an otherwise available provider is a failed
    # check, never a recoverable missing premise.
    def corrupt(provider, action, arg):
        answer = backend(provider, action, arg)
        if provider == "solver":
            answer["evidence"]["goal_sha256"] = "0"*64
        return answer

    try:
        api.solve(records[-1][0], corrupt)
    except api.InvalidEvidence:
        pass
    else:
        raise AssertionError("corrupt provider did not fail verification")
    # Future mixed-provider choices cannot be executed on separate full budgets.
    planned = api.plan(records[-1][0], backend)
    planned["alternatives"].append(dict(planned["alternatives"][0], engine="rust"))
    for alternatives in (planned["alternatives"], list(reversed(planned["alternatives"]))):
        with patch.object(api, "plan", return_value=dict(planned, alternatives=alternatives)):
            blocked = api.solve(records[-1][0], None)
        assert blocked["status"] == "open" and blocked["missing"] == ["shared_provider_reservation"]
        assert blocked["work"]["attempts"] == 0
    examples = ROOT / "companions/solver/examples/homological"
    first = json.loads((examples / "filtered_lifts.json").read_bytes())
    target = json.loads((examples / "bounded_filtration.json").read_bytes())
    target.update(complex=first["complex"], filtration=first["filtration"])
    hand = {"page": native(first), "next": native(dict(first, page=3)), "target": native(target)}
    assert hand["page"]["result"]["proof"]["target"] == hand["next"]["result"]["proof"]["source"]
    assert hand["target"]["result"]["conclusion"]["target_dimension"] == 0
    assert review.check(s, hand) == result and result["differential_rank"] == 1
    for bad in (dict(s, basis=["y", "x"]), dict(s, filtration=[1, 3]),
                mutate(s, ["complex", "d", 0, 1], "-1"), dict(s, page=3)):
        # These are legitimate new questions, never valid substitutions.
        if bad["basis"] == s["basis"]:
            reject(review.check, bad, ev)
        else:
            assert review.check(bad, ev)["subject_sha256"] != result["subject_sha256"]
    reject(review.validate, dict(s,basis=["x","x"]))
    reject(review.check, s, dict(ev, page=ev["next"], next=ev["page"]))
    # The same rank, dimensions and verdict under a different differential.
    other = native(mutate(first, ["complex", "d", 0, 1], "-1"))
    assert other["result"]["conclusion"] == ev["page"]["result"]["conclusion"]
    reject(review.check, s, dict(ev, page=other))
    other["goal_sha256"] = digest(first)
    reject(review.check, s, dict(ev, page=other))

    s = dict(s, basis=["x", "y", "z"], filtration=[0, 2, 0],
             complex=dict(grading="cochain", degrees=[0, 1, 1],
                          d=[["0", "1", "0"], ["0"]*3, ["0"]*3]))
    ev, result = make(s, "page_target")
    assert result["target_basis"] == [["0", "0", "1"]] and result["comparison"] == [["1"]]
    for key, path in (("target", ["comparison", 0, 0]), ("page", ["transition", 0, 0]),
                      ("next", ["source", "lifts", 0, 2]),
                      ("page", ["target", "denominators", 0, 1])):
        reject(review.check, s, mutate(ev, [key, "result", "proof", *path], "-1"))

    # dx = 2a + b, with a in the same level as x. Over Q the first
    # differential removes x. Over F_2 it survives to hit b on page two.
    delayed = dict(s, filtration=[0, 0, 2],
                   complex=dict(s["complex"], d=[["0", "2", "1"], ["0"]*3, ["0"]*3]))
    rational, q = make(delayed, "page_target")
    modular = dict(delayed, ring="F_p", prime=2)
    ev, mod = make(modular, "page_target")
    assert q["differential_rank"] == 0 and mod["differential_rank"] == 1
    assert q["target_basis"] == [["0", "1", "0"]] and q["comparison"] == [["-2"]]
    assert mod["target_basis"] == [["0", "1", "0"]] and mod["comparison"] == [["1"]]
    reject(review.check, modular, dict(ev, target=rational["target"]))
    reject(review.check, dict(modular, prime=3), ev)
    reject(review.check, modular, mutate(ev, ["page", "result", "proof", "source", "d", 0, 2], "3"))
    for bad in (dict(delayed, prime=2), dict(delayed, ring="F_p"), dict(modular, prime=4),
                dict(modular, prime=True), dict(modular, prime=65537), dict(delayed, ring="Z"),
                mutate(modular, ["complex", "d", 0, 1], "1/2")):
        reject(review.validate, bad)

    # Cover the reported 35-generator size and the new upper boundary.
    for n in (35, 36, 37):
        padded = dict(modular, basis=[f"x{i}" for i in range(n)], filtration=[0, 0, 2]+[0]*(n-3),
                      complex=dict(grading="cochain", degrees=[0, 1, 1]+[0]*(n-3),
                                   d=[["0", "2", "1"]+["0"]*(n-3)] + [["0"]*n]*(n-1)))
        if n == 37:
            reject(review.validate, padded)
            continue
        _, result = make(padded, "page_target", construct_work=40_000_000, replay_work=40_000_000)
        assert result["differential_rank"] == 1 and result["target_dimension"] == n - 2

    s = subject("model_orbit")
    ev, result = make(s, "zero_tail")
    assert result["start"] == 2 and result["window"] == ["0", "0"]
    assert result["scope"] == "given_initial_state"
    # Direct multiplication gives A²=0. Assemble both law certificates by
    # hand, without consulting either the producer or a recurrence search.
    m = s["model"]
    assert m == dict(matrix=[["0", "1"], ["0", "0"]], output=["1", "0"], initial=["0", "1"])
    taps = ["0", "0", "1"]
    hand = {}
    for key, scope, model in (("law", "all_states", dict(matrix=m["matrix"], output=m["output"])),
                              ("orbit", "given_initial_state", m)):
        q = dict(format="encabulator/recurrence-route-problem-v1", model=model, scope=scope,
                 degree_cap=2, stored=[taps])
        # The recurrence protocol hashes compact JSON without a final newline.
        binding = sha256(json.dumps(q, separators=(",", ":"), sort_keys=True).encode()).hexdigest()
        hand[key] = dict(format="encabulator/recurrence-route-v1", scope=scope, law=dict(taps=taps),
                         problem_sha256=binding, assumptions=[])
    window = dict(kind="orbit.zero_window", model=m, basis=["x", "y"], ring="Q", taps=taps, start=2)
    hand["window"] = dict(goal_sha256=digest(window), values=["0", "0"])
    assert review.check(s, hand) == result and hand == ev
    for bad in (dict(s, start=True), dict(s, start=-1), dict(s, start=65), dict(s, taps=["1"]),
                dict(s, taps=["0", "0"]), dict(s, taps=["00", "1"]), dict(s, samples=["0"]),
                dict(s, scope="all_states"), mutate(s, ["model", "matrix", 0, 0], "1025")):
        reject(review.validate, bad)
    for bad in (dict(s, start=3), mutate(s, ["model", "initial", 1], "0"),
                mutate(s, ["model", "output", 0], "-1")):
        reject(review.check, bad, ev)
    for path, replacement in ((["law", "scope"], "samples"), (["law", "assumptions"], ["sample"]),
                              (["law", "law"], dict(numerator=["0"], denominator=["1"])),
                              (["orbit", "law", "taps"], ["1"]), (["window", "values"], ["0"])):
        reject(review.check, s, mutate(ev, path, replacement))
    # Rebinding the window digest to time one still leaves a nonzero term.
    early = dict(s, start=1)
    reject(cli_producer.build, early, native)
    exempt = deepcopy(records[-1][0])
    exempt["objects"]["subject"] = early
    failed = api.solve(exempt, backend)
    assert failed["status"] == "open" and failed["proof"] is None and not failed["objective_met"]
    assert failed["trace"][-1]["reason"] == "missing_premise"
    for values in (["0", "0"], ["1", "0"]):
        spoof = dict(goal_sha256=digest(dict(window, start=1)), values=values)
        reject(review.check, early, dict(ev, window=spoof))
    # A true orbit-specific law cannot discharge the all-state slot.
    special = dict(s, model=dict(m, initial=["0", "0"]), taps=["0", "1"])
    reject(cli_producer.build, special, native)
    # A non-nilpotent system with a zero orbit and an explicit all-state law.
    scalar = dict(s, model=dict(matrix=[["2"]], output=["1"], initial=["0"]),
                  basis=["x0"], taps=["-2", "1"], start=64)
    assert make(scalar, "zero_tail")[1]["window"] == ["0"]

    s = subject("dual_sequence")
    ev, result = make(s, "additive_relation")
    assert result["relation"] == ["-2", "1"] and result["generators"] == ["line", "dual"]
    for bad in (dict(s, generators=["line", "other"]), dict(s, basis=["epsilon", "one"]),
                dict(s, degree=1), dict(s, complete=True), dict(s, projection=[["0"], ["1"]])):
        reject(review.validate, bad)
    reject(review.check, s, mutate(ev, ["presentation", "result", "proof", "relations", 0, 0], "2"))
    # Both sections split the same projection. Only the original coordinates
    # are shared by all three certificates.
    alternate = deepcopy(ev)
    p = alternate["field"]["result"]["proof"]
    p.update(section=[["1", "1"]], line_basis=[["0", "1"], ["1", "1"]])
    solver.check(review.goals(s)["field"], alternate["field"])
    reject(review.check, s, alternate)
    q = review.goals(s)["presentation"]
    wrong = dict(q, generators=["line", "other"], exact=[dict(q["exact"][0], middle="other")])
    other = native(wrong, "finite_presentation")
    assert other["result"]["conclusion"] == ev["presentation"]["result"]["conclusion"]
    reject(review.check, s, dict(ev, presentation=other))

    s = subject("dual_action")
    ev, result = make(s, "page_product")
    assert result["unrestricted"] is False and result["page"] == 1
    assert result["binary"] == [["1", "0"], ["0", "1"], ["0", "1"], ["0", "0"]]
    for bad in (dict(s, ring="F2"), dict(s, arity=4), dict(s, filtration=[0, 0]),
                dict(s, unrestricted=True), dict(s, degree=True)):
        reject(review.validate, bad)
    product = ["action", "result", "proof", "page_product"]
    reject(review.check, s, mutate(ev, product + ["binary"], []))
    reject(review.check, s, mutate(ev, product + ["binary", 3], ["1", "0"]))
    reject(review.check, s, mutate(ev, ["action", "result", "conclusion", "unrestricted"], True))
    odd = dict(s, algebra="interval_cochains", basis=["left", "right", "edge"],
               filtration=[0, 0, 0], arity=2, page=0)
    ev, result = make(odd, "page_product")
    assert result["binary"][7] == ["0", "0", "1"]
    # The signed cup-one identity on an edge detects a reversed sign.
    action = review.goals(odd)["action"]
    for goal in (mutate(action, ["operations", 1, 8, 2], "-1"), dict(action, operations=[])):
        reject(solver.check, goal, dict(ev["action"], goal_sha256=digest(goal)))

    s = subject("weil_export")
    ev, result = make(s, "finite_positivity")
    assert result["bridge"] == "weil_export" and result["dimension"] == 9
    # Direct graph replay of the hand-authored analysis example and independent
    # proof-v1 replay on the checked-in finite proposition.
    graph = sys.modules["proof_graph"]
    plan = json.loads((DISCOVERY / "analysis/examples/graph-weil.goal.json").read_bytes())
    proof = dict(format=graph.EVIDENCE, target=graph._prepare_plan(plan)[2],
                 proofs=dict(source=ev["source"]["proofs"]["source"], floor=ev["bracket"]["floor"]))
    assert graph.verify(plan, proof)["claim_sha256"] == result["bracket_sha256"]
    statement = json.loads((DATA / "weil/statement.json").read_bytes())["statement"]
    load(ROOT / "verification/check_proof_v1.py").replay(ev["matrix"], statement)
    assert result["statement_sha256"] == digest(statement)
    for bad in (dict(s, slack="1/2"), mutate(s, ["source", "aperture"], "12"),
                mutate(s, ["bracket", "lower"], "0")):
        reject(review.validate, bad)
    for path, value in ((["source", "target"], "0"*64),
                        (["bracket", "floor", "transport"], {}),
                        (["matrix", "steps", 1, "witness", "shift"], "1/2"),
                        (["matrix", "statement", "matrix", 0, 0], "0")):
        reject(review.check, s, mutate(ev, path, value))
    # Fail closed even if an analytical verifier reports a conditional claim
    # beside a valid unconditional matrix proof.
    with patch.object(graph, "_verify", return_value={"status": "conditional", "unresolved": ["X"]}):
        reject(review.check, s, ev)
    return records


def portable(records):
    # A second interpreter, no constructor imports, no executable lookup.
    sys.path.insert(0, str(DISCOVERY / "analysis"))
    import proof_graph
    with patch.object(subprocess, "Popen", side_effect=AssertionError), \
            patch.object(proof_graph, "_construct", side_effect=AssertionError), \
            patch.object(proof_graph, "_export_portable", side_effect=AssertionError):
        for request, proof, verified in records:
            assert outer.check(request, proof) == verified
        assert "composition_pilots" not in sys.modules and "research_case" not in sys.modules


if __name__ == "__main__":
    if sys.argv[1] == "--replay":
        portable(json.load(sys.stdin))
    else:
        results = run(load(DISCOVERY / "composition_pilots.py"))
        subprocess.run([sys.executable, "-IB", __file__, "--replay"], check=True,
                       input=json.dumps(results, sort_keys=True).encode())
        print(f"verified {len(results)} pilot proofs, independent replay and negative controls")
