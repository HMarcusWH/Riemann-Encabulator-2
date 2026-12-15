"""Matched signed permutation systems, exact independent FLINT rank check."""

import collections
import hashlib
import json
import random
import statistics
import subprocess
import sys
from pathlib import Path

from flint import fmpz_mat

if not __debug__:
    raise SystemExit("Assertions required")
exe, out, revision = sys.argv[1:]
out = Path(out)
out.mkdir(parents=True, exist_ok=False)
seed = 40348976104
rng = random.Random(seed)
tasks = []


def law(r):
    return [-1] + [0] * (r - 1) + [1]


def stream(a, c, x, n):
    x = fmpz_mat([[z] for z in x])
    c = fmpz_mat([c])
    result = []
    for i in range(n):
        result.append(int((c * x)[0, 0]))
        x = a * x
    return result


for j in range(100):
    n = [8, 12, 16, 24, 32][j % 5]
    d = rng.choice([z for z in range(2, n) if n % z == 0])
    p = list(range(n))
    rng.shuffle(p)
    s = [rng.choice([-1, 1]) for _ in p]
    c = [0] * n
    c[p[0]] = s[0]
    x = [0] * n
    for i in range(0, n, d):
        x[p[i]] = s[i]
    for full in [False, True]:
        a = [[0] * n for _ in p]
        for i in range(n):
            t = (i + 1) % n
            if not full:
                if i == d - 1:
                    t = 0
                if i == n - 1:
                    t = d
            a[p[i]][p[t]] = s[i] * s[t]
        tasks.append(dict(pair=j, n=n, d=d, full=full, a=a, c=c, x=x))
rng.shuffle(tasks)
payload = "".join(
    " ".join(map(str, [z["n"]] + sum(z["a"], []) + z["c"] + z["x"])) + "\n" for z in tasks
)
assert len(set(payload.splitlines())) == 200
inputs = hashlib.sha256(payload.encode()).hexdigest()
(out / "input.sha256").write_text(inputs + "\n")
worker = subprocess.run([exe], input=payload, text=True, stdout=-1, check=True)
results = []
for z, line in zip(tasks, worker.stdout.splitlines(), strict=True):
    r = json.loads(line)
    n = z["n"]
    d = z["d"]
    target = n if z["full"] else d
    assert r["universal"] == law(target) and r["scalar"] == law(d)
    assert r["fits_all"] == (target == d)
    a = fmpz_mat(z["a"])
    h = fmpz_mat([z["c"]])
    rows = []
    for i in range(n):
        rows.append(h.tolist()[0])
        h = h * a
    assert fmpz_mat(rows).rank() == target
    seq = stream(a, z["c"], z["x"], 2 * n)
    assert seq == r["y"] == [int(i % d == 0) for i in range(2 * n)]
    # Ordinary scalar Hankel rank for x, then for a more informative probe.
    for init, ref in [(z["x"], d), (z["c"], target)]:
        ys = stream(a, z["c"], init, 2 * n)
        rank = fmpz_mat([ys[i : i + n] for i in range(n)]).rank()
        assert rank == ref
    r.update(pair=z["pair"], n=n, d=d, full=z["full"])
    results.append(r)
pairs = collections.defaultdict(list)
for r in results:
    pairs[r["pair"]].append(r)
assert len(pairs) == 100
for left, right in pairs.values():
    assert left["y"] == right["y"] and left["universal"] != right["universal"]


def summary(rows):
    a, b, c = [[statistics.median(r["times_ns"][idx]) for r in rows] for idx in range(3)]
    return dict(
        n=len(rows),
        median_us=dict(
            discovery_and_replay=statistics.median(a) / 1000,
            probe_hankel_and_replay=statistics.median(b) / 1000,
            scalar_fit_only=statistics.median(c) / 1000,
        ),
        total_ms=dict(
            discovery_and_replay=sum(a) / 1e6,
            probe_hankel_and_replay=sum(b) / 1e6,
            scalar_fit_only=sum(c) / 1e6,
        ),
        median_paired_probe_over_direct=statistics.median(t / u for u, t in zip(a, b)),
        direct_faster=sum(t > u for u, t in zip(a, b)),
    )


report = dict(
    seed=seed,
    revision=revision,
    input_sha256=inputs,
    pairs_same_signal_different_universal=100,
    scalar_verified_on_one_orbit=200,
    scalar_replay_accepted_for_all_states=sum(r["fits_all"] for r in results),
    universal_verified_each_full_input_method=200,
    rounds=12,
    all=summary(results),
    full=summary([r for r in results if r["full"]]),
    reduced=summary([r for r in results if not r["full"]]),
)
(out / "cases.jsonl").write_text(
    "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in results)
)
(out / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report))
