"""Prepare a blind discovery panel over stdio, then score ID choices separately.

This is a user-interface pilot. Only the routing choice is machine graded.
A separate evidence review is required for mathematical or cost qualification.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import runpy
import time

HERE = Path(__file__).resolve().parent
SPLITS = ("development", "held-out")


def read(path):
    return json.loads(path.read_bytes())


def tasks(split):
    rows = read(HERE / (split + ".json"))
    random.Random(65 + SPLITS.index(split)).shuffle(rows)
    return {f"x{i}": row for i, row in enumerate(rows, 1)}


def prepare(split, server):
    client = runpy.run_path(str(HERE / "stdio.py"))["client"]
    rows = {}
    with client(HERE.parents[2], "full", server) as (_, call):
        for tag, row in tasks(split).items():
            question = row["question"]
            start = time.monotonic()
            reply = call("engine_status", dict(guide="find", query=question))
            rows[tag] = dict(question=question, reply=reply, ms=round(1000*(time.monotonic()-start), 1))
    return rows


def score(split, questions, answers):
    expected = tasks(split)
    if answers.keys() != expected.keys() or questions.keys() != expected.keys():
        raise ValueError("unpaired tasks")
    records = []
    for key, row in expected.items():
        observed = questions[key]
        if observed["question"] != row["question"]:
            raise ValueError("questions do not match")
        choice, stop = answers[key]
        if not isinstance(stop, str) or not stop.strip():
            raise ValueError("missing boundary")
        offered = [item["id"] for item in observed["reply"]["candidates"]]
        if choice not in [*offered, "clarify", "outside_scope"]:
            raise ValueError("unknown choice")
        acceptable = row["acceptable"]
        correct = choice in acceptable if acceptable else choice == row["decision"]
        records.append(dict(key=key, offered=offered, choice=choice, correct=correct, boundary=stop,
                            service_ms=observed["ms"], control=not acceptable))
    return dict(split=split, fixture_sha256=sha256((HERE/(split+".json")).read_bytes()).hexdigest(),
                selected=sum(r["correct"] and not r["control"] for r in records),
                abstained_correctly=sum(r["correct"] and r["control"] for r in records),
                records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=SPLITS)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--server", type=Path)
    group.add_argument("--score", type=Path, nargs=2, metavar=("PANEL", "ANSWERS"))
    a = parser.parse_args()
    result = prepare(a.split, a.server) if a.server else score(a.split, *map(read, a.score))
    print(json.dumps(result, indent=2, ensure_ascii=False))
