"""Recompute paired aggregates and test every stored support or filter against the true polynomial."""

import csv
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import sympy as sp

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")
out = Path(sys.argv[1])


def read(f):
    with gzip.open(f) as stream:
        return json.load(stream)


bank = read("inputs/bank.json.gz")
st = read("inputs/prior.json.gz")
refs = read("inputs/references.json.gz")
pred = read(out / "predictions.json.gz")
with gzip.open(out / "times.csv.gz", "rt") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len({(r["id"], r["solver"], r["trial"]) for r in rows}) == 6400
assert all(v == 2 for v in Counter((r["id"], r["solver"], r["position"]) for r in rows).values())
sha = lambda z: hashlib.sha256(
    json.dumps(z, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
).hexdigest()
programs = {p["id"]: p for p in st["programs"]}
assert len(programs) == 241
seen = set()


def divides(f, v):
    # Monic polynomial division over the integers. Coefficients in ascending order.
    y = list(v)
    assert f[-1] == 1 and len(f) > 1
    while len(y) >= len(f):
        c = y[-1]
        i = len(y) - len(f)
        for j, t in enumerate(f):
            y[i + j] -= c * t
        assert y[-1] == 0
        y.pop()
    return not any(y)


def compatible(q, v):
    z = q["value"]
    if q["kind"] == "filter":
        return len(z) < len(v) and divides(z, v)
    assert q["kind"] == "support"
    return z[-1] == len(v) - 1 and {i for i, c in enumerate(v) if c}.issubset(z)


z = sp.Symbol("z")
diagnostics = []
for x in bank:
    task = x["id"]
    d = len(x["A"])
    v = x["reference"]
    assert x["train"][:d] == [0] * (d - 1) + [1]
    assert len(v) == d + 1 and v[-1] == 1 and all(v != f["v"] for f in st["facts"])
    assert all(not sum(a * b for a, b in zip(v, x["train"][i:])) for i in range(32 - d))
    assert tuple(v) not in seen
    seen.add(tuple(v))
    a = pred[task]["bounded"]
    for k, b in pred[task].items():
        assert sha(b) == refs[task][k]
    assert a["rank"] == d and a["reads"] == 417 and not a["error"]
    hit = [q for q in programs.values() if compatible(q, v)]
    detail = dict(
        id=task,
        shape=x["shape"],
        degree=d,
        route=programs.get(a["via"], {}).get("kind", a["via"]),
        skipped_cache=a["skipped"],
        fit_degree=d,
        valid_filter=[q["id"] for q in hit if q["kind"] == "filter"],
        valid_support=[q["id"] for q in hit if q["kind"] == "support"],
        attempted_support=[p for p in a["calls"] if programs[p]["kind"] == "support"],
        attempted_filter=[p for p in a["calls"] if programs[p]["kind"] == "filter"],
    )
    detail["attempted_valid"] = [q["id"] for q in hit if q["id"] in a["calls"]]
    if x["shape"] == "dense" and d > 12:
        assert not a["v"] and pred[task]["upgraded"]["fallback_used"]
        assert len(a["trial"]) == 16 and all(t[1] == 0 for t in a["trial"])
        assert all(["shift-" + str(i), 0] in a["trial"] for i in range(1, 13))
        f = sp.Poly(list(reversed(v)), z, domain=sp.QQ)
        detail["irreducible_Q"] = bool(f.is_irreducible)
    diagnostics.append(detail)
(out / "diagnostics.json").write_text(json.dumps(diagnostics, indent=2) + "\n")


def partition(m):
    return [
        m["shape"] + "_d" + ("9_12" if int(m["degree"]) <= 12 else "13_16"),
        m["shape"],
        "d" + ("9_12" if int(m["degree"]) <= 12 else "13_16"),
        "all",
    ]


def timing(group):
    total = {}
    for arm in ["hankel", "bm", "bounded", "upgraded"]:
        items = [r for r in group if r["solver"] == arm]
        n = len(items) // 8
        data = dict(
            n=n,
            verified=sum(int(r["verified"]) for r in items) // 8,
            fallback=sum(int(r["fallback"]) for r in items) // 8,
            routes=dict(Counter(r["via"] for r in items if r["trial"] == "0")),
        )
        for key in ("search", "proof", "total"):
            seq = defaultdict(list)
            totals = [0] * 8
            for r in items:
                value = int(r[key + "_ns"])
                seq[r["id"]].append(value)
                totals[int(r["trial"])] += value
            case_meds = [median(m) for m in seq.values()]
            data[key] = dict(
                median_batch_ms=round(median(totals) / 1e6, 5),
                median_task_ms=round(median(case_meds) / 1e6, 5),
                sum_task_medians_ms=round(sum(case_meds) / 1e6, 5),
                batch_ms=[round(t / 1e6, 5) for t in totals],
            )
        total[arm] = data
    return total


totals = {}
for group in sorted({k for x in diagnostics for k in partition(x)}):
    sample = [x for x in diagnostics if group in partition(x)]
    fit = {}
    for k in (
        "valid_filter",
        "valid_support",
        "attempted_valid",
        "attempted_filter",
        "attempted_support",
    ):
        fit[k] = dict(matches=sum(len(x[k]) for x in sample), cases=sum(bool(x[k]) for x in sample))
    if group == "dense_d13_16":
        fit["irreducible_Q"] = sum(x["irreducible_Q"] for x in sample)
    totals[group] = dict(
        timing=timing([r for r in rows if group in partition(r)]), compatibility=fit
    )
    if group == "dense_d13_16":
        print(fit)
    print(
        group,
        " ".join(
            k
            + "="
            + str(
                (
                    v["verified"],
                    round(v["search"]["median_batch_ms"], 2),
                    round(v["total"]["median_batch_ms"], 2),
                )
            )
            for k, v in totals[group]["timing"].items()
        ),
    )
(out / "summary.json").write_text(json.dumps(totals, indent=2) + "\n")
