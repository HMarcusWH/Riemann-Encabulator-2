"""Replay a finite DAG with typed mathematical edges and an optional proof cache."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

import analysis_cli as leaf
import matrix_bounds as mb
import routing

GRAPH = "encabulator/analysis-graph/1"
EVIDENCE = "encabulator/analysis-graph-proof/1"
MAX_NODES = 64
MAX_DEPTH = 16
RULES = {
    "weil-spectrum-bracket": 1,
    "inertia-to-positivity": 1,
    "positive-weil-direction": 1,
    "join-literal-energy": 2,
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
    fields(original,"format","nodes","target")
    mb.require(original["format"]==GRAPH and name(original["target"]), "invalid graph target")
    raw=original["nodes"]
    mb.require(type(raw) is list and 1 <= len(raw) <= MAX_NODES, "graph node limit")
    mb.require(len(leaf.wire(original)) <= leaf.GOAL_BYTES, "graph input byte limit")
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
    return raw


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


def _transport(rule, args, parents, proof, propose):
    if rule=="weil-spectrum-bracket":
        fields(args,"lower","upper")
        source=parents[0]
        mb.require(source.kind=="canonical-weil-source","canonical source enclosure required")
        matrix=source.conclusion["matrix"]
        lo,hi=args["lower"],args["upper"]
        if propose:
            return mb.prepare(matrix,lo,hi)
        result=mb.verify(matrix,lo,hi,proof)
        return source.subject,dict(result,scope="finite canonical centered Weil matrix")
    if propose:
        return {}
    fields(proof)
    if rule=="inertia-to-positivity":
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
    observed=leaf.replay(goal,proof)["results"][0]
    conditions={}
    if observed["status"]=="conditional":
        props=observed.get("premises")
        mb.require(type(props) is list and props and all(type(p) is str for p in props),
                   "conditional leaf has no explicit premises")
        for prop in props:
            premise={"subject_sha256":leaf.digest(goal),"profile":goal["kind"],"proposition":prop}
            conditions[leaf.digest(premise)]=premise
    return goal,observed,conditions


def _evaluate(node, parents, proof):
    inertia_certificate=None
    if "goal" in node:
        kind=node["goal"]["kind"]
        subject,conclusion,assumptions=_leaf_claim(node["goal"],proof)
        if kind in INERTIA:
            inertia_certificate=proof["proofs"][leaf.digest(subject)]
    else:
        kind=node["rule"]
        subject,conclusion=_transport(kind,node["parameters"],parents,proof,False)
        assumptions={key:fact for parent in parents for key,fact in parent.assumptions.items()}
    key=leaf.digest({"kind":kind,"subject":subject,"conclusion":conclusion,
                     "unresolved":assumptions,"evidence":leaf.digest(proof),
                     "dependencies":[p.digest for p in parents]})
    return Claim(kind,subject,conclusion,assumptions,key,inertia_certificate)


def _propose(node, parents):
    if "goal" in node:
        return leaf.construct(node["goal"])
    return _transport(node["rule"],node["parameters"],parents,None,True)


def _checker_identity():
    analysis=Path(__file__).resolve().parent
    discovery=analysis.parent
    files=[*analysis.glob("*.py"),*(discovery/"strategy").glob("*.py"),
           discovery/"discover.py",discovery/"verify.py"]
    return leaf.digest({"python":sys.implementation.name+" "+sys.version,
                        "sources":{p.relative_to(discovery).as_posix():
                                       hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in sorted(files)}})


class EvidenceCache:
    """Store candidates only. A cache hit remains subject to full proof replay."""

    def __init__(self,path):
        self.path=Path(path)
        self.path.mkdir(exist_ok=True,parents=True)
        self.identity=_checker_identity()

    def address(self,node,parents):
        data={k:v for k,v in node.items() if k not in ("id","parents")}
        return self.path/(leaf.digest({"checker":self.identity,"rule":data,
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


def _walk(original, provided=None, cache=None):
    nodes=plan(original)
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
            claim=_evaluate(node,parents,proof)
        elif cache is None:
            proof=_propose(node,parents)
            claim=_evaluate(node,parents,proof)
        else:
            address=cache.address(node,parents)
            candidate=cache.get(address)
            try:
                claim=_evaluate(node,parents,candidate)
            except (ValueError,ArithmeticError):
                proof=_propose(node,parents)
                claim=_evaluate(node,parents,proof)
                cache.put(address,proof)
            else:
                proof=candidate
                hits+=1
        claims[key]=claim
        proofs[key]=proof
    return claims[original["target"]],proofs,hits


def construct(original, cache=None):
    _,proofs,hits=_walk(original,cache=cache)
    evidence={"format":EVIDENCE,"target":leaf.digest(original),"proofs":proofs}
    mb.require(len(leaf.wire(evidence))<=leaf.EVIDENCE_BYTES,"graph evidence byte limit")
    return evidence,hits


def verify(original, evidence):
    fields(evidence,"format","target","proofs")
    mb.require(evidence["format"]==EVIDENCE and evidence["target"]==leaf.digest(original),
               "foreign graph target")
    mb.require(len(leaf.wire(evidence))<=leaf.EVIDENCE_BYTES,"graph evidence byte limit")
    mb.require(type(evidence["proofs"]) is dict,"missing graph evidence")
    claim,_,_=_walk(original,provided=evidence["proofs"])
    return {"status":"conditional" if claim.assumptions else "established",
            "rule":claim.kind,"subject":claim.subject,"conclusion":claim.conclusion,
            "unresolved":[claim.assumptions[k] for k in sorted(claim.assumptions)],
            "claim_sha256":claim.digest}


def export_portable(original,evidence,slack):
    """Emit the rational child of a successfully replayed canonical bracket."""
    fields(evidence,"format","target","proofs")
    mb.require(evidence["format"]==EVIDENCE and evidence["target"]==leaf.digest(original)
               and len(leaf.wire(evidence))<=leaf.EVIDENCE_BYTES,"foreign graph target")
    nodes=plan(original)
    target=nodes[-1]
    mb.require(target.get("rule")=="weil-spectrum-bracket","expected canonical bracket as target")
    mb.require(type(evidence["proofs"]) is dict and set(evidence["proofs"])=={n["id"] for n in nodes},
               "missing or unreferenced graph evidence")
    source=next(n for n in nodes if n["id"]==target["parents"][0])
    goal=source.get("goal")
    mb.require(type(goal) is dict and goal.get("kind")=="canonical-weil-source","expected canonical source")
    subject,computed,conditions=_leaf_claim(goal,evidence["proofs"][source["id"]])
    claim=Claim(goal["kind"],subject,computed,conditions,leaf.digest(subject))
    _evaluate(target,[claim],evidence["proofs"][target["id"]])
    return mb.portable_lower(computed["matrix"],target["parameters"]["lower"],slack)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("prove","verify","portable","refine"))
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
            evidence,hits=construct(original,EvidenceCache(args.cache) if args.cache else None)
            result=verify(original,evidence)
            with args.proof.open("xb") as out:
                out.write(leaf.wire(evidence))
            result["cache_replayed"]=hits
        elif args.action=="verify":
            result=verify(original,leaf.read(args.proof,leaf.EVIDENCE_BYTES))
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
                            target["parameters"]["upper"])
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
        print(leaf.wire({"status":"open" if args.action in ("prove","refine") else "rejected",
                         "reason":str(error)}).decode())
        return 2
    print(leaf.wire(result).decode())
    return 0


if __name__=="__main__":
    sys.exit(main())
