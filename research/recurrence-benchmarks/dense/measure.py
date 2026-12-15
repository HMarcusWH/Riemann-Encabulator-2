"""Paired timing for four routes on the same integer recurrence predictions and proof checks."""

import csv
import gzip
import hashlib
import io
import json
import os
import platform
import random
import subprocess
import sys
import time
from pathlib import Path

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")
repo = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2])
out.mkdir()
commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
assert commit == "dc1c65393cf2e6f25d27aaace2162cd1d4782001"
worker = Path(os.environ["ACC_BIN"])
sys.path.insert(0, str(repo / "research" / "accumulation"))
import learn
import policy
import screened
import sympy
import verify


def load(name):
    with gzip.open("inputs/" + name + ".json.gz") as h:
        return json.load(h)


bank, state, refs = map(load, ["bank", "prior", "references"])
assert verify.digest(bank) == "72232ab95aab35b602fd4e5f15c615b5372b67d08eacccc3dbdc4144a7d3a22a"
state_hash = verify.digest(state)
assert state_hash == "bee055e9b0035f37bddc729595caeabc18c546960ba5e41b4cc258dd7b42d957"
assert (
    len(bank) == len(refs) == 200
    and set(os.sched_getaffinity(0))
    and len(os.sched_getaffinity(0)) == 1
)
for prog in state["programs"]:
    verify.program(prog, state["sources"])
kind = {p["id"]: p["kind"] for p in state["programs"]}
empty = learn.initial()
eng = policy.Native()
methods = ("hankel", "bm", "bounded", "upgraded")
functions = [
    lambda a: policy.predict(a, empty, eng, "wide"),
    lambda a: policy.predict(a, empty, eng, "BM"),
    lambda a: screened.predict(a, state, eng, fallback=False),
    lambda a: screened.predict(a, state, eng),
]
# Each method runs in every position and every ordered pair occurs as neighbors in each block.
orders = [[(x + k) % 4 for x in (0, 1, 3, 2)] for k in range(4)]
costs = []
pred = {}
now = time.perf_counter_ns


def exercise(idx, roundno, record):
    model = bank[idx]
    task = model["id"]
    n = len(model["A"])
    for position, k in enumerate(orders[(idx + roundno) % 4]):
        solver = functions[k]
        route = methods[k]
        a = model["train"][:]
        t0 = now()
        b = solver(a)
        t1 = now()
        j, _ = learn.judge(model, b)
        t2 = now()
        assert verify.digest(b) == refs[task][route]
        if j["ok"]:
            assert verify.digest(j["proof"]) == refs[task]["proof"] and b["v"] == model["reference"]
        else:
            assert not b["v"] and route == "bounded" and n > 12 and model["shape"] == "dense"
        if record:
            pred.setdefault(task, {})[route] = b
            costs.append(
                dict(
                    id=task,
                    shape=model["shape"],
                    degree=n,
                    trial=roundno,
                    position=position,
                    solver=route,
                    via=kind.get(b["via"], b["via"]),
                    fallback=int(b.get("fallback_used", False)),
                    verified=int(j["ok"]),
                    search_ns=t1 - t0,
                    proof_ns=t2 - t1,
                    total_ns=t2 - t0,
                )
            )


try:
    # One example per shape and degree for warmup.
    seen = set()
    for i, x in enumerate(bank):
        group = (x["shape"], len(x["A"]))
        if group not in seen:
            exercise(i, -1, False)
            seen.add(group)
    assert len(seen) == 16
    for r in range(8):
        nums = list(range(200))
        random.Random(159145 + r).shuffle(nums)
        for i in nums:
            exercise(i, r, True)
        print("Completed trial", r + 1, flush=True)
finally:
    eng.close()
    eng.p.stdout.close()
assert verify.digest(state) == state_hash and len(costs) == 6400
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=costs[0].keys(), lineterminator="\n")
w.writeheader()
w.writerows(costs)
(out / "times.csv.gz").write_bytes(gzip.compress(buf.getvalue().encode(), mtime=0))
(out / "predictions.json.gz").write_bytes(gzip.compress(verify.canonical(pred).encode(), mtime=0))
meta = dict(
    sha=commit,
    python=platform.python_version(),
    sympy=sympy.__version__,
    platform=platform.system(),
    cpu_affinity=list(os.sched_getaffinity(0)),
    worker_sha256=hashlib.sha256(worker.read_bytes()).hexdigest(),
    trials=8,
    orders=orders,
    methods=methods,
    warmup_cases=16,
    n=200,
    recorded_attempts=len(costs),
    bank=verify.digest(bank),
    state=state_hash,
)
(out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
