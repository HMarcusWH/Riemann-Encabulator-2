"""Exercise whole-matrix source replay and independent proof-v1 admission."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
ANALYSIS=ROOT/"companions/discovery/analysis"
GRAPH=[sys.executable,"-B",str(ANALYSIS/"proof_graph.py")]
PY=[sys.executable,"-B",str(ROOT/"verification/check_proof_v1.py")]
NODE=["node",str(ROOT/"companions/proof-runtime/cli.mjs"),"admit"]
SLACK="1/"+str(10**33)


def invoke(command,*args):
    return subprocess.run(command+list(map(str,args)),capture_output=True,timeout=140)


def result(command,*args):
    replay=invoke(command,*args)
    if replay.returncode:
        raise ValueError(replay.stdout.decode()+"\n"+replay.stderr.decode())
    return json.loads(replay.stdout)


def portable_wire(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode("utf-8")


def main():
    audit=invoke([sys.executable,"-B",str(ANALYSIS/"checker_dependencies.py")],"--check")
    if audit.returncode:
        raise ValueError(audit.stdout.decode()+"\n"+audit.stderr.decode())
    source=ANALYSIS/"examples/graph-weil.goal.json"
    with tempfile.TemporaryDirectory() as work:
        work=Path(work)
        evidence=work/"graph.proof.json"
        cache=work/"cache"
        first=result(GRAPH,"prove",source,evidence,"--cache",cache)
        replay=result(GRAPH,"verify",source,evidence)
        second=result(GRAPH,"prove",source,work/"cached.json","--cache",cache)
        if first.pop("cache_replayed")!=0 or second.pop("cache_replayed")!=2 or first!=replay or first!=second:
            raise ValueError("cold, cached and independent replay disagree")
        if replay["status"]!="established" or replay["unresolved"] or replay["conclusion"]["dimension"]!=9:
            raise ValueError("canonical result did not close at its finite scope")
        portable=work/"portable"
        result(GRAPH,"portable",source,evidence,"--export",portable,"--slack",SLACK)
        goal,proof=portable/"matrix.goal.json",portable/"matrix.proof.json"
        if result(PY,proof,goal)!=json.loads(goal.read_bytes()):
            raise ValueError("Python rational subgoal replay changed the target")
        if result(NODE,proof,goal)["status"]!="established":
            raise ValueError("Node rational subgoal replay failed")

        bad=work/"altered.json"
        changed=json.loads(proof.read_bytes())
        changed["steps"][1]["witness"]["factor"][0][0]="0"
        bad.write_bytes(portable_wire(changed))
        if any(invoke(cmd,bad,goal).returncode!=1 for cmd in (PY,NODE)):
            raise ValueError("modified factor did not reject in both replayers")
        changed=json.loads(goal.read_bytes())
        changed["matrix"][0][0]="0"
        bad.write_bytes(portable_wire(changed))
        if any(invoke(cmd,proof,bad).returncode!=1 for cmd in (PY,NODE)):
            raise ValueError("modified target did not reject in both replayers")
        print("Canonical source, proof graph, persistent replay, and Python/Node rational claim passed.")


if __name__=="__main__":
    main()
