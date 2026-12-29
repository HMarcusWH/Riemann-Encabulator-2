"""Replay source-bound extensions and reject forged scope, direction, or dependencies.

Run with python -IBS companions/solver/tests/test_shtuka_advanced.py --native PATH.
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
    examples = json.loads((ROOT/"companions/solver/data/shtuka/advanced.json").read_bytes())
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

    def reject(op, data, answer, path=None, replacement=None):
        forged = deepcopy(answer)
        forged["input_sha256"] = CHECK.digest(dict(operation=op, data=data))
        if path:
            target = forged["result"]
            for key in path[:-1]:
                target = target[key]
            CHECK.need(target[path[-1]] != replacement, "ineffective mutation")
            target[path[-1]] = replacement
        try:
            CHECK.check(op, data, forged)
        except ValueError:
            passed["tampering_rejected"] += 1
            return
        raise AssertionError(f"unverified {op} answer accepted at {path}")

    def invalid(op, data, prior):
        CHECK.need("error" in call(op, data), "invalid advanced request accepted")
        passed["bad_inputs_rejected"] += 1
        reject(op, data, prior)

    op = "translated_couple"
    data = examples[op]["data"]
    answer = solve(op, data)
    r = answer["result"]
    CHECK.same([len(r["pairs"]), len(r["survivors"])], [2, 1])
    other = solve(op, dict(tower=dict(data["tower"], step=5)))
    reject(op, data, answer, ["boardman"], other["result"]["boardman"])
    reject(op, data, answer, ["basis", 0], r["basis"][1])
    reject(op, data, answer, ["pairs"], [])
    reject(op, data, answer, ["summary", "target"], "limit")
    invalid(op, dict(tower=dict(data["tower"], step=1)), answer)
    half = dict(data["tower"], method="boardman_half")
    del half["compute_W"]
    CHECK.same(solve(op, dict(tower=half))["result"]["summary"]["theorem"], "7.1")
    # Two distinct middle vectors have proportional nonzero images.
    middle = dict(grading="cochain", degrees=[0, 1, 1, 2],
                  d=[["0", "1", "1", "0"], ["0", "0", "0", "1"],
                     ["0", "0", "0", "-1"], ["0"]*4])
    answer = solve(op, dict(tower=dict(half, complex=middle, filtration=[0, 1, 1, 2])))
    CHECK.same(answer["result"]["survivors"], [])

    op = "integral_pages"
    data = examples[op]["data"]
    answer = solve(op, data)
    r = answer["result"]
    CHECK.same(r["summary"]["h1"], {"free_rank": 0, "torsion": ["2"]})
    CHECK.same(r["h1_transitions"][0]["section_status"], "nonsplit")
    for value, torsion in [("4", ["3"]), ("2", [])]:
        changed = deepcopy(data)
        changed["source"]["differentials"][0][1][1] = value
        other = solve(op, changed)["result"]
        # The rational schedule does not identify these integral sources.
        CHECK.same(other["summary"]["h1"]["torsion"], torsion)
        CHECK.same(other["summary"]["integral_member"], not torsion)
        for key in ["sections", "finite_proof", "h1_transitions"]:
            reject(op, data, answer, [key], other[key])
    reject(op, data, answer, ["summary", "assembly_convergence"], True)
    reject(op, data, answer, ["h1_transitions", 0, "section_status"], "split")
    reject(op, data, answer, ["finite_proof", "request", "objective", "formal"], True)
    # A finite section has no independent global assembly verdict.
    invalid(op, dict(data, block=False), answer)

    op = "symbolic_conditions"
    data = examples[op]["data"]
    answer = solve(op, data)
    CHECK.same(answer["result"]["instance"]["status"], "refuted")
    CHECK.same(answer["result"]["evaluations"], [dict(value=-6, holds=False)])
    for alt in (dict(data, assembly="product"), dict(data, assignment=dict(a=2, b=0))):
        CHECK.same(solve(op, alt)["result"]["instance"]["status"], "satisfied")
        reject(op, alt, answer)
    reject(op, data, answer, ["evaluations", 0, "value"], 0)
    invalid(op, dict(data, assignment=dict(a=1)), answer)
    invalid(op, dict(data, assignment=dict(a=1, b=True)), answer)
    # Sufficiency only. Failure of the proposed witness is inconclusive.
    fixture = json.loads((ROOT/"companions/solver/examples/conditions/affine.json").read_bytes())
    f = fixture["objects"]["family"]
    data = {k: f[k] for k in ("law", "variables", "assembly")}
    data["assignment"] = dict(u=2)
    answer = solve(op, data)
    CHECK.same(answer["result"]["instance"]["status"], "open")
    reject(op, data, answer, ["instance", "status"], "refuted")
    reject(op, data, answer, ["implication"], "necessary_and_sufficient")

    # Graph-only potentials retain the differential coverage obligation.
    for name in ("crossing", "differential", "shear_finite", "shear_squares",
                 "block_n", "block_nn", "torsion", "transient"):
        fixture = json.loads((ROOT/f"companions/solver/examples/conditions/{name}.json").read_bytes())
        f = fixture["objects"]["family"]
        data = {k: f[k] for k in ("law", "variables", "assembly")}
        data["assignment"] = dict.fromkeys(data["variables"], 0)
        answer = solve(op, data)
        if name == "crossing":
            CHECK.same(answer["result"]["family_status"], "conditional")
            reject(op, data, answer, ["instance", "obligations"], [])
            reject(op, data, answer, ["family_status"], "certified")

    op = "sparse_family_pages"
    data = examples[op]["data"]
    answer = solve(op, data)
    for n in [-1_000_000, -16, 0, 7, 1_000_000]:
        r = solve(op, dict(data, route="crossing", block=n))["result"]
        CHECK.same([r["event"]["page"], r["stable_from"]], [abs(n)+1, abs(n)+2])
        CHECK.same(r["materialization"]["available"], -16 <= n <= 7)
    reject(op, data, answer, ["uniform_stable_from"], 1_000_002)
    reject(op, data, answer, ["source_transfer"], "proved")
    invalid(op, dict(data, block=1_000_001), answer)
    altered = deepcopy(data)
    altered["source"]["degrees"][0] = [0, 3]
    invalid(op, altered, answer)

    op = "indexed_family_pages"
    data = examples[op]["data"]
    answer = solve(op, data)
    reject(op, data, answer, ["summary", "uniform_stable_from"], 5)
    reject(op, data, answer, ["events", 1, "index"], [0, 1])
    altered = deepcopy(data)
    altered["source"]["positive"]["y"][1] = 4
    other = solve(op, altered)["result"]
    reject(op, data, answer, ["boardman"], other["boardman"])
    reject(op, altered, answer)
    altered["source"]["positive"]["x"] = [1, 5]
    invalid(op, altered, answer)  # eventually y<=x, despite a good origin
    altered = deepcopy(data)
    altered["source"]["negative"]["degree"][1] = 0
    invalid(op, altered, answer)
    altered = deepcopy(data)
    altered["route"] = "direct"
    source = altered["source"]
    source["head"] *= 14
    source["positive"]["y"][1] = 1
    source["negative"]["y"][1] = -1
    CHECK.same(solve(op, altered)["result"]["summary"]["uniform_stable_from"], 5)

    op = "causal_pages"
    data = examples[op]["data"]
    answer = solve(op, data)
    r = answer["result"]
    CHECK.same(r["route"], "filtered_contraction")
    CHECK.same(r["summary"]["strong_convergence"], True)
    inverse = dict(data, source=dict(data["source"], target="limit"))
    inv = solve(op, inverse)["result"]
    CHECK.same(inv["summary"]["strong_convergence"], False)
    CHECK.same(r["prefix"], inv["prefix"])
    reject(op, inverse, answer)
    # A lag beyond the sampled prefix changes the polynomial witness.
    late = deepcopy(data)
    late["source"]["source"]["bands"].extend([[["0", "0"], ["0", "0"]],
                                                [["1", "0"], ["0", "0"]]])
    delayed = solve(op, late)["result"]
    CHECK.same(r["prefix"], delayed["prefix"])
    reject(op, late, answer)
    summed = deepcopy(data)
    summed["source"]["source"]["assembly"] = "direct_sum"
    projection = solve(op, summed)
    CHECK.same(projection["result"]["prefix"], r["prefix"])
    CHECK.same(projection["result"]["route"], "one_way_refutation")
    for key in ["polynomial", "source_proof"]:
        reject(op, data, answer, [key], projection["result"][key])
    reject(op, summed, projection, ["route"], "filtered_contraction")
    reject(op, summed, projection, ["summary", "strong_convergence"], True)
    # The same rational prefix may also have an open integral theorem.
    shifted = deepcopy(summed)
    shifted["source"]["source"].update(cells=[[1, 0, 0]], bands=[[["1"]], [["-1"]]])
    open_case = solve(op, shifted)
    CHECK.same(open_case["result"]["source_proof"], None)
    reject(op, shifted, open_case, ["summary", "strong_convergence"], False)
    product = deepcopy(shifted)
    product["source"]["source"]["assembly"] = "product"
    solved = solve(op, product)
    CHECK.same(solved["result"]["prefix"], open_case["result"]["prefix"])
    reject(op, shifted, solved)
    invalid(op, dict(data, levels=0), answer)
    invalid(op, dict(summed, source=dict(summed["source"], target="limit")), projection)

    op = "pivot_plan"
    data = examples[op]["data"]
    answer = solve(op, data)
    reject(op, data, answer, ["ranked"], [2, 1])
    reject(op, data, answer, ["candidates", 1, "score", 2], 0)
    reject(op, data, answer, ["candidates", 1, "pool", "columns"], [1])
    # Symbolic weights at one sample are insufficient, and pools cannot widen.
    invalid(op, dict(data, pools=[dict(rows=[1], columns=[0])]), answer)
    invalid(op, dict(data, source=dict(data["source"], pivot=data["pools"][0])), answer)
    for a, b, retained in [("2", "3", 1), ("2", "4", 3)]:
        src = dict(kind="integral_schur", ring="Z", index=None, pivot=None, degree=0,
                   weights=[[0, 0], [0]], differentials=[[[a, b]]], rhs=["1"])
        auto = dict(source=src, pools=[])
        out = solve(op, auto)
        r = out["result"]
        # Only the fallback can combine nonunits to expose gcd(2, 3) = 1.
        CHECK.same([v["score"][0] for v in r["candidates"]], [retained, 3, 3])
        reject(op, auto, out, ["candidates"], r["candidates"][:1])
    return passed


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--native", type=Path, required=True)
    print(json.dumps(run(args.parse_args().native), sort_keys=True))
