"""Run installed MCP against native CLI and independently replay in a second process.

Usage: python -IB companions/solver/tests/end_to_end.py /path/to/encabulator-solver
Set ENCABULATOR_NATIVE to its matching executable. Requires the staged wheel.
"""
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from time import perf_counter

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
CLI = Path(sys.argv[1]).resolve()
CASE = ROOT / "companions/discovery/research_case.py"
PY = sys.executable
if not __debug__:
    raise RuntimeError("Enable assertions for qualification")


def raw(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()


def read(path):
    return json.loads(path.read_bytes())


def command(*args):
    p=sp.run(args, capture_output=True, timeout=90)
    if p.returncode:
        raise RuntimeError((str(args)[:140],p.stderr[:320],p.stdout[-320:]))
    return json.loads(p.stdout)


class Client:
    def __init__(self, process):
        self.p = process
        self.id = 0

    def rpc(self, method, params, notify=False):
        request = dict(jsonrpc="2.0",method=method,params=params)
        if not notify:
            self.id += 1
            request.update(id=self.id)
        self.p.stdin.write(raw(request)+b"\n")
        self.p.stdin.flush()
        if notify:
            return
        response = json.loads(self.p.stdout.readline())
        assert response["id"] == self.id and "result" in response, str(response)[:360]
        return response["result"]

    def call(self, name, args, error=False):
        response = self.rpc("tools/call",dict(name=name,arguments=args))
        if bool(response.get("isError")) != error:
            raise ValueError(f"{name} returned {str(response)[:380]}")
        return response["structuredContent"]


@contextmanager
def server(native):
    env={k:v for k,v in os.environ.items() if not k.startswith("ENCABULATOR_")}
    if native:
        env["ENCABULATOR_NATIVE"] = os.environ["ENCABULATOR_NATIVE"]
    with tempfile.TemporaryDirectory() as cwd, sp.Popen(
            [PY,"-IB","-m","encabulator_mcp","--profile","solver"],
            cwd=cwd, env=env, stdin=sp.PIPE, stdout=sp.PIPE) as p:
        client = Client(p)
        client.rpc("initialize",dict(protocolVersion="2025-11-25",capabilities={},
                   clientInfo=dict(name="qualification",version="1")))
        client.rpc("notifications/initialized",{},True)
        try:
            yield client
        finally:
            p.stdin.close()
            p.wait(timeout=15)


def alternative(objective):
    """Ask for a different ordinary value, keeping the registered comparison."""
    from fractions import Fraction
    def changed(v):
        if type(v) is bool:
            return not v
        if type(v) is int:
            return v+1
        if isinstance(v,str):
            if v in ("colimit","limit"):
                return "limit" if v=="colimit" else "colimit"
            return str(Fraction(v)+1)
        if isinstance(v,list) and v:
            return [changed(v[0]),*v[1:]]
        if isinstance(v,dict):
            return alternative(v)
        raise ValueError("no other value")
    result = deepcopy(objective)
    if "member" in result:
        result["member"] = not result["member"]
        return result
    if "missing" in result and result.get("status") == "inconclusive":
        result["missing"] = []
        return result
    if "full" in result and "positive" in result:
        result["full"] = [changed(x) for x in result["full"]]
        return result
    for key,value in result.items():
        if key in ("type","assessment","decided","obligations"):
            continue
        try:
            result[key] = changed(value)
            return result
        except ValueError:
            pass
    raise AssertionError(objective)


def spectral_decisions(full,reviewer,tmp):
    # A sign change alone does not distinguish one root from three.
    # An even-order zero and a positive polynomial can agree at both ends.
    guide = full.call("engine_status",{"guide":"solver:calc_spectral_flow"})
    req = guide["arguments"]
    req["goal"] = dict(format="encabulator/solver-goal-v1",kind="spectral.flow",op="bracket",
                       endpoints=["-1","1"],subspace="full",continuity="polynomial")
    count = 0
    for coefs,existence in (([0,1],True),([0,"-1/4",0,1],True),([0,0,1],None),([1,0,1],None)):
        req["goal"]["path"] = [[[str(c)]] for c in coefs]
        for field,target in (("existence",True),("existence",False),("unique",True),("unique",False)):
            req["objective"]["conclusion"]={field:target}
            expected = field=="existence" and target is True and existence is True
            path = tmp/"bracket.request.json"
            path.write_bytes(raw(req))
            case = tmp/("bracket-"+str(count))
            command(CLI,"solve","--request",path,"--out",case)
            answer = full.call("goal_solve",req)
            assert raw(answer)==raw(read(case/"answer.json"))
            assert answer["status"]=="checked" and answer["objective_met"] is expected
            claim = answer["conclusion"]
            assert claim["unique"] is None and claim["existence"] is existence
            bundle = read(case/"replay.json")
            result = reviewer.call("case_replay",bundle)
            assert result["replayed"] is True and result["objectives"]["complete"] is expected
            count += 1
    assert count==16
    print("PASS 16 installed spectral decisions",flush=True)


def run(log=None):
    catalogue = read(BASE/"data/catalogue.json")
    want = read(BASE/"data/expected.json")
    assert command(CLI,"catalogue") == catalogue
    assert {row["id"] for row in catalogue["routes"]} == set(want)
    assert len(want)==70
    revision = sp.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    sys.path.insert(0, str(BASE / 'tests'))
    import solver_coverage
    from interface_observations import Observations, digest
    observations = Observations("handoff", 350)
    observed = {}
    times=[]
    with server(True) as full, server(False) as reviewer, tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        assert len(full.rpc("tools/list",{})["tools"]) == 9
        report = reviewer.call("engine_status",{})
        assert "goal_solve" in report["unavailable"] and "case_replay" in report["available_tools"]
        producer_manifest = full.call("case_adapters",{})
        reviewer_manifest = reviewer.call("case_adapters",{})
        assert reviewer_manifest["count"] == 100
        reviewer.call("goal_solve",read(BASE/"examples/request.json"),error=True)
        for file in sorted((BASE/"fixtures/examples").glob("*.json")):
            fixture=read(file)
            for op in ("plan","solve","replay"):
                if op+"_call" not in fixture:
                    continue
                call=fixture[op+"_call"]["params"]
                if op=="replay":
                    assert reviewer.call(**dict(name=call["name"],args=call["arguments"]))["objectives"]["complete"] == fixture["expected_replay_objectives_complete"]
                else:
                    assert full.call(call["name"],call["arguments"])==fixture["expected_"+op]
        print("PASS 7 audited calls and installed producer-free replay", flush=True)
        for entry in catalogue["routes"]:
            name=entry["id"]
            goal=read(BASE/"examples"/entry["family"]/(name+".json"))
            obj=dict(scope=entry["scope"],conclusion=want[name],allowed_assumptions=[])
            limits=dict(construct_work=10_000_000,replay_work=100_000,max_bits=65536,max_attempts=2)
            # Start where an MCP client starts. Compare against the separate
            # repository fixture before forwarding the server's own arguments.
            guide=full.call("engine_status",{"guide":"solver:"+name})
            assert guide["tool"] == "goal_plan" and guide["adapter"] == entry["adapter"], name
            request=guide["arguments"]
            assert raw(request)==raw(dict(goal=goal,objective=obj,mode="auto",limits=limits)),name
            path=tmp/(name+".json")
            path.write_bytes(raw(request))
            case=tmp/name
            # Retain this separately before any producer runs.
            expect=tmp/(name+".expected")
            expected=command(CLI,"expect","--request",path)
            expect.write_bytes(raw(expected))
            plan=command(CLI,"plan","--request",path)
            assert plan==full.call("goal_plan",request),name
            start=perf_counter()
            result=command(CLI,"solve","--request",path,"--out",case)
            native=perf_counter()-start
            assert result.get("objective_met") is True,(name,str(result)[:290])
            assert command(CLI,"check","--case",case,"--expect",path)["verified"]
            answer=read(case/"answer.json")
            start=perf_counter()
            assert raw(full.call("goal_solve",request)) == raw(answer),name
            elapsed=perf_counter()-start
            assert answer["route"]==name and answer["goal_sha256"]==sha256(raw(goal)+b"\n").hexdigest()
            inputs=read(case/"replay.json")
            start=perf_counter()
            replay=reviewer.call("case_replay",inputs)
            replay_time=perf_counter()-start
            assert replay["objectives"]["complete"],(name,str(replay)[:400])
            node, = inputs["nodes"]
            assert replay["objectives"]["met"] == [node["id"]], name
            target=tmp/(name+".portable")
            command(PY,"-IB",CASE,"handoff","--request",case/"replay.json","--expect",expect,
                    "--out",target,"--source-revision",revision)
            moved=tmp/(name+".moved")
            target.rename(moved)
            moved_verdict = command(PY,"-IB",CASE,"check","--case",moved,"--expect",expect,"--require-objectives")
            corrupted = deepcopy(inputs)
            corrupted["nodes"][0]["evidence"] = solver_coverage.corrupt(entry, node["evidence"])
            assert raw(corrupted) != raw(inputs)
            rejected = reviewer.call("case_replay", corrupted)
            assert rejected["replayed"] is False and rejected["unresolved"] == [node["id"]], name
            assert rejected["nodes"][0]["status"] == "rejected" and not rejected["objectives"]["complete"], name
            bad=deepcopy(inputs)
            changed = alternative(node["objective"]["conclusion"])
            bad["nodes"][0]["objective"]["conclusion"]=changed
            denied = reviewer.call("case_replay",bad)["objectives"]
            assert not denied["complete"] and denied["unmet"] == [node["id"]], (name,denied)
            negative = dict(request, objective=dict(obj,conclusion=changed))
            path.write_bytes(raw(negative))
            unmet = command(CLI,"solve","--request",path)
            assert unmet["status"]=="checked" and unmet["objective_met"] is False, name
            assert raw(unmet["evidence"]) == raw(answer["evidence"]), name
            moved_checked = True
            observed[name] = solver_coverage.observe(entry, goal, answer, moved_checked)
            fixture = name+" / "+entry["goal"]
            for op, value in (("plan", plan), ("solve", answer), ("relocate_producer_free", moved_verdict)):
                observations.record(fixture, op, "retained_semantic_expectation", request, value,
                                    original_expectation_sha256=digest(expected), goal_sha256=answer["goal_sha256"],
                                    producer_removed=(op == "relocate_producer_free"))
            observations.record(fixture, "valid_objective_change", "objective_false", negative, unmet,
                                original_request_sha256=digest(request), objective_met=False,
                                evidence_sha256=digest(answer["evidence"]), independently_unmet=denied["unmet"])
            observations.record(fixture, "proof_mutation", "reject_evidence", request, rejected,
                                original_evidence_sha256=digest(answer["evidence"]),
                                mutation_sha256=digest(corrupted["nodes"][0]["evidence"]),
                                producer_removed=True, node_status="rejected")
            times.append(dict(route=name,cli_ms=round(native*1000,2),solve_ms=round(elapsed*1000,2),
                         replay_ms=round(replay_time*1000,2),answer_bytes=len(raw(answer)),replay_bytes=len(raw(inputs))))
            print("PASS",name, flush=True)
        spectral_decisions(full,reviewer,tmp)
        request["goal"]=read(BASE/"examples/homological/gap_witness.json")
        del request["goal"]["method"]
        request["objective"].update(scope="finite_complex",conclusion={"exact":False,"gap":1})
        assert len(full.call("goal_plan",request)["routes"]) == 2
        assert full.call("goal_solve",request)["objective_met"]
        request["limits"]["max_attempts"]=1
        assert full.call("goal_solve",request)["status"]=="open"
    solver_coverage.audit(CLI, catalogue["routes"], observed, producer_manifest, reviewer_manifest)
    observations.finish(log)
    print(json.dumps(times,separators=(",",":")))


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver", type=Path)
    parser.add_argument("--out", type=Path)
    run(parser.parse_args().out)
