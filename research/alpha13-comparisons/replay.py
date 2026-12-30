"""Recheck a moved result file without any of the construction functions."""
import argparse
import ast
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DROP = {
    "b07/peer.py":{"produce"}, "b11/peer.py":{"produce"},
    "c06/green.py":{"produce","_gram","_upper"}, "c06/window.py":{"_events","measure"},
    "c06/peer.py":{"produce"}, "panel.py":set(), "z3bridge.py":set()
}


def reduced(dst):
    for name,drop in DROP.items():
        src = ast.parse((ROOT/name).read_text(encoding="utf-8"))
        remove = [f for f in src.body if isinstance(f,ast.FunctionDef) and f.name in drop]
        if len(remove)!=len(drop):
            raise ValueError(f"review export list changed in {name}")
        src.body = [f for f in src.body if f not in remove]
        path = dst/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(ast.unparse(src)+"\n",encoding="utf-8")
    (dst/"replay.py").write_bytes(Path(__file__).read_bytes())


def review(data):
    from panel import panel, challenge_rows, canonical, expect
    cases = data["cases"]
    if set(cases)!={key for key,*_ in panel()} or data["protocol"]!="peer-panel/v1":
        raise ValueError("panel membership")
    total = 0
    for name,peer,q in panel():
        if hasattr(peer,"produce") or ROOT not in Path(peer.__file__).resolve().parents:
            raise ValueError("unexpected module")
        record = cases[name]
        p = record["proof"]
        if canonical(q)!=canonical(record["question"]) or len(canonical(p))!=record["payload_bytes"]:
            raise ValueError("original question or bytes")
        checked = peer.review(q,p)
        expect(name,q,checked)
        if canonical(checked)!=canonical(record["review"]):
            raise ValueError("outcome mismatch")
        rejected = []
        if name in challenge_rows():
            for kind,other,wrong in peer.controls(q,p):
                try:
                    peer.review(other,wrong)
                except ValueError:
                    rejected.append(kind)
                else:
                    raise ValueError(kind)
        if rejected!=record["rejected"]:
            raise ValueError("control list")
        total += len(rejected)
    print(f"Reviewed {len(cases)} records, refused {total} substitutions, constructors removed.")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("result",type=Path)
    parser.add_argument("--reduced",action="store_true",help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.reduced:
        review(json.loads(args.result.read_bytes()))
    else:
        with tempfile.TemporaryDirectory() as work:
            dst = Path(work)
            reduced(dst)
            (dst/"moved.json").write_bytes(args.result.read_bytes())
            subprocess.run([sys.executable,"-B","replay.py","moved.json","--reduced"],
                           cwd=dst,check=True,timeout=180)
