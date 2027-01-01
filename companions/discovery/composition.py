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


class InvalidEvidence(ValueError):
    """Independent review failed. Never try another construction on this failure."""


class MissingPremise(ValueError):
    """A fixed tuple could not establish a required premise."""


def review_evidence(check, *args, **kwargs):
    try:
        return check(*args, **kwargs)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        raise InvalidEvidence(str(exc)) from exc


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
    # Native replay reconstructs the filtered quotients. Let the larger
    # finite-field blocks use the caller's share up to the construction cap.
    modular = subject["kind"] == "filtered_pages" and subject["ring"] == "F_p"
    review = min((limits["replay_work"]-2048) // count, 10**7 if modular else 100000)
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
        if answer.get("status") != "checked" or "evidence" not in answer:
            raise InvalidEvidence("missing leaf evidence")
        evidence = answer["evidence"]
        _, spent = review_evidence(solver.check, goal, evidence, 4096)
        if spent > review:
            raise OverflowError("leaf replay reservation exceeded")
        work["replay"] += spent
        return evidence

    provider = module(HERE / "composition_pilots.py")
    try:
        evidence = provider.build(subject, leaf)
    except provider.MissingPremise as exc:
        raise MissingPremise(str(exc)) from exc
    evidence["root"] = review_evidence(v.load("check_composition_pilots").check, subject, evidence)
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
    subject = request["objects"][request["subject"]]
    kind = subject["kind"]
    available = [c for c in info["alternatives"] if not c["missing"]]
    result = dict(format="encabulator/composition-result-v1", status="open",
                  request_sha256=info["request_sha256"], objective_met=False, proof=None,
                  verification=None, trace=[], missing=info["missing"],
                  work=dict(attempts=0, construct=0, replay=0))
    if not available:
        result["trace"].append(dict(event="blocked", stage="plan", reason="inapplicable",
                                    missing=info["missing"]))
        return result, None
    if request["objective"].get("formal") and lean is None:
        result["missing"] = ["formal_checker"]
        result["trace"].append(dict(event="blocked", stage="formal", reason="unavailable"))
        return result, None
    # Native alternatives share a single metered search. A pilot reserves
    # the complete tuple up front. Never give a second engine the original
    # budget because its entry happens to follow the first engine's entry.
    engines = {c["engine"] for c in available}
    if engines == {"rust"}:
        if prior is not None:
            answer = native("composition", "continue", dict(request=request, checkpoint=prior))
        else:
            answer = native("composition", "solve", request)
        if (type(answer) is not dict or answer.get("request_sha256") != info["request_sha256"]
                or answer.get("registry_sha256") != info["registry_sha256"]
                or answer.get("format") != "encabulator/composition-candidate-v1"):
            raise InvalidEvidence("mismatched producer")
        result.update(trace=answer["trace"], missing=answer["missing"], work=answer["work"])
        if answer["status"] == "open":
            review_evidence(v.need, answer["candidate"] is None, "invalid open attempt")
            return result, answer["checkpoint"]
        review_evidence(v.need, answer["status"] == "constructed", "unknown producer status")
        candidate = answer.get("candidate")
        if type(candidate) is not dict or not {"rule", "strategy", "nodes"} <= candidate.keys():
            raise InvalidEvidence("incomplete candidate")
    elif engines == {"python"} and len(available) == 1:
        v.need(prior is None, "fixed tuple has no resumable partial bindings")
        choice, = available
        try:
            if kind in v.CALCULUS:
                provider = module(HERE / "composition_calculus.py")
                candidate = provider.build(request, subject, choice, native, lean, result["work"],
                                           v, module, solve, InvalidEvidence, MissingPremise)
            else:
                candidate = pilot(request, subject, choice, native, result["work"])
        except MissingPremise as exc:
            result["missing"] = [str(exc)]
            result["trace"].append(dict(event="blocked", stage="construct",
                                        reason="missing_premise", rule=choice["rule"]))
            return result, None
        result["trace"].append(dict(event="selected", rule=candidate["rule"], strategy=candidate["strategy"]))
    else:
        result["missing"] = ["shared_provider_reservation"]
        result["trace"].append(dict(event="blocked", stage="plan", reason="unavailable"))
        return result, None
    choice = review_evidence(v.selected, request, subject, candidate["rule"], candidate["strategy"])
    receipt = None
    if request["objective"].get("formal") and kind in v.LINEAR:
        _, proofs = v.bound_evidence(request,subject,choice,candidate)
        lift=v.load("check_composition_lift")
        review_evidence(lift.check,request,subject,proofs,v.load,v.digest,v.raw)
        receipt=lift.certify(subject,proofs,lean,v.load,v.digest)
    elif request["objective"].get("formal") and kind=="contracted_convergence":
        _, proofs = v.bound_evidence(request,subject,choice,candidate)
        _,_,ctx=review_evidence(v.load("check_contracted_convergence").check,request,subject,choice,proofs,v.load,v.digest,v.raw)
        try:
            receipt=v.load("check_composition_contracted").certify(request,candidate,ctx,lean)
        except NotImplementedError:
            result["missing"]=["formal_instance"]
            return result,None
    elif request["objective"].get("formal") and kind in ("graded_adapter","k_calculation"):
        _,proofs=v.bound_evidence(request,subject,choice,candidate)
        adapter=v.load(v.IC[kind])
        adapter.check(subject,dict(witness={**proofs["local"],**proofs["residual"]},conclusion=proofs["root"]))
        receipt=adapter.certify(subject,candidate,lean,v.load,v.digest)
    elif request["objective"].get("formal") and kind == "parametric":
        _, proofs = v.bound_evidence(request, subject, choice, candidate)
        conditions = v.load("check_composition_conditions")
        conditions.check(subject, proofs["root"], request["limits"]["max_bits"],
                         request["limits"]["replay_work"])
        receipt = conditions.certify(subject, proofs["root"]["conditions"], lean, v.load)
    elif request["objective"].get("formal") and kind == "integral_schur":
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
    try:
        verified = review_evidence(v.check, request, proof, lean=lean)
    except OverflowError:
        if kind != "parametric":
            raise
        # Independent elimination can encounter larger intermediate integers.
        # Never publish an unreviewed condition or infer a counterexample.
        result["missing"] = ["replay_budget"]
        result["trace"].append(dict(event="blocked", stage="review", reason="exhausted"))
        return result, None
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


def backend(binary, *, timeout=120):
    def call(provider, action, arg):
        if provider == "composition" and action in ("plan", "solve", "continue", "check"):
            command = "compose-"+action
        elif (provider, action) == ("solver", "solve"):
            command = "solve"
        elif ((provider, action) == ("shtuka", "solve") and
              arg.get("operation") == "moment_observations"):
            # The worker is an installed sibling of the operator-selected
            # solver. No component of the path comes from a question.
            exe = Path(binary).resolve()
            worker = exe.with_name("encabulator-mcp-native" + (".exe" if exe.suffix == ".exe" else ""))
            proc = subprocess.run([worker], input=v.raw([provider, action, arg]), timeout=120, capture_output=True)
            data = decode(proc.stdout)
            if proc.returncode or set(data) != {"ok"}:
                raise ValueError("moment observation worker rejected the question")
            return data["ok"]
        else:
            raise ValueError("unregistered provider")
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)/"input.json"
            path.write_bytes(v.raw(arg))
            proc = subprocess.run([binary, command, "--request", path], timeout=timeout, capture_output=True)
            if proc.returncode:
                if proc.stderr.strip() == b'{"error":"budget"}':
                    raise OverflowError("native composition budget exhausted")
                raise RuntimeError(proc.stderr.decode("utf-8", "replace")[:512])
            return decode(proc.stdout)
    return call


def expectations(req, choice):
    return v.load("check_composition_handoff").expectations(req, choice)


def compatible(req, choice, proof):
    return v.load("check_composition_handoff").compatible(req, choice, proof)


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


def handoff_files(manifest, request, proof):
    """Only fixed sibling names. Never take paths or the question from a manifest."""
    paths = dict(handoff=manifest)
    for name in ("request", "proof", "expectation", "verification", "case-request", "case-expected"):
        path = manifest.with_name(name+".json")
        if path.exists() or not name.startswith("case-"):
            paths[name] = path
    v.need(sum(p.stat().st_size for p in paths.values()) <= 64 << 20, "offline aggregate limit")
    for name, independent in (("request", request), ("proof", proof)):
        v.need(v.raw(read(paths.pop(name))) == v.raw(independent), "changed handoff " + name)
    return {key: read(path) for key, path in paths.items()}


def history(request, proof, *, lean=None):
    """A verified precedent yields ordering only, with no imported evidence."""
    verified = v.check(request, proof, lean=lean)
    v.need(verified["objective_met"], "no successful precedent")
    return [proof["candidate"]["strategy"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    subs.add_parser("contracts", help="show evidence contracts for every registered strategy")
    for action in ("plan", "solve", "resume", "check", "expect", "history", "specialize", "handoff"):
        sub = subs.add_parser(action)
        sub.add_argument("--request", type=Path, required=True)
        if action in ("solve", "resume", "plan"):
            sub.add_argument("--solver", required=True)
        if action in ("solve", "resume", "check", "history", "specialize", "handoff"):
            sub.add_argument("--lean", help="trusted Lean executable for formal replay")
        if action in ("solve", "resume", "handoff"):
            sub.add_argument("--out", type=Path, required=True)
        if action == "resume":
            sub.add_argument("--case", type=Path, required=True)
            sub.add_argument("--receipt", type=Path, required=True)
        if action in ("check", "history", "specialize", "handoff"):
            sub.add_argument("--proof", type=Path, required=True)
        if action == "specialize":
            sub.add_argument("--assignment", type=Path, required=True)
        if action == "check":
            sub.add_argument("--expect", type=Path)
            sub.add_argument("--handoff", type=Path, help="check the manifest and accompanying receipts")
        if action == "expect":
            sub.add_argument("--rule", required=True)
            sub.add_argument("--strategy", required=True)
    args = parser.parse_args()
    if args.action == "contracts":
        return v.load("check_composition_handoff").contracts()
    req = read(args.request)
    subject = v.validate(req)
    if args.action == "plan":
        return plan(req, backend(args.solver))
    if args.action == "expect":
        return expectations(req, v.selected(req, subject, args.rule, args.strategy))
    if args.action in ("history", "check", "specialize", "handoff"):
        proof = read(args.proof)
        if args.action == "history":
            return dict(preferred_strategies=history(req, proof, lean=args.lean))
        if args.action == "check" and args.handoff:
            files = handoff_files(args.handoff, req, proof)
            return v.load("check_composition_handoff").check(
                req, proof, files, lean=args.lean, expected=read(args.expect) if args.expect else None)
        verified = v.check(req, proof, lean=args.lean)
        if args.action == "handoff":
            files = v.load("check_composition_handoff").documents(req, proof, verified)
            write(args.out, dict(request=req, proof=proof, **files))
            return verified
        if args.action == "specialize":
            v.need(subject["kind"] == "parametric", "expected a parametric subject")
            applied = v.load("check_composition_conditions").specialize(
                subject, verified["conclusion"], read(args.assignment),
                req["limits"]["max_bits"], req["limits"]["replay_work"])
            return dict(verification=verified, instance=applied)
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
        receipt = result["verification"]
        docs.update(proof=proof, **v.load("check_composition_handoff").documents(req, proof, receipt))
    else:
        receipt = result
    write(args.out, docs)
    return receipt


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(v.raw(main()))
    except (ValueError, KeyError, TypeError, RuntimeError, OSError, ArithmeticError, subprocess.SubprocessError) as err:
        sys.exit(str(err))
