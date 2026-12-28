"""Cross-domain transfer and Boardman 8.2 over an installed solver profile."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from end_to_end import BASE, CASE, CLI, PY, ROOT, command, raw, read, server

if not __debug__:
    raise RuntimeError("Enable assertions for qualification")

routes = {r["id"]:r for r in read(BASE/"data/catalogue.json")["routes"]}
objectives = read(BASE/"data/expected.json")
limits = dict(max_bits=65536, construct_work=10000000, replay_work=100000, max_attempts=2)


def request(method, data=None, assertion=None):
    row=routes[method]
    goal=read(BASE/"examples"/row["family"]/(method+".json"))
    if data is not None:
        goal["data"]=data
    return dict(goal=goal,objective=dict(scope=row["scope"],conclusion=assertion or objectives[method],
                allowed_assumptions=[]),mode="auto",limits=dict(limits))


def composite(full, reviewer, tmp, route):
    theorem=request("convergence_boardman")
    theorem["goal"]["data"]["obstruction"]=route
    a=theorem["goal"]["data"]["couple"]
    def node(label, req):
        g=req["goal"]
        pin=sha256(raw(g)+b"\n").hexdigest()
        answer=full.call("goal_solve",req)
        assert answer["objective_met"]
        return dict(id=label,goal=g,expected_goal_sha256=pin,adapter=g["kind"].replace(".","_"),
                    objective=req["objective"],evidence=answer["evidence"],parents=[],expected_parents=[])
    premise = [("exact","exact_couple_verify",a),("target","convergence_conditional",dict(couple=a,target="colimit")),
               ("cycles","convergence_re_infinity",a)]
    if route=="direct":
        premise.append(("w","convergence_whole_obstruction",a))
    else:
        premise.append(("crossing","convergence_crossing",a))
    nodes=[node(label,request(method,subject)) for label,method,subject in premise]
    edges=[dict(id=label,conclusion=method,role="inference",transformation="apply",
                rule="boardman_"+("W" if label=="w" else label)+"_v1") for label,method,_ in premise]
    root=node("target_claim",theorem)
    root.update(parents=edges,expected_parents=deepcopy(edges))
    nodes.append(root)
    def complete(test):
        r=reviewer.call("case_replay",dict(nodes=test,requested=["target_claim"]))
        return r["objectives"]["complete"]
    assert complete(nodes)
    # A perfectly valid proof of vanishing on a different filtered object.
    other=deepcopy(a)
    other["bars"][0]["degree"]=[1,1,0]
    for i,(label,method,_) in enumerate(premise):
        changed=deepcopy(nodes)
        data=other if i!=1 else dict(couple=other,target="colimit")
        changed[i]=node(label,request(method,data))
        assert not complete(changed)
    for i in range(4):
        changed=deepcopy(nodes)
        for key in ("parents","expected_parents"):
            changed[-1][key].pop(i)
        assert not complete(changed)
    stale=deepcopy(nodes)
    stale[-1]["parents"].reverse()
    assert not complete(stale)
    # Save the checked multi-premise problem with independent inputs.
    expected={"format":"encabulator/research-case-expected-v1","requested":["target_claim"],"max_work":100000,"nodes":{n["id"]:dict(adapter=n["adapter"],
              goal_sha256=n["expected_goal_sha256"],allowed_assumptions=[],parents=n["expected_parents"],
              objective=n["objective"]) for n in nodes}}
    src=tmp/("composite-"+route)
    src.mkdir()
    (src/"replay.json").write_bytes(raw(dict(nodes=nodes,requested=["target_claim"],max_work=100000)))
    reference=tmp/"ref.json"
    reference.write_bytes(raw(expected))
    revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    command(PY,"-IB",CASE,"handoff","--request",src/"replay.json","--expect",reference,
            "--out",src/"case","--source-revision",revision)
    command(PY,"-IB",CASE,"check","--case",src/"case","--expect",reference,"--require-objectives")
    print("PASS 8.2",route,"five nodes, nine altered graphs, portable replay",flush=True)


def matrices(full):
    for gap in (False,True):
        # The homological API uses columns. The tower diagram uses target rows.
        outgoing=[["0"],["0" if gap else "1"]]
        incoming=[["1","0"]]
        chain=request("gap_witness" if gap else "minor_pair",assertion={"exact":not gap})
        chain["goal"].update(shape=[1,2,1],incoming=incoming,outgoing=outgoing)
        chain["goal"]={k:chain["goal"][k] for k in ("kind","format","method","ring","shape","incoming","outgoing")}
        assert full.call("goal_solve",chain)["objective_met"]
        maps=[list(map(lambda row:list(map(int,row)),zip(*cols,strict=True))) for cols in (incoming,outgoing)]
        data=dict(direction="inverse",ring="Q",family=dict(kind="diagram",operation="homology",maps=maps))
        req=request("tower_limit",data,{"limit_zero":not gap})
        got=full.call("goal_solve",req)
        assert got["objective_met"] and got["evidence"]["result"]["proof"]["facts"]["proof"]["rank"]==int(gap)
        data["family"]["maps"][1][0][0]=1
        full.call("goal_solve",req,error=True)
    print("PASS column conversion, exact and gapped diagrams and nonzero composites",flush=True)


def combinations(full, reviewer, tmp):
    # Test the actual published example, with its independent objective.
    example = (ROOT / "docs/BOARDMAN-CERTIFICATES.md").read_text(encoding="utf-8")
    grid = json.loads(example.split("```json")[1].split("```")[0])

    def replay(name, req, success):
        path, out = tmp/(name+".json"), tmp/name
        path.write_bytes(raw(req))
        assert command(CLI, "plan", "--request", path) == full.call("goal_plan", req)
        command(CLI, "solve", "--request", path, "--out", out)
        answer = full.call("goal_solve", req)
        assert answer == read(out/"answer.json")
        assert answer["objective_met"] is success
        assert command(CLI, "check", "--case", out, "--expect", path)["verified"]
        audit = reviewer.call("case_replay", read(out/"replay.json"))
        assert audit["objectives"]["complete"] is success
        if name.startswith("grid_"):
            changed = read(out/"replay.json")
            facts = changed["nodes"][0]["evidence"]["result"]["proof"]["facts"]
            row = facts["couple"]["rows"][0]
            assert row["nested_crossing_cap"] == 2
            row["nested_crossing_cap"] = 1
            assert not reviewer.call("case_replay", changed)["objectives"]["complete"]
        return answer["conclusion"], answer["evidence"]["result"]["proof"]["facts"]

    for target in ("colimit", "limit"):
        grid["goal"]["data"]["target"] = target
        conclusion, facts = replay("grid_"+target, grid, True)
        assert conclusion["obstruction_route"] == "crossing"
        assert conclusion["status"] == "proved" and conclusion["conditional"]
        assert all(facts["couple"][k] for k in ("RE_zero", "W_zero", "derived_limit_zero"))
    bar = grid["goal"]["data"]["couple"]["bars"][0]
    bar.update(u=[0,0], v=[1], seed=[[1],[2]])
    conclusion, facts = replay("transposed", grid, False)
    assert conclusion["conditional"] and conclusion["missing"] == ["RE_infty_zero"]
    assert facts["couple"]["W_zero"] and not facts["couple"]["derived_limit_zero"]
    bar.update(u=[1], seed=[[1]])
    conclusion, facts = replay("unbounded", grid, False)
    assert not facts["couple"]["W_zero"] and not conclusion["boardman_applied"]
    assert "crossing_bound" in conclusion["missing"]
    bar.update(prime=4)
    full.call("goal_solve", grid, error=True)
    print("PASS recurrence crossing on both targets, altered caps, transpose, unbounded grid and invalid field", flush=True)

    def tower(family):
        return request("tower_lim1", dict(direction="inverse", ring="Q", family=family), {"lim1_zero":True})
    section = tower(dict(kind="simultaneous", cycle=[[[[2]],[[3]]],[[[-1]],[[7]]]]))
    conclusion, facts = replay("section", section, True)
    assert conclusion["lim1_zero"] and facts["proof"]["quantifier"] == "all_product_targets"
    prefix = tower(dict(kind="unknown", prefix=[1]*32))
    conclusion, facts = replay("prefix", prefix, False)
    assert conclusion["status"] == "inconclusive" and facts["ml"] is None
    print("PASS simultaneous sections and a finite plateau with unknown tail", flush=True)


def run():
    with server(True) as full,server(False) as reviewer,tempfile.TemporaryDirectory() as work:
        combinations(full, reviewer, Path(work))
        matrices(full)
        for route in ("crossing","direct"):
            composite(full,reviewer,Path(work),route)
        req=request("convergence_boardman")
        req["limits"]["construct_work"]=1
        assert full.call("goal_solve",req)["status"]=="open"
        req=request("convergence_boardman")
        req["goal"]["data"]["couple"]["bars"]=[dict(model="boardman_fold",completion="product")]
        req["goal"]["data"].update(theorem="8.10",obstruction="direct")
        answer=full.call("goal_solve",req)
        assert not answer["objective_met"] and answer["conclusion"]["status"]=="disproved"
        print("PASS budget stop and completed fold obstruction")


if __name__=="__main__":
    run()
