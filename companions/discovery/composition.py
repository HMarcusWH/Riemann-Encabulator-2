"""Compose registered questions. The independent verifier owns proof acceptance."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def module(path):
    spec = importlib.util.spec_from_file_location("_compose_"+path.stem, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


v = module(HERE.parents[1] / "verification/check_composition.py")


def plan(request, native):
    subject = v.validate(request)
    choices = v.options(request, subject)
    missing = [] if any(not c["missing"] for c in choices) else sorted(
        {x for c in choices if "required_rule" not in c["missing"] for x in c["missing"]})
    expected = dict(format="encabulator/composition-plan-v1", status="planned",
                    request_sha256=v.digest(request), subject_sha256=v.digest(subject),
                    registry_sha256=v.digest(v.REGISTRY), alternatives=choices, missing=missing)
    actual = native("composition", "plan", request)
    v.need(v.raw(actual) == v.raw(expected), "native planner disagrees with installed contracts")
    return expected


def pilot(req, subject, choice, native, work):
    """Reserve each fixed provider's share before constructing its witnesses."""
    limits = req["limits"]
    count = choice["nodes"]
    units = min(limits["construct_work"] // count, 10**7)
    # Leave a structural allowance for the full selected proof.
    review = min((limits["replay_work"]-2048) // count, 100000)
    if (limits["max_attempts"] < count or limits["max_bits"] < 4096 or
            units < 10000 or review < 4096):
        raise OverflowError("insufficient pilot reservation")
    work.update(attempts=count, construct_reserved=count*units, replay_reserved=count*review)
    # The fixed analytical and recurrence calls use reservations. Do not
    # report zero arithmetic work for providers without an instruction meter.
    work.pop("construct")
    work["provider_calls"] = count-1
    goals = v.questions(req, subject, choice)
    solver = v.load("check_solver")

    def leaf(goal, scope, conclusion):
        request = dict(goal=goal, mode="auto", objective=dict(scope=scope, conclusion=conclusion,
                       allowed_assumptions=[]), limits=dict(max_attempts=1, max_bits=4096,
                                                           construct_work=units, replay_work=review))
        answer = native("solver", "solve", request)
        if answer.get("status") == "open":
            raise OverflowError("leaf did not complete within reservation")
        evidence = answer["evidence"]
        _, spent = solver.check(goal, evidence, 4096)
        v.need(spent <= review, "leaf replay reservation exceeded")
        work["replay"] += spent
        return evidence

    evidence = module(HERE / "composition_pilots.py").build(subject, leaf)
    evidence["root"] = v.load("check_composition_pilots").check(subject, evidence)
    nodes, pins = [], {}
    for slot in choice["slots"]:
        key = slot["id"]
        node = dict(id=key, method=slot["method"], parents=v.expected_parents(slot, pins),
                    goal_sha256=v.digest(goals[key]), evidence=evidence[key])
        nodes.append(node)
        pins[key] = v.digest(node)
    return dict(rule=choice["rule"], strategy=choice["strategy"], nodes=nodes)


def run(request, native, lean, prior=None):
    info = plan(request, native)
    subject = v.validate(request)
    kind = subject["kind"]
    available = [c for c in info["alternatives"] if not c["missing"]]
    result = dict(format="encabulator/composition-result-v1", status="open",
                  request_sha256=info["request_sha256"], objective_met=False, proof=None,
                  verification=None, trace=[], missing=info["missing"],
                  work=dict(attempts=0, construct=0, replay=0))
    if not available:
        return result, None
    if request["objective"].get("formal") and lean is None:
        result["missing"] = ["formal_checker"]
        return result, None
    if available[0]["engine"] == "rust":
        if prior is not None:
            answer = native("composition", "continue", dict(request=request, checkpoint=prior))
        else:
            answer = native("composition", "solve", request)
        v.need(answer["request_sha256"] == info["request_sha256"] and
               answer["registry_sha256"] == info["registry_sha256"] and
               answer["format"] == "encabulator/composition-candidate-v1", "mismatched producer")
        result.update(trace=answer["trace"], missing=answer["missing"], work=answer["work"])
        if answer["status"] == "open":
            v.need(answer["candidate"] is None, "invalid open attempt")
            return result, answer["checkpoint"]
        v.need(answer["status"] == "constructed", "unknown producer status")
        candidate = answer["candidate"]
    else:
        v.need(prior is None, "fixed tuple has no resumable partial bindings")
        try:
            candidate = pilot(request, subject, available[0], native, result["work"])
        except ValueError as exc:
            result["missing"] = [str(exc)]
            result["trace"].append(dict(event="blocked", rule=available[0]["rule"]))
            return result, None
        result["trace"].append(dict(event="selected", rule=candidate["rule"], strategy=candidate["strategy"]))
    choice = v.selected(request, subject, candidate["rule"], candidate["strategy"])
    receipt = None
    if request["objective"].get("formal") and kind == "integral_schur":
        # Validate every matrix and dimension before translating a native proposal.
        _, proofs = v.bound_evidence(request, subject, choice, candidate)
        v.load("check_integral_schur").check(subject,proofs,request["limits"]["max_bits"],
                                           request["limits"]["replay_work"])
        receipt = v.load("check_composition_schur").certify(subject,candidate,lean)
    elif request["objective"].get("formal") and kind == "causal_complex":
        # Review the polynomial identity and all bindings before code generation.
        _, proofs = v.bound_evidence(request, subject, choice, candidate)
        allowed = {"selected", "det", "adj"}
        v.need(type(proofs["local"]) is dict and type(proofs["residual"]) is dict and
               set(proofs["local"]) <= allowed and not allowed.intersection(proofs["residual"]),
               "causal obligations")
        claim = v.load("check_ic").check(subject, dict(
            witness={**proofs["local"], **proofs["residual"]}, conclusion=proofs["root"]))
        if not claim["compression"]:
            result["missing"] = ["invertible_pivot"]
            return result, None
        receipt = v.load("check_composition_causal").certify(subject, candidate, lean)
    elif request["objective"].get("formal"):
        receipt = v.load("check_composition_formal").certify(
            subject["source"], v.REGISTRY["couple"], subject["target"], "8.2", choice["strategy"], lean=lean)
    proof = dict(format="encabulator/composition-proof-v1", request_sha256=info["request_sha256"],
                 subject_sha256=info["subject_sha256"], registry_sha256=info["registry_sha256"],
                 checker_sha256=v.checker_identity(kind), plan_sha256=v.digest(choice),
                 candidate=candidate, formal_receipt=receipt)
    if len(v.raw(proof)) > request["limits"]["max_result_bytes"]:
        raise OverflowError("proof exceeds result limit")
    structural = choice["nodes"] + len(v.raw(proof))//64
    result["work"]["structural_replay"] = structural
    if structural+choice["estimate"]["min_replay_work"] > request["limits"]["replay_work"]:
        raise OverflowError("independent replay allocation exhausted")
    verified = v.check(request, proof, lean=lean)
    result.update(status="checked", objective_met=verified["objective_met"], verification=verified, proof=proof)
    return result, None


def solve(request, native, *, lean=None):
    return run(request, native, lean)[0]


def decode(data):
    def pairs(items):
        obj = dict(items)
        v.need(len(obj) == len(items), "duplicate key")
        return obj
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=pairs)
    v.strict(obj)
    return obj


def read(path):
    with path.open("rb") as f:
        data = f.read((64 << 20)+1)
    v.need(len(data) <= (64 << 20), "oversize document")
    return decode(data)


def backend(binary):
    def call(provider, action, arg):
        if provider == "composition" and action in ("plan", "solve", "continue", "check"):
            command = "compose-"+action
        elif (provider, action) == ("solver", "solve"):
            command = "solve"
        else:
            raise ValueError("unregistered provider")
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)/"input.json"
            path.write_bytes(v.raw(arg))
            proc = subprocess.run([binary, command, "--request", path], timeout=120, capture_output=True)
            if proc.returncode:
                if proc.stderr.strip() == b'{"error":"budget"}':
                    raise OverflowError("native composition budget exhausted")
                raise RuntimeError(proc.stderr.decode("utf-8", "replace")[:512])
            return decode(proc.stdout)
    return call


def expectations(req, choice):
    """Derive the authorized graph before attaching evidence."""
    s = v.validate(req)
    goals = v.questions(req, s, choice)
    graph = dict(format="encabulator/composition-expect-v1", request_sha256=v.digest(req),
                 subject_sha256=v.digest(s), registry_sha256=v.digest(v.REGISTRY),
                 checker_sha256=v.checker_identity(s["kind"]), choice=choice,
                 goals={name: v.digest(g) for name, g in goals.items()})
    return graph


def compatible(req, choice, proof):
    """Export a v1 case only where v1 has an actual rule for the entire tuple."""
    if choice["rule"] not in ("q_sparse", "same_coefficients_v1", "boardman_8_2_v1"):
        return {}
    goals = v.questions(req, v.validate(req), choice)
    scopes = {r["id"]: r["scope"] for r in v.load("check_solver").ROUTES}
    nodes, edges, expected = [], [], {}
    claims = dict(q_sparse=dict(member=True), exact_couple_verify=dict(exact=True),
                  convergence_conditional=dict(conditional=True),
                  convergence_re_infinity=dict(RE_zero=True),
                  convergence_crossing=dict(W_zero_by_crossing=True),
                  convergence_whole_obstruction=dict(W_zero=True))
    for slot, n in zip(choice["slots"], proof["candidate"]["nodes"], strict=True):
        key, method = slot["id"], slot["method"]
        goal = goals[key]
        parents = list(edges) if key == "root" else []
        if key != "root":
            joint = choice["rule"] == "same_coefficients_v1"
            suffix = ("crossing" if choice["strategy"] == "crossing" else "W") if key == "w" else key
            edges.append(dict(id=key, role="inference", conclusion="relation_member" if joint else method,
                              transformation="stack" if joint else "apply",
                              rule=choice["rule"] if joint else "boardman_"+suffix+"_v1"))
        claim = claims.get(method)
        if method == "convergence_boardman":
            claim = dict(strong_convergence=True, boardman_applied=True,
                         theorem="8.2", target=goal["data"]["target"], obstruction_route=choice["strategy"])
        objective = dict(conclusion=claim, allowed_assumptions=[], scope=scopes[method])
        adapter = goal["kind"].replace(".", "_")
        expected[key] = dict(adapter=adapter, goal_sha256=v.digest(goal), allowed_assumptions=[],
                             parents=parents, objective=objective)
        nodes.append(dict(id=key, adapter=adapter, goal=goal, evidence=n["evidence"], objective=objective,
                          parents=parents, expected_parents=parents, expected_goal_sha256=v.digest(goal)))
    return {"case-request": dict(nodes=nodes, requested=["root"], max_work=req["limits"]["replay_work"]),
            "case-expected": dict(format="encabulator/research-case-expected-v1", nodes=expected,
                                  requested=["root"])}


def stop(req, checkpoint):
    return dict(format="encabulator/composition-resume-v1", request_sha256=v.digest(req),
                checker_sha256=v.checker_identity(v.validate(req)["kind"]),
                checkpoint_sha256=v.digest(checkpoint), status="open", objective_met=False)


def resume(directory, receipt, revised):
    old, state = read(directory/"request.json"), read(directory/"checkpoint.json")
    v.need(v.raw(receipt) == v.raw(stop(old, state)), "stale checkpoint or independent receipt")
    v.need(v.raw(dict(old, limits=revised["limits"])) == v.raw(revised),
           "only the resource allocation may change")
    return state


def write(out, documents):
    data = {name: v.raw(obj) for name, obj in documents.items()}
    v.need(sum(map(len, data.values())) <= 64 << 20, "offline aggregate limit")
    out.mkdir()
    for name, payload in data.items():
        with (out/(name+".json")).open("xb") as f:
            f.write(payload)


def history(request, proof, *, lean=None):
    """A verified precedent yields ordering only, with no imported evidence."""
    verified = v.check(request, proof, lean=lean)
    v.need(verified["objective_met"], "no successful precedent")
    return [proof["candidate"]["strategy"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    for action in ("plan", "solve", "resume", "check", "expect", "history"):
        sub = subs.add_parser(action)
        sub.add_argument("--request", type=Path, required=True)
        if action in ("solve", "resume", "plan"):
            sub.add_argument("--solver", required=True)
        if action in ("solve", "resume", "check", "history"):
            sub.add_argument("--lean", help="trusted Lean executable for formal replay")
        if action in ("solve", "resume"):
            sub.add_argument("--out", type=Path, required=True)
        if action == "resume":
            sub.add_argument("--case", type=Path, required=True)
            sub.add_argument("--receipt", type=Path, required=True)
        if action in ("check", "history"):
            sub.add_argument("--proof", type=Path, required=True)
        if action == "check":
            sub.add_argument("--expect", type=Path)
        if action == "expect":
            sub.add_argument("--rule", required=True)
            sub.add_argument("--strategy", required=True)
    args = parser.parse_args()
    req = read(args.request)
    subject = v.validate(req)
    if args.action == "plan":
        return plan(req, backend(args.solver))
    if args.action == "expect":
        return expectations(req, v.selected(req, subject, args.rule, args.strategy))
    if args.action in ("history", "check"):
        proof = read(args.proof)
        if args.action == "history":
            return dict(preferred_strategies=history(req, proof, lean=args.lean))
        verified = v.check(req, proof, lean=args.lean)
        if args.expect:
            c = proof["candidate"]
            expected = expectations(req, v.selected(req, subject, c["rule"], c["strategy"]))
            v.need(v.raw(read(args.expect)) == v.raw(expected), "independent expectation mismatch")
        return verified
    prior = resume(args.case, read(args.receipt), req) if args.action == "resume" else None
    result, state = run(req, backend(args.solver), args.lean, prior)
    if len(v.raw(result)) > req["limits"]["max_result_bytes"]:
        raise OverflowError("result byte limit")
    docs = dict(request=req, result=result, trace=result["trace"])
    if state is not None:
        docs.update(checkpoint=state)
        receipt = stop(req, state)
    elif result["proof"]:
        proof = result["proof"]
        c = proof["candidate"]
        choice = v.selected(req, subject, c["rule"], c["strategy"])
        docs.update(proof=proof, expectation=expectations(req, choice), verification=result["verification"])
        docs.update(compatible(req, choice, proof))
        receipt = result["verification"]
    else:
        receipt = result
    write(args.out, docs)
    return receipt


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(v.raw(main()))
    except (ValueError, KeyError, TypeError, RuntimeError, OSError, ArithmeticError, subprocess.SubprocessError) as err:
        sys.exit(str(err))
