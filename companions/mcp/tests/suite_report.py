"""Time the installed MCP tests and preserve full, partial and skipped test identities."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parent
# One study test (including all its subtests) used about 396 of 835 seconds on the Alpha 12 Linux host.
STUDIES = {"test_studies.AllReplays.test_every_suite_in_isolated_workers"}
SHARDS = ("clients","studies")


def require(ok, label):
    if not ok:
        raise ValueError(str(label)[:480])


def flat(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from flat(test)
        else:
            yield test


def shard(name):
    return "studies" if name in STUDIES else "clients"


def signature(ids):
    return hashlib.sha256(("\n".join(sorted(ids))+"\n").encode()).hexdigest()


class Ledger(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.records = {}
        self.current = None

    def startTest(self, test):
        super().startTest(test)
        self.started = time.monotonic()
        self.current = test
        self.records[test.id()] = dict(status="incomplete", subtests=0, skipped=[], failures=[])

    def stopTest(self,test):
        record = self.records[test.id()]
        record["seconds"] = round(time.monotonic()-self.started,6)
        if record["failures"]:
            record["status"] = "failed"
        elif record["skipped"]:
            record["status"] = "partial" if record["subtests"] else "skipped"
        super().stopTest(test)
        self.current = None

    def addSkip(self,test,reason):
        if self.current is not None:
            self.records[self.current.id()]["skipped"].append(dict(id=test.id(),reason=reason))
        super().addSkip(test, reason)

    def addSubTest(self,test,subtest,err):
        self.records[test.id()]["subtests"] += 1
        if err is not None:
            self.records[test.id()]["failures"].append(subtest.id())
        super().addSubTest(test, subtest, err)

    def addSuccess(self,test):
        self.records[test.id()]["status"] = "complete"
        super().addSuccess(test)

    def addFailure(self,test,err):
        self.records[test.id()]["failures"].append(test.id())
        super().addFailure(test,err)

    def addError(self,test,err):
        if self.current is not None:
            self.records[self.current.id()]["failures"].append(test.id())
        super().addError(test,err)

    def addExpectedFailure(self,test,err):
        self.records[test.id()]["status"] = "expected_failure"
        super().addExpectedFailure(test,err)


def write(target, value):
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x", encoding="utf-8",newline="\n") as f:
        json.dump(value,f,sort_keys=True,indent=2)
        f.write("\n")


def merge(ids, parts):
    combined = {}
    seen = set()
    for part in parts:
        name = part["shard"]
        require(name in SHARDS and name not in seen and part["discovered"] == signature(ids), "wrong discovery")
        seen.add(name)
        expected = {key for key in ids if shard(key) == name}
        require(set(part["records"]) == expected and part["success"] is True, ("incomplete shard",name))
        require(not combined.keys() & part["records"].keys(), "overlap")
        combined.update(part["records"])
    require(seen == set(SHARDS) and set(combined) == set(ids), "missing test")
    return combined


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--shard",choices=SHARDS)
    selection.add_argument("--join",type=Path,nargs="+")
    parser.add_argument("--require-complete",action="store_true",help="Require every test and subtest on the full host")
    args = parser.parse_args()
    tests = list(flat(unittest.defaultTestLoader.discover(str(ROOT),pattern="test_*.py")))
    ids = {test.id() for test in tests}
    require(len(tests) == len(ids) >= 513 and STUDIES <= ids, "invalid discovery")
    report = dict(platform=sys.platform, machine=platform.machine(), python=platform.python_version(),
                  host=os.getenv("RUNNER_OS"), commit=os.getenv("GITHUB_SHA"), attempt=os.getenv("GITHUB_RUN_ATTEMPT"),
                  shard=args.shard or ("joined" if args.join else "all"), discovered=signature(ids), total=len(ids))
    if args.join:
        parts = [json.loads(p.read_bytes()) for p in args.join]
        require(all(p[k] == report[k] for p in parts for k in ("commit","attempt","platform","machine","python")),
                "foreign shard")
        records = merge(ids,parts)
        success = True
    else:
        selected = [test for test in tests if not args.shard or shard(test.id()) == args.shard]
        suite = unittest.TestSuite(selected)
        result = unittest.TextTestRunner(resultclass=Ledger,verbosity=2).run(suite)
        records, success = result.records, result.wasSuccessful()
        success &= set(records) == {test.id() for test in selected}
    counts = Counter(r["status"] for r in records.values())
    success &= set(counts) <= ({"complete"} if args.require_complete else {"complete","partial","skipped","expected_failure"})
    report.update(records=records, counts=counts, success=success, included=signature(records))
    write(args.out,report)
    for name,row in records.items():
        for item in row["skipped"]:
            print("SKIP",item["id"],item["reason"])
    print("Selected", len(records), "of", len(ids), "tests", dict(counts))
    raise SystemExit(0 if success else 1)


if __name__ == "__main__":
    main()
