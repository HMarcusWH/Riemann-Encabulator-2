"""Cross the existing solver-evidence and composition boundaries with independent small witnesses."""
import argparse
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument("--re2", type=Path, required=True)
cli.add_argument("--save", type=Path, help="new directory for two rechecked page bundles")
args=cli.parse_args()
root=args.re2.resolve()
kit=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(kit),str(root)]
from verification import check_solver as S, check_composition as C, check_composition_formal as F
from verification import check_composition_handoff as hand
from verification import check_solver_homological as H
from companions.discovery import research_case as rc
from model import read, need, bind
from solve import solve
from review import check
from translated import export
from replay import complexes
from bridge import Audit
sys.path.insert(0,str(root/"companions/solver/tests"))
from test_flag_ranks import page_example

def schedule(g, facts):
    target, receipt = page_example(g, facts, Counter())
    ranks, _ = S.check(target, receipt)
    need(ranks["pages"] == facts["pages"], "solver page schedule")
    return ranks


def rejected(f,*a):
    try:
        f(*a)
    except ValueError:
        return 1
    raise RuntimeError("an invalid control passed")


def outer(g,r):
    doc=dict(format="encabulator/solver-evidence-v1",goal_sha256=S.digest(g),result=r)
    verified,work=S.check(g,doc)
    need(verified==r["conclusion"] and work>0,"outer evidence")
    return doc


def pilot(survivor,where):
    # The two admitted complexes have one arrow x -> y at page 2 and
    # zero or one survivor. Construct exact lifts independently of H.filtered.
    req=read(root/"companions/solver/examples/composition/filtered_pages.json")
    s=req["objects"]["subject"]
    if survivor:
        s.update(basis=["x","y","z"],filtration=[0,2,0],
                 complex=dict(grading="cochain",degrees=[0,1,1],
                              d=[["0","1","0"],["0"]*3,["0"]*3]))
    C.validate(req)
    choice=C.selected(req,s,"page_target_v1","tuple")
    expected=hand.expectations(req,choice)
    goals=C.questions(req,s,choice)
    diag=check(goals["page"],solve(goals["page"]))
    schedule(goals["page"],diag)
    k=int(survivor)
    n=2+k
    unit=lambda i:["1" if j==i else "0" for j in range(n)]
    x,y=unit(0),unit(1)
    z=[unit(2)] if k else []
    one=[["1"]] if k else []
    src=dict(lifts=[x]+z+[y],denominators=[y],bidegrees=[[0,0]]+([[0,1]] if k else [])+[[2,-1]],
             d=[unit(n-1)]+[["0"]*n for _ in range(n-1)])
    stable=dict(lifts=z,denominators=[y,y],bidegrees=[[0,1]] if k else [],d=[["0"]] if k else [])
    rule=dict(declaration="RE2.FilteredTowers.shiftedStrong",lean="4.37.1",
              source_sha256=hashlib.sha256((root/"companions/solver/lean/FilteredTowers.lean").read_bytes()).hexdigest())
    witnesses=dict(page=dict(source=src,target=stable,homology=[unit(1)] if k else [],
                             transition=one,inverse=one),
                   next=dict(source=stable,target=stable,homology=one,transition=one,inverse=one),
                   target=dict(stable=stable,cohomology=z,comparison=one,exhaustive_at=0,zero_at=3,rule=rule))
    facts=dict(page=dict(page=2,dimension=n,d_rank=1,next_dimension=k),
               next=dict(page=3,dimension=k,d_rank=0,next_dimension=k),
               target=dict(strong=True,target_dimension=k,stable_by=3))
    # The sidecar is used only for the schedule. It cannot certify a representative.
    need(diag["stable_from"]==3 and diag["pages"][2:]==[[2,n,1],[3,k,0]],"predicted page")
    ev={}
    for slot in witnesses:
        g=goals[slot]
        r=dict(scope="finite_complex",route=g["method"],proof=witnesses[slot],
               conclusion=dict(type=g["method"],**facts[slot]))
        ev[slot]=outer(g,r)
    ev["root"]=dict(type="page_target",page=2,differential_rank=1,stable_by=3,target_dimension=k,
                    target_basis=z,comparison=one,page_sha256=C.digest(stable),
                    subject_sha256=C.digest(s),inherited_assumptions=[])
    def bundle(evidence):
        pins={}
        nodes=[]
        for slot in choice["slots"]:
            key=slot["id"]
            node=dict(id=key,method=slot["method"],parents=C.expected_parents(slot,pins),
                      goal_sha256=C.digest(goals[key]),evidence=evidence[key])
            nodes.append(node)
            pins[key]=C.digest(node)
        return dict(format="encabulator/composition-proof-v1",request_sha256=C.digest(req),
                    subject_sha256=C.digest(s),registry_sha256=C.digest(C.REGISTRY),
                    checker_sha256=C.checker_identity("filtered_pages"),plan_sha256=C.digest(choice),
                    candidate=dict(nodes=nodes,rule=choice["rule"],strategy=choice["strategy"]),
                    formal_receipt=None)
    proof=bundle(ev)
    verified=C.check(req,proof)
    need(verified["objective_met"] and not verified["formal"],"wrong proof scope")
    docs=hand.documents(req,proof,verified)
    need(not docs["handoff"]["case_projection"],"unexpected case projection")
    need(hand.check(req,proof,docs,expected=expected)==verified,"manifest")
    where.mkdir()
    for name,obj in dict(request=req,proof=proof,**docs).items():
        (where/(name+".json")).write_bytes(C.raw(obj))
    command=[sys.executable,"-IBS",str(root/"companions/discovery/composition.py"),"check",
             "--request",str(where/"request.json"),"--proof",str(where/"proof.json"),
             "--expect",str(where/"expectation.json"),"--handoff",str(where/"handoff.json")]
    need(json.loads(subprocess.check_output(command,cwd=root))==verified,"fresh process replay")
    # Rebuild all parent hashes. The mathematics must still be checked.
    bad=deepcopy(ev)
    bad["page"]["result"]["proof"]["source"]["lifts"][0][0]="-1"
    neg=rejected(C.check,req,bundle(bad))
    bad=deepcopy(ev)
    bad["page"]["result"]["proof"]=diag
    neg+=rejected(C.check,req,bundle(bad))
    bad=deepcopy(docs)
    bad["handoff"]["measurements"]["nodes"]=3
    neg+=rejected(hand.check,req,proof,bad)
    if not survivor:
        native=read(root/"companions/mcp/src/encabulator_mcp/reviews.json")["filtered_pages"]
        need(verified==C.check(req,native["arguments"]["proof"]),"shipped result mismatch")
    return dict(target_dimension=k,first_stable=3,outer_nodes=len(proof["candidate"]["nodes"]),
                objective_met=True,formal=False,cli_handoff=True,negative_controls=neg)


def main(out):
    examples=[pilot(False,out/"plain"),pilot(True,out/"survivor")]
    source=read(kit/"examples/cancellation.json")
    goal=read(root/"companions/solver/examples/composition/filtered_pages.json")
    goal["objects"]["subject"]=dict(kind="filtered_pages",basis=["x0","x1","y1","y3"],
                                   **{k:source[k] for k in ("complex","filtration","page","ring")})
    # General filtered complexes now pass the composition pilot. They
    # still require distinct coordinates and a proof for this very input.
    C.validate(goal)
    malformed=deepcopy(goal)
    malformed["objects"]["subject"]["basis"][1]="x0"
    controls=rejected(C.validate,malformed)
    stale=read(root/"companions/mcp/src/encabulator_mcp/reviews.json")["filtered_pages"]
    rejected(C.check,goal,stale["arguments"]["proof"])
    need(S.digest(source)!=bind(source),"namespace test")
    total=0
    test=[(source,4)]+[(g,8) for j,g in enumerate(complexes(Random(577))) if j>=324 and g["complex"]["degrees"]]
    nodes=[]
    expected=dict(format=rc.EXPECTED,max_work=100000,nodes={},requested=[])
    for g,step in test:
        key=f"t{total:02}"
        # Derive the new translated question from the original complex before constructing proof.
        target=dict(format=g["format"],kind="convergence.strong",method="boardman_whole",
                    ring="Q",complex=g["complex"],filtration=g["filtration"],step=step,compute_W=True)
        objective=dict(scope="tower_diagnostic",allowed_assumptions=[],
                       conclusion=dict(type="boardman_whole",boardman_applied=False,
                                       translated_strong=True,W_zero=True))
        expected["requested"].append(key)
        expected["nodes"][key]=dict(adapter="convergence_strong",goal_sha256=S.digest(target),
                                    objective=objective,allowed_assumptions=[],parents=[])
        plan=solve(g)
        schedule(g, check(g, plan))
        pair=export(H,g,plan,step)
        dest,r=pair["goal"],pair["result"]
        need(dest==target,"changed translated source")
        ev=outer(dest,r)
        nodes.append(dict(id=key,adapter="convergence_strong",goal=target,evidence=ev,
                          scope="tower_diagnostic",parents=[],allowed_assumptions=[],
                          expected_goal_sha256=S.digest(target),expected_parents=[],objective=objective))
        need(r["scope"]=="tower_diagnostic" and r["proof"]["obligations"]==["theorem_8_2"]
             and r["conclusion"]["boardman_applied"] is False,"overclaim")
        if total==0:
            controls+=rejected(S.check,dest,dict(ev,goal_sha256=bind(dest)))
            controls+=rejected(S.check,dest,dict(ev,result=dict(r,scope="finite_complex")))
            bad=deepcopy(ev)
            bad["result"]["conclusion"]["boardman_applied"]=True
            controls+=rejected(S.check,dest,bad)
        total+=1
    need(total==51,"missing translated examples")
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        origin=tmp/"origin"
        moved=tmp/"moved"
        replay=dict(nodes=nodes,requested=expected["requested"],max_work=expected["max_work"])
        (tmp/"expected.json").write_bytes(rc.canonical(expected))
        (tmp/"request.json").write_bytes(rc.canonical(replay))
        initial=rc.handoff(tmp/"request.json",tmp/"expected.json",origin,"local-shtuka-replay")
        need(initial["objectives"]["complete"],"handoff did not satisfy original objectives")
        origin.rename(moved)
        report=rc.check_case(moved,expected)
        need(report["objectives"]["complete"] and len(report["nodes"])==total and
             all(n["status"]=="replayed" and n["verified_scope"]=="tower_diagnostic"
                 for n in report["nodes"]),"moved case replay")
        overclaim=deepcopy(expected)
        overclaim["nodes"]["t00"]["objective"]["conclusion"]["boardman_applied"]=True
        need(not rc.check_case(moved,overclaim)["objectives"]["complete"],"promoted a diagnostic")
        controls+=1
    # Cover every registered-family block inside the current finite level range.
    family=read(root/"companions/solver/examples/composition/filtered_family.json")
    model=family["objects"]["subject"]["source"]
    for route in ("crossing","direct"):
        F.validate(model,C.REGISTRY["couple"],"colimit","8.2",route)
    audit=Audit(root)
    blocks=[]
    for n in range(-16,8):
        levels=[a+b*n+c*abs(n) for a,b,c in model["levels"]]
        deg=[a+b*n for a,b in model["degrees"]]
        cols=[list(map(str,v)) for v in zip(*model["differential"])]
        r=1+abs(n)
        g=dict(kind="spectral.page",method="filtered_lifts",format=source["format"],ring="Q",
               complex=dict(grading="cochain",degrees=deg,d=cols),filtration=levels,page=r)
        res=audit.verify(g,solve(g))
        schedule(g, res)
        need(res["degree_pairs"]==[[2*n,n,n+r]] and res["stable_from"]==r+1 and
             res["stable_dimension"]==1 and res["pages"][r]==[r,3,1],"family rank")
        page,nxt,_,_=H.filtered(g,None,True)
        need(nxt["lifts"]==[["0","0","1"]] and page["d"][0]==["0","0","1"],"sign or survivor")
        blocks.append(dict(index=n,page=r,first_stable=r+1))
    return dict(pilots=examples,translated_outer=total,moved_nodes=len(report["nodes"]),other_controls=controls,
                family=dict(blocks=blocks,**audit.summary()),
                goal_hashes=dict(kit=bind(source),solver=S.digest(source)))

if args.save:
    args.save.mkdir()
    result=main(args.save.resolve())
else:
    with tempfile.TemporaryDirectory() as work:
        result=main(Path(work))
print(json.dumps(result,indent=2))
