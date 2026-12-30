"""Replay AS07–AS08 via the native protocol and reject false witnesses.

Run with python -IBS companions/solver/tests/test_shtuka_applications.py --native PATH.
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
    catalogue = json.loads((ROOT/"companions/solver/data/shtuka/applications.json").read_bytes())
    passed = dict(replayed=0, tampering_rejected=0, bad_inputs_rejected=0, solver_batches=0)

    def call(module, args):
        wire = CHECK.raw(["solver/2" if module=="solver" else module, "solve", args])
        return json.loads(subprocess.check_output([native], input=wire, timeout=30))

    def solve(op, data):
        reply = call("shtuka", dict(operation=op, data=data))
        CHECK.need("ok" in reply, f"{op} rejected {reply}")
        CHECK.check(op, data, reply["ok"])
        passed["replayed"] += 1
        return reply["ok"]

    def reject(op, data, evidence):
        try:
            CHECK.check(op, data, evidence)
        except ValueError:
            passed["tampering_rejected"] += 1
            return
        raise AssertionError(f"false {op} answer accepted")

    def batch(goal, members):
        objective = dict(scope="finite_dictionary", allowed_assumptions=[],
                         conclusion=dict(type="relation_batch", members=members))
        limits = dict(construct_work=10000000, replay_work=10000000, max_bits=4096, max_attempts=1)
        reply = call("solver", dict(goal=goal, mode="direct", objective=objective, limits=limits))
        CHECK.need("ok" in reply and reply["ok"]["objective_met"], f"batch failed {reply}")
        conclusion = CHECK.solver_leaf(goal, reply["ok"]["evidence"])
        CHECK.same(conclusion, dict(type="relation_batch", decided=True, members=members))
        passed["solver_batches"] += 1

    source = {op: example["data"] for op, example in catalogue.items()}
    answers = {op: solve(op, d) for op, d in source.items()}

    mutations = {
        "jets_lift": (("bands", "states", 1, "basis", 0, 0), "1"),
        "jets_erasure": (("panels", 0, "separator", 1), "0"),
        "division_normalize": (("multiplier",), "8"),
        "division_split": (("quotient_cofactor", 0, 2), "1"),
        "division_intersection": (("sites", 0, 1), 1),
        "division_inclusion": (("remainder", 0, 2), "1"),
        "relation_image": (("vertical",), []),
        "relation_inverse_image": (("domain_intersection", 0, 1), "0"),
        "relation_converse": (("generators", 1, 2), "1"),
        "relation_compose": (("generators", 0, 1), "1"),
        "action_inspect": (("unstable", 0, "separator", 1), "1"),
        "trace_form": (("radical", 0, 0), "1"),
        "trace_scaled_decoder": (("scale",), "1"),
        "trace_transport": (("reverse", "delta", 1, 1), "0"),
    }
    CHECK.need(source.keys() == mutations.keys(), "missing application mutation")
    for op, (path, value) in mutations.items():
        wrong = deepcopy(answers[op])
        part = wrong["result"]
        for key in path[:-1]:
            part = part[key]
        part[path[-1]] = value
        reject(op, source[op], wrong)

    # Equal ranks after every erasure can conceal different shared observables.
    op = "jets_erasure"
    for crossed in (True, False):
        d = deepcopy(source[op])
        if not crossed:
            d["source"]["sites"][1]["frame"]["levels"] = [2, 0]
        answer = solve(op, d)
        r = answer["result"]
        CHECK.same([p["rank"] for p in r["panels"]], [3] * 4)
        CHECK.same(r["common_dimension"], 0 if crossed else 3)
        for p in r["panels"]:
            batch(p["goals"][0], [not crossed or j != p["lost"] for j in range(4)])
        if crossed:
            r["panels"][0]["goals"] = []
        else:
            r["panels"][0]["decoder"] = ["0"] * 3
        reject(op, d, answer)
        if not crossed:
            wrong = solve(op, d)
            wrong["result"]["common"][0] = ["1"] + ["0"] * 5
            reject(op, d, wrong)

    # Export just the last loss from 65 measurements. Only the last target
    # fails, so a dropped second batch would reverse the recovery verdict.
    basis = [[str(int(i == j)) for i in range(7)] for j in range(7)]
    sites = [dict(at=str(i), frame=dict(basis=basis, levels=[0]*6+[1] if i < 10 else [0]*4+[1, 1, 0]))
             for i in range(11)]
    d = dict(source=dict(dimension=7, order=1, sites=sites), level=1, export_lost=64)
    answer = solve(op, d)
    panels = answer["result"]["panels"]
    CHECK.need(len(panels) == 65 and not any(p["goals"] for p in panels[:-1]), "wrong batch filter")
    first, last = panels[-1]["goals"]
    batch(first, [True]*64)
    batch(last, [False])
    panels[-1]["goals"].pop()
    reject(op, d, answer)
    singleton = dict(dimension=1, order=1, sites=[dict(at=None, frame=dict(levels=[0], basis=[["1"]]))])
    CHECK.same(solve(op, dict(source=singleton, level=0))["result"]["panels"], [])
    CHECK.same(solve(op, dict(source=singleton, level=1))["result"]["panels"],
               [dict(rank=0, lost=0, decoder=None, separator=["1"], goals=[])])

    # At order one all sites give the same lift. Bind the actual site even
    # when replacing it leaves every numerical matrix unchanged.
    op = "jets_lift"
    answer = solve(op, dict(source=singleton))
    changed = deepcopy(singleton)
    changed["sites"][0]["at"] = "0"
    d = dict(source=changed)
    CHECK.same(answer["result"]["bands"], solve(op, d)["result"]["bands"])
    answer["input_sha256"] = CHECK.digest(dict(operation=op, data=d))
    reject(op, d, answer)

    # Below cap, order three suffices even though the stronger bound fails.
    op = "division_inclusion"
    CHECK.same(answers[op]["result"]["remainder"], [[1, 1, "2"]])
    for order, outcome in ((3, "included"), (4, "vacuous")):
        d = dict(source[op], d=[["0", order]])
        answer = solve(op, d)
        CHECK.same(answer["result"]["status"], outcome)
        CHECK.same(answer["result"]["upstream_sufficient"], order == 4)
        answer["result"]["status"] = "vacuous" if order == 3 else "included"
        reject(op, d, answer)
    # Two distinct pairs sum to one. The larger local order is decisive,
    # even with a nonconstant common factor C.
    d = dict(a=[["0", 2], ["1", 1]], b=[["0", 1], ["1", 2]], c=[["-1", 1]],
             d=[["0", 2], ["1", 3], ["2", 2]], cap=9)
    answer = solve(op, d)
    CHECK.same(answer["result"]["required"], d["d"])
    CHECK.same(answer["result"]["status"], "included")
    answer["result"]["required"][1][1] = 4
    reject(op, d, answer)
    solve("division_split", dict(divisor=dict(coefficients=["1", "-2"], axis="y", sites=[["1", 1]]),
                                 input=[[1, 0, "1"], [1, 2, "2"]], independent=[["0", 1]], cap=4))

    # Degenerate middle spaces, redundant observations and a non-orthogonal
    # conjugator exercise the two directions of transport independently.
    solve("relation_compose", dict(relation=dict(source=1, target=0, generators=[["1"]]),
                                   next=dict(source=0, target=1, generators=[["1"]])))
    op = "trace_transport"
    probes = source["trace_scaled_decoder"]["panel"]
    d = dict(conjugator=[["1", "0"], ["2", "1"]], source=probes, target=probes+probes[:1])
    answer = solve(op, d)
    CHECK.same(answer["result"]["equivalent"], True)
    answer["result"]["forward"]["map"][0][0] = "13"
    reject(op, d, answer)
    CHECK.same(solve(op, dict(d, source=[], target=[]))["result"]["equivalent"], True)
    CHECK.same(solve(op, dict(d, source=[]))["result"]["equivalent"], False)
    # Multiples of a valid integer decoder certify the given scale. The
    # protocol deliberately makes no claim that this scale is minimal.
    op = "trace_scaled_decoder"
    doubled = [[str(2 * int(x)) for x in v] for v in source[op]["decoder"]]
    solve(op, dict(source[op], decoder=doubled, scale="4"))

    # Rebind each digest to ensure the reviewer checks the mathematics too.
    for op, changes in [
        ("jets_erasure", dict(level=True)),
        ("jets_erasure", dict(export_lost=4)),
        ("division_normalize", dict(form=dict(source["division_normalize"]["form"], axis="z"))),
        ("division_split", dict(independent=[["1", 1]])),
        ("division_split", dict(input=[[0, 1, "0"]])),
        ("division_intersection", dict(other=[["1", 1], ["1", 2]])),
        ("division_inclusion", dict(a=[["0", 0]])),
        ("relation_image", dict(subspace=[["1", "2"]])),
        ("relation_compose", dict(next=dict(source=1, target=1, generators=[]))),
        ("action_inspect", dict(frame=[["1", "1"], ["1", "1"]])),
        ("trace_form", dict(algebra=source["trace_form"]["algebra"][:2])),
        ("trace_form", dict(algebra=probes[:3])),
        ("trace_scaled_decoder", dict(scale="1")),
        ("trace_scaled_decoder", dict(decoder=[["1/2"]*4]*4)),
        ("trace_transport", dict(conjugator=[["0", "1"], ["0", "1"]])),
    ]:
        d = dict(source[op], **changes)
        request = dict(operation=op, data=d)
        CHECK.need("error" in call("shtuka", request), f"malformed {op} source accepted")
        passed["bad_inputs_rejected"] += 1
        reject(op, d, dict(answers[op], input_sha256=CHECK.digest(request)))
    return passed


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--native", type=Path, required=True)
    print(json.dumps(run(args.parse_args().native), sort_keys=True))
