"""Cross-check finite flag evidence without calling the new checker internals.

Run with python3 -IBS companions/solver/tests/test_flag_ranks.py. Add
--solver /path/to/encabulator-solver to compare every native receipt as well.
"""
import argparse
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
KIT = ROOT / "research/kits/shtuka"
sys.path[:0] = [str(KIT), str(ROOT / "verification"), str(ROOT / "companions/discovery")]
import check_solver as S
import check_solver_homological as H
import research_case as rc
import replay as kit
from model import eye, linear, need, read
from solve import inverse, matches


def evidence(g, proof, conclusion):
    proof["source_sha256"] = S.digest(g)
    conclusion["type"] = g["method"]
    result = dict(scope=S.provider(g)["scope"], route=g["method"], proof=proof, conclusion=conclusion)
    return dict(format="encabulator/solver-evidence-v1", goal_sha256=S.digest(g), result=result)


def grid(a, b, pairs):
    return [[i, j, sum(x >= i and y >= j for x, y in pairs)]
            for i in sorted(set(a)) for j in sorted(set(b))]


def flag_example(g):
    a, b = [g[side]["levels"] for side in ("left", "right")]
    left, right = [[[Q(x) for x in col] for col in g[side]["basis"]] for side in ("left", "right")]
    inv = inverse(right)
    matrix = [[sum(x*y for x, y in zip(row, col)) for row in inv] for col in left]
    pairs = sorted([a[x], b[y]] for x, y in matches(a, b, matrix))
    proof = dict(left=sorted([i, m] for i, m in Counter(a).items()),
                 right=sorted([i, m] for i, m in Counter(b).items()), quadrants=grid(a, b, pairs))
    return evidence(g, proof, dict(joint=pairs, pos=sorted(j-i for i, j in pairs), degree=sum(b)-sum(a)))


def page_example(g, result, counts):
    """Read the outgoing maps directly from the old quotient-and-lift implementation."""
    f, _, _, k, _ = linear(g)
    positions = sorted({(i, u-i) for u, i in zip(k, f)})
    bound = max(f, default=0) - min(f, default=0) + 1
    stable = result["stable_from"]
    cells, atoms = [], []
    for r in sorted(set(range(bound + 1)) | {g.get("page", 0)}):
        old = dict(g, kind="spectral.page", method="filtered_lifts", page=r)
        src, dst, _, _ = H.filtered(old, None, return_page=True)
        matrix = [[Q(x) for x in col] for col in src["d"]]
        wanted = result["pages"][min(r, stable)]
        need([len(matrix), H.rank(matrix)] == wanted[1:], "page total")
        need(len(dst["d"]) == len(matrix) - 2 * wanted[2], "next page dimension")
        need(set(src["bidegrees"]).issubset(positions), "unexpected bidegree")
        counts["pages"] += 1
        for i, q in positions:
            block = [v for u, v in zip(src["bidegrees"], matrix) if u == (i, q)]
            rank = H.rank(block)
            atoms.extend([[i+q, i, i+r]] * rank)
            if r <= stable:
                cells.append([r, i, q, len(block), rank])
            counts["initial_positions_checked"] += 1
            counts["nonempty_cells"] += bool(block)
    need(sorted(atoms) == sorted(result["degree_pairs"]), "differential matching")
    images = []
    for degree in sorted(set(k)):
        pairs = sorted([i, j] for u, i, j in atoms if u == degree)
        a, b = [[i for i, v in zip(f, k) if v == u] for u in (degree, degree + 1)]
        images.append(dict(degree=degree, joint=pairs, quadrants=grid(a, b, pairs)))
    proof = dict(degrees=k, filtration=f, images=images, cells=cells, block_8_7=result["block_8_7"])
    claim = {key: result[key] for key in ("pages", "stable_from", "stable_dimension")}
    target = dict(g, kind="spectral.page_ranks", method="filtered_page_ranks")
    target.pop("page", None)
    counts["complexes"] += 1
    return target, evidence(target, proof, claim)


def rejected(error, *args, **kwargs):
    try:
        S.check(*args, **kwargs)
    except error:
        return
    raise AssertionError("invalid input or receipt accepted")


def negative_controls(g, ev):
    _, cost = S.check(g, ev)
    need(S.check(g, ev, max_work=cost)[1] == cost, "work boundary")
    rejected(S.ReplayLimit, g, ev, max_work=cost - 1)
    rejected(ValueError, g, dict(ev, goal_sha256=kit.bind(g)))
    for field in ("proof", "conclusion"):
        for key in ev["result"][field]:
            bad = deepcopy(ev)
            del bad["result"][field][key]
            rejected(ValueError, g, bad)
    bad = deepcopy(ev)
    bad["result"]["conclusion"]["boardman_applied"] = True
    rejected(ValueError, g, bad)
    if g["method"] == "flag_joint":
        edits = [(("left", "basis", 0), ["0", "1"]), (("n",), 17),
                 (("left", "levels", 1), False), (("right", "levels", 0), -17),
                 (("left", "basis", 0, 0), str(2**96)), (("left", "basis", 0, 0), "2/2")]
        mutations = [("proof", "quadrants", 3, 2), ("conclusion", "joint", 0, 1)]
    else:
        edits = [(("complex", "degrees", 0), False), (("complex", "degrees", 1), 1025),
                 (("filtration", 0), 2), (("complex", "d", 0, 2), "-0"),
                 (("page",), 0), (("map",), []), (("filtration", 1), -17)]
        mutations = [("proof", "cells", 0, 4), ("proof", "images", 0, "quadrants", 1, 2),
                     ("proof", "block_8_7", 0, 1, 1), ("conclusion", "pages", 3, 2)]
    for path in mutations:
        bad = deepcopy(ev)
        obj = bad["result"]
        for key in path[:-1]:
            obj = obj[key]
        obj[path[-1]] = bool(obj[path[-1]])  # True == 1 and False == 0 in Python.
        rejected(ValueError, g, bad)
    for path, value in edits + [(("ring",), "Z")]:
        goal = deepcopy(g)
        obj = goal
        for key in path[:-1]:
            obj = obj[key]
        obj[path[-1]] = value
        bad = deepcopy(ev)
        bad["goal_sha256"] = bad["result"]["proof"]["source_sha256"] = S.digest(goal)
        rejected(ValueError, goal, bad)


def portable(tmp, examples):
    expected = dict(format=rc.EXPECTED, max_work=100_000, nodes={}, requested=[])
    claims = read(BASE / "data/expected.json")
    nodes = []
    for key, (g, ev) in examples.items():
        row = S.provider(g)
        obj = dict(scope=row["scope"], conclusion=claims[key], allowed_assumptions=[])
        spec = dict(adapter=row["adapter"], objective=obj, allowed_assumptions=[], parents=[])
        expected["requested"].append(key)
        expected["nodes"][key] = dict(spec, goal_sha256=S.digest(g))
        nodes.append(dict(spec, id=key, goal=g, evidence=ev, scope=row["scope"],
                          expected_goal_sha256=S.digest(g), expected_parents=[]))
    request = dict(nodes=nodes, requested=expected["requested"], max_work=expected["max_work"])
    (tmp / "request.json").write_bytes(rc.canonical(request))
    (tmp / "expected.json").write_bytes(rc.canonical(expected))
    origin, moved = tmp / "origin", tmp / "moved"
    report = rc.handoff(tmp / "request.json", tmp / "expected.json", origin, "finite-flag-test")
    need(report["objectives"]["complete"], "handoff")
    origin.rename(moved)
    report = rc.check_case(moved, expected)
    need(report["objectives"]["complete"] and len(report["nodes"]) == 2, "moved replay")
    for node in report["nodes"]:
        scope = expected["nodes"][node["id"]]["objective"]["scope"]
        need(node["status"] == "replayed" and node["verified_scope"] == scope, "moved scope")
        bad = deepcopy(expected)
        bad["nodes"][node["id"]]["objective"]["conclusion"]["boardman_applied"] = True
        need(not rc.check_case(moved, bad)["objectives"]["complete"], "stronger objective")
    cost = sum(n["cost"] for n in report["nodes"])
    small = rc.check_case(moved, dict(expected, max_work=cost - 1))
    first, last = small["nodes"]
    need(first["status"] == "replayed" and last["status"] == "unavailable"
         and last["phase"] == "budget" and not small["objectives"]["complete"], "case budget")


def run(tmp, solver):
    counts, examples = Counter(), {}
    test_goals = {name: read(BASE / "examples/homological" / (name + ".json"))
                  for name in ("flag_joint", "filtered_page_ranks")}

    def verify(g, ev, bits=65536):
        actual, _ = S.check(g, ev, bits)
        need(actual == ev["result"]["conclusion"], "conclusion")
        if g == test_goals[g["method"]]:
            examples[g["method"]] = g, ev
        if solver:
            obj = dict(scope=S.provider(g)["scope"], conclusion=actual, allowed_assumptions=[])
            limits = dict(construct_work=10_000_000, replay_work=10_000_000, max_bits=bits, max_attempts=1)
            path = tmp / "request.json"
            path.write_bytes(rc.canonical(dict(goal=g, objective=obj, mode="auto", limits=limits)))
            reply = json.loads(subprocess.check_output([solver, "solve", "--request", path], timeout=30))
            need(reply["objective_met"] is True and S.raw(reply["evidence"]) == S.raw(ev),
                 "native evidence disagreement")
            counts["native"] += 1

    def on_complex(g, result):
        verify(*page_example(g, result, counts))

    kit.run(None, on_complex=on_complex)
    for name in ("filtered_lifts", "bounded_filtration"):
        g = read(BASE / "examples/homological" / (name + ".json"))
        on_complex(g, kit.solve(g)["result"])
    for key, total in dict(complexes=378, pages=1660, initial_positions_checked=5301,
                           nonempty_cells=3566).items():
        need(counts[key] == total, key)
    template = test_goals["flag_joint"]
    verify(template, flag_example(template))
    rng = Random(417)
    for n in range(17):
        def frame():
            basis = kit.random_basis(rng, n) if n >= 2 else eye(n)
            return dict(levels=rng.choices([-16, -1, 0, 1, 16], k=n), basis=kit.text(basis))
        g = dict(template, n=n, left=frame(), right=frame())
        h = dict(g, left=g["right"], right=g["left"])
        a, b = flag_example(g), flag_example(h)
        verify(g, a)
        verify(h, b)
        need(sorted([y, x] for x, y in a["result"]["conclusion"]["joint"])
             == b["result"]["conclusion"]["joint"], "dual flag reversal")
        counts["random_flags"] += 2
    wide = deepcopy(template)
    wide["left"]["basis"][0][0] = "3"
    ev = flag_example(wide)
    verify(wide, ev)
    rejected(S.ReplayLimit, wide, ev, bits=1)
    need(examples.keys() == test_goals.keys(), "missing catalogue example")
    for g, ev in examples.values():
        negative_controls(g, ev)
    # Eliminating from the bottom creates 9/2 on this two-bit input.
    # Top-down reduction needs only 3. Exercise the outer request limit too.
    small = deepcopy(test_goals["filtered_page_ranks"])
    small["filtration"] = [0] * 4
    small["complex"]["d"] = [["0","0","3","2"], ["0","0","3","-1"],
                              ["0"] * 4, ["0"] * 4]
    lifted = dict(small, kind="spectral.page", method="filtered_lifts", page=0)
    _, receipt = page_example(lifted, kit.solve(lifted)["result"], Counter())
    for bits in (2, 3, 65537, 131072):
        verify(small, receipt, bits)
    rejected(S.ReplayLimit, small, receipt, bits=1)
    rejected(ValueError, small, receipt, bits=131073)
    portable(tmp, examples)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solver", type=Path)
    with tempfile.TemporaryDirectory() as work:
        print(json.dumps(run(Path(work), parser.parse_args().solver), sort_keys=True))
