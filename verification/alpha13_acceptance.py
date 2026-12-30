"""Record and reconcile the native and independent semantic controls for Alpha 13."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "qa/calculus"
PLAN = QA / "test-plan.csv"
PLAN_SHA = "2780ab2db54d31fb3e6710537903c35bd9afa791599e5271a703c120c94cb7fd"
# These are refusals for a missing premise. The remaining V refusals are outside the domain.
INSUFFICIENT = {"V15", "V39", "V41", "V43", "V62"}
INDETERMINATE = {"V03", "V04", "V20", "V22", "V49"}


def require(ok, label):
    if not ok:
        raise ValueError(str(label)[:300])


def raw(x):
    return json.dumps(x, separators=(",", ":"), ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def digest(x):
    return sha256(raw(x)).hexdigest()


def file_sha(path):
    return sha256(path.read_bytes()).hexdigest()


def unique(entries):
    data = dict(entries)
    require(len(entries) == len(data), "duplicate JSON key")
    return data


def plan():
    require(file_sha(PLAN) == PLAN_SHA, "test plan changed")
    with PLAN.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    result = {r["case_id"]: r for r in rows}
    keys = [f"{k}{i+1:02}" for k,n in (("V",62),("C",6),("B",12)) for i in range(n)]
    require(len(rows) == 480 and set(result) == {k+x for k in keys for x in "ABCDEF"}, "plan coverage")
    return result


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args], text=True).strip()


def identity(binary, revision="HEAD"):
    commit = git("rev-parse","--verify",revision+"^{commit}")
    return dict(commit=commit, tree=git("rev-parse",commit+"^{tree}"), plan=PLAN_SHA,
                solver=file_sha(Path(binary)),
                environment=dict(os=platform.system(),machine=platform.machine(),python=platform.python_version(),
                                 host=os.getenv("RUNNER_OS"),run=os.getenv("GITHUB_RUN_ID"),
                                 attempt=os.getenv("GITHUB_RUN_ATTEMPT")))


class Journal:
    def __init__(self, path, binary):
        self.items = plan()
        self.path = path
        if path:
            self.identity = identity(binary)
            require(not git("status","--porcelain","--untracked-files=no"), "commit tracked edits before measuring")
            path.touch(exist_ok=False)

    def append(self, row):
        if self.path:
            with self.path.open("ab") as stream:
                stream.write(raw(dict(row, **self.identity)) + b"\n")

    def start(self, key):
        self.key = key
        self.step = 0
        self.begin = time.perf_counter_ns()
        self.when = datetime.now(timezone.utc).isoformat()
        return self

    def __enter__(self):
        return self

    def __exit__(self, kind, value, trace):
        if kind is not None:
            self.append(dict(case_id=self.key+"ABCDEF"[min(5,self.step)], first_failure=kind.__name__,
                             started=self.when, elapsed_ns=time.perf_counter_ns()-self.begin))
        else:
            require(self.step == 6, ("missing control",self.key))

    def done(self, phase, actual, request, evidence, work, **details):
        require("ABCDEF"[self.step] == phase, ("phase order",phase))
        if self.path:
            case = self.key + phase
            row = self.items[case]
            count = len(raw(evidence)) if evidence is not None else 0
            self.append(dict(case_id=case, expectation=row["expected"], actual=actual, first_failure=None,
                             engine="composition" if row["stage"]=="7" else "solver",
                             profile="offline", transport="files", protocol="cli",
                             input_sha256=digest(request), objective_sha256=digest(request["objective"]),
                             proof_sha256=digest(evidence) if count else None,
                             proof_bytes=count, replay_work=work, details=details,
                             started=self.when, elapsed_ns=time.perf_counter_ns()-self.begin))
            require(actual == row["expected"], (case,actual,row["expected"]))
        self.step += 1
        self.begin = time.perf_counter_ns()
        self.when = datetime.now(timezone.utc).isoformat()


def reconcile(reports, expected, context):
    collected = {}
    for path in reports:
        for line in path.read_bytes().splitlines():
            row = json.loads(line, object_pairs_hook=unique)
            key = row["case_id"]
            require(key in expected and key not in collected, ("unexpected or duplicate", key))
            require(row["first_failure"] is None, ("failed",key))
            require(all(raw(row[k]) == raw(v) for k,v in context.items()), ("stale",key))
            entry = expected[key]
            require(row["actual"] == row["expectation"] == entry["expected"], ("outcome",key))
            require(row["engine"] == ("composition" if entry["stage"]=="7" else "solver")
                    and (row["profile"],row["transport"],row["protocol"]) == ("offline","files","cli"),key)
            refused = key.endswith("D") and row["actual"] != "unresolved_or_singular"
            if refused:
                require(row["replay_work"] == 0, ("refused work", key))
                if key.startswith("V"):
                    require(row["details"]["exit_code"] == 2, ("domain refusal", key))
                else:
                    missing = row["details"]["missing"]
                    require(type(missing) is list and missing and all(type(x) is str and x for x in missing),
                            ("missing premise", key))
            elif key.endswith("D"):
                require(row["details"]["assessment"] == "unresolved", ("overclaim", key))
            for name in ("input_sha256", "objective_sha256","proof_sha256"):
                if refused and name == "proof_sha256":
                    require(row[name] is None and row["proof_bytes"] == 0, key)
                else:
                    require(re.fullmatch("[0-9a-f]{64}",row[name] or ""), (key,name))
            for name in ("replay_work","proof_bytes","elapsed_ns"):
                require(type(row[name]) is int and row[name] >= int(name=="elapsed_ns" or not refused),key)
            require(datetime.fromisoformat(row["started"]).tzinfo is not None, key)
            collected[key] = row
    require(set(collected) == set(expected), ("missing", sorted(set(expected)-set(collected))[:10]))
    for key in sorted(k[:-1] for k in collected if k.endswith("A")):
        a,b,c,d,e,f = [collected[key+x] for x in "ABCDEF"]
        require(a["details"]["objective_met"] is True and b["details"]["objective_met"] is False, key)
        require(a["input_sha256"] != b["input_sha256"] and a["input_sha256"] != d["input_sha256"], key)
        require(re.fullmatch("[0-9a-f]{64}", a["details"]["conclusion_sha256"]), key)
        require(len({row["input_sha256"] for row in (a,b,d,e)}) == 4, ("reused input", key))
        require(all(a["objective_sha256"] == row["objective_sha256"] for row in (c,d,e)),
                ("changed control objective", key))
        require(a["proof_sha256"] != c["proof_sha256"] and a["input_sha256"] == c["input_sha256"], key)
        require(a["replay_work"] == c["replay_work"] and a["proof_bytes"] == e["proof_bytes"], key)
        require(c["details"]["rejected"] is True and d["details"]["objective_met"] is False, key)
        require(e["details"]["limit"] == a["replay_work"]-1 and e["details"]["equality_passed"] is True,key)
        require(e["replay_work"] == a["replay_work"] and f["details"]["producer_removed"] is True, key)
        require(all(a[k] == f[k] for k in ("input_sha256","objective_sha256","proof_sha256",
                                           "replay_work","proof_bytes")), key)
        if key.startswith("V"):
            require(b["objective_sha256"] != a["objective_sha256"] and b["proof_sha256"] == a["proof_sha256"],key)
            require(e["proof_sha256"] == a["proof_sha256"], key)
        else:
            # The composition's subject contains its target. The outer objective
            # stays fixed. Both target and budget changes require a new proof.
            require(b["objective_sha256"] == a["objective_sha256"], key)
            require(len({row["proof_sha256"] for row in (a,b,c,e)}) == 4, key)
    return dict(**context, cases=len(collected), counts=Counter(r["actual"] for r in collected.values()),
                rows_sha256=digest(collected))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--solver", type=Path, required=True)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    summary = reconcile(args.reports,plan(),identity(args.solver))
    if args.out:
        with args.out.open("xb") as file:
            file.write(raw(summary)+b"\n")
    print(raw(summary).decode())


if __name__ == "__main__":
    main()
