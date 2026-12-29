"""Replay finite geometry from the native JSON boundary and corrupt each witness.

Run with python -IBS companions/solver/tests/test_shtuka_geometry.py --native PATH.
"""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("check_shtuka", ROOT/"verification/check_shtuka.py")
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


def run(native):
    examples = json.loads((ROOT/"companions/solver/data/shtuka/geometry.json").read_bytes())
    passed = {"replayed": 0, "tampering_rejected": 0, "bad_inputs_rejected": 0}

    def call(op, data):
        wire = CHECK.raw(["shtuka", "solve", dict(operation=op, data=data)])
        return json.loads(subprocess.check_output([native], input=wire, timeout=30))

    def solve(op, data):
        reply = call(op, data)
        CHECK.need("ok" in reply, f"{op} rejected {reply}")
        CHECK.check(op, data, reply["ok"])
        passed["replayed"] += 1
        return reply["ok"]

    def reject(op, data, answer):
        try:
            CHECK.check(op, data, answer)
        except ValueError:
            passed["tampering_rejected"] += 1
            return
        raise AssertionError(f"unverified {op} answer accepted")

    # Mutations change the mathematical content while preserving wire shape.
    mutations = {
        "match_image": (("pairs", 0, 1), 1),
        "filtered_defect": (("leaks", 0, 1), 2),
        "bands_profile": (("weight",), "0"),
        "bands_evaluate": (("frame", "levels", 0), 2),
        "dilation_crossing": (("leg", "cut"), "1"),
        "bands_update": (("bands", "cuts", 1), "7/4"),
        "move_leg": (("bands", "cuts", 1), "2"),
        "bands_dilate": (("exp_rank",), "1"),
        "bands_pullback": (("bands", "states", 0, "basis", 0, 1), "0"),
        "interval_intersections": (("intervals", 0, "levels", 1, "inclusion", 0, 0), "0"),
        "order_one_bars": (("bars", 0, "right_closed"), "2"),
        "realize_legs": (("frontier_sizes", 3), 1),
        "rees_lattice": (("layers", 0, 0, 0), "0"),
        "rees_recognize": (("separator", 0), "0"),
        "rees_compare": (("simultaneous_primal", 0, 0), "17"),
    }
    CHECK.need(examples.keys() == mutations.keys(), "missing geometry review cases")
    for op, (path, value) in mutations.items():
        data = examples[op]["data"]
        result = solve(op, data)
        target = result["result"]
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        reject(op, data, result)

    # Realizable and impossible inputs have distinct proof obligations.
    op = "realize_legs"
    data = dict(n=2, cuts=["1", "3"], types=[[0, 1], [-1, 0]])
    possible = solve(op, data)
    CHECK.need(possible["result"]["status"] == "realized", "missing valid path")
    possible["result"] = dict(status="impossible", frontier_sizes=[1, 1, 1])
    reject(op, data, possible)

    # The full-preimage quotient may contain dependent generators.
    lattice = examples["rees_lattice"]["data"]
    trunc = solve("rees_lattice", lattice)["result"]["truncation"]
    trunc["generators"].append(trunc["generators"][0])
    op = "rees_recognize"
    stable = solve(op, trunc)
    CHECK.need(stable["result"]["status"] == "stable", "lost reconstructed flag")
    stable["result"]["frame"]["levels"][0] = 0
    reject(op, trunc, stable)
    zero = dict(n=2, height=0, generators=[], tail="full_preimage")
    CHECK.need(solve(op, zero)["result"]["lattice"]["colength"] == 0, "height-zero tail")
    v = dict(n=1, height=2, generators=[["1", "0"]], tail="full_preimage")
    failure = solve(op, v)
    CHECK.need(failure["result"]["operator"] == "multiply_by_u", "wrong obstruction")
    failure["result"]["operator"] = "substitute_twice_u"
    reject(op, v, failure)

    # At a cut the current state and the right limit can differ.
    data = examples["bands_evaluate"]["data"]
    at = solve("bands_evaluate", dict(data, right=False))
    CHECK.need(at["result"]["frame"]["levels"] == [2, 0], "wrong closed endpoint")
    d = dict(examples["dilation_crossing"]["data"], mu="2")
    CHECK.need(solve("dilation_crossing", d)["result"]["leg"] is None, "wrong open endpoint")
    for x, y, a in [([], [16], []), ([-16], [], [[]]), ([], [], [])]:
        raw = dict(source=x, target=y, columns=a)
        CHECK.need(solve("match_image", raw)["result"]["rank"] == 0, "empty image")
        empty = solve("filtered_defect", dict(raw, shift=33))
        CHECK.need(empty["result"]["greatest_shift"] is None, "finite bound on a zero map")

    for op, patch in [
        ("rees_recognize", dict(tail="unknown")),
        ("bands_evaluate", dict(right=1)),
        ("move_leg", dict(target="4")),
        ("dilation_crossing", dict(t="2")),
        ("interval_intersections", dict(grades=[1, 1])),
        ("realize_legs", dict(types=[[0, True], [-1, 1], [-2, 0]])),
        ("filtered_defect", dict(shift=True)),
        ("bands_dilate", dict(t="6/4")),
        ("rees_compare", dict(height=1)),
    ]:
        source = examples[op]["data"]
        changed = dict(source, **patch)
        CHECK.need("error" in call(op, changed), "malformed geometry source accepted")
        passed["bad_inputs_rejected"] += 1
        # Rebind the digest to prove the semantic checker rejects the changed source.
        old = deepcopy(solve(op, source))
        old["input_sha256"] = CHECK.digest(dict(operation=op, data=changed))
        reject(op, changed, old)
    # The ratio is just 2, but the first (unnormalized) leg alone has
    # a denominator of 2^5760. Both engines enforce the leg product limit.
    eye = [[str(int(i == j)) for i in range(12)] for j in range(12)]
    wide = dict(bands=dict(n=12, cuts=[str(2**30), str(2**31)],
                           states=[dict(levels=[16]*12, basis=eye)]))
    CHECK.need("error" in call("bands_profile", wide), "oversized leg accepted")
    try:
        CHECK.replay("bands_profile", wide, {})
    except ValueError as exc:
        CHECK.need("profile bit limit" in str(exc), "leg product was not bounded")
    else:
        raise AssertionError("accepted oversized leg")
    passed["bad_inputs_rejected"] += 1
    return passed


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--native", type=Path, required=True)
    print(json.dumps(run(args.parse_args().native), sort_keys=True))
