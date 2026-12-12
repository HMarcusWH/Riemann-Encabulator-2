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
FACTOR_ERROR = ("shifted-factor residual violates the strict bound", "INVALID_PROOF",
                "shifted-factor residual is outside the strict bound")
TARGET_ERROR = ("independently supplied goal differs from the exact conclusion", "TARGET_MISMATCH",
                "verified conclusion differs from the independently supplied goal")


def invoke(command,*args):
    return subprocess.run(command+list(map(str,args)),capture_output=True,timeout=140)


def result(command,*args):
    replay=invoke(command,*args)
    if replay.returncode:
        raise ValueError(replay.stdout.decode()+"\n"+replay.stderr.decode())
    return json.loads(replay.stdout)


def portable_wire(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode("utf-8")


def require_rejection(proof, goal, expected):
    """A crash, malformed request or capacity stop cannot satisfy a mutation control."""
    diagnostic, code, message = expected
    python = invoke(PY, proof, goal)
    if (python.returncode != 1 or python.stdout or
            python.stderr.replace(b"\r\n", b"\n") != f"proof-v1 replay failed: {diagnostic}\n".encode()):
        raise ValueError(f"expected Python rejection for {code}, got {python!r}")
    node = invoke(NODE, proof, goal)
    verdict = {"status": "rejected", "phase": "replay", "code": code, "message": message}
    if node.returncode != 1 or node.stderr or json.loads(node.stdout) != verdict:
        raise ValueError(f"expected Node replay rejection for {code}, got {node!r}")


def check_child(source, evidence, portable, slack):
    result(GRAPH, "portable", source, evidence, "--export", portable, "--slack", slack)
    goal, proof = portable / "matrix.goal.json", portable / "matrix.proof.json"
    if result(PY, proof, goal) != json.loads(goal.read_bytes()):
        raise ValueError("Python rational subgoal replay changed the target")
    if result(NODE, proof, goal)["status"] != "established":
        raise ValueError("Node rational subgoal replay failed")

    bad = portable / "altered.json"
    changed = json.loads(proof.read_bytes())
    changed["steps"][1]["witness"]["factor"][0][0] = "0"
    bad.write_bytes(portable_wire(changed))
    require_rejection(bad, goal, FACTOR_ERROR)
    changed = json.loads(goal.read_bytes())
    changed["matrix"][0][0] = "0"
    bad.write_bytes(portable_wire(changed))
    require_rejection(proof, bad, TARGET_ERROR)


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
        check_child(source, evidence, work / "portable", SLACK)
        sharp = ANALYSIS / "examples/graph-weil-sharp.goal.json"
        weighted = work / "sharp.proof.json"
        receipt = result(GRAPH, "prove", sharp, weighted, "--cache", cache)
        if (receipt["cache_replayed"] != 1 or receipt["status"] != "established"
                or receipt["unresolved"] or receipt["conclusion"]["method"] != "weighted-diagonal/1"):
            raise ValueError("weighted bracket failed or reused the wrong graph dependency")
        check_child(sharp, weighted, work / "weighted", "1/" + str(10**72))
        print("Canonical source, proof graph, cache, and both Python/Node rational claims passed.")


if __name__=="__main__":
    main()
