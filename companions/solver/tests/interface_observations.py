"""Record offline outcomes after checking them against independently retained plan identities."""
import csv
from hashlib import sha256
import json
from pathlib import Path


def raw(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()+b"\n"


def digest(value):
    return sha256(raw(value)).hexdigest()


class Observations:
    def __init__(self, group, total):
        with (Path(__file__).resolve().parents[3]/"qa/calculus/interface-plan.csv").open(
                encoding="utf-8-sig", newline="") as src:
            self.plan = {(r["fixture"], r["operation"]): r for r in csv.DictReader(src) if r["group"] == group}
        if len(self.plan) != total:
            raise ValueError(f"{group} coverage drift")
        self.records = {}

    def record(self, fixture, operation, outcome, question, result, **evidence):
        row = self.plan[fixture, operation]
        ident = row["planned_id"]
        if ident in self.records or row["expectation"] != outcome:
            raise ValueError(f"{ident} unexpected outcome or duplicate observation")
        self.records[ident] = dict(row, passed=True, outcome=outcome, request_sha256=digest(question),
                                   result_sha256=digest(result), **evidence)

    def finish(self, path):
        if len(self.records) != len(self.plan):
            raise ValueError("unobserved plan rows")
        if path:
            with Path(path).open("xb") as out:
                for ident in sorted(self.records):
                    out.write(raw(self.records[ident]))
