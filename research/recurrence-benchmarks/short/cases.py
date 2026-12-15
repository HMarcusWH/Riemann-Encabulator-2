"""Generate standalone exact transfer checks. Run with bash run.sh CHECKOUT."""

import csv
import hashlib
import json
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path
from statistics import median

import flint
from flint import fmpz_mat

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")
SEED = 240215726
rng = random.Random(SEED)
ARMS = (
    "plain_short",
    "enc_support",
    "cramer",
    "scan_degree",
    "full_given",
    "full_extend",
    "degree_extend",
    "support_extend",
)
TYPES = ("same_law", "changed_weight", "added_edge", "delayed_edge")


def series(a, row, x):
    result = []
    for _ in range(2 * len(x)):
        result.append(sum(c * v for c, v in zip(row, x)))
        x = [sum(c * v for c, v in zip(r, x)) for r in a]
    return result


def oracle(y, n):
    # A finite n-state linear representation has Hankel rank at most n.
    H = fmpz_mat([y[k : k + n] for k in range(n)])
    r = H.rank()
    B = fmpz_mat([y[k : k + r] for k in range(r)])
    v = B.solve(fmpz_mat([[-y[k + r]] for k in range(r)]))
    taps = [int(str(v[k, 0])) for k in range(r)] + [1]
    assert all(sum(a * b for a, b in zip(taps, y[k:])) == 0 for k in range(n))
    return taps


def source(b):
    # Counts of one-dimensional tilings by colored tiles.
    d = len(b)
    a = [list(b)] + [[int(j == i) for j in range(d)] for i in range(d - 1)]
    e = [1] + [0] * (d - 1)
    y = series(a, e, e)
    tilings = [1]
    for size in range(1, 2 * d):
        tilings.append(
            sum(colors * tilings[size - k] for k, colors in enumerate(b, 1) if k <= size)
        )
    assert y == tilings and oracle(y, d) == [-c for c in b[::-1]] + [1]
    return a, e, e, y


def target(b, initial, delay):
    # Walk counts at vertex zero with a feeding chain of length 2d+1.
    d = len(b)
    n = 3 * d + 1
    a = [[0] * n for _ in range(n)]
    for j, w in enumerate(b):
        a[j][0] = w
    for j in range(1, d):
        a[j - 1][j] = 1
    for j in range(d + 1, n):
        a[j - 1][j] = 1
    a[0][d] = int(delay)
    row = [1] + [0] * (n - 1)
    x = list(initial) + [0] * (2 * d) + [1]
    return a, row, x, series(a, row, x)


def wire(m):
    a, c, x, y = m
    return " ".join(map(str, [len(a), *sum(a, []), *c, *x, *y]))


def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()


pool = []
for d in range(4, 8):
    for k in range(1, d - 1):
        for top in (1, 2):
            for middle in (1, 2, 3):
                for end in (1, 2, 3):
                    b = [0] * d
                    b[0] = top
                    b[k] = middle
                    b[-1] = end
                    pool.append(b)
assert len(set(map(tuple, pool))) == 252
groups = []
for b in rng.sample(pool, 125):
    d = len(b)
    initial = [rng.randint(1, 12) for _ in range(d)]
    changed = b.copy()
    changed[-1] += 1
    added = b.copy()
    added[rng.choice([i for i in range(d) if b[i] == 0])] = 1
    targets = [target(w, initial, False) for w in (b, changed, added)]
    targets.append(target(b, initial, True))
    assert targets[3][-1][: 2 * d + 1] == targets[0][-1][: 2 * d + 1]
    assert targets[3][-1][2 * d + 1] == targets[0][-1][2 * d + 1] + 1
    groups.append((source(b), targets))
request = "".join(" ".join(map(wire, [s] + ms)) + "\n" for s, ms in groups)
assert digest(request) == "53c50f258f801e206f62b26ca2c7bb40f0c61d8157d29c7d005e6d3124d51115"
# No target answer or family label is passed to the Rust solver.
run = subprocess.run(["tmp/worker"], input=request, check=True, text=True, capture_output=True)
lines = run.stdout.splitlines()
assert len(lines) == 500
rows = []
for i, (src, targets) in enumerate(groups):
    d = len(src[0])
    source_law = oracle(src[3], d)
    for k, m in enumerate(targets):
        a, c, x, y = m
        n = len(a)
        true = oracle(y, n)
        result = iter(lines[4 * i + k].split())
        unpack = lambda txt: list(map(int, txt.split(":"))) if txt != "-" else []
        srclaw = next(result)
        assert unpack(srclaw) == source_law
        size, short, train = [int(next(result)) for _ in range(3)]
        assert short == d + 3
        first = next(
            (j + d for j in range(n) if sum(u * v for u, v in zip(source_law, y[j:])) != 0), None
        )
        row = dict(
            group=i,
            case=TYPES[k],
            colors=":".join(map(str, src[0][0])),
            model_hash=digest(wire(m)),
            n=n,
            initial=":".join(map(str, x[:d])),
            short_terms=short,
            full_terms=2 * n,
            source_law=srclaw,
            target_law=":".join(map(str, true)),
            snapshot_bytes=size,
            group_source_ns=train,
            first_failure_term=first,
        )
        for arm in ARMS:
            status = next(result)
            taps = next(result)
            timings = next(result)
            p = unpack(taps)
            if p:
                valid = all(sum(u * v for u, v in zip(p, y[j:])) == 0 for j in range(n))
                expected = "proved" if p == true else ("nonminimal" if valid else "false")
                assert status == expected, (status, expected)
            else:
                assert status in ("no_fit", "unresolved", "Overflow")
            times = unpack(timings)
            assert len(times) == 16
            row.update(
                {
                    arm: status,
                    arm + "_taps": taps,
                    arm + "_ns": median(times),
                    arm + "_trials_ns": timings,
                }
            )
        assert list(result) == []
        rows.append(row)
assert len(set(r["model_hash"] for r in rows)) == 500
with open("cases.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)


def stats(sub):
    return {
        arm: dict(
            verdicts=dict(Counter(r[arm] for r in sub)),
            median_ns=median(r[arm + "_ns"] for r in sub),
        )
        for arm in ARMS
    }


# Distinct integer recurrences of the same minimum order with the same d+3 prefix
# and a different next term. A free off-support coefficient is varied, with the
# other three adjustments computed by the homogeneous kernel of the 3 x 4 matrix.
from math import gcd

witnesses = []
common = []
for r in rows:
    y = groups[r["group"]][1][TYPES.index(r["case"])][3]
    assert r["enc_support"] == r["cramer"]
    assert r["enc_support_taps"] == r["cramer_taps"]
    if r["case"] not in TYPES[:2]:
        continue
    assert r["enc_support"] == r["scan_degree"] == "proved"
    common.append(r)
    p = list(map(int, r["target_law"].split(":")))
    d = len(p) - 1
    assert d + 3 == r["short_terms"]
    assert d > 3 and p[-1] == 1
    taps = [i for i in range(d) if p[i]]
    assert len(taps) == 3
    h = fmpz_mat([y[i : i + d] for i in range(3)])
    assert h.rank() == 3
    assert fmpz_mat([[y[i + j] for j in taps] for i in range(3)]).det() != 0

    def expand(c):
        assert len(c) == d + 1 and c[-1] == 1
        z = y[:d]
        while len(z) < 2 * d + 1:
            z.append(-sum(a * b for a, b in zip(c, z[-d:])))
        return z

    assert expand(p) == y[: 2 * d + 1]
    alternatives = []
    for j in range(d):
        if j in taps:
            continue
        support = taps + [j]
        delta = [0] * (d + 1)
        for k, pos in enumerate(support):
            inds = [x for x in support if x != pos]
            delta[pos] = int(
                (-1) ** k * fmpz_mat([[y[i + l] for l in inds] for i in range(3)]).det()
            )
        assert delta[j] != 0
        delta = [v // gcd(*delta) for v in delta]
        # The leading determinant is a nonzero polynomial in this multiplier
        # at lambda=0. Only nonzero integer multipliers are tested here.
        for factor in [1, -1, 2, -2]:
            q = [x + factor * b for x, b in zip(p, delta)]
            z = expand(q)
            assert z[: d + 3] == y[: d + 3]
            if z[d + 3] == y[d + 3] or not q[0]:
                continue
            if fmpz_mat([z[i : i + d] for i in range(d)]).det() == 0:
                continue
            assert oracle(z, d) == q
            alternatives.append((sum(map(abs, q)), q, z[d + 3]))
    assert alternatives
    _, alt, next_alt = min(alternatives)
    assert fmpz_mat([y[i : i + d] for i in range(d)]).det() != 0
    witnesses.append(
        dict(
            group=r["group"],
            case=r["case"],
            degree=d,
            prefix=y[: d + 3],
            full_rank=3,
            free_coefficients=d - 3,
            actual=p,
            actual_next=y[d + 3],
            alternative=alt,
            alternative_next=next_alt,
        )
    )
assert len(witnesses) == 250
Path("ambiguous.json").write_text(json.dumps(witnesses, indent=2) + "\n")


def timed(sub):
    return {
        k: dict(
            statuses=dict(Counter(r[k] for r in sub)),
            median_us=median(r[k + "_ns"] for r in sub) / 1e3,
            total_ms=sum(r[k + "_ns"] for r in sub) / 1e6,
        )
        for k in ARMS
    }


result = dict(
    revision=sys.argv[1],
    seed=SEED,
    inputs_sha256=digest(request),
    trials=16,
    flint=flint.__version__,
    source_ns=sum(r["group_source_ns"] for r in rows[::4]),
    groups=len(groups),
    n=len(rows),
    ambiguous_prefixes=len(witnesses),
    matching=timed(common),
    all=timed(rows),
    by_type={t: timed([r for r in rows if r["case"] == t]) for t in TYPES},
)
Path("summary.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result["matching"], indent=2))
