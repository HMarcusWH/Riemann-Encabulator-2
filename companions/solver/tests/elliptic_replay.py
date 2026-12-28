"""Replay all 27 grid and six shared-flag regressions through the public CLI.

python3 -IB companions/solver/tests/elliptic_replay.py PATH_TO_encabulator-solver

The golden matrix, ordered-label and target digests come from the separate
2026-12-28 BS #53/#56 probes. No upstream code or network is needed here.
"""
from pathlib import Path
from copy import deepcopy
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]/"verification"))
from check_solver import check


def load(method):
    return json.loads((HERE.parent/"examples"/"elliptic"/(method+".json")).read_text())


def goals():
    for mode in ("strict","tie"):
        pool = load("compatible_pool")
        if mode == "tie":
            for frame in pool["frames"][1:]:
                # In each tied chart add the pivot to the first replacement.
                frame[1][0] = [str(x+y) for x,y in zip(map(int,frame[0][0]),map(int,frame[1][0]+["0"]))]
        yield mode+"-projected", dict(pool,rows="top")
        yield mode+"-zero-extended", pool
        yield mode+"-induced", dict(pool,target_rows="all")
    twenty = load("prepared_signed_grid")
    # Exercise descent on the full problem. Adding and subtracting one
    # actual grid introduces and then cancels all its height-six faces.
    d = [1]+[0]*19
    source = [x+y for x,y in zip(twenty["weights"],d)]
    yield "twenty",dict(twenty,preparation=dict(source=source,subtract=d))
    for j in range(20):
        yield f"twenty-drop-{j:02}",dict(twenty,columns=[k for k in range(20) if j != k])
    flags = load("joint_terminal_flags")
    yield "flags-complete",flags
    for j in range(3):
        yield f"flags-delete-{j}",dict(flags,columns=[k for k in range(3) if j != k])
    altered = dict(flags,weights=[1,-3,3],target_rows="private")
    yield "flags-modified-private-only",dict(altered,rows="private")
    yield "flags-modified-complete",altered


def reject_changed_source(g, ev):
    changed = deepcopy(g)
    pivot = changed["frames" if "frames" in changed else "sources"][0][0]
    pivot[0][0] = str(int(pivot[0][0])+1)
    try:
        check(changed, ev, 1024)
    except ValueError as exc:
        if "another question" not in str(exc):
            raise
    else:
        raise AssertionError("certificate survived a changed source label")


def run(cli):
    if not __debug__:
        raise ValueError("use assertions")
    expected = json.loads((HERE/"elliptic_references.json").read_text())
    successes = 0
    with TemporaryDirectory() as work:
        path = Path(work)/"request.json"
        for name, g in goals():
            ref = expected.pop(name)
            request = dict(goal=g,mode="auto",limits=dict(construct_work=10000000,replay_work=100000,
                           max_attempts=1,max_bits=1024),
                           objective=dict(scope="finite_dictionary",conclusion=dict(decided=True),allowed_assumptions=[]))
            path.write_text(json.dumps(request))
            start = time.monotonic()
            answer = json.loads(subprocess.check_output([cli,"solve","--request",path],timeout=120))
            assert answer["status"] == "checked" and answer["objective_met"] is True,(name,answer)
            ev = answer["evidence"]
            cert = ev["result"]["proof"]["initial"]
            for k,v in ref.items():
                if k == "verdict":
                    assert cert["member"] is (v == "solution"), name
                else:
                    assert cert[k] == v,(name,k,cert[k],v)
            if name == "twenty":
                assert ev["result"]["proof"]["preparation"]["subtraction"]["removed_height_six"] > 0
                assert ev["result"]["conclusion"]["raw_equal"] is True
            if name == "flags-modified-complete":
                assert [row[0] for row in cert["conflict"]] == [0,25,26,27]
                assert cert["vector"] == [[i,"1"] for i in [0,25,26,27]]
            conclusion, _ = check(g,ev,1024)
            assert conclusion == answer["conclusion"] and conclusion["member"] == cert["member"]
            successes += cert["member"]
            reject_changed_source(g, ev)
            bad = deepcopy(ev)
            bad["result"]["proof"]["initial"]["vector"] = []
            try:
                check(g,bad,1024)
            except ValueError:
                pass
            else:
                raise AssertionError(f"accepted empty vector for {name}")
            print(f"{name} {ref['verdict']} {time.monotonic()-start:.3f}s",flush=True)
    assert not expected and successes == 7
    print("PASS 33 source systems, 7 solutions, 26 separators, 33 altered vectors, 33 altered sources")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
