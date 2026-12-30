"""Retain the questions, independent expectations and proofs for the wire campaign.

Only V60 and V61 need smaller inputs. Their CLI campaign still exercises
level 307. The wire version uses the components of V62 at level 5.
"""
import argparse
from copy import deepcopy
import csv
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

TESTS = Path(__file__).resolve().parent
c = runpy.run_path(str(TESTS/"calculus.py"))
QA, invoke, read, request, checker = (c[k] for k in ("QA", "invoke", "read", "request", "reviewer"))


def questions():
    examples = read(QA/"examples.json")
    combined = examples["V62"]["input"]
    with (QA/"variants.csv").open(newline="", encoding="utf-8-sig") as src:
        for v in csv.DictReader(src):
            key = v["id"]
            item = deepcopy(examples[key])
            if key in ("V60", "V61"):
                item = dict(input=dict(combined[v["op"]], parents=combined["parents"]),
                            want={"qualified": True})
            req = request(v, item)
            req["limits"].update(construct_work=10_000_000, replay_work=100_000, max_attempts=2)
            yield v, req


def change(value):
    if type(value) is bool:
        return not value
    if type(value) is int:
        return value + 1
    if type(value) is str:
        return str(Fraction(value) + 1)
    if type(value) is list and value:
        if len(value) == 2 and all(type(x) is str for x in value):
            return [change(x) for x in value]
        return [change(value[0]), *value[1:]]
    if type(value) is dict:
        return alternate(value)
    raise ValueError("No replacement")


def alternate(value):
    for k, v in value.items():
        if k not in ("type", "assessment", "op", "obligations", "open_obligations", "decided"):
            try:
                return {**value, k: change(v)}
            except ValueError:
                pass
    raise ValueError("No alternative")


def ordinary(req, result):
    original = req["objective"]["conclusion"]
    if "cutoff" in original:
        return dict(original, cutoff=original["cutoff"] - 1)
    try:
        return alternate(original)
    except ValueError:
        pass
    for field, value in result["conclusion"].items():
        try:
            return dict(original, **alternate({field: value}))
        except ValueError:
            pass
    raise ValueError("Supply a concrete alternate objective")


def retain(exe, v, req, target):
    key = v["id"]
    expected = invoke(exe, "expect", req)
    plan = invoke(exe, "plan", req)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"case"
        invoke(exe, "solve", req, out=path)
        replay, answer = read(path/"replay.json"), read(path/"answer.json")
    assert answer["status"] == "checked" and answer["objective_met"] is True, (key, str(answer)[:420])
    assert answer["route"] == plan["routes"][0]["route"] == v["route"]
    node, = replay["nodes"]
    assert checker.raw(node["goal"]) == checker.raw(req["goal"])
    assert checker.raw(node["objective"]) == checker.raw(req["objective"])
    conclusion, cost = checker.check(req["goal"], answer["evidence"], max_work=100_000)
    assert checker.raw(conclusion) == checker.raw(answer["conclusion"])
    negative = deepcopy(req)
    negative["objective"]["conclusion"] = ordinary(req, answer)
    missed = invoke(exe, "solve", negative)
    assert missed["status"] == "checked" and missed["objective_met"] is False
    assert checker.raw(answer["evidence"]) == checker.raw(missed["evidence"])
    doc = dict(request=req, expected=expected, plan=plan, replay=replay, answer=answer,
               negative=negative, missed=missed, cost=cost)
    raw = checker.raw(doc)
    (target/(key+".json")).write_bytes(raw)
    print(key, cost, len(raw), sha256(raw).hexdigest()[:12], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("solver", type=Path)
    args.add_argument("--out", type=Path, required=True)
    args.add_argument("--only", nargs="*")
    opts = args.parse_args()
    opts.out.mkdir(exist_ok=True, parents=True)
    failed = []
    for variant, query in questions():
        if opts.only and variant["id"] not in opts.only:
            continue
        try:
            retain(opts.solver, variant, query, opts.out)
        except Exception as error:
            failed.append(variant["id"])
            print("FAIL", variant["id"], type(error).__name__, str(error)[:450], flush=True)
    assert not failed, failed
