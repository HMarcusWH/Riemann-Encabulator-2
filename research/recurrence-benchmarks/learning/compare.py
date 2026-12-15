"""Reconcile two independent workers after excluding clock fields."""

import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions required")
first, second = map(Path, sys.argv[1:3])


def norm(at):
    with gzip.open(at / "attempts.csv.gz", "rt") as f:
        return [{k: v for k, v in x.items() if not k.endswith("_ns")} for x in csv.DictReader(f)]


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def summaries(d):
    return {k: v for k, v in d.items() if k not in ("revision", "arms")}


def clocks(d):
    return {
        panel: {
            arm: round(rec["search_s"] + rec["proof_s"] + rec["update_s"], 6)
            for arm, rec in records.items()
        }
        for panel, records in d["arms"].items()
    }


reports = [json.loads((p / "summary.json").read_bytes()) for p in (first, second)]
assert summaries(reports[0]) == summaries(reports[1])
a, b = norm(first), norm(second)
assert a == b
result = dict(
    revisions=[r["revision"] for r in reports],
    screened_sha256=reports[0]["screened_sha256"],
    identical_attempts=len(a),
    attempts_sha256_without_clock_fields=digest(a),
    timings_seconds=[clocks(r) for r in reports],
    matching_archives={},
)
for name in [
    "predictions.json.gz",
    "certificates.json.gz",
    "methods.json.gz",
    "transitions.json.gz",
    "timeline.json",
]:
    data = (first / name).read_bytes()
    assert data == (second / name).read_bytes(), name
    result["matching_archives"][name] = hashlib.sha256(data).hexdigest()
print(json.dumps(result, indent=2, sort_keys=True))
