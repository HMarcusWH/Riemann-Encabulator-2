"""Compare proposals, full sample agreement and independent model verification."""

import json

import policy
import screened
from learn import initial, judge

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")


def inspect(model, worker):
    y = model["train"]
    result = screened.solve(model, initial(), worker)
    candidates = {
        "hankel": policy.predict(y, initial(), worker, "wide")["v"],
        "bm": policy.bm(y),
        "screened": result["prediction"]["v"],
    }
    rows = {}
    for method, v in candidates.items():
        # Include BM degrees above the worker cap in the raw agreement check.
        fits = (
            all(sum(a * b for a, b in zip(v, y[i:])) == 0 for i in range(len(y) + 1 - len(v)))
            if v
            else None
        )
        rows[method] = dict(taps=v, fits_all_windows=fits, verified=judge(model, {"v": v})[0]["ok"])
    assert rows["screened"]["verified"] == result["verified"]
    rows["screened"]["reason"] = result["reason"]
    return rows


constant = dict(A=[[1]], x=[1], c=[1])
transient = dict(A=[[1, 0], [0, 0]], x=[1, 1], c=[1, 1])
first = [2] + [1] * 31
cases = {
    "clean": (constant, [1] * 32, True),
    "first_changed": (constant, first, False),
    "last_changed": (constant, [1] * 31 + [2], False),
    "first_changed_alternate_source": (transient, first, True),
}
worker = policy.Native()
results = {}
try:
    for label, (source, train, expected) in cases.items():
        rows = inspect(dict(source, id=label, train=train), worker)
        assert all(row["verified"] == expected for row in rows.values())
        results[label] = rows
finally:
    worker.close()
print(json.dumps(results, indent=2))
