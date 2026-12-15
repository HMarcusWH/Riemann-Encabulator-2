"""Model-aware first-order ratio search. Python 3.12 and SymPy 1.14."""

import csv
import gzip
import hashlib
import json
import math
import os
import random
import statistics
import subprocess
import sys
from pathlib import Path
from time import perf_counter_ns

import sympy as sp

if not __debug__:
    raise RuntimeError("Assertions required")
repo = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2])
out.mkdir(exist_ok=False, parents=True)
lab = repo / "research/theorems"
sys.path.insert(0, str(lab))
from conventional import bm
from score import construct
from search import Engine
from verify import check, failure, product

os.environ["THEOREM_BIN"] = os.environ.get(
    "ACC_BIN", str(repo / "research/accumulation/engine/target/release/accumulate")
)
src = lambda p: (repo / f"research/{p}/engine/src/main.rs").read_text()
fragment = lambda s: s[
    s.index("fn kernel(") : s.index("fn fit(") + s[s.index("fn fit(") :].index("\n}\n") + 3
]
assert fragment(src("theorems")) == fragment(src("accumulation"))


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def archive(name, x):
    (out / (name + ".json.gz")).write_bytes(gzip.compress(canon(x), mtime=0))


def generate():
    for y in json.loads((lab / "data/private.json").read_bytes()):
        if y.get("law", {}).get("type") == "ratio":
            yield dict(
                panel="archive", family=y["family"], id=y["id"], terms=y["terms"], law=y["law"]
            )
    for family in [
        "rising_factorial",
        "central_binomial",
        "catalan_squared",
        "central_binomial_cubed",
    ]:
        for r in range(1, 26):
            if family == "rising_factorial":
                terms = [math.factorial(n + r) // math.factorial(r) for n in range(80)]
                p, q = [r + 1, 1], [1]
            else:
                power = {"central_binomial": 1, "catalan_squared": 2, "central_binomial_cubed": 3}[
                    family
                ]
                cat = int(family == "catalan_squared")
                terms = [
                    (math.comb(2 * k, k) // (k + 1 if cat else 1)) ** power
                    for k in range(r, r + 80)
                ]
                p, q = [1], [1]
                for _ in range(power):
                    p = product(p, [4 * r + 2, 4])
                    q = product(q, [r + 1 + cat, 1])
            yield dict(
                panel="new",
                family=family,
                id=family + "_" + str(r),
                terms=terms,
                law=dict(type="ratio", p=p, q=q),
            )


def direct(a):
    # Independent first-order rational interpolation, then check every remaining training term.
    for d in range(4):
        h = 2 * d + 1
        M = sp.Matrix([[a[n + j] * n**k for j in (0, 1) for k in range(d + 1)] for n in range(h)])
        candidates = M.nullspace()
        for v in candidates:
            z = [int(t * math.lcm(*(w.q for w in v))) for t in v]
            if z[d + 1] < 0:
                z = [-x for x in z]
            if z[d + 1] <= 0 or min(z[d + 1 :]) < 0:
                continue
            if all(
                sum(z[j * (d + 1) + k] * a[n + j] * n**k for j in (0, 1) for k in range(d + 1)) == 0
                for n in range(h, 31)
            ):
                return dict(form="ratio", v=list(map(str, z)))
    raise RuntimeError("no rational first-order fit")


def native(engine, a, wide):
    req = dict(kind="machine", wide=True, train=a) if wide else dict(kind="seq", train=a)
    z = engine.run(req, arm="single")
    assert z["error"] is None, z["error"]
    h = z["answer"]
    if wide:
        assert h["via"] == "wide"
    assert h and h["form"] == ("rec" if wide else "ratio")
    return dict(form=h["form"], v=h["v"])


def forecast(h, a, truth):
    # Forecast up to the first failure or all 48 samples, never feeding any back.
    x = a[:]
    v = list(map(int, h["v"]))
    from fractions import Fraction

    if h["form"] == "rec":
        order = len(v) - 1
        while len(x) < 80:
            x.append(-sum(Fraction(j, v[-1]) * z for j, z in zip(v[:-1], x[-order:])))
            if x[-1] != truth[len(x) - 1]:
                break
    else:
        d = len(v) // 2
        while len(x) < 80:
            n = len(x) - 1
            x.append(
                -x[-1]
                * Fraction(
                    sum(c * n**i for i, c in enumerate(v[:d])),
                    sum(c * n**i for i, c in enumerate(v[d:])),
                )
            )
    return x


def one(engine, case, warmup=False):
    a = case["terms"][:32]
    x = dict(kind="seq", id=case["id"], train=a)
    funcs = dict(
        native_ratio=lambda: native(engine, a, False),
        full_Hankel=lambda: native(engine, a, True),
        rational_BM=lambda: bm(a),
        direct_ratio=lambda: direct(a),
    )
    order = list(funcs)
    shift = randomizer.randrange(len(order))
    order = order[shift:] + order[:shift]
    fixed = {}
    trials = {k: [] for k in funcs}
    for i in range(reps if not warmup else 1):
        for k in order[i % 4 :] + order[: i % 4]:
            start = perf_counter_ns()
            v = funcs[k]()
            dt = perf_counter_ns() - start
            assert fixed.setdefault(k, v) == v
            trials[k].append(dt)
    records = {}
    raw = {}
    for k, h in fixed.items():
        assert failure(a, h) is None
        pred = forecast(h, a, case["terms"])
        actual = case["terms"]
        bad = next((i for i in range(32, len(pred)) if actual[i] != pred[i]), None)
        assert bad == (32 if h["form"] == "rec" else None)
        proof = None
        if h["form"] == "rec":
            assert len(h["v"]) == 17
        else:
            proof = construct(x, case, h, None)
            check(x, case, h, proof)
            corrupted = dict(proof, left=["0"] * len(proof["left"]))
            try:
                check(x, case, h, corrupted)
            except ValueError:
                pass
            else:
                raise AssertionError("false proof accepted")
        row = dict(
            panel=case["panel"],
            family=case["family"],
            id=case["id"],
            method=k,
            form=h["form"],
            shift_order=(len(h["v"]) - 1 if h["form"] == "rec" else 1),
            fit_ns=statistics.median(trials[k]),
            forecast_ok=int(bad is None),
            first_failure=bad,
            proof_checked=int(proof is not None),
        )
        raw[k] = dict(
            answer=h,
            predicted_next=str(pred[32]),
            actual_next=str(actual[32]),
            proof=proof,
            fit_ns=trials[k],
        )
        records[k] = row
    for i in range(reps if not warmup else 1):
        for k in order[i % 4 :] + order[: i % 4]:
            h = fixed[k]
            start = perf_counter_ns()
            miss = failure(case["terms"], h)
            if not miss:
                proof = construct(x, case, h, None)
                check(x, case, h, proof)
            dt = perf_counter_ns() - start
            assert bool(miss) == (h["form"] == "rec")
            raw[k].setdefault("decision_ns", []).append(dt)
    for k, row in records.items():
        row["decide_ns"] = statistics.median(raw[k]["decision_ns"])
        row["combined_ns"] = statistics.median(
            p + q for p, q in zip(trials[k], raw[k]["decision_ns"])
        )
    return list(records.values()), raw


seed = 941214
randomizer = random.Random(seed)
reps = 4
inputs = list(generate())
randomizer.shuffle(inputs)
assert len(inputs) == len(set(tuple(e["terms"][:32]) for e in inputs)) == 107
archive("inputs", inputs)
worker = Engine()
try:
    one(worker, inputs[0], True)
    cases = []
    results = {}
    for i, x in enumerate(inputs):
        rows, r = one(worker, x)
        if i % 10 == 0:
            print("case", i + 1, flush=True)
        cases.extend(rows)
        results[x["id"]] = r
finally:
    worker.close()
archive("predictions", results)
with open(out / "cases.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cases[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(cases)
summary = dict(
    seed=seed,
    trials=reps,
    commit=subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip(),
    bank_sha256=hashlib.sha256(canon(inputs)).hexdigest(),
    fit_sha256=hashlib.sha256(fragment(src("theorems")).encode()).hexdigest(),
    version=sys.version.split()[0],
    sympy=sp.__version__,
    groups={},
)
for group in [
    "archive",
    "new",
    "Permutations",
    "rising_factorial",
    "central_binomial",
    "catalan_squared",
    "central_binomial_cubed",
]:
    table = {}
    for k in ["native_ratio", "full_Hankel", "rational_BM", "direct_ratio"]:
        rows = [r for r in cases if r["method"] == k and group in (r["panel"], r["family"])]
        table[k] = dict(
            count=len(rows),
            forecast_ok=sum(r["forecast_ok"] for r in rows),
            model_proved=sum(r["proof_checked"] for r in rows),
            **{
                field.replace("_ns", "_ms"): statistics.median(r[field] for r in rows) / 1e6
                for field in ("fit_ns", "decide_ns", "combined_ns")
            },
        )
    summary["groups"][group] = table
    if group in ("archive", "new", "Permutations"):
        print(group, table)
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
