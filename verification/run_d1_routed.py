"""Verification-only D1 shape dispatch. The pinned four-lane driver stays independent.

Run once without --measure. Review the outcomes and pass both printed digests
with --measure and --json on the same sources. The rule is exploratory: four
fixtures have multiple right-hand sides, but only one has order below ten.
"""

import argparse
import json
import os
from pathlib import Path
import tempfile

from generate_scope import parse
from run_d1 import ROOT, command, require
import run_d1_timing as timing

ROUTE = ROOT / "verification/d1/routed.rs"
LANES = ("routed", "packed", "dixon")


def identity(raw, protocol):
    pin = timing.identity(raw, protocol)
    for path in (ROUTE, Path(__file__).resolve()):
        pin["source_sha256"][path.relative_to(ROOT).as_posix()] = timing.sha256(path.read_bytes())
    manifest = json.dumps(pin["source_sha256"], sort_keys=True, separators=(",", ":")).encode()
    pin["implementation_sha256"] = timing.sha256(manifest + b"\n")
    return pin


def build(work, protocol):
    # Stage a single hook after the pinned fixture checks. Neither the original
    # source nor the manifest used by the four-lane runner changes.
    for name in (*timing.SOURCE_PATHS, ROUTE.relative_to(ROOT).as_posix()):
        if not name.endswith(".rs"):
            continue
        target = work / name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = (ROOT / name).read_bytes()
        if name == "verification/d1/timing.rs":
            marker = b"        for round in 0..warmups + trials {"
            require(data.count(marker) == 1, "D1 trial loop changed")
            hook = (b"        if cfg!(d1_routed) {\n"
                    b"            routed::group(&fixture, count, warmups, trials, measured)?;\n"
                    b"            continue;\n        }\n")
            data = data.replace(marker, hook + marker) + b'\n#[path = "routed.rs"] mod routed;\n'
        target.write_bytes(data)
    binary = work / "routed"
    rustc = ("rustc", "+" + protocol["rust"])
    compiler = command(*rustc, "-vV", capture_output=True, text=True).splitlines()
    require(f"host: {protocol['target']}" in compiler and f"release: {protocol['rust']}" in compiler,
            "unexpected compiler or target")
    command(*rustc, "--edition=2021", "-Dwarnings", "--cfg", "d1_routed", "-C",
            f"opt-level={protocol['opt_level']}", "--target", protocol["target"],
            work / "verification/d1/main.rs", "-o", binary)
    return binary, compiler


def decode(raw, selected, protocol, measured):
    rows = iter(line.split("\t") for line in raw.decode().splitlines())
    tag, schema, integer, descriptor = next(rows)
    require((tag, schema) == ("timing", "1") and min(int(integer), int(descriptor)) > 0,
            "unexpected timing header")
    trials = protocol["measured_trials"] if measured else 1
    warmups = protocol["warmup_trials"] if measured else 0
    cases = {}
    for name, info in selected.items():
        tag, case, m, n, k, elapsed = next(rows)
        require(tag == "fixture" and case == name and list(map(int, (m, n, k))) == info["shape"],
                "unexpected routed fixture")
        priority = "packed" if int(n) < 10 and int(k) > 1 else "dixon"
        repeats = info["iterations"] if measured else 1
        lanes = {lane: {"samples": []} for lane in LANES}
        controls = []
        if not measured:
            for words, lifts in ((0, 32), (6, 1), (0, 1)):
                tag, case, w, limit, solver = next(rows)
                require((tag, case, int(w), int(limit)) == ("capacity", name, words, lifts),
                        "invalid dispatch control")
                controls.append(solver)
            expected = {
                "rational-metric-pencil-two-rhs": ["dixon", "packed", "dixon"],
                "hilbert-13-solve": ["dixon", "packed", "fixed"],
                "hilbert-32-solve": ["dixon", "packed", "fixed"],
            }
            require(controls == expected.get(name, ["dixon"] * 3), "capacity routing changed")
        for i in range(trials):
            start = (warmups + i) % len(LANES)
            for lane in LANES[start:] + LANES[:start]:
                tag, case, trial, method, used, count, cost, replay = next(rows)
                require((tag, case, int(trial), method, int(count)) == ("route", name, i, lane, repeats),
                        "invalid routed timing order")
                require(used == (priority if lane == "routed" else lane), "unexpected solver on pinned input")
                lanes[lane]["samples"].append({"iterations": repeats,
                    "checked_solve_ns": timing.duration(cost, measured),
                    "common_recheck_ns": timing.duration(replay, measured)})
        if measured:
            for row in lanes.values():
                row["latency_summary"] = timing.summarize(row["samples"], repeats)
        cases[name] = {**info, "selected": priority, "parse_ns": timing.duration(elapsed, measured),
                       "lanes": lanes, "capacity_controls": controls}
    require(next(rows, None) is None, "unexpected trailing report")
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--protocol-sha256")
    parser.add_argument("--implementation-sha256")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    raw = timing.PROTOCOL.read_bytes()
    protocol = parse(raw, str(timing.PROTOCOL))
    pin = identity(raw, protocol)
    if args.measure and (not args.json or args.protocol_sha256 != pin["protocol_sha256"]
                         or args.implementation_sha256 != pin["implementation_sha256"]):
        parser.error("--measure requires both dry-run digests and --json")
    stream, selected, _ = timing.inputs(protocol)
    cpu = None
    if args.measure:
        cpu = min(os.sched_getaffinity(0))
        os.sched_setaffinity(0, {cpu})
        require(os.sched_getaffinity(0) == {cpu}, "D1 worker affinity did not apply")
    with tempfile.TemporaryDirectory() as folder:
        binary, compiler = build(Path(folder), protocol)
        dry = decode(command(binary, "--timing-dry-run", input=stream, capture_output=True),
                     selected, protocol, False)
        controls = [*timing.dry_controls(binary, stream), "wrong_solution_coordinate"]
        cases = dry
        if args.measure:
            flags = ("--timing", str(protocol["warmup_trials"]), str(protocol["measured_trials"]))
            cases = decode(command(binary, *flags, input=stream, capture_output=True),
                           selected, protocol, True)
            for key, case in cases.items():
                case["capacity_controls"] = dry[key]["capacity_controls"]
    require(pin == identity(timing.PROTOCOL.read_bytes(), protocol), "routed timing sources changed")
    result = {"experiment": "D1 shape dispatch", "measured": args.measure, **pin,
              "rule": "packed first when order < 10 and RHS columns > 1, otherwise Dixon first",
              "capacity_controls": ["zero packed words", "one lift", "both limits"],
              "lanes": LANES, "order": "rotate first lane by one every round",
              "warmups": protocol["warmup_trials"] if args.measure else 0,
              "trials": protocol["measured_trials"] if args.measure else 1, "compiler": compiler,
              "host": timing.host_identity(cpu), "dry_controls": controls, "cases": cases}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        with args.json.open("x", encoding="utf-8") as file:
            json.dump(result, file, indent=2, sort_keys=True)
            file.write("\n")
    print("Protocol SHA-256", pin["protocol_sha256"])
    print("Implementation SHA-256", pin["implementation_sha256"])


if __name__ == "__main__":
    main()
