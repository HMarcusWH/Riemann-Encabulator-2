"""Separate exact re-use from solving a previously unseen recurrence."""

import csv
import gzip
import json
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
here = Path(__file__).resolve().parent


def get(path):
    with gzip.open(path) as f:
        return json.load(f)


folder = Path(sys.argv[1])
with gzip.open(folder / "attempts.csv.gz", "rt") as f:
    rows = {(r["id"], r["arm"]): r for r in csv.DictReader(f)}
hist = get(here / "inputs/methods.json.gz")
fresh = get(folder / "methods.json.gz")
d = {}
for label, prefix in [("primary", ""), ("holdout", "holdout_"), ("confirmation", "confirmation_")]:
    batches = get(here / "inputs" / (prefix + "models.json.gz"))
    records = []
    for i, batch in enumerate(batches):
        snapshot = i if prefix == "" else 20
        old = {tuple(f["v"]) for f in hist[snapshot]["facts"]}
        new = {tuple(f["v"]) for f in fresh[snapshot]["facts"]}
        for x in batch:
            k = x["id"]
            known = tuple(x["reference"]) in new
            h = rows[k, "history_default"]
            s = rows[k, "retrained_default"]
            assert known == (s["route"] == "lookup")
            records.append(
                dict(
                    known=known,
                    old=tuple(x["reference"]) in old,
                    worked_before=not int(h["fallback"]),
                    worked_now=not int(s["fallback"]),
                )
            )
    d[label] = dict(
        n=len(records),
        new_state_known_law=sum(r["known"] for r in records),
        old_state_known_law=sum(r["old"] for r in records),
        unseen_law=sum(not r["known"] for r in records),
        unseen_solved_before_fallback=sum(not r["known"] and r["worked_now"] for r in records),
        stopped_needing_fallback=sum(r["worked_now"] and not r["worked_before"] for r in records),
        started_needing_fallback=sum(not r["worked_now"] and r["worked_before"] for r in records),
    )
print(json.dumps(d, indent=2))
