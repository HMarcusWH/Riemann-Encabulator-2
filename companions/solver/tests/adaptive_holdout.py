"""Run the frozen panel routing comparison against an encabulator-solver binary.

Usage: python -IB adaptive_holdout.py /path/to/encabulator-solver
Every constructed proof is replayed with the separate Python checker.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location(
    "independent", HERE.parents[2] / "verification/check_composition.py")
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


def requests(protocol):
    rng = random.Random(protocol["seed"])
    for h in protocol["dimensions"]:
        for kind in protocol["strata"]:
            shared = h if kind == "dense" else 1
            rows = []
            for i in range(h):
                a = [rng.randint(2, 9) for _ in range(shared)] + [0] * h
                b = rng.randint(1, 7)
                a[shared + i] = 1
                if kind == "dependent":
                    a = [1] + [0] * h
                    b = 257
                elif kind == "contradiction" and i == h - 1:
                    a = [0] * (h + 1)
                elif kind == "growth":
                    b = 2 ** 80 + rng.randrange(100)
                    a[shared + i] = "1/" + str(2 ** 80 + 1)
                elif kind == "wide_direct":
                    a[0] = 2 ** 120 + rng.randrange(100)
                rows.append(dict(id=f"r{i}", coefficients=list(map(str, a)), rhs=str(b)))
            for budget in protocol["budgets"]:
                q = json.loads((HERE.parent / "examples/composition.json").read_bytes())
                q["objects"]["panels"].update(
                    rows=rows, variables=[f"v{j}" for j in range(h + shared)])
                q["policy"].update(version=2, preferred_strategies=["direct"])
                if budget == "sparse":
                    q["limits"]["construct_work"] = 20 * h + 12
                elif budget == "one_attempt":
                    q["limits"]["max_attempts"] = 1
                elif budget == "refusal":
                    q["limits"]["construct_work"] = 1
                yield f"{kind}/{h}/{budget}", q, kind != "contradiction"


def evaluate(binary, path, op, q, expected):
    proc = subprocess.run([binary, "compose-" + op, "--request", path],
                          capture_output=True, check=True, timeout=60)
    ans = json.loads(proc.stdout)
    work = ans["work"]
    limits = q["limits"]
    for field, cap in [("construct", "construct_work"), ("replay", "replay_work"),
                       ("attempts", "max_attempts")]:
        checker.need(0 <= work[field] <= limits[cap], "ledger violation")
    row = Counter(construct=work["construct"], native_replay=work["replay"],
                  attempts=work["attempts"], independent_replay=0, proof_bytes=0)
    if ans["status"] == "open":
        checker.need(ans["candidate"] is None, "refusal with proof")
        row["refused"] = 1
    else:
        candidate = ans["candidate"]
        subject = q["objects"]["panels"]
        choice = checker.selected(q, subject, candidate["rule"], candidate["strategy"])
        proof = dict(format="encabulator/composition-proof-v1", candidate=candidate,
                     request_sha256=checker.digest(q), subject_sha256=checker.digest(subject),
                     registry_sha256=checker.digest(checker.REGISTRY), formal_receipt=None,
                     checker_sha256=checker.checker_identity("rational_panels"),
                     plan_sha256=checker.digest(choice))
        receipt = checker.check(q, proof)
        checker.need(receipt["conclusion"]["member"] is expected, "wrong decision")
        row["decided"] = 1
        row["proof_bytes"] = len(checker.raw(proof))
        goals, evidence = checker.bound_evidence(q, subject, choice, candidate)
        row["independent_replay"] = choice["nodes"] + row["proof_bytes"] // 64
        for key, goal in goals.items():
            row["independent_replay"] += checker.load("check_solver").check(
                goal, evidence[key], limits["max_bits"])[1]
    row["total_replay"] = row["native_replay"] + row["independent_replay"]
    return row, ans["trace"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    protocol = (HERE / "adaptive_holdout.json").read_bytes()
    pin = hashlib.sha256(protocol).hexdigest()
    checker.need(pin == "2cd4f270efa908effa55ae586fd9af8286847853a0aad9630312b0904947d8e7",
                 "preregistration changed")
    corpus = list(requests(json.loads(protocol)))
    checker.need(checker.digest(corpus) ==
                 "b32b94c03aa780e010044f15a3b9b5556240a6f87a78da63d57e53a6991969e3",
                 "generated holdout changed")
    totals = {"solve": Counter(), "adaptive": Counter()}
    scores = Counter(wins=0, regressions=0, both_refused=0, both_decided=0)
    winners, losses, routes = [], [], Counter()
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "request.json"
        for name, q, expected in corpus:
            path.write_bytes(checker.raw(q))
            pair = {}
            for op, total in totals.items():
                sample, trace = evaluate(args.binary.resolve(), path, op, q, expected)
                total.update(sample)
                pair[op] = sample
                if op == "adaptive":
                    for event in trace:
                        if event["event"] == "adaptive":
                            routes[event["route"]] += 1
            left, right = pair["solve"], pair["adaptive"]
            if left["decided"] and right["decided"]:
                scores["both_decided"] += 1
                for field in ("total_replay", "proof_bytes", "construct"):
                    delta = right[field] - left[field]
                    scores[field + ("_less" if delta < 0 else "_more" if delta else "_same")] += 1
                    scores[field + "_delta"] += delta
            elif left["decided"]:
                losses.append(name)
                scores["regressions"] += 1
            elif right["decided"]:
                winners.append(name)
                scores["wins"] += 1
            else:
                scores["both_refused"] += 1
    print(json.dumps(dict(protocol_sha256=pin, corpus_sha256=checker.digest(corpus),
                          count=len(corpus), totals=totals, scores=scores,
                          wins=winners, regressions=losses, routes=routes),
                     indent=2, sort_keys=True))
    checker.need(not losses, "lost direct decisions")


if __name__ == "__main__":
    main()
