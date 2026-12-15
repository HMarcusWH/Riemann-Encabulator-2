"""Recheck the recorded mathematical claims on the pinned checkout without building Rust."""

import csv
import gzip
import hashlib
import json
import math
import statistics
import sys
from fractions import Fraction
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run without -O")

lab = Path(sys.argv[1]).resolve() / "research" / "theorems"
sys.path.insert(0, str(lab))
from verify import check, failure, horner

folder = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent / "results"
data = gzip.decompress((folder / "inputs.json.gz").read_bytes())
cases = json.loads(data)
predictions = json.loads(gzip.decompress((folder / "predictions.json.gz").read_bytes()))
summary = json.loads((folder / "summary.json").read_bytes())
assert hashlib.sha256(data).hexdigest() == summary["bank_sha256"]
assert len(predictions) == len(cases) == len({tuple(c["terms"][:32]) for c in cases}) == 107
archive = {
    x["id"]: x
    for x in json.loads((lab / "data/private.json").read_bytes())
    if x.get("law", {}).get("type") == "ratio"
}
assert len(archive) == sum(c["panel"] == "archive" for c in cases) == 7

with (folder / "cases.csv").open(newline="") as stream:
    rows = {(r["id"], r["method"]): r for r in csv.DictReader(stream)}
assert len(rows) == 4 * len(cases)
for c in cases:
    key, terms = c["id"], c["terms"]
    if c["panel"] == "archive":
        assert all(c[k] == archive[key][k] for k in ("law", "terms", "family"))
    else:
        r = int(key.split("_")[-1])
        assert 1 <= r <= 25
        for n, term in enumerate(terms):
            k = n + r
            b = math.comb(2 * k, k)
            expected = {
                "rising_factorial": math.factorial(k) // math.factorial(r),
                "central_binomial": b,
                "catalan_squared": (b // (k + 1)) ** 2,
                "central_binomial_cubed": b**3,
            }
            assert term == expected[c["family"]]
    record = predictions[key]
    assert set(record) == {"native_ratio", "direct_ratio", "full_Hankel", "rational_BM"}
    for method, result in record.items():
        row = rows[key, method]
        h = result["answer"]
        v = list(map(int, h["v"]))
        assert not failure(terms[:32], h)
        assert result["actual_next"] == str(terms[32])
        assert len(result["fit_ns"]) == len(result["decision_ns"]) == 4
        totals = [a + b for a, b in zip(result["fit_ns"], result["decision_ns"])]
        for field, values in (
            ("fit_ns", result["fit_ns"]),
            ("decide_ns", result["decision_ns"]),
            ("combined_ns", totals),
        ):
            assert statistics.median(values) == float(row[field])
        if method in ("native_ratio", "direct_ratio"):
            assert h["form"] == "ratio" and not row["first_failure"]
            assert row["forecast_ok"] == row["proof_checked"] == "1"
            d = len(v) // 2
            value = terms[31]
            for n in range(31, 79):
                value *= Fraction(-horner(v[:d], n), horner(v[d:], n))
                assert value == terms[n + 1]
            assert result["predicted_next"] == str(terms[32])
            x = dict(id=key, kind="seq", train=terms[:32])
            check(x, c, h, result["proof"])
            bad = dict(result["proof"], left=["0"] * len(result["proof"]["left"]))
            try:
                check(x, c, h, bad)
            except ValueError:
                pass
            else:
                raise AssertionError("Corruption accepted")
        else:
            assert h["form"] == "rec" and len(v) == 17 and result["proof"] is None
            assert row["forecast_ok"] == row["proof_checked"] == "0"
            assert row["first_failure"] == "32" and failure(terms, h)[0] == 32
            value = Fraction(-sum(i * j for i, j in zip(v[:-1], terms[16:32])), v[-1])
            assert str(value) == result["predicted_next"] and value != terms[32]
            if c["family"] == "Permutations":
                assert terms[32] - value == math.factorial(16) ** 2
    assert record["full_Hankel"]["predicted_next"] == record["rational_BM"]["predicted_next"]
for group, methods in summary["groups"].items():
    for method, stats in methods.items():
        selected = [
            r for r in rows.values() if r["method"] == method and group in (r["family"], r["panel"])
        ]
        assert len(selected) == stats["count"]
        for col, field in (("forecast_ok", "forecast_ok"), ("proof_checked", "model_proved")):
            assert sum(int(r[col]) for r in selected) == stats[field]
        for field in ("fit", "decide", "combined"):
            assert (
                statistics.median(float(r[field + "_ns"]) for r in selected) / 1e6
                == stats[field + "_ms"]
            )
print(
    "107 prefixes. All 214 ratio forecasts and certificates passed. All 214 altered proofs rejected."
)
print("All 214 constant-coefficient fits first diverge at index 32. Timing aggregates match.")
