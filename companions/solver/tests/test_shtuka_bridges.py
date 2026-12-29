"""Cross-check Schur and Boardman bridges, including replacement by valid but unrelated leaves.

Run with python -IBS companions/solver/tests/test_shtuka_bridges.py --native PATH.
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
    examples = json.loads((ROOT/"companions/solver/data/shtuka/bridges.json").read_bytes())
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
        CHECK.need("error" in call(op, data), "invalid bridge request accepted")
        passed["bad_inputs_rejected"] += 1
        reject(op, data, prior)

    op = "schur_pages"
    data = examples[op]["data"]
    answer = solve(op, data)
    other = solve(op, dict(data, block=-2))
    for leaf in ("pages", "reduced_pages", "projection", "inclusion"):
        # Same length of differential and ranks, different bidegrees.
        reject(op, data, answer, (leaf,), other["result"][leaf])
    for path, replacement in [
        (("schur", "contraction", "homotopy", 0, 0, 0), "0"),
        (("schur", "response", "response", "modulus"), "3"),
        (("schur", "root", "image_member"), True),
        (("summary", "from_page"), 0),
        (("projection", "evidence", "result", "proof", "comparison", "page", 0, 0), "73"),
        (("inclusion", "evidence", "result", "proof", "comparison", "next", 0, 0), "73"),
    ]:
        reject(op, data, answer, path, replacement)
    invalid(op, dict(data, block=True), answer)
    invalid(op, dict(data, block=8), answer)
    for entry, count in (("1", 1), ("2", 0)):
        finite = dict(source=dict(kind="integral_schur", ring="Z", weights=[[0], [0]],
                      differentials=[[[entry]]], degree=0, pivot=None, index=None, rhs=["1"]), block=0)
        out = solve(op, finite)["result"]
        CHECK.same(out["summary"]["cancelled"], count)
        CHECK.same(out["summary"]["integral_member"], entry == "1")

    # Non-square matrices and an interior contraction. Both neighbours
    # survive, so transposing a map or dropping a degree changes the schedule.
    middle = dict(source=dict(kind="integral_schur", ring="Z", degree=1, pivot=None,
                  index=None, rhs=None, weights=[[0], [1, 1], [1, 1], [3]],
                  differentials=[[["1"], ["-1"]], [["1", "1"], ["1", "1"]], [["1", "-1"]]]),
                  block=0)
    out = solve(op, middle)["result"]
    CHECK.same(out["summary"]["cancelled"], 1)
    CHECK.same(out["summary"]["integral_member"], None)
    CHECK.same(out["reduced_pages"]["goal"]["complex"]["degrees"], [0, 1, 2, 3])

    piece = deepcopy(data)
    piece["source"]["index"] = dict(assembly="completion", head=[[[0, 0], [0, 2]], [[0, 0], [0, 3]]],
        positive=[[[0, 0], [0, 4]], [[0, 0], [0, 2]]],
        negative=[[[0, 0], [0, 5]], [[0, 0], [0, 2]], [[0, 0], [0, 1]]])
    for n, weight in ((0, 1), (1, 2), (-1, 3), (2, 4), (-2, 5), (3, 6), (-3, 8)):
        piece["block"] = n
        answer = solve(op, piece)
        CHECK.same(answer["result"]["reduced_pages"]["goal"]["filtration"], [0, weight])
    piece["source"]["index"]["positive"][1][1][1] = -1
    invalid(op, piece, answer)

    op = "boardman_pages"
    data = examples[op]["data"]
    answer = solve(op, data)
    for path, replacement in [
        (("summary", "boardman_applied"), True),
        (("summary", "obligations"), []),
        (("tower", "evidence", "result", "proof", "whole_plane", "towers", 0, "dimensions", 0), 0),
        (("pages", "evidence", "result", "proof", "block_8_7", 0, 1, 0), 0),
    ]:
        reject(op, data, answer, path, replacement)
    # A translated block may have identical ranks even with different entries.
    scaled = deepcopy(data)
    scaled["tower"]["complex"]["d"][0][1] = "2"
    other = solve(op, scaled)
    for leaf in ("tower", "pages"):
        reject(op, data, answer, (leaf,), other["result"][leaf])
    no_w = deepcopy(data)
    del no_w["tower"]["compute_W"]
    other = solve(op, no_w)
    reject(op, no_w, other, ("summary", "W_zero"), True)
    no_w["tower"]["method"] = "boardman_half"
    half = solve(op, no_w)
    CHECK.same(half["result"]["summary"]["obligations"], ["theorem_7_1"])
    no_w["tower"]["compute_W"] = True
    invalid(op, no_w, half)

    op = "family_pages"
    data = examples[op]["data"]
    answer = solve(op, data)
    for n in range(-16, 8):
        out = solve(op, dict(data, block=n, route="direct" if n % 2 else "crossing"))["result"]
        CHECK.same(out["summary"]["differential_page"], abs(n) + 1)
        CHECK.same(out["summary"]["stable_from"], abs(n) + 2)
    other = solve(op, dict(data, block=3, route="crossing"))
    for leaf in ("boardman", "pages"):
        reject(op, data, answer, (leaf,), other["result"][leaf])
    reject(op, data, answer, ("summary", "source_transfer"), "proved")
    invalid(op, dict(data, block=-17), answer)
    invalid(op, dict(data, route="auto"), answer)
    # Same evaluated degrees at -3, different global descriptor.
    changed = deepcopy(data)
    changed["source"]["degrees"][0] = [3, 3]
    invalid(op, changed, answer)
    return passed


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--native", type=Path, required=True)
    print(json.dumps(run(args.parse_args().native), sort_keys=True))
