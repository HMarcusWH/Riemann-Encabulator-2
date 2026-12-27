"""Compare the opt-in boundary probe to quotient-auto without changing v3 lanes."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from random import Random

from campaign_archive import accounting, admission
from campaign_cases import BITS, CAPS, ORDERS, digest, generate, groups, require
from strategy import engine

POLICIES = ("quotient-auto", "quotient-span")


def campaign(split, cap):
    for key in groups(split):
        yield *generate(key), cap


def additional():
    """Fixed follow-up inputs. Replays use the same generator and a separate oracle."""
    rng = Random(5824427)
    for i in range(600):
        n = rng.randrange(4, 11)
        rank = rng.randint(1, min(4, n - 1))
        dense = rng.choice((True, True, False))
        cap = rng.randint(50, 2300)
        key = 5000 + i, rank, dense, 2 * n, rng.choice((32, 128)), rng.choice(ORDERS)
        yield *generate(key, n=n, variant=25), cap


def cancellation():
    # The first two rows agree. The first action cancels exactly, so the
    # remainder is cheap even though the direct upper bound is large.
    for n in range(4, 11):
        problem = dict(kind="observable", dimension=n, word=[0, 1] * n,
                       target=["1", "-1"] + ["0"] * (n - 2), rows=[["1"] * n], rhs=["1"],
                       operators=[[["1"] * n for _ in range(n)],
                                  [[str(j + 1) for j in range(n)] for _ in range(n)]])
        for cap in range(6 * n, 16 * n + 1):
            yield problem, "0", cap


def trial(problem, expected, cap, policy):
    report = engine.solve(problem, "auto", cap, BITS, policy=policy)
    metrics = report["metrics"]
    route, checked = "unfinished", {}
    if report["status"] == "verified":
        route = "quotient" if "auxiliary" in report else "direct"
        checked = admission(problem, expected, policy, report["evidence"], report.get("auxiliary"))
        require(report["result"] == {"kind": "forced", "value": expected}, "wrong observable")
        if route == "quotient":
            require(checked["auxiliary_work"] == metrics["auxiliary_work"], "quotient charge drift")
    else:
        require(report["status"] == "open" and not {"result", "evidence", "auxiliary"} & report.keys(),
                "invalid refusal")
    accounting(dict(lane=policy, cap=cap, status=report["status"], reason=report.get("reason"),
                    stages=report["stages"], work=metrics["work"], metrics=metrics,
                    route=route, admission=checked))
    return report


def compare(inputs):
    totals = {name: Counter(verified=0, quotients=0, work=0, auxiliary_work=0,
                            aggregate_work=0, fresh_admission_work=0) for name in POLICIES}
    identities = []
    gains, losses = [], []
    for index, (problem, expected, cap) in enumerate(inputs):
        goal = digest(problem)
        identities.append((goal, expected, cap))
        proofs = {}
        for policy in (POLICIES if index % 2 == 0 else POLICIES[::-1]):
            report = trial(problem, expected, cap, policy)
            require(digest(problem) == goal, "caller goal changed")
            totals[policy].update({k: report["metrics"][k] for k in
                                   ("work", "aggregate_work", "auxiliary_work", "fresh_admission_work")})
            if report["status"] == "verified":
                totals[policy]["verified"] += 1
                totals[policy]["quotients"] += int("auxiliary" in report)
                proofs[policy] = report["evidence"]
        if len(proofs) == 1:
            (gains if POLICIES[1] in proofs else losses).append((goal, cap))
        elif proofs:
            require(proofs[POLICIES[0]] == proofs[POLICIES[1]], "different primary witnesses")
    require(identities, "empty panel")
    return dict(cases=len(identities), inputs=digest(identities), totals=totals, gains=len(gains),
                losses=len(losses), lost=losses)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new JSON report")
    args = parser.parse_args()
    require(not args.out.exists(), "choose a new report")
    results = {f"{split}/{cap}": compare(campaign(split, cap))
               for split in ("sentinel", "development", "heldout") for cap in CAPS}
    results["additional"] = compare(additional())
    results["cancellation"] = compare(cancellation())
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as file:
        json.dump(results, file, indent=2, sort_keys=True)
        file.write("\n")
    require(not any(panel["losses"] for panel in results.values()), "lost original completion")


if __name__ == "__main__":
    main()
