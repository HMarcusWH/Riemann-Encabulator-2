"""Replay v2 and compare strategy policies on its original and reordered goals."""
import argparse
from hashlib import sha256
from itertools import cycle, islice, permutations
import json
from pathlib import Path
import tempfile

import discover
import replay
import replay_synthetic_study
import synthetic_width_benchmark as control
from strategy import check, engine
from strategy.common import Budget, MAX_WORK, digest, require, wire

ARCHIVE = Path(__file__).resolve().parents[2] / "qa/analysis/synthetic-width-v2.evidence.json"
CORPUS = "69882d7acd2c90f5bae031a5a1713760f6ec846ed5f93dd92b4c663ef49d77de"
# Keep the original v2 panel stable as new opt-in policies become available.
POLICIES = ("qualified", "quotient-auto", "quotient-ordered", "quotient-growth")
ROUTES = ("direct", "quotient", "auto")
CAP = 600


def archived_cases(path=ARCHIVE):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == CORPUS, "changed v2 input")
    require(replay_synthetic_study.replay(path) == 306, "incomplete v2 replay")
    return json.loads(data)["cases"]


def legacy(path, goal, expected, route, work=control.WORK, bits=control.BITS):
    report = control.discover(path, route, work, bits)
    if report["status"] == "open":
        reason = control.WORK_STOP if work < control.WORK else control.WIDTH_STOP
        control.stopped(report, reason)
    else:
        receipt = replay.verify_report(goal, report)
        require(receipt["kind"] == "forced" and
                report["evidence"]["certificate"]["value"] == expected, "wrong discovery result")
        used = "quotient" if "quotient" in receipt else "direct"
        require(route == "auto" or used == route, "wrong explicit discovery route")
    return report


def pilot_orders(path, goal, expected, case, order, original):
    reports = {r: legacy(path, goal, expected, r) for r in ROUTES}
    rows = []
    for route, report in reports.items():
        metrics = report["metrics"]
        work, bits = metrics["operations"], metrics["peak_bits"]
        w0, b0 = original.setdefault(route, (work, bits))
        indices = tuple(range(len(order)))
        if route != "auto" and order in (indices, indices[::-1]):
            frozen = next(r for r in case["routes"] if r["route"] == route)
            if order != indices:
                frozen = frozen["reversed_order"]
            require(frozen["evidence"] == report["evidence"] and frozen["operations"] == work
                    and frozen.get("peak_rational_bits", frozen.get("peak_bits")) == bits, "v2 drift")
        wc = legacy(path, goal, expected, route, work=w0)["status"]
        bc = legacy(path, goal, expected, route, bits=b0)["status"]
        require((wc == "open") == (work > w0) and (bc == "open") == (bits > b0),
                "discovery cap mismatch")
        rows.append(dict(case=case["case_id"], order=order, route=route, work=work, bits=bits,
                         work_stop=wc == "open", width_stop=bc == "open",
                         evidence=digest(report["evidence"]), goal=digest(goal)))
    require(rows[-1]["work"] == min(row["work"] for row in rows[:2]), "auto control drift")
    return rows


def prefixes(case, path):
    """Value oracle acts on a column from right to left, independently of discovery."""
    base = case["problem"]
    initial = case["witnesses"][0] if case["witnesses"] else [base["rhs"][0], -3, 5, 7]

    def dot(row, point):
        return sum(int(a) * int(b) for a, b in zip(row, point, strict=True))

    for length in range(1, 129):
        word = list(islice(cycle(base["word"]), length))
        goal = {**base, "word": word}
        point = initial
        for i in reversed(word):
            point = [dot(row, point) for row in goal["operators"][i]]
        expected = str(dot(goal["target"], point))
        control.write(path, goal)
        costs = {r: legacy(path, goal, expected, r)["metrics"]["operations"] for r in ROUTES}
        extra = costs["auto"] - min(costs["direct"], costs["quotient"])
        yield dict(case=case["case_id"], length=length, goal=digest(goal), extra=extra, **costs)


def strategy(goal, expected, policy, cap=control.WORK, bits=control.BITS, timings=None):
    before = digest(goal)
    report = engine.solve(goal, "auto", cap, bits, policy=policy)
    m, stages = report["metrics"], report["stages"]
    require(before == digest(goal), "strategy changed the input")
    require(sum(s["operations"] for s in stages if s["meter"] == "search") == m["work"] <= cap
            and sum(s["operations"] for s in stages if s["meter"] == "auxiliary") == m["auxiliary_work"]
            and sum(s.get("admission_work", 0) for s in stages) == m["verified_work"],
            "stage work mismatch")
    if timings is not None:
        timings.append(dict(goal=before, policy=policy, cap=cap,
                            cpu_ns=m["cpu_ns"], wall_ns=m["wall_ns"], stages=stages))
    row = dict(policy=policy, goal=before, status=report["status"], work=m["work"],
               bits=m["peak_bits"], fresh=m["fresh_admission_work"], verified=m["verified_work"],
               auxiliary=m["auxiliary_work"], evidence_bytes=m["evidence_bytes"],
               pivots=next((s["pivot_ids"] for s in stages if "pivot_ids" in s), []))
    if report["status"] == "open":
        require(not {"result", "evidence", "auxiliary"}.intersection(report)
                and any(stage["status"] == "open" for stage in stages), "unclean budget stop")
        return dict(row, stop_stage=m["stop_stage"])
    require(report["status"] == "verified", "unexpected strategy outcome")
    receipt = check.admit(goal, report["evidence"], Budget(MAX_WORK, bits))
    require(receipt["result"] == report["result"] == {"kind": "forced", "value": expected}
            and receipt["metrics"]["work"] == row["fresh"]
            and receipt["metrics"]["peak_bits"] == m["fresh_admission_peak_bits"]
            and row["evidence_bytes"] == len(wire(report["evidence"])), "primary replay mismatch")
    if "auxiliary" in report:
        aux = check.admit(discover.quotient_goal(goal), report["auxiliary"], Budget(MAX_WORK, bits))
        require(aux["result"]["kind"] == "quotient" and aux["metrics"]["work"] == row["auxiliary"],
                "quotient replay mismatch")
        row["quotient"] = digest(report["auxiliary"])
        row["quotient_bytes"] = len(wire(report["auxiliary"]))
    return dict(row, evidence=digest(report["evidence"]))


def gate(sentinel):
    require(len(sentinel) == len({row["case"] for row in sentinel}) == 24, "missing sentinel")
    accepted = {p: {row["case"] for row in sentinel if row[p]["status"] == "verified"}
                for p in POLICIES}
    control_set = accepted["qualified"]
    require(len(control_set) == 12, "qualified control changed")
    required = control_set | {row["case"] for row in sentinel if row["family"] == "dense_long"}
    require(len(required) == 18, "unexpected sentinel families")
    for policy in POLICIES[1:]:
        require(required <= accepted[policy], f"{policy} lost a completion or missed a dense long case")
    return {p: len(ids) for p, ids in accepted.items()}


def diagonal(timings):
    """Price complete proofs on either side of the historical scheduler threshold."""
    n = 24
    goal = dict(kind="linear_solve", dimension=n, rhs=list(map(str, range(1, n + 1))),
                matrix=[[str((i + 1) * int(i == j)) for j in range(n)] for i in range(n)])
    for mode, cap in [("auto", 1200), ("auto", 46305), ("auto", 46306),
                      ("direct", control.WORK), ("compose", control.WORK)]:
        report = engine.solve(goal, mode, cap, control.BITS)
        m = report["metrics"]
        receipt = check.admit(goal, report["evidence"], Budget(MAX_WORK, control.BITS))
        require(receipt["result"]["solution"] == ["1"] * n
                and receipt["metrics"]["work"] == m["fresh_admission_work"], "bad linear proof")
        if timings is not None:
            timings.append(dict(goal=digest(goal), mode=mode, cap=cap, cpu_ns=m["cpu_ns"],
                                wall_ns=m["wall_ns"], stages=report["stages"]))
        yield dict(mode=mode, cap=cap, rule=report["evidence"]["proof"]["rule"],
                   work=m["work"], fresh=m["fresh_admission_work"], verified=m["verified_work"],
                   evidence_bytes=m["evidence_bytes"])


def run(timings=None):
    cases = archived_cases()
    sentinel, orders, controls, sweep, spread = [], [], [], [], []
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "goal.json"
        for case in cases:
            base = case["problem"]
            expected = case["routes"][0]["evidence"]["certificate"]["value"]
            control.write(path, base)
            low = legacy(path, base, expected, "auto", CAP)
            row = dict(case=case["case_id"], family=case["family"], discovery=low["status"],
                       discovery_work=low["metrics"]["operations"])
            for p in POLICIES:
                row[p] = strategy(base, expected, p, CAP, timings=timings)
            sentinel.append(row)
            originals, legacy_originals = {}, {}
            families = {p: [] for p in POLICIES}
            for order in permutations(range(len(base["rows"]))):
                goal = {**base, **{k: [base[k][j] for j in order] for k in ("rows", "rhs")}}
                control.write(path, goal)
                controls.extend(pilot_orders(path, goal, expected, case, order, legacy_originals))
                for p in POLICIES:
                    entry = strategy(goal, expected, p, timings=timings)
                    require(entry["status"] == "verified", "ample order failed")
                    w0, b0 = originals.setdefault(p, (entry["work"], entry["bits"]))
                    wc = strategy(goal, expected, p, cap=w0)
                    bc = strategy(goal, expected, p, bits=b0)
                    families[p].append(entry)
                    orders.append(dict(entry, case=case["case_id"], order=order,
                                       original_work_cap=wc["status"], original_bit_cap=bc["status"]))
            for p, outcomes in families.items():
                work = [r["work"] for r in outcomes]
                bits = [r["bits"] for r in outcomes]
                spread.append(dict(case=case["case_id"], policy=p, worst_work=max(work),
                                   worst_bits=max(bits), work_range=max(work) - min(work),
                                   bit_range=max(bits) - min(bits)))
            if case["planted_coordinate_bits"] == 128:
                sweep.extend(prefixes(case, path))
    require(len(orders) == 252 * len(POLICIES) and len(controls) == 756 and len(sweep) == 512,
            "incomplete coverage")
    require(sum(row["discovery"] == "candidate" for row in sentinel) == 18
            and sum(row["extra"] == 0 for row in sweep) == 502
            and sum(row["extra"] for row in sweep) == 275, "legacy pilot drift")
    return dict(schema="strategy-sentinel/1", corpus=CORPUS, v2_replays=306, cap=CAP,
                verified=gate(sentinel), sentinel=sentinel, orders=orders, spread=spread,
                discovery_orders=controls, prefixes=sweep, diagonal=list(diagonal(timings)))


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True, help="new deterministic JSON file")
    cli.add_argument("--timings", type=Path, help="optional separate host samples")
    args = cli.parse_args(argv)
    if args.output.exists() or (args.timings and (args.timings.exists()
                                                or args.timings.resolve() == args.output.resolve())):
        cli.error("choose distinct new files")
    timings = [] if args.timings else None
    report = run(timings)
    with args.output.open("xb") as stream:
        stream.write(wire(report) + b"\n")
    if args.timings:
        with args.timings.open("xb") as stream:
            stream.write(wire(timings) + b"\n")
    print(json.dumps(report["verified"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
