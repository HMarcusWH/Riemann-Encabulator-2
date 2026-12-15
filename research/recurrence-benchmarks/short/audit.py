"""Recount all decisions and verify that each saved short prefix has two minimal continuations."""

import csv
import json
from fractions import Fraction
from pathlib import Path
from statistics import median

if not __debug__:
    raise SystemExit("Use Python without -O")


def full(a):
    a = [[Fraction(v) for v in row] for row in a]
    j = 0
    for i in range(len(a[0])):
        r = next((k for k in range(j, len(a)) if a[k][i]), None)
        if r is None:
            continue
        a[r], a[j] = a[j], a[r]
        for k in range(j + 1, len(a)):
            f = a[k][i] / a[j][i]
            a[k] = [x - f * y for x, y in zip(a[k], a[j])]
        j += 1
        if j == len(a):
            return True
    return False


s = json.loads(Path("summary.json").read_text())
rows = list(csv.DictReader(open("cases.csv")))
by = {(int(r["group"]), r["case"]): r for r in rows}
assert len(rows) == len(by) == 500
witnesses = json.loads(Path("ambiguous.json").read_text())
matched = []
for w in witnesses:
    r = by[w["group"], w["case"]]
    assert r["enc_support"] == r["cramer"] == "proved"
    assert list(map(int, r["enc_support_taps"].split(":"))) == w["actual"]
    d = w["degree"]
    y = w["prefix"]
    assert len(y) == d + 3 and full([y[i : i + d] for i in range(3)])
    indices = [i for i, v in enumerate(w["actual"][:-1]) if v]
    assert len(indices) == 3 and full([[y[i + j] for j in indices] for i in range(3)])
    assert w["actual_next"] != w["alternative_next"]
    for k in ["actual", "alternative"]:
        u = w[k]
        assert len(u) == d + 1 and u[-1] == 1
        z = y[:d]
        while len(z) < 2 * d + 1:
            z.append(-sum(a * b for a, b in zip(u[:-1], z[-d:])))
        assert z[: d + 3] == y and z[d + 3] == w[k + "_next"]
        assert full([z[j : j + d] for j in range(d)])
    matched.append(r)
assert len(matched) == len({r["model_hash"] for r in matched}) == 250
for label, sub in [("matching", matched), ("all", rows)]:
    for arm, report in s[label].items():
        times = []
        for r in sub:
            raw = list(map(int, r[arm + "_trials_ns"].split(":")))
            assert len(raw) == 16 and median(raw) == float(r[arm + "_ns"])
            times.append(median(raw))
        assert (
            median(times) / 1000 == report["median_us"] and sum(times) / 1e6 == report["total_ms"]
        )
        assert report["statuses"].get("proved", 0) == sum(r[arm] == "proved" for r in sub)
assert all(
    r["plain_short"] == "no_fit"
    and r["full_given"] == r["full_extend"] == r["degree_extend"] == r["support_extend"] == "proved"
    for r in rows
)
assert all(r["enc_support"] == "false" for r in rows if r["case"] == "delayed_edge")
print(
    "500 targets, 250 non-uniqueness witnesses, 125 delayed-edge controls, and all 8 timing series verified."
)
