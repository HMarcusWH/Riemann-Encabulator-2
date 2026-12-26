"""Build finite graph-period goals and claims for the B4 checker (issue #52).

    python3 -IB companions/discovery/graph_periods.py example NAME
    python3 -IB companions/discovery/graph_periods.py prove GOAL.json

`example` prints one of the synthetic goals of the B4 controls. `prove` evaluates a goal with
the independent checker and prints the claims document; it never searches.

The synthetic graph has six components indexed modulo 6. Each has two vertices and two
parallel edges in the same direction, and its cycle is their difference. iota shifts the
components by 3 and sigma by 2. The doubled graph carries the period map (u, v) -> u + v.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("_graph_check", ROOT / "verification" / "check_graph_periods.py")
gp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gp)

RELATORS = [[["iota", 2]], [["sigma", 3]], [["iota", 1], ["sigma", 1], ["iota", -1], ["sigma", -1]]]
PREMISES = list(gp.POLYNOMIAL_DEPENDENCIES)


def shift_matrix(n, k):
    return [[int(i == (j + k) % n) for j in range(n)] for i in range(n)]


def components(copies):
    vertices, edges, walks = [], [], {}
    for k in range(copies):
        for c in range(6):
            a, b = f"a{k}.{c}", f"b{k}.{c}"
            vertices += [a, b]
            edges += [{"id": f"x{k}.{c}", "tail": a, "head": b}, {"id": f"y{k}.{c}", "tail": a, "head": b}]
            walks[f"z{k}.{c}"] = [[f"x{k}.{c}", 1], [f"y{k}.{c}", -1]]
    return vertices, edges, walks


def action(copies, shift, target):
    vmap, emap = {}, {}
    for k in range(copies):
        for c in range(6):
            d = (c + shift) % 6
            vmap[f"a{k}.{c}"], vmap[f"b{k}.{c}"] = f"a{k}.{d}", f"b{k}.{d}"
            emap[f"x{k}.{c}"], emap[f"y{k}.{c}"] = [f"x{k}.{d}", 1], [f"y{k}.{d}", 1]
    return {"vertices": vmap, "edges": emap, "target": target}


def goal(copies=1, sector="faithful", period=None, zero=(), relations=(), transgression=None, primitive=None,
         premises=(), level="synthetic-six"):
    vertices, edges, walks = components(copies)
    n = 6 * copies
    if period is None:
        period = [[int(j % 6 == i) for j in range(n)] for i in range(6)]
    return {"format": gp.GOAL, "level_id": level, "vertices": vertices, "edges": edges, "walks": walks,
            "cycle_basis": [f"z{k}.{c}" for k in range(copies) for c in range(6)], "cycle_quotient": None,
            "actions": {"iota": action(copies, 3, shift_matrix(6, 3)), "sigma": action(copies, 2, shift_matrix(6, 2))},
            "relators": RELATORS, "sector": sector, "period_map": {"target_dimension": 6, "matrix": period},
            "known_zero_loops": list(zero), "target_relations": [list(r) for r in relations],
            "transgression": transgression, "primitive_map": primitive, "premises": list(premises)}


def pair_chain(c):
    return {"chain": [[f"z0.{c}", 1], [f"z1.{c}", -1]], "reason": "computed"}


def regular_transgression(T, R):
    """Source and primitive target are the regular representation of Z/6 with the shifts."""
    acts = {"iota": shift_matrix(6, 3), "sigma": shift_matrix(6, 2)}
    return ({"source_dimension": 6, "matrix": T, "source_actions": acts},
            {"target_dimension": 6, "matrix": R, "relations": [], "actions": acts})


def combo(*terms):
    out = [[0] * 6 for _ in range(6)]
    for coeff, k in terms:
        for i, row in enumerate(shift_matrix(6, k)):
            out[i] = [x + coeff * y for x, y in zip(out[i], row)]
    return out


def examples():
    eye = shift_matrix(6, 0)
    odd = [[_half(x) for x in row] for row in combo((1, 0), (-1, 3))]
    out = {}
    for sector in ("all", "odd", "faithful"):
        out[f"single-{sector}"] = goal(1, sector)
    out["doubled-faithful-all-pairs"] = goal(2, zero=[pair_chain(c) for c in range(6)])
    out["doubled-faithful-two-pairs"] = goal(2, zero=[pair_chain(c) for c in (0, 1)])
    out["doubled-faithful-one-pair"] = goal(2, zero=[pair_chain(0)])
    out["doubled-zero-period-map"] = goal(2, period=[[0] * 12 for _ in range(6)],
                                          zero=[pair_chain(c) for c in range(6)])
    out["relation-kills-loop"] = goal(1, "all", relations=[[int(i == c) - int(i == (c + 3) % 6) for i in range(6)]
                                                           for c in range(6)],
                                      zero=[{"chain": [["z0.0", 1], ["z0.3", -1]], "reason": "computed"},
                                            {"stabilizer_matrix": [[1, 0], [0, 1]], "reason": "stabilizer"}])
    out["polynomial-period"] = goal(2, zero=[dict(pair_chain(0), reason="polynomial-period",
                                                  frame={"subring": "k[u]", "six_vectors": [[0]] * 6,
                                                         "extended_automorphism": [[1]]})],
                                    premises=PREMISES)
    t, r = regular_transgression(eye, eye)
    out["transgression-identity"] = goal(2, zero=[pair_chain(c) for c in range(6)], transgression=t, primitive=r)
    t, r = regular_transgression(combo((1, 0), (1, 2), (1, 4)), eye)
    out["transgression-failed-descent"] = goal(2, transgression=t, primitive=r)
    t, r = regular_transgression(odd, odd)
    out["transgression-loop-outside-image"] = goal(2, "all", transgression=t, primitive=r)
    t, r = regular_transgression(eye, [[0] * 6 for _ in range(6)])
    out["transgression-zero-primitive"] = goal(2, transgression=t, primitive=r)
    out["af5-small-control"] = small_control([0, 1, 0])
    out["af5-zero-primitive"] = small_control([0, 0, 0])
    out["af5-descent-mutation"] = small_control([0, 1, 1], third=-1)
    return out


def small_control(R, third=1, source=None):
    """AF5 PR 8 small control on three self-loops: T = diag(1,1,0), involutions diag(1,-1,third)."""
    inv = [[1, 0, 0], [0, -1, 0], [0, 0, third]]
    edges = [{"id": f"l{i}", "tail": "o", "head": "o"} for i in range(3)]
    return {"format": gp.GOAL, "level_id": "af5-small", "vertices": ["o"], "edges": edges,
            "walks": {f"w{i}": [[f"l{i}", 1]] for i in range(3)}, "cycle_basis": ["w0", "w1", "w2"],
            "cycle_quotient": None,
            "actions": {"iota": {"vertices": {"o": "o"}, "edges": {f"l{i}": [f"l{i}", inv[i][i]] for i in range(3)},
                                 "target": inv}},
            "relators": [[["iota", 2]]], "sector": "odd",
            "period_map": {"target_dimension": 3, "matrix": [[1, 0, 0], [0, 1, 0], [0, 0, 1]]},
            "known_zero_loops": [], "target_relations": [],
            "transgression": {"source_dimension": 3, "matrix": [[1, 0, 0], [0, 1, 0], [0, 0, 0]],
                              "source_actions": {"iota": source or inv}},
            "primitive_map": {"target_dimension": 1, "matrix": [R], "relations": [], "actions": {"iota": [[-1]]}},
            "premises": []}


def _half(x):
    from fractions import Fraction
    f = Fraction(x, 2)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def prove(g):
    return {"format": gp.CLAIMS, "goal_sha256": gp.digest(g), "result": gp.evaluate(g)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    e = sub.add_parser("example")
    e.add_argument("name", choices=sorted(examples()))
    p = sub.add_parser("prove")
    p.add_argument("goal", type=Path)
    args = ap.parse_args(argv)
    try:
        out = examples()[args.name] if args.command == "example" else prove(gp.strict_load(args.goal.read_bytes()))
    except gp.Rejected as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(out, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
