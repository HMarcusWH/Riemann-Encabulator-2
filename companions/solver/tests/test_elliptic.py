"""Complement the 33-system replay with the other finite elliptic routes.

    python3 -IB companions/solver/tests/test_elliptic.py PATH_TO_encabulator-solver
"""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "verification"))
from check_solver_elliptic import check


def load(method):
    return json.loads((HERE.parent / "examples" / "elliptic" / (method + ".json")).read_text())


def reject(g, r, bits=1024):
    try:
        check(g, r, bits)
    except ValueError:
        return
    raise AssertionError(f"accepted edited {g['method']} evidence")


def run(cli, g):
    scope = "finite_dictionary" if "columns" in g else "finite_equation"
    request = dict(
        goal=g, mode="auto",
        limits=dict(construct_work=10000000, replay_work=100000, max_attempts=1, max_bits=1024),
        objective=dict(scope=scope, conclusion=dict(type=g["kind"]), allowed_assumptions=[]),
    )
    with TemporaryDirectory() as work:
        path = Path(work) / "request.json"
        path.write_text(json.dumps(request))
        answer = json.loads(subprocess.check_output([cli, "solve", "--request", path], timeout=120))
    assert answer["status"] == "checked" and answer["objective_met"]
    r = answer["evidence"]["result"]
    check(g, r, 1024)
    reject(g, dict(r, scope="unrestricted"))
    return r


def main(cli):
    if not __debug__:
        raise ValueError("assertions required")
    g = load("both_planes")
    g["points"] = [["2", "5"], ["2", "-5"]]
    g["matrix"][2] = [["-5"], ["1"]]
    r = run(cli, g)
    assert r["proof"]["unaccounted_degree"][3] == 2
    reject(dict(g, points=[["2", "6"]]), r)
    g = load("symbol_templates")
    g["places"] = [7, 11]
    r = run(cli, g)
    assert r["conclusion"]["member"]
    reject(dict(g, places=[7, 9]), r)
    reject(g, r, 1)
    for t in ("1e999999999", "2/2", "0", "1", "3/-2", True):
        reject(dict(g, tuples=[[t, "3"]]), r)
    g = dict(g, places=[], weight=3, tuples=[["2", "3", "5"]], target=[["-30", 1]])
    assert not run(cli, g)["conclusion"]["member"]
    g = load("marked_minor_faces")
    r = run(cli, g)
    assert len(r["proof"]["coefficients"]) == 120
    reject(g, r, 8)
    g["frames"][0][1] = g["frames"][0][0]
    reject(g, r)
    g = load("order_six_blocks")
    r = run(cli, g)
    assert r["conclusion"]["kernel"] and r["conclusion"]["image_terms"] == 576
    del r["proof"]["trace"][1]
    reject(g, r)
    g = load("terminal_comparison")
    r = run(cli, g)
    assert r["conclusion"]["comparison"] and r["conclusion"]["support"] == 900
    r["proof"]["grids"]["coefficients"] = r["proof"]["children"]["coefficients"]
    reject(g, r)
    g = load("separator_enlargement")
    r = run(cli, g)
    p = r["proof"]
    assert not p["initial"]["member"] and p["expanded"]["member"]
    assert p["priorities"][0][1] != "0"
    stale = deepcopy(r)
    stale["proof"]["expanded"] = p["initial"]
    reject(g, stale)
    p["initial"]["conflict"][0][2][0] = 9999
    reject(g, r)
    print("PASS six additional methods, both symbol weights, divisor orders and negative controls")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
