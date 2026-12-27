"""Direct full fits versus screening and authorized fallback, with fresh model families.

Set ACC_BIN to a release build of research/accumulation/engine. No archive is written.
"""

import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
import json
from math import comb, isqrt
import os
from pathlib import Path
import platform
from random import Random
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "learning"
ACC = HERE.parent / "accumulation"
sys.path.insert(0, str(ACC))
from learn import evolve, initial, judge
from policy import Native, predict
from screened import predict as screen
from verify import digest, validate

SEED = 20261227
ARMS = ("wide", "BM", "screen_only", "screen_then_full")
CONTROLS = dict(wide="wide", BM="BM", screen_only="retrained_screened", screen_then_full="retrained_default")
FRESH_PINS = ["a052c39a2970ce3a33a5c1cbafcd854e0cf0a6dd1d1d62a5eb10053e17207a38",
              "9b75f0570ce73fd19c611e1bacef503cf6c48e6598f2a6ea65969f3121d974f8"]
PINS = {
    "certificates": "df5c069011d11aaaceeef02f021dcb3f0593b9d8eaea75424bb124124e8bbcc2",
    "methods": "bda333a242ae5ab5937d0feec9ab71019257cade84d0905e2d498eb0c5bc3635",
    "predictions": "903d021491148fda099dd78810e979a0a68f8ad093740e1513e49fef758f71b7",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, expected):
    data = path.read_bytes()
    if path.suffix != ".gz":
        data = data.replace(b"\r\n", b"\n")
    require(sha256(data).hexdigest() == expected, f"archive pin mismatch: {path.name}")
    return data


def archives():
    for path, expected in (
        (ARCHIVE / "INPUTS.sha256", "b389c4a2cadf597182f62a326f12857c49d0d8fc421973dd830893a8ee060753"),
        (ACC / "SEARCH.sha256", "2c52330885a9b93b888ed9bf2517462b862b79e655d36cf39d1b1a96ab4f1926"),
        (ACC / "LOCK.sha256", "f5a685c2a2173c11332bce05067542b8b84defa702c8260683765c51420e1ab7"),
    ):
        for line in pinned(path, expected).decode().splitlines():
            target, name = line.split("  ", 1)
            pinned(path.parent / name, target)
    pinned(ACC / "screened.py", "a281b000fd18377faee361fa5a9c4faa4a6a74889297e03dd0d563dd7bd4316e")
    controls = {key: json.loads(gzip.decompress(pinned(ARCHIVE / "results" / (key+".json.gz"), value)))
                for key, value in PINS.items()}
    paths = [ARCHIVE / "inputs" / (prefix+"models.json.gz") for prefix in ("", "holdout_", "confirmation_")]
    banks = [json.loads(gzip.decompress(path.read_bytes())) for path in paths]
    return banks, controls


def product(taps, factor):
    result = [0]*(len(taps)+len(factor)-1)
    for i, x in enumerate(taps):
        for j, y in enumerate(factor):
            result[i+j] += x*y
    return result


def generate(family, index, rng):
    """Independent reference from the block factors. The search only sees scalar terms."""
    n = 8 + 2*(index % 5)
    A = [[0]*n for _ in range(n)]
    x, c, taps = [0]*n, [0]*n, [1]
    if family == "signed_moments":
        for i, root in enumerate(rng.sample([j for j in range(-19, 20) if j], n)):
            A[i][i] = root
            x[i], c[i] = rng.randrange(1, 8), 1
            taps = product(taps, [-root, 1])
    elif family == "even_exchange":
        # Two-state exchanges have zero odd moments and distinct nonsquare gains.
        for j, q in enumerate(rng.sample([d for d in range(2, 103) if isqrt(d)**2 != d], n//2)):
            i = 2*j
            A[i][i+1], A[i+1][i] = 1, q
            x[i] = c[i] = 1
            taps = product(taps, [-q, 0, 1])
    elif family == "shifted_cycle":
        b, w = 2+index//10, 1+index%10
        for i in range(n):
            A[i][i], A[i][(i+1) % n] = b, w
        x[0] = c[0] = 1
        taps = [comb(n, i)*(-b)**(n-i) for i in range(n+1)]
        taps[0] -= w**n
    elif family == "oscillators":
        # Distinct constant terms and negative discriminants separate the blocks.
        for j, q in enumerate(rng.sample(range(11, 99), n//2)):
            i, p = 2*j, rng.randrange(-4, 5)
            A[i][i], A[i][i+1], A[i+1][i] = p, 1, -q
            x[i] = c[i] = 1
            taps = product(taps, [q, -p, 1])
    else:
        raise ValueError("unknown family")
    seq, state = [], x
    for _ in range(32):
        seq.append(sum(a*b for a, b in zip(c, state)))
        state = [sum(a*b for a, b in zip(row, state)) for row in A]
    return dict(id=digest([A, x, c])[:24], family=family, A=A, c=c, x=x, train=seq, reference=taps)


def fresh(seed):
    rng = Random(seed)
    for families in (("signed_moments", "even_exchange"), ("shifted_cycle", "oscillators")):
        panel = [generate(family, i, rng) for family in families for i in range(100)]
        rng.shuffle(panel)
        yield [panel[i:i+50] for i in range(0, 200, 50)]


def check_fresh(banks, new):
    archived = [x for bank in banks for batch in bank for x in batch]
    original = []
    for line in (ACC / "bank/BANK.sha256").read_text().splitlines():
        expected, name = line.split("  ", 1)
        if name.endswith(".json"):
            original.extend(json.loads(pinned(ACC / "bank/data" / name, expected)))
    recent = [x for bank in new for batch in bank for x in batch]
    require(len(archived) == 1400 and len(original) == 130 and len(recent) == 400, "wrong panel sizes")
    require(not {x["family"] for x in recent} & {x["family"] for x in archived}, "overlapping families")
    for key in ("id", "train"):
        old = {digest(x[key]) for x in archived + original}
        require(len({digest(x[key]) for x in recent} - old) == 400, f"repeated {key}")
    known = {tuple(x["reference"]) for x in archived + original}
    laws = {tuple(x["reference"]) for x in recent}
    require(len(laws-known) == 400, "repeated law")
    return dict(distinct_laws=len(laws), laws_seen_before=len(laws & known))


def propose(arm, train, state, worker):
    if arm in ("wide", "BM"):
        return predict(train, initial(), worker, arm)
    require(arm in ("screen_only", "screen_then_full"), "unknown arm")
    return screen(train, state, worker, fallback=arm == "screen_then_full")


def batch_predictions(batch, state, worker, index):
    # Freeze all arms and the state before anyone sees model checks or references.
    offset = index % len(ARMS)
    before = digest(state)
    outputs, times = {}, {}
    for arm in ARMS[offset:] + ARMS[:offset]:
        outputs[arm], times[arm] = [], []
        for model in batch:
            train = model["train"][:]
            start = perf_counter_ns()
            output = propose(arm, train, state, worker)
            times[arm].append(perf_counter_ns()-start)
            outputs[arm].append(output)
            require(train == model["train"], "mutated prefix")
    require(digest(state) == before, "mutated prior")
    return outputs, times


def reject_mutations(model, proof):
    for change in (dict(det=str(int(proof["det"])+1)), dict(id="wrong-target")):
        try:
            validate(model, proof["law"], dict(proof, **change))
        except ValueError:
            continue
        raise ValueError("corrupted proof accepted")


def summarize(rows, maintenance):
    totals = {}
    for arm in ARMS:
        selected = [r for r in rows if r["arm"] == arm]
        work = {k: sum(r[k] for r in selected) for k in
                ("verified", "fallbacks", "recovered", "search_ns", "construct_ns", "verify_ns")}
        work["update_ns"] = maintenance if arm == "screen_then_full" else 0
        work["total_ns"] = sum(v for k, v in work.items() if k.endswith("_ns"))
        totals[arm] = dict(models=len(selected), **work)
    return totals


def measure(banks, controls, worker, rotation):
    new = list(fresh(SEED))
    require(list(map(digest, new)) == FRESH_PINS, "fresh panel drift")
    novelty = check_fresh(banks, new)
    state, records, panels = initial(), [], {}
    for panel, batches in zip(("primary", "fresh_a", "fresh_b"), [banks[0], *new], strict=True):
        training = panel == "primary"
        start_state = digest(state)
        rows, maintenance, predictions, proofs = [], 0, [], {}
        for g, batch in enumerate(batches):
            require(state == controls["methods"][g if training else -1], "prior snapshot mismatch")
            outputs, times = batch_predictions(batch, state, worker, g + rotation)
            predictions.append(digest(outputs))
            updates = {}
            for arm, answers in outputs.items():
                if training:
                    require(answers == controls["predictions"][g][CONTROLS[arm]], "primary prediction drift")
                for i, (model, answer) in enumerate(zip(batch, answers, strict=True)):
                    key = model["id"]
                    result, (construct, replay) = judge(model, answer)
                    valid = result["ok"]
                    require(valid == bool(answer["v"]) and (not valid or answer["v"] == model["reference"]),
                            f"invalid candidate {arm}/{key}")
                    if arm != "screen_only":
                        require(valid, f"incomplete full solve {arm}/{key}")
                    if valid:
                        proof = result["proof"]
                        if key not in proofs:
                            reject_mutations(model, proof)
                        require(proof == proofs.setdefault(key, proof), "proof disagreement")
                        if training:
                            require(proof == controls["certificates"][key], "archived certificate changed")
                    fallback = answer.get("fallback_used", False)
                    if arm == "screen_then_full":
                        require(fallback == (not outputs["screen_only"][i]["v"]), "unaccounted screen miss")
                        updates[key] = {**answer, **result}
                    rows.append(dict(panel=panel, batch=g+1, id=key, family=model["family"], arm=arm,
                                     verified=int(valid), fallbacks=int(fallback), recovered=int(valid and fallback),
                                     search_ns=times[arm][i], construct_ns=construct, verify_ns=replay))
            if training:
                start = perf_counter_ns()
                state, _ = evolve(state, "C", g+1, updates, worker)
                maintenance += perf_counter_ns()-start
                require(state == controls["methods"][g+1], "evolution drift")
        require(training or digest(state) == start_state, "follow-up changed the prior")
        panels[panel] = dict(models=len(proofs), models_sha256=digest(batches), proofs_sha256=digest(proofs),
                             predictions_sha256=digest(predictions), prior_sha256=start_state,
                             after_sha256=digest(state), rejected_mutations=2*len(proofs),
                             arms=summarize(rows, maintenance))
        if not training:
            panels[panel]["families"] = {family: summarize([r for r in rows if r["family"] == family], 0)
                                          for family in sorted({r["family"] for r in rows})}
        records.extend(rows)
    return dict(seed=SEED, python=platform.python_version(), rotation=rotation, fresh=novelty, panels=panels), records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, help="write per-attempt timings to a new CSV")
    parser.add_argument("--rotation", type=int, choices=range(len(ARMS)), default=0,
                        help="rotate the first arm, keeping each panel and its order fixed")
    args = parser.parse_args()
    banks, controls = archives()
    binary = Path(os.environ.get("ACC_BIN", ACC / "engine/target/release/accumulate")).resolve()
    os.environ["ACC_BIN"] = str(binary)
    worker = Native()
    try:
        report, records = measure(banks, controls, worker, args.rotation)
    finally:
        worker.close()
        worker.p.stdout.close()
    report["worker_sha256"] = sha256(binary.read_bytes()).hexdigest()
    if args.rows:
        with args.rows.open("x", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
