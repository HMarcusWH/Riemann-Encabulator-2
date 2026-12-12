"""Summarize a completed v3 replay. No tuning or constructor imports."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import re
import subprocess
from tempfile import TemporaryDirectory

from campaign_archive import ATTEMPTS, COMMITMENTS, atomic, manifest, read, validate
from campaign_cases import CAPS, digest, groups, require, wire
from campaign_v3 import LIMITS, revision

RESAMPLES = 10_000
SEED = 7045
PAIRS = (("qualified", "quotient-auto"), ("qualified", "quotient-ordered"),
         ("direct", "quotient"), ("direct", "auto"))
COLUMNS = ("group", "goal", "attempt", "block", "rank", "lift", "length", "width", "order",
           "cap", "lane", "route", "status", "reason", "search_work", "peak_bits",
           "primary_replay_work", "aux_replay_work", "primary_bytes", "aux_bytes",
           "wall_ns", "cpu_ns", "engine_wall_ns", "check_ns", "worker_peak_rss_bytes")


@dataclass(frozen=True, slots=True)
class Sample:
    verified: bool
    wall: int
    cpu: int
    rss: int


def throughput(rows):
    count = len(rows)
    verified = sum(r.verified for r in rows)
    cpu = sum(r.cpu for r in rows)
    wall = sorted(r.wall for r in rows)
    return dict(attempts=count, verified=verified, open=count - verified,
                verified_pct=100 * verified / count if count else None,
                wall_ns=sum(wall), cpu_ns=cpu,
                p95_wall_ns=wall[(95 * count - 1) // 100] if count else None,
                peak_rss_bytes=max(r.rss for r in rows) if count and all(r.rss for r in rows) else None,
                verified_per_cpu_hour=verified * 3.6e12 / cpu if cpu else None,
                attempts_per_cpu_hour=count * 3.6e12 / cpu if cpu else None)


def paired_interval(blocks):
    """Resample whole paired blocks with replacement, including opens in the denominator."""
    if len(blocks) < 2:
        return None
    rng = Random(SEED)
    values = [blocks[b] for b in sorted(blocks)]
    deltas = []
    for _ in range(RESAMPLES):
        gain = total = 0
        for _ in values:
            diff, n = rng.choice(values)
            gain += diff
            total += n
        deltas.append(100 * gain / total)
    deltas.sort()
    return [deltas[RESAMPLES // 40 - 1], deltas[39 * RESAMPLES // 40 - 1]]


def changes(before, after):
    def ratio(key):
        if not before[key] or after[key] is None:
            return None
        return after[key] / before[key]

    tail = ratio("p95_wall_ns")
    memory = ratio("peak_rss_bytes")
    return dict(throughput_ratio=ratio("verified_per_cpu_hour"), p95_ratio=tail,
                rss_ratio=memory, review_p95=tail > 1.05 if tail is not None else None,
                review_rss=memory > 1.05 if memory is not None else None)


def compare(keys, left, right, cap):
    block_counts = defaultdict(lambda: [0, 0])
    families = defaultdict(list)
    matched = ([], [])
    gains = losses = 0
    for (block, rank, dense, length, _, _), a, b in zip(keys, left, right, strict=True):
        delta = b.verified - a.verified
        block_counts[block][0] += delta
        block_counts[block][1] += 1
        family = f"rank {rank}, {'dense' if dense else 'sparse'}, length {length}"
        families[family].append((a, b))
        gains += delta > 0
        losses += delta < 0
        if a.verified and b.verified:
            matched[0].append(a)
            matched[1].append(b)
    breakdown = {}
    for family, pairs in sorted(families.items()):
        before, after = map(throughput, zip(*pairs))
        breakdown[family] = dict(pairs=len(pairs), verified_before=before["verified"],
                                 verified_after=after["verified"],
                                 lost=sum(a.verified and not b.verified for a, b in pairs),
                                 gained=sum(b.verified and not a.verified for a, b in pairs),
                                 **changes(before, after))
    before, after = map(throughput, matched)
    return dict(pairs=len(keys), gained=gains, lost=losses,
                gain_pp=100 * (gains - losses) / len(keys),
                ci95_pp=paired_interval(block_counts) if cap == 600 else None,
                blocks={str(k): dict(net_gain=v[0], pairs=v[1]) for k, v in block_counts.items()},
                all_attempts=changes(throughput(left), throughput(right)),
                matched=dict(before=before, after=after, **changes(before, after)), families=breakdown)


def charge(totals, stages, record, sample):
    """Keep independent checks, engine counters and nested stages separate."""
    engine = sample["stages"]
    require(type(engine["wall_ns"]) is int and
            0 <= engine["wall_ns"] <= sample["wall_ns"] - sample["check_ns"], "bad engine timing")
    admission = record.get("admission", {})
    totals.update(search_work=record["work"], check_ns=sample["check_ns"],
                  engine_wall_ns=engine["wall_ns"], primary_bytes=record["bytes"][0],
                  auxiliary_bytes=record["bytes"][1], primary_replay_work=admission.get("work", 0),
                  auxiliary_replay_work=admission.get("auxiliary_work", 0))
    trace = record.get("stages", record["trace"])
    for step, clocks in zip(trace, sample["intervals"], strict=True):
        if "operations" not in step:
            require(not clocks, "unidentified stage timing")
            continue
        require(all(type(clocks.get(k)) is int and 0 <= clocks[k] <= sample[k]
                    for k in ("cpu_ns", "wall_ns")), "bad stage timing")
        stage = step.get("meter", "search") + "/" + step["step"]
        stages[stage].update(calls=1, operations=step["operations"],
                             wall_ns=clocks["wall_ns"], cpu_ns=clocks["cpu_ns"])


def analyze(base, plan, verified, writer):
    ordered = plan["groups"]
    count = len(ordered) * len(ATTEMPTS)
    require(verified["complete"] is True and verified["mode"] == "replay"
            and verified["id"] == plan["id"], "expected complete replay of this manifest")
    folder = base / "groups"
    require(not folder.is_symlink() and {p.name for p in folder.iterdir()}
            == {name + ".json.gz" for name in ordered}, "wrong group inventory")
    rows, totals, stages = defaultdict(list), defaultdict(Counter), defaultdict(lambda: defaultdict(Counter))
    reasons, routes = Counter(), defaultdict(Counter)
    identities, goals = {}, []
    size = 0
    writer.writerow(COLUMNS)
    for group, key in ordered.items():
        path = folder / (group + ".json.gz")
        data, goal_commitment = validate(path, group, key)
        size += path.stat().st_size
        body = data["body"]
        identities[group] = digest(body)
        goals.append(goal_commitment)
        block, rank, dense, length, width, order = key
        for record, sample in zip(body["attempts"], data["samples"], strict=True):
            tag = f"{record['lane']}/{record['cap']}"
            ok = record["status"] == "verified"
            rows[tag].append(Sample(ok, sample["wall_ns"], sample["cpu_ns"], sample["rss"]))
            routes[tag][record["route"]] += 1
            if not ok:
                reasons[record["reason"]] += 1
            charge(totals[tag], stages[tag], record, sample)
            admission = record.get("admission", {})
            writer.writerow([group, body["goal"], record["id"], block, rank, "dense" if dense else "sparse",
                             length, width, order, record["cap"], record["lane"], record["route"],
                             record["status"], record["reason"], record["work"], record["metrics"]["peak_bits"],
                             admission.get("work", 0), admission.get("auxiliary_work", 0), *record["bytes"],
                             sample["wall_ns"], sample["cpu_ns"], sample["stages"]["wall_ns"],
                             sample["check_ns"], sample["rss"] or None])
    require(digest(identities) == verified["receipts"], "verified receipt digest drift")
    commitment = digest(goals)
    require(commitment == verified["goals"] == COMMITMENTS.get(plan["split"], commitment), "goal commitment drift")
    lane_totals = {name: dict(**throughput(values), **totals[name], routes=routes[name], stages=stages[name])
                   for name, values in rows.items()}
    all_samples = [r for values in rows.values() for r in values]
    overall = throughput(all_samples)
    for key in ("check_ns", "engine_wall_ns", "search_work", "primary_replay_work", "auxiliary_replay_work",
                "primary_bytes", "auxiliary_bytes"):
        overall[key] = sum(t[key] for t in totals.values())
    completions = {tag: t["verified"] for tag, t in lane_totals.items()}
    comparisons = {}
    for cap in CAPS:
        for old, new in PAIRS:
            stats = compare(list(ordered.values()), rows[f"{old}/{cap}"], rows[f"{new}/{cap}"], cap)
            comparisons[f"{old} → {new} / {cap}"] = dict(before=old, after=new, cap=cap, **stats)
    lost = comparisons["qualified → quotient-auto / 600"]["lost"]
    rate = overall["verified_per_cpu_hour"]
    checks = dict(planned=count, checked=count, remaining=0, failed=0, open=reasons, bytes=size,
                  verified=overall["verified"], totals=completions, peak_rss=max(t.rss for t in all_samples),
                  verified_per_cpu_hour=round(rate) if rate is not None else None, lost=lost,
                  development_gate=not lost and completions["quotient-auto/600"] >= completions["qualified/600"])
    require(wire({k: verified.get(k) for k in checks}) == wire(checks), "replay accounting mismatch")
    return dict(format="observable-study-v3", split=plan["split"], commit=plan["commit"], manifest=plan["id"],
                replay=verified, groups=len(ordered), overall=overall, lanes=lane_totals,
                bootstrap=dict(seed=SEED, replicates=RESAMPLES, unit="paired seed block", cap=600),
                comparisons=comparisons)


def markdown(report):
    replay = report["replay"]
    overall = report["overall"]
    lines = [
        f"# Observable v3 · {report['split']}", "",
        f"Commit `{report['commit']['sha']}`  ",
        f"Replay digest `{replay['receipts']}`", "",
        f"All {replay['checked']:,} attempts across {report['groups']:,} groups were accounted for. "
        f"{overall['verified']:,} verified and {overall['open']:,} remained open. "
        f"The independent replay took {replay['elapsed_s']:.3f} seconds.", "",
        f"Attempts consumed {overall['cpu_ns']/1e9:,.3f} CPU seconds. In-worker checks took "
        f"{overall['check_ns']/1e9:,.3f} summed wall seconds with "
        f"{overall['primary_replay_work']:,} primary and {overall['auxiliary_replay_work']:,} auxiliary "
        "verification units.", "",
        "## Outcome and cost by lane", "",
        "| Lane | Budget | Verified | Open | CPU s | Check s | Verified/CPU h | p95 ms | Peak MiB |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    def fmt(number, precision=2):
        return "—" if number is None else f"{number:,.{precision}f}"

    for cap, lane in ATTEMPTS:
        t = report["lanes"][f"{lane}/{cap}"]
        memory = t["peak_rss_bytes"]
        lines.append(f"| {lane} | {cap:,} | {t['verified']} | {t['open']} | {t['cpu_ns']/1e9:.3f} | "
                     f"{t['check_ns']/1e9:.3f} | {fmt(t['verified_per_cpu_hour'], 0)} | "
                     f"{t['p95_wall_ns']/1e6:.2f} | {fmt(memory/2**20 if memory else None)} |")

    lines.extend(["", "## Paired comparisons", "",
                  "| Lane change / budget | Gained | Lost | Gain (pp) | 95% interval (pp) | Matched | "
                  "All speed ratio | Matched speed ratio |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|"])
    flags = []
    for label, study in report["comparisons"].items():
        ci = study["ci95_pp"]
        interval = f"[{ci[0]:.2f}, {ci[1]:.2f}]" if ci else "—"
        matched = study["matched"]
        lines.append(f"| {label} | {study['gained']} | {study['lost']} | {study['gain_pp']:.2f} | "
                     f"{interval} | {matched['before']['verified']} | "
                     f"{fmt(study['all_attempts']['throughput_ratio'])} | {fmt(matched['throughput_ratio'])} |")
        for family, stats in study["families"].items():
            issues = []
            if stats["lost"]:
                issues.append(f"{stats['lost']} lost")
            if stats["review_p95"]:
                issues.append(f"p95 ×{stats['p95_ratio']:.2f}")
            if stats["review_rss"]:
                issues.append(f"peak RSS ×{stats['rss_ratio']:.2f}")
            if issues:
                flags.append(f"| {label} | {family} | {stats['pairs']} | {', '.join(issues)} |")
    lines.extend(["",
                  "Gain measures the change in verified percentage points. At 600 units the percentile "
                  "interval resamples paired seed blocks 10,000 times. One block cannot estimate uncertainty. "
                  "An interval containing zero is inconclusive.", "",
                  "Speed ratios divide candidate verified goals per CPU hour by baseline throughput. "
                  "The all-attempt rate charges open attempts too. The matched rate uses only pairs that "
                  "both lanes verified. A speed-only improvement needs at least 1.10× throughput.", "",
                  "CPU totals include the in-worker check. Stage timings in study.json are components of "
                  "attempt time. The separate replay job has its own wall clock. RSS records a worker's "
                  "high-water mark and may include earlier attempts. A dash indicates missing or "
                  "inapplicable information.", "",
                  "## Families for review", "",
                  "Review any loss or increase above 5% in p95 wall time or peak RSS. "
                  "Single observations are noisy. These results confer no release approval.", ""])
    if flags:
        lines.extend(["| Lane change / budget | Family | Pairs | Review |", "|---|---|---:|---|", *flags])
    else:
        lines.append("No measured family crossed a review threshold.")
    return "\n".join(lines) + "\n"


def reference(base, split, mirrored_commit):
    """For offline review only, allow a public mirror of the exact measured tree."""
    if mirrored_commit is None:
        return manifest(revision(), split, groups(split))
    require(re.fullmatch(r"[a-f0-9]{40}", mirrored_commit), "expected a full source commit")
    tree = subprocess.check_output(["git", "rev-parse", "--verify", mirrored_commit + "^{tree}"],
                                   cwd=Path(__file__).parent, text=True).strip()
    measured = read(base / "manifest.json")["commit"]
    require(measured["tree"] == tree and re.fullmatch(r"[a-f0-9]{40}", measured["sha"]),
            "not the same measured tree")
    # Keep the original commit identity. Only the coordinator may have changed.
    # Require the same checker, worker, generators, engines and frozen inputs.
    plan = manifest(measured, split, groups(split))
    coordinator = subprocess.check_output(
        ["git", "show", mirrored_commit + ":companions/discovery/campaign_v3.py"],
        cwd=Path(__file__).parent)
    plan["source"]["campaign_v3.py"] = sha256(coordinator).hexdigest()
    plan.pop("id")
    plan.pop("groups")
    plan["id"] = digest(plan)
    plan["groups"] = {digest([plan["id"], key]): list(key) for key in groups(split)}
    return plan


def study(root, split, mirrored_commit=None):
    base = root / split
    require(base.is_dir() and not base.is_symlink(), "invalid study directory")
    plan = reference(base, split, mirrored_commit)
    require(wire(read(base / "manifest.json")) == wire(plan), "foreign plan, commit or sources")
    receipt = base / "verified.json"
    verified = read(receipt)
    with TemporaryDirectory(dir=base) as tmp:
        csv_path = Path(tmp) / "attempts.csv"
        with csv_path.open("w", encoding="utf-8", newline="") as stream:
            report = analyze(base, plan, verified, csv.writer(stream, lineterminator="\n"))
        summary = markdown(report)
        require(wire(read(receipt)) == wire(verified) and wire(read(base / "manifest.json")) == wire(plan)
                and reference(base, split, mirrored_commit) == plan, "replay or sources changed while reading")
        csv_path.replace(base / csv_path.name)
        atomic(base / "study.md", summary.encode("utf-8"))
        atomic(base / "study.json", (json.dumps(report, indent=2, allow_nan=False) + "\n").encode("utf-8"))
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("split", choices=LIMITS)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--mirrored-commit", help="offline review of measurements from an identical Git tree")
    args = cli.parse_args()
    summary = study(args.out, args.split, args.mirrored_commit)
    print(json.dumps(summary["overall"], sort_keys=True))
