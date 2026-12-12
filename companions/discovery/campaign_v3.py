"""Resumable, fail-closed synthetic experiment. See CAMPAIGN.md for the protocol."""
from argparse import ArgumentParser
from collections import Counter, deque
import json
import multiprocessing as mp
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time

from campaign_archive import ATTEMPTS, COMMITMENTS, HERE, atomic, manifest, read, sources
from campaign_cases import digest, generate, groups, require, wire
from campaign_worker import execute

JOB_BYTES = 2 << 30
DEADLINE = 30
LIMITS = dict(sentinel=600, development=7200, heldout=28800)


def revision():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=HERE).decode().strip()
    return dict(sha=git("rev-parse", "HEAD"), tree=git("rev-parse", "HEAD^{tree}"))


def origin():
    return dict(run=os.getenv("GITHUB_RUN_ID", "local"), attempt=os.getenv("GITHUB_RUN_ATTEMPT", "1"),
                host=platform.platform(), python=platform.python_version(), start_ns=time.time_ns())


def record(path, value):
    atomic(path, wire(value) + b"\n")


def progress(done, planned, started, retries, elapsed):
    open_by_cause = Counter(r for v in done.values() for r in v["reasons"])
    count = len(done) * len(ATTEMPTS)
    verified = count - sum(open_by_cause.values())
    cpu = sum(v["cpu_ns"] for v in done.values())
    return dict(planned=planned, started=started, checked=count, remaining=planned - count,
                verified=verified, open=dict(open_by_cause), retries=retries, failed=0,
                recovered=sum(v["action"] == "recovered" for v in done.values()),
                bytes=sum(v["bytes"] for v in done.values()), elapsed_s=round(elapsed, 3),
                peak_rss=max((v["peak"] for v in done.values()), default=0),
                projected_remaining_s=round(elapsed * (planned - count) / count, 2) if count else None,
                verified_per_cpu_hour=round(verified * 3.6e12 / cpu) if cpu else None)


def inventory(folder, jobs, mode):
    expected = {name + ".json.gz" for name in jobs}
    existing = set()
    for path in folder.iterdir():
        if mode == "run" and re.fullmatch(r"tmp[a-z0-9_]{8}", path.name) and path.is_file():
            # A killed writer can leave a sibling NamedTemporaryFile. Never
            # read it or count it as evidence, even if the body looks complete.
            quarantine = folder.parent / "quarantine"
            require(not quarantine.is_symlink(), "linked quarantine")
            quarantine.mkdir(exist_ok=True)
            os.replace(path, quarantine / (path.name + "." + str(time.time_ns())))
            continue
        require(path.name in expected and not path.is_symlink() and path.is_file(), "unexpected checkpoint")
        existing.add(path.name)
    if mode == "replay":
        require(existing == expected, "incomplete checkpoint inventory")
    return existing


def run(root, split, mode, workers=1, seconds=3000, stop_after=None, quiet=False):
    """Process a bounded shard. stop_after counts whole groups for recovery drills."""
    require(mode in ("run", "replay") and workers in (1, 2) and 0 < seconds <= 3600, "job limits")
    require(stop_after is None or stop_after > 0, "invalid group limit")
    start = time.monotonic()
    keys = groups(split)
    plan = manifest(revision(), split, keys)
    base = root / split
    folder = base / "groups"
    if split == "heldout":
        lock = read(root / "development" / "verified.json")
        dev = manifest(plan["commit"], "development", groups("development"))
        require(lock["id"] == dev["id"] and lock["goals"] == COMMITMENTS["development"]
                and lock["mode"] == "replay" and lock["complete"] is True
                and lock["checked"] == len(dev["groups"]) * len(ATTEMPTS)
                and lock["failed"] == lock["lost"] == lock["remaining"] == 0
                and lock["development_gate"] is True, "development gate closed")
        inventory(root / "development" / "groups", dev["groups"], "replay")
    require(not base.is_symlink() and not folder.is_symlink(), "linked output")
    spec = base / "manifest.json"
    if spec.exists() or mode == "replay":
        require(wire(read(spec)) == wire(plan), "foreign plan, commit or sources")
    else:
        require(not folder.exists(), "orphan receipts")
        record(spec, plan)
    folder.mkdir(parents=True, exist_ok=True)
    jobs = plan["groups"]
    require(not (base / "quarantine").is_symlink() and not (base / "jobs").is_symlink(),
            "linked job directory")
    existing = inventory(folder, jobs, mode)
    queue = deque(sorted(jobs, key=lambda group: group + ".json.gz" in existing)[:stop_after])
    planned = len(keys) * len(ATTEMPTS)
    stamp = origin()
    history = base / "jobs"
    prior = sum(read(p)["elapsed_s"] for p in history.glob("*.json"))
    seconds = min(seconds, LIMITS[split] - prior)
    require(seconds > 0, "stage time exhausted")
    done, busy, retried = {}, {}, set()
    started = 0
    last = start
    size = sum(p.stat().st_size for p in folder.iterdir())
    progress_path = base / "progress.json"
    verified = base / "verified.json"
    verified.unlink(missing_ok=True)
    construction = base / "constructed.json"
    frozen = read(construction) if construction.exists() else None
    if mode == "replay":
        require(frozen and frozen["complete"] and frozen["id"] == plan["id"],
                "missing completed construction")

    def update():
        stats = progress(done, planned, started, len(retried), time.monotonic() - start)
        stats.update(id=plan["id"], mode=mode, origin=stamp, workers=workers, complete=False)
        record(progress_path, stats)
        if not quiet:
            print(json.dumps(stats, sort_keys=True), flush=True)
        return stats

    def failure(group, error):
        stats = update()
        stats.update(failed=1, key=jobs[group], error=str(error), group=group,
                     problem=generate(jobs[group])[0], command=f"campaign_v3.py {mode} {split}")
        record(base / "failure.json", stats)
        record(history / f"{stamp['start_ns']}.json", stats)

    update()
    ctx = mp.get_context("spawn")
    pool = ctx.Pool(workers)
    try:
        while queue or busy:
            now = time.monotonic()
            if now - last >= 300:
                update()
                last = now
            while (queue and len(busy) < workers and now - start < 0.9 * seconds
                   and (mode == "replay" or size < 0.9 * JOB_BYTES)):
                group = queue.popleft()
                job = pool.apply_async(execute, (folder, group, jobs[group], mode, stamp))
                busy[group] = (job, now)
                started += len(ATTEMPTS)
            if not busy:
                break
            for group, (job, began) in list(busy.items()):
                if not job.ready() and now - began < DEADLINE:
                    continue
                try:
                    value = job.get(timeout=0)
                    require(group not in done, "duplicate completion")
                    done[group] = value
                    if value["action"] != "replayed":
                        size += value["bytes"]
                    require(size <= JOB_BYTES, "job storage limit")
                    del busy[group]
                except (OSError, mp.TimeoutError) as error:
                    if group in retried:
                        failure(group, error)
                        raise
                    retried.add(group)
                    if isinstance(error, mp.TimeoutError):
                        pool.terminate()
                        pool.join()
                        queue.extendleft(busy)
                        busy.clear()
                        pool = ctx.Pool(workers)
                        break
                    del busy[group]
                    queue.appendleft(group)
                except Exception as error:
                    failure(group, error)
                    raise
            if busy:
                next(iter(busy.values()))[0].wait(timeout=0.004)
    except BaseException:
        pool.terminate()
        raise
    else:
        pool.close()
    finally:
        pool.join()
    require(sources() == plan["source"] and revision() == plan["commit"], "source drift")
    stats = update()
    if len(done) == len(jobs):
        require(set(done) == set(jobs), "incomplete inventory")
        goals = digest([done[group]["commitment"] for group in jobs])
        if split in COMMITMENTS:
            require(COMMITMENTS[split] == goals, "generator drift")
        totals = {f"{lane}/{cap}": sum(v["completed"][i] for v in done.values())
                  for i, (cap, lane) in enumerate(ATTEMPTS)}
        losses = sum(v["completed"][3] and not v["completed"][4] for v in done.values())
        stats.update(complete=True, goals=goals, totals=totals, lost=losses,
                     development_gate=(not losses and totals["quotient-auto/600"] >= totals["qualified/600"]),
                     receipts=digest({k: v["sha256"] for k, v in done.items()}))
        inventory(folder, jobs, "replay")
        if frozen is not None and frozen["receipts"] != stats["receipts"]:
            record(base / "conflict.json", dict(previous=frozen["receipts"], observed=stats["receipts"]))
            raise ValueError("conflicting receipt set, inspect the archive")
        record(verified if mode == "replay" else construction, stats)
    record(history / f"{stamp['start_ns']}.json", stats)
    record(progress_path, stats)
    if not quiet:
        print(json.dumps(stats, sort_keys=True), flush=True)
    return stats


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("run", "replay"))
    cli.add_argument("split", choices=LIMITS)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--workers", type=int, choices=(1, 2), default=1)
    cli.add_argument("--seconds", type=int, default=3000)
    cli.add_argument("--stop-after", type=int, help="interrupt after this many complete groups")
    args = cli.parse_args()
    result = run(args.out, args.split, args.mode, args.workers, args.seconds, args.stop_after)
    return 0 if result["complete"] else 3


if __name__ == "__main__":
    sys.exit(main())
