"""Finite incidence regression against the strict finite flag verifier.

python3 -IBS check_incidence.py --kit /path/to/research/kits/shtuka

Run with --strict to require rejection of Boolean grades.
"""
import argparse
from copy import deepcopy
from fractions import Fraction as Q
from itertools import combinations
import json
from pathlib import Path
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rejects_value(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True, type=Path, help="trusted Shtuka kit directory")
    parser.add_argument("--strict", action="store_true", help="require rejection of Boolean grades")
    args = parser.parse_args()
    sys.path.insert(0, str(args.kit.resolve()))
    from jets import compile_jets, verify_lift
    from model import bind
    from review import check, rank
    from solve import solve

    e1, e2, e3 = [list(v) for v in ("100", "010", "001")]
    a, b = [e1, e2, e3], [e1, e3, e2]
    choices = ([a, b, [e1, list("011"), e3]], [a, b, [e2, e3, e1]])

    def goal(frames, level=2):
        return dict(kind="bands", n=3, cuts=[str(i + 1) for i in range(len(frames) + 1)],
                    states=[dict(basis=f, levels=[level, level, 0]) for f in frames])

    def profile(frames, level=2):
        g = goal(frames, level)
        return check(g, solve(g))

    def dimension(frames):
        # Solve A u = B v and A u = C w together. Each plane has two
        # independent columns. Its expansion is unique, so nullity is exact.
        x, y, z = [[list(map(Q, v)) for v in f[:2]] for f in frames]
        zero = [Q(0)] * 3
        cols = ([v + v for v in x] + [[-t for t in v] + zero for v in y]
                + [zero + [-t for t in v] for v in z])
        return len(cols) - rank(cols, 6)

    pair = [[0, 2], [2, 0], [2, 2]]
    for frames in choices:
        for two in combinations(frames, 2):
            require(profile(two)["legs"][1]["joint"] == pair, "pair table changed")
    left, right = map(profile, choices)
    require(left == right and left["bars"] is None, "unexpected profile distinction")
    require((left["exp_rk"], left["wt"]) == ("256", "12"), "integrals changed")
    require(rejects_value(check, goal(choices[1]), solve(goal(choices[0]))),
            "receipt accepted for the other goal")
    dims = list(map(dimension, choices))
    entire = [sum(bar[:2] == ["1", "4"] for bar in profile(f, 1)["bars"]) for f in choices]
    require(dims == entire == [1, 0], "triple intersection mismatch")

    raw = dict(order=1, dimension=1, nodes=[dict(at="0", basis=[["1"]], levels=[1])])
    other = deepcopy(raw)
    other["nodes"][0]["at"] = "infinity"
    lifted = compile_jets(raw)
    require(bind(raw) != bind(other) and lifted == compile_jets(other), "jet binding changed")
    verify_lift(raw, lifted)
    verify_lift(other, lifted)
    bad = deepcopy(raw)
    bad["nodes"][0]["levels"] = [True]
    require(rejects_value(compile_jets, bad), "compiler accepted a Boolean grade")
    rejected = rejects_value(verify_lift, bad, lifted)
    require(rejected or not args.strict, "verify_lift accepted a Boolean grade")
    print(json.dumps(dict(joint_per_pair=pair, pairs_checked=6, same_level_two_summary=True,
                          exp_rk=left["exp_rk"], wt=left["wt"], triple_intersections=dims,
                          full_interval_bars_at_level_one=entire, wrong_goal_rejected=True,
                          distinct_jet_sources_same_bands=True, compiler_rejected_boolean=True,
                          verifier_rejected_boolean=rejected), indent=2))


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        sys.exit("Rejected: " + str(exc))
