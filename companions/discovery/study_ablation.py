"""Measure direct arithmetic and quotient routing separately on public v3 goals."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path
import platform
from time import perf_counter_ns, process_time_ns

from campaign_archive import COMMITMENTS, accounting, admission, atomic, sources
from campaign_cases import BITS, CAPS, ORDERS, PROTOCOL, WIDTHS, digest, generate, groups, require, wire
from strategy import engine
from study_report import Sample, paired_interval, throughput


LOW, HIGH = CAPS
ARMS = {
    "base": ("auto", "qualified"),
    "free": ("direct", "quotient-auto"),
    "auto": ("auto", "quotient-auto"),
}
PAIRS = (("base", "free"), ("free", "auto"), ("base", "auto"))
SIGNATURE = (*ARMS, "auto_route", "base_work", "free_work", "auto_work_at_600")


def fingerprint():
    files = sources()
    for path in (Path(__file__).resolve(), Path(__file__).resolve().with_name("study_report.py")):
        files[path.name] = sha256(path.read_bytes()).hexdigest()
    return digest(dict(protocol=PROTOCOL, sources=files))


def measure(problem, expected, arm, cap):
    """Time one attempt and independently admit every successful primary and subgoal."""
    mode, policy = ARMS[arm]
    start, cpu = perf_counter_ns(), process_time_ns()
    report = engine.solve(problem, mode, cap, BITS, policy=policy)
    metrics = report["metrics"]
    require(0 <= metrics["work"] <= cap and metrics["peak_bits"] <= BITS, "construction budget")
    verified = report["status"] == "verified"
    if verified:
        if "auxiliary" in report:
            require(isinstance(report["auxiliary"], dict), "malformed quotient evidence")
        route = "quotient" if "auxiliary" in report else "direct"
        require(arm == "auto" or route == "direct", "direct control took a quotient")
        check = admission(problem, expected, policy, report["evidence"], report.get("auxiliary"))
        require(report["result"] == dict(kind="forced", value=expected), "wrong forced result")
    else:
        require(cap == LOW and report["status"] == "open" and report["reason"] == "work cap reached"
                and not {"evidence", "auxiliary", "route_evidence", "result"}.intersection(report),
                "unexpected stop")
        route, check = "unfinished", None
    sample = Sample(verified, perf_counter_ns() - start, process_time_ns() - cpu, 0)
    accounting(dict(lane=policy, cap=cap, status=report["status"], reason=report.get("reason"),
                    stages=report["stages"], work=metrics["work"], metrics=metrics,
                    route=route, admission=check))
    return report, sample


def compare_case(split, key, index=0):
    block, rank, dense, length, width, order = key
    problem, expected = generate(key)
    goal = digest(problem)
    commitment = digest((problem, expected))
    controls = {}
    timings = {}
    for arm in ("base", "free"):
        controls[arm], timings[arm + "_control"] = measure(problem, expected, arm, HIGH)
    old, new = controls["base"], controls["free"]
    old_work, new_work = (item["metrics"]["work"] for item in (old, new))
    require(old["evidence"] == new["evidence"], "different direct evidence")

    def debits(report):
        return [(s["step"], s["operations"]) for s in report["stages"] if s["meter"] == "search"]

    original = debits(old)
    saving = 2 * rank ** 2
    require(original == [(step, n + saving if step == "test_residual" else n)
                         for step, n in debits(new)]
            and dict(original)["test_residual"] == 2 * rank * problem["dimension"]
            and old_work - new_work == saving, "unexpected direct work difference")

    # Rotate the three capped modes, without sharing search state across attempts.
    arms = list(ARMS)
    shift = index % len(arms)
    capped = {}
    for arm in arms[shift:] + arms[:shift]:
        report, sample = measure(problem, expected, arm, LOW)
        if sample.verified:
            require(report["evidence"] == old["evidence"], "primary receipt changed")
        capped[arm], timings[arm] = report, sample
    require(timings["base"].verified == (old_work <= LOW)
            and timings["free"].verified == (new_work <= LOW), "direct budget threshold")
    require(goal == digest(problem), "caller goal changed")
    auto = capped["auto"]
    route = "quotient" if "auxiliary" in auto else "direct" if timings["auto"].verified else "open"
    row = dict(partition=split, block=block, rank=rank, lift="dense" if dense else "sparse",
               length=length, width=width, order=order, goal=goal,
               **{arm: int(timings[arm].verified) for arm in ARMS}, auto_route=route,
               base_work=old_work, free_work=new_work, auto_work_at_600=auto["metrics"]["work"])
    return row, commitment, timings


def summarize(rows):
    """Compare paired outcomes within a split. Width variants can have different RHS."""
    require(rows and len({r["partition"] for r in rows}) == 1, "expected one nonempty partition")
    by_input, by_family, by_width = defaultdict(list), defaultdict(list), defaultdict(set)
    blocks = defaultdict(list)
    for r in rows:
        stem = r["block"], r["rank"], r["lift"], r["length"]
        by_input[stem + (r["width"],)].append(r)
        by_family[stem].append(r)
        by_width[stem + (r["order"],)].add(tuple(r[k] for k in SIGNATURE))
        blocks[r["block"]].append(r)
    for family in by_family.values():
        require(Counter((r["width"], r["order"]) for r in family)
                == Counter((w, o) for w in WIDTHS for o in ORDERS), "incomplete or duplicate order/width")

    counts = {}
    for arm in ARMS:
        counts[arm] = dict(
            ordered=sum(r[arm] for r in rows),
            all_orders=sum(all(r[arm] for r in g) for g in by_input.values()),
            some_order=sum(any(r[arm] for r in g) for g in by_input.values()),
            all_orders_and_widths=sum(all(r[arm] for r in g) for g in by_family.values()),
            some_order_and_width=sum(any(r[arm] for r in g) for g in by_family.values()))
    paired = {}
    for before, after in PAIRS:
        deltas = {b: (sum(r[after] - r[before] for r in group), len(group))
                  for b, group in blocks.items()}
        gains = Counter(f"rank-{r['rank']}/{r['lift']}/length-{r['length']}" for r in rows
                        if r[after] and not r[before])
        losses = sum(r[before] and not r[after] for r in rows)
        paired[before + "_to_" + after] = dict(
            gained=sum(gains.values()), losses=losses, net=sum(gains.values()) - losses,
            gains_by_stratum=dict(gains), block_deltas={str(b): v[0] for b, v in deltas.items()},
            paired_bootstrap_95_points=paired_interval(deltas))
    return dict(unique_blocks=len(blocks), ordered_goals=len(rows), before_order=len(by_input),
                before_order_and_width=len(by_family), width_triplets=len(by_width),
                width_triplets_with_unchanged_work_and_outcomes=sum(len(s) == 1 for s in by_width.values()),
                counts=counts, paired=paired,
                high_budget_residual_operations_saved=sum(r["base_work"] - r["free_work"] for r in rows))


def run(out, smoke=False):
    """Use a fresh destination. results.json is written last, after all checks."""
    out.mkdir(parents=True, exist_ok=False)
    initial = fingerprint()
    report = dict(format="observable-ablation-v1", source_sha256=initial,
                  protocol=PROTOCOL["version"], cap=LOW, control=HIGH, bits=BITS, arms=ARMS,
                  smoke_only=smoke)
    timing = dict(host=platform.platform(), python=platform.python_version())
    stream = StringIO()
    writer = None
    for part in (("smoke",) if smoke else ("development", "heldout")):
        keys = groups("development")[:len(WIDTHS) * len(ORDERS)] if smoke else groups(part)
        rows, commitments = [], []
        samples = defaultdict(list)
        for index, key in enumerate(keys):
            row, commitment, timings = compare_case(part, key, index)
            commitments.append(commitment)
            rows.append(row)
            for arm, sample in timings.items():
                samples[arm].append(sample)
        goals = digest(commitments)
        if not smoke:
            require(COMMITMENTS[part] == goals, "generator or oracle drift")
        report[part] = dict(goals=goals, **summarize(rows))
        timing[part] = {arm: throughput(data) for arm, data in samples.items()}
        if writer is None:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
        writer.writerows(rows)
    require(fingerprint() == initial, "diagnostic sources changed during run")
    data = stream.getvalue().encode("ascii")
    report["csv_sha256"] = sha256(data).hexdigest()
    atomic(out / "ablation.csv", data)
    atomic(out / "timings.json", wire(timing) + b"\n")
    atomic(out / "results.json", wire(report) + b"\n")
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new diagnostic output directory")
    parser.add_argument("--smoke", action="store_true", help="one development family, without a full score")
    args = parser.parse_args()
    result = run(args.out, args.smoke)
    for name in ("smoke", "development", "heldout"):
        if isinstance(result.get(name), dict):
            print(name, result[name]["counts"])
