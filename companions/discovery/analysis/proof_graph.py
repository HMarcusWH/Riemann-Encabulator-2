"""Replay a finite DAG with typed mathematical edges and an optional proof cache."""
import argparse
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

import analysis_cli as leaf
import checker_dependencies
import matrix_bounds as mb
import weil_source

GRAPH = "encabulator/analysis-graph/1"
EVIDENCE = "encabulator/analysis-graph-proof/1"
MAX_NODES = 64
MAX_DEPTH = 16
MAX_BATCH = 32
RULES = {
    "weil-spectrum-bracket": 1,
    "weil-spectrum-lower": 1,
    "weil-spectrum-upper": 1,
    "canonical-weil-direction": 1,
    "inertia-to-positivity": 1,
    "positive-weil-direction": 1,
    "join-literal-energy": 2,
    "compare-literal-energy": 1,
    "energy-to-literal-moment": 1,
}
INERTIA = {"spectral-inertia", "spectral-sectors", "spectral-auto"}
ENERGY = {"literal-ramp-energy", "join-literal-energy"}


@dataclass
class Claim:
    kind: str
    subject: dict
    conclusion: dict
    assumptions: dict
    digest: str
    inertia_certificate: dict | None = None


def fields(obj, *names):
    mb.require(type(obj) is dict and obj.keys()==set(names), "unexpected graph fields")


def name(raw):
    return type(raw) is str and re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,47}",raw)


def plan(original):
    return _prepare_plan(original)[0]


def _prepare_plan(original):
    fields(original,"format","nodes","target")
    mb.require(original["format"]==GRAPH and name(original["target"]), "invalid graph target")
    raw=original["nodes"]
    mb.require(type(raw) is list and 1 <= len(raw) <= MAX_NODES, "graph node limit")
    encoded = leaf.wire(original)
    mb.require(len(encoded) <= leaf.GOAL_BYTES, "graph input byte limit")
    previous={}
    depths={}
    for node in raw:
        mb.require(type(node) is dict and name(node.get("id")), "invalid node id")
        key=node["id"]
        mb.require(key not in previous,"duplicate graph node")
        if "goal" in node:
            fields(node,"id","goal")
            goal=node["goal"]
            mb.require(type(goal) is dict and goal.get("kind")!="all","expected a single analytical leaf")
            leaf._requests(goal)
            parents=[]
        else:
            fields(node,"id","rule","parents","parameters")
            rule, parents=node["rule"],node["parents"]
            mb.require(type(rule) is str and rule in RULES, "unsupported analytical edge")
            mb.require(type(parents) is list and len(parents)==RULES[rule]
                       and all(name(p) and p in previous for p in parents)
                       and len(set(parents))==len(parents),"wrong or non-preceding graph premises")
            mb.require(type(node["parameters"]) is dict,"edge parameters must be an object")
        previous[key]=parents
        depths[key]=1+max((depths[p] for p in parents),default=0)
        mb.require(depths[key]<=MAX_DEPTH,"graph depth limit")
    mb.require(original["target"] in previous, "missing target")
    active={original["target"]}
    for key in reversed(previous):
        if key in active:
            active.update(previous[key])
    mb.require(active==set(previous),"unreferenced graph node")
    return raw, original["target"], hashlib.sha256(encoded).hexdigest()


def _window(raw):
    mb.require(type(raw) is list and len(raw)==2,"expected interval endpoints")
    lo,hi=map(mb.number,raw)
    mb.require(lo<hi,"interval endpoints out of order")
    return lo,hi


def _literal_energy(claim):
    mb.require(claim.kind in ENERGY,"literal quadratic-energy premise required")
    result=claim.conclusion
    lower,upper=map(mb.number,result["interval"])
    lo,hi=result["window"]
    mb.require(0<=lower<=upper and 1<=lo<hi, "invalid literal energy premise")
    return lo,hi,lower,upper,result["source"]


def _compare_literal(args, parent):
    """Containment on a single finite window, never a cofinal transfer."""
    import importlib.util
    import ramp

    fields(args, "source", "pin", "level", "window", "quantity", "goal", "evidence")
    a, b, low, high, source = _literal_energy(parent)
    level = args["level"]
    mb.require(type(level) is int and 2 <= level <= 5, "outside literal and native overlap")
    mb.require(args["source"] == source == ramp.SOURCE and args["pin"] == ramp.PIN,
               "different literal source")
    mb.require(args["quantity"] == "literal_full_millionths", "full literal energy required")
    mb.require(args["window"] == [a,b] == [level**2, level**3], "different energy window")
    goal, evidence = args["goal"], args["evidence"]
    expected = dict(format="encabulator/solver-goal-v1", kind="energy.signed_window", level=level)
    mb.require(leaf.wire(goal) == leaf.wire(expected), "different signed-window goal")
    fields(evidence, "format", "goal_sha256", "result")
    raw = json.dumps(goal, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    mb.require(evidence["format"] == "encabulator/solver-evidence-v1" and
               evidence["goal_sha256"] == hashlib.sha256(raw).hexdigest(), "foreign native proof")
    path = Path(__file__).resolve().parents[3] / "verification/check_solver_zeta.py"
    spec = importlib.util.spec_from_file_location("_zeta_replay", path)
    zeta = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(zeta)
    zeta.check(goal, evidence["result"])
    result = evidence["result"]["conclusion"]
    lower, upper = [mb.number(x)/1_000_000 for x in result[args["quantity"]]]
    mb.require(lower <= low <= high <= upper, "literal interval outside native enclosure")
    subject = {k:args[k] for k in ("source", "pin", "level", "window", "quantity")}
    conclusion = dict(scope="finite_window_containment", contained=True,
                      literal=[str(low), str(high)], native=[str(lower), str(upper)],
                      signed_pair_energy=result["energy"], diagonal=result["diagonal"],
                      source_obligations=["cofinal_one_sided_cross_bound", "S5_transport",
                                          "C1_both_parity_comparison"])
    return subject, conclusion


def _bracket_options(args, endpoints=("lower", "upper")):
    required = set(endpoints)
    allowed = required | {"factorization", "uncertainty"}
    mb.require(required <= args.keys() <= allowed, "unexpected graph fields")
    if "factorization" in args:
        mb.require(args["factorization"] == mb.REVERSAL_FACTORS, "unsupported midpoint factorization")
    if "uncertainty" in args:
        mb.require(args["uncertainty"] in (mb.ROW_DIAGONAL, *mb.BOX_POLICIES),
                   "unsupported uncertainty transport")
        mb.require("factorization" not in args or args["uncertainty"] == mb.ROW_DIAGONAL,
                   "box policies require direct minor checks")
    return {name: args[name] for name in ("factorization", "uncertainty") if name in args}


def _transport(rule, args, parents, proof, propose):
    if rule in ("weil-spectrum-bracket", "weil-spectrum-lower", "weil-spectrum-upper",
                "canonical-weil-direction"):
        source=parents[0]
        mb.require(source.kind=="canonical-weil-source","canonical source enclosure required")
        matrix=source.conclusion["matrix"]
        if rule == "weil-spectrum-bracket":
            options = _bracket_options(args)
            lo,hi=args["lower"],args["upper"]
            if propose:
                return mb.prepare(matrix,lo,hi,**options)
            result=mb.verify(matrix,lo,hi,proof,**options)
        elif rule == "weil-spectrum-lower":
            options = _bracket_options(args, ("lower",))
            pairs, midpoint, radii = mb.check_box(matrix)
            lo = mb.number(args["lower"])
            factorization, uncertainty = options.get("factorization"), options.get("uncertainty")
            if propose:
                return mb._prepare_lower(midpoint, radii, lo, factorization, uncertainty, pairs=pairs)
            result = mb._verify_lower(midpoint, radii, lo, proof, factorization, uncertainty, pairs=pairs)
        elif rule == "weil-spectrum-upper":
            fields(args, "upper")
            pairs, midpoint, radii = mb.check_box(matrix)
            hi = mb.number(args["upper"])
            if propose:
                return mb._prepare_upper(pairs, midpoint, max(radii), hi)
            result = mb._verify_upper(pairs, hi, proof)
        else:
            fields(args, "vector", "sign")
            mb.require(args["sign"] in ("positive", "negative"), "strict direction sign required")
            pairs, _, _ = mb.check_box(matrix)
            direction = mb.vector(args["vector"], len(matrix))
            if propose:
                return {}
            fields(proof)
            lower = mb._rayleigh(pairs, direction, upper=False)
            upper = mb._rayleigh(pairs, direction)
            mb.require(lower > 0 if args["sign"] == "positive" else upper < 0,
                       "direction enclosure does not establish the requested sign")
            result = dict(args, rayleigh_interval=[str(lower), str(upper)])
        return source.subject,dict(result,scope="finite canonical centered Weil matrix")
    if propose:
        return {}
    fields(proof)
    if rule=="inertia-to-positivity":
        import routing

        fields(args,"strict","interval")
        mb.require(type(args["strict"]) is bool,"strict must be boolean")
        parent=parents[0]
        mb.require(parent.kind in INERTIA,"whole-interval inertia premise required")
        lo,hi=_window(args["interval"])
        left,right=_window(parent.subject["interval"])
        mb.require(left<=lo<hi<=right,"positive interval is outside the inertia domain")
        profile=parent.conclusion.get("profile",parent.conclusion)
        for cell in routing.restrict_checked_inertia(parent.kind,parent.inertia_certificate,
                                                     profile,(left,right),(lo,hi)):
            _,negative,zero=cell["inertia"]
            mb.require(negative==0 and (zero==0 or not args["strict"]),
                       "inertia does not certify the requested positivity")
        subject={"coefficients":parent.subject["coefficients"],"interval":args["interval"]}
        return subject,dict(args,scope="original symmetric matrix polynomial")
    if rule=="positive-weil-direction":
        fields(args)
        parent=parents[0]
        mb.require(parent.kind=="weil-direction" and parent.conclusion["sign"]=="positive",
                   "strict positive directional enclosure required")
        return parent.subject,{"claim":parent.conclusion["claim"],"sign":"positive"}
    if rule=="compare-literal-energy":
        return _compare_literal(args, parents[0])
    if rule=="join-literal-energy":
        fields(args)
        a,b,left_lo,left_hi,source=_literal_energy(parents[0])
        c,d,right_lo,right_hi,other=_literal_energy(parents[1])
        mb.require(b==c and source==other,"energy windows must be adjacent and share a source")
        subject={"source":source,"window":[a,d]}
        return subject,dict(subject,interval=[str(left_lo+right_lo),str(left_hi+right_hi)])
    if rule=="energy-to-literal-moment":
        fields(args,"interval","strict_upper")
        a,b,_,energy,source=_literal_energy(parents[0])
        lo,hi=_window(args["interval"])
        q=mb.number(args["strict_upper"])
        mb.require(a<=lo<hi<=b and q>0,"invalid moment interval or requested bound")
        squared=energy*(1/lo-1/hi)
        mb.require(squared<q*q,"Cauchy-Schwarz has insufficient margin")
        subject={"source":source,"interval":args["interval"],"density":"dx/x^2"}
        return subject,{"strict_upper":str(q),"squared_bound":str(squared)}
    raise ValueError("unregistered analytical edge")


def _leaf_claim(goal, proof):
    replay=leaf.replay(goal,proof)
    observed=replay["results"][0]
    conditions={}
    if observed["status"]=="conditional":
        props=observed.get("premises")
        mb.require(type(props) is list and props and all(type(p) is str for p in props),
                   "conditional leaf has no explicit premises")
        for prop in props:
            premise={"subject_sha256":replay["target"],"profile":goal["kind"],"proposition":prop}
            conditions[leaf.digest(premise)]=premise
    return goal,observed,conditions


def _evaluate(node, parents, proof, session=None):
    inertia_certificate=None
    if "goal" in node:
        kind=node["goal"]["kind"]
        if session is not None and kind == "canonical-weil-source":
            subject, conclusion, assumptions = session.check_source(node["goal"], proof)
        else:
            subject,conclusion,assumptions=_leaf_claim(node["goal"],proof)
        if kind in INERTIA:
            inertia_certificate=proof["proofs"][proof["target"]]
    else:
        kind=node["rule"]
        subject,conclusion=_transport(kind,node["parameters"],parents,proof,False)
        assumptions={key:fact for parent in parents for key,fact in parent.assumptions.items()}
    key=leaf.digest({"kind":kind,"subject":subject,"conclusion":conclusion,
                     "unresolved":assumptions,"evidence":leaf.digest(proof),
                     "dependencies":[p.digest for p in parents]})
    return Claim(kind,subject,conclusion,assumptions,key,inertia_certificate)


def _propose(node, parents, session=None):
    if session is None or node.get("goal", {}).get("kind") == "canonical-weil-source":
        return _build_node(node, parents, session)
    # Node labels are local to the plan. Parent digests bind the checked
    # subjects, proofs, conditions and dependency order across those labels.
    request = {k: v for k, v in node.items() if k not in ("id", "parents")}
    key = leaf.digest([request, [parent.digest for parent in parents]])
    saved = session.proposals.get(key)
    if saved is not None and weil_source._same_tree(saved[0], request):
        session.shared_proposals += 1
        return deepcopy(saved[1])
    proof = _build_node(node, parents, session)
    session.proposals[key] = (request, proof)
    return proof


def _build_node(node, parents, session):
    if "goal" in node:
        if session is not None and node["goal"]["kind"] == "canonical-weil-source":
            return session.propose_source(node["goal"])
        return leaf.construct(node["goal"])
    return _transport(node["rule"],node["parameters"],parents,None,True)


def _source_settings():
    return {"pin": weil_source.PIN, "formula": weil_source.FORMULA,
            "aperture": str(weil_source.APERTURE), "scale": weil_source.SCALE}


class _BatchSession:
    """Keep the one registered canonical source immutable for one batch."""

    def __init__(self):
        self._source = None
        self.source_rebuilds = 0
        self.proposals = {}
        self.shared_proposals = 0

    def _value(self, goal):
        weil_source._validate_goal(goal)
        settings = _source_settings()
        if self._source is None:
            target = leaf.digest(goal)
            channels, ledger = weil_source._compute_source()
            certificate = weil_source._certificate(channels, ledger)
            proof = {"format": leaf.FORMAT, "target": target, "proofs": {target: certificate}}
            result = weil_source._source_result(certificate, channels)
            self._source = settings, leaf.wire(proof), leaf.wire(result)
            self.source_rebuilds += 1
        source_settings, proof, result = self._source
        mb.require(source_settings == settings, "canonical source changed within the batch")
        return proof, result

    def propose_source(self, goal):
        proof, _ = self._value(goal)
        return json.loads(proof)

    def check_source(self, goal, candidate):
        proof, result = self._value(goal)
        mb.require(weil_source._same_tree(candidate, json.loads(proof)),
                   "canonical source transcript mismatch")
        return goal, json.loads(result), {}


class EvidenceCache:
    """Store candidates only. A cache hit remains subject to full proof replay."""

    def __init__(self,path):
        self.path=Path(path)
        self.path.mkdir(exist_ok=True,parents=True)

    def fingerprints(self):
        return checker_dependencies.CheckerFingerprints(leaf.PROFILE_MODULES, RULES)

    def address(self,node,parents,fingerprints=None):
        if fingerprints is None:
            fingerprints = self.fingerprints()
        data={k:v for k,v in node.items() if k not in ("id","parents")}
        rule = "leaf:" + node["goal"]["kind"] if "goal" in node else "edge:" + node["rule"]
        identity = fingerprints.identity(rule, _source_settings())
        return self.path/(leaf.digest({"checker":identity,"rule":data,
                                      "dependencies":[p.digest for p in parents]})+".json")

    def get(self,address):
        try:
            return leaf.read(address,leaf.EVIDENCE_BYTES)
        except (OSError,ValueError,ArithmeticError,RecursionError):
            return None

    def put(self,address,proof):
        with tempfile.NamedTemporaryFile(dir=self.path,delete=False) as out:
            temporary=Path(out.name)
            try:
                out.write(leaf.wire(proof))
            except Exception:
                out.close()
                temporary.unlink(missing_ok=True)
                raise
        try:
            temporary.replace(address)
        finally:
            temporary.unlink(missing_ok=True)


def _walk(prepared, provided=None, cache=None, session=None, fingerprints=None, trace=None):
    nodes, target, _ = prepared
    claims={}
    proofs={}
    hits=0
    if provided is not None:
        mb.require(type(provided) is dict and set(provided)=={n["id"] for n in nodes},
                   "missing or unreferenced graph evidence")
    for node in nodes:
        key=node["id"]
        parents=[claims[p] for p in node.get("parents",[])]
        if provided is not None:
            proof=provided[key]
            claim=_evaluate(node,parents,proof,session)
        elif cache is None:
            proof=_propose(node,parents,session)
            claim=_evaluate(node,parents,proof,session)
        else:
            address=cache.address(node,parents,fingerprints)
            candidate=cache.get(address)
            try:
                claim=_evaluate(node,parents,candidate,session)
            except (ValueError,ArithmeticError):
                proof=_propose(node,parents,session)
                claim=_evaluate(node,parents,proof,session)
                cache.put(address,proof)
            else:
                proof=candidate
                hits+=1
        claims[key]=claim
        proofs[key]=proof
    if trace is not None:
        trace.update(claims)
    return claims[target],proofs,hits


def construct(original, cache=None):
    return _construct(_prepare_plan(original), cache, fingerprints=cache.fingerprints() if cache else None)


def _construct(prepared, cache, session=None, fingerprints=None):
    _,proofs,hits=_walk(prepared,cache=cache,session=session,fingerprints=fingerprints)
    evidence={"format":EVIDENCE,"target":prepared[2],"proofs":proofs}
    mb.require(len(leaf.wire(evidence))<=leaf.EVIDENCE_BYTES,"graph evidence byte limit")
    return evidence,hits


def verify(original, evidence):
    return _verify(_prepare_plan(original), evidence)


def _verify(prepared, evidence, session=None, *, trace=None):
    fields(evidence,"format","target","proofs")
    mb.require(evidence["format"]==EVIDENCE and evidence["target"]==prepared[2],
               "foreign graph target")
    mb.require(len(leaf.wire(evidence))<=leaf.EVIDENCE_BYTES,"graph evidence byte limit")
    mb.require(type(evidence["proofs"]) is dict,"missing graph evidence")
    claim,_,_=_walk(prepared,provided=evidence["proofs"],session=session,trace=trace)
    return {"status":"conditional" if claim.assumptions else "established",
            "rule":claim.kind,"subject":claim.subject,"conclusion":claim.conclusion,
            "unresolved":[claim.assumptions[k] for k in sorted(claim.assumptions)],
            "claim_sha256":claim.digest}


def audit_scope(original, evidence):
    """Report exactly what was replayed, retaining every conditional premise."""
    prepared = _prepare_plan(original)
    claims = {}
    result = _verify(prepared, evidence, trace=claims)
    fingerprints = checker_dependencies.CheckerFingerprints(leaf.PROFILE_MODULES, RULES)
    rules, sources, records = {}, {}, []
    for node in prepared[0]:
        key = node["id"]
        claim = claims[key]
        rule = ("leaf:" if "goal" in node else "edge:") + claim.kind
        if rule not in rules:
            paths = fingerprints.scoped_paths(rule)
            mb.require(paths is not None, "scope report requires the reviewed checker dependencies")
            sources.update({path: fingerprints.sources.hash(path) for path in paths})
            rules[rule] = {"checker_sha256": fingerprints.identity(rule, _source_settings()),
                           "sources": paths}
        records.append({
            "id": key, "rule": rule, "claim_sha256": claim.digest,
            "request_sha256": leaf.digest(node),
            "proof_sha256": leaf.digest(evidence["proofs"][key]),
            "subject_sha256": leaf.digest(claim.subject),
            "conclusion_sha256": leaf.digest(claim.conclusion),
            "depends_on": [{"id": name, "claim_sha256": claims[name].digest}
                           for name in node.get("parents", [])],
            "status": "conditional" if claim.assumptions else "established",
            "unresolved": sorted(claim.assumptions),
        })
    # Hash environment values rather than copying paths or settings into reports.
    return {"format": "encabulator/analysis-scope/1", "target": prepared[2],
            "evidence_sha256": leaf.digest(evidence), "result": result,
            "environment_sha256": leaf.digest(fingerprints.environment),
            "nodes": records, "rules": rules, "sources": sources}


def _batch_plans(plans):
    mb.require(type(plans) is list and 1 <= len(plans) <= MAX_BATCH, "graph batch size limit")
    mb.require(len(leaf.wire(plans)) <= leaf.GOAL_BYTES, "graph batch input byte limit")


def _batch_size(total, index, proof_bytes):
    # Start with both array brackets and charge one comma after the first item.
    total += proof_bytes + int(index > 0)
    mb.require(total <= leaf.EVIDENCE_BYTES, "graph batch evidence byte limit")
    return total


def construct_batch(plans, cache=None):
    """Create individually replayable proofs for a bounded list of graph plans."""
    _batch_plans(plans)
    session = _BatchSession()
    fingerprints = cache.fingerprints() if cache else None
    proofs, results = [], []
    hits = 0
    seen = {}
    size = 2
    for index, original in enumerate(plans):
        prepared = _prepare_plan(original)
        key = prepared[2]
        if key in seen:
            previous, proof_bytes = seen[key]
            # A caller using the Python API can supply a tuple that serializes
            # like a JSON array. Only identical typed trees share construction.
            if weil_source._same_tree(original, plans[previous]):
                size = _batch_size(size, index, proof_bytes)
                proofs.append(deepcopy(proofs[previous]))
                results.append(deepcopy(results[previous]))
                continue
        evidence, count = _construct(prepared, cache, session, fingerprints)
        proof_bytes = len(leaf.wire(evidence))
        size = _batch_size(size, index, proof_bytes)
        proofs.append(evidence)
        results.append(_verify(prepared, evidence, session))
        seen[key] = index, proof_bytes
        hits += count
    return proofs, {"results": results, "cache_replayed": hits, "source_rebuilds": session.source_rebuilds,
                    "shared_proposals": session.shared_proposals}


def verify_batch(plans, proofs):
    """Independently replay a batch and rebuild each registered source once."""
    _batch_plans(plans)
    mb.require(type(proofs) is list and len(proofs) == len(plans), "graph batch evidence count")
    size = 2
    for index, proof in enumerate(proofs):
        size = _batch_size(size, index, len(leaf.wire(proof)))
    session = _BatchSession()
    results = [_verify(_prepare_plan(original), evidence, session)
               for original, evidence in zip(plans, proofs, strict=True)]
    return {"results": results, "source_rebuilds": session.source_rebuilds}


def export_portable(original,evidence,slack):
    """Emit the rational child of a successfully replayed canonical lower bound."""
    return _export_portable(original, evidence, slack, session=None)


def _export_portable(original, evidence, slack, session):
    fields(evidence,"format","target","proofs")
    nodes, _, identity = _prepare_plan(original)
    mb.require(evidence["format"]==EVIDENCE and evidence["target"]==identity
               and len(leaf.wire(evidence))<=leaf.EVIDENCE_BYTES,"foreign graph target")
    target=nodes[-1]
    rule = target.get("rule")
    mb.require(rule in ("weil-spectrum-bracket", "weil-spectrum-lower"),
               "expected canonical lower bound as target")
    mb.require(type(evidence["proofs"]) is dict and set(evidence["proofs"])=={n["id"] for n in nodes},
               "missing or unreferenced graph evidence")
    source=next(n for n in nodes if n["id"]==target["parents"][0])
    goal=source.get("goal")
    mb.require(type(goal) is dict and goal.get("kind")=="canonical-weil-source","expected canonical source")
    claim = _evaluate(source, [], evidence["proofs"][source["id"]], session)
    computed = claim.conclusion
    _evaluate(target, [claim], evidence["proofs"][target["id"]], session)
    endpoints = ("lower", "upper") if rule == "weil-spectrum-bracket" else ("lower",)
    options = _bracket_options(target["parameters"], endpoints)
    transport = evidence["proofs"][target["id"]].get("transport")
    if transport is not None:
        mb.require(transport["method"] == mb.WEIGHTED_DIAGONAL,
                   "sign corners have no single portable matrix")
    return mb.portable_lower(computed["matrix"],target["parameters"]["lower"],slack,
                             uncertainty=options.get("uncertainty"), transport=transport)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("prove","verify","scope","portable","refine","prove-batch","verify-batch"))
    parser.add_argument("plan",type=Path)
    parser.add_argument("proof",type=Path)
    parser.add_argument("--cache",type=Path)
    parser.add_argument("--export",type=Path)
    parser.add_argument("--slack")
    args=parser.parse_args()
    if args.action=="portable" and (args.export is None or args.slack is None):
        parser.error("portable requires --export and --slack")
    if args.action=="refine" and args.export is None:
        parser.error("refine requires --export for the refined goal")
    try:
        original=leaf.read(args.plan,leaf.GOAL_BYTES)
        if args.action=="prove":
            prepared = _prepare_plan(original)
            cache = EvidenceCache(args.cache) if args.cache else None
            evidence,hits=_construct(prepared,cache,fingerprints=cache.fingerprints() if cache else None)
            result=_verify(prepared,evidence)
            with args.proof.open("xb") as out:
                out.write(leaf.wire(evidence))
            result["cache_replayed"]=hits
        elif args.action=="scope":
            result=audit_scope(original,leaf.read(args.proof,leaf.EVIDENCE_BYTES))
        elif args.action=="verify":
            result=verify(original,leaf.read(args.proof,leaf.EVIDENCE_BYTES))
        elif args.action == "prove-batch":
            evidence, result = construct_batch(original, EvidenceCache(args.cache) if args.cache else None)
            with args.proof.open("xb") as out:
                out.write(leaf.wire(evidence))
        elif args.action == "verify-batch":
            result = verify_batch(original, leaf.read(args.proof, leaf.EVIDENCE_BYTES))
        elif args.action=="refine":
            mb.require(args.export.resolve()!=args.proof.resolve(), "use different goal and proof paths")
            mb.require(not args.export.exists() and not args.proof.exists(),
                       "refined goal and evidence paths must be new")
            nodes=plan(original)
            target=nodes[-1]
            mb.require(target.get("rule")=="weil-spectrum-bracket", "expected canonical bracket as target")
            source=next(n for n in nodes if n["id"]==target["parents"][0])
            goal=source.get("goal")
            mb.require(type(goal) is dict and goal.get("kind")=="canonical-weil-source",
                       "expected canonical source")
            _, computed, _ = _leaf_claim(goal, leaf.construct(goal))
            lo,hi=mb.refine(computed["matrix"], target["parameters"]["lower"],
                            target["parameters"]["upper"], **_bracket_options(target["parameters"]))
            target["parameters"].update(lower=lo, upper=hi)
            evidence,_=construct(original)
            result=verify(original,evidence)
            with args.export.open("xb") as out:
                out.write(leaf.wire(original))
            with args.proof.open("xb") as out:
                out.write(leaf.wire(evidence))
        else:
            goal,proof=export_portable(original,leaf.read(args.proof,leaf.EVIDENCE_BYTES),args.slack)
            args.export.mkdir(exist_ok=False)
            for name, value in (("matrix.goal.json",goal),("matrix.proof.json",proof)):
                data=(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode("utf-8")
                (args.export/name).write_bytes(data)
            result={"status":"candidate","scope":"rational positiveDefinite child"}
    except (ValueError,ArithmeticError,OSError,RecursionError,TypeError,KeyError) as error:
        print(leaf.wire(leaf.failure_report(error, proposing=args.action in ("prove","refine","prove-batch"))).decode())
        return 2
    print(leaf.wire(result).decode())
    return 0


if __name__=="__main__":
    sys.exit(main())
