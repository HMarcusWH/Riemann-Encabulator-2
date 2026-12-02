"""Dry-check or measure matched exact H13 residuals on the pinned Rust host."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
D1 = ROOT / "verification/d1"
ORACLE = ROOT / "verification/d1_preview.py"
PROTOCOL = ROOT / "verification/d1_scalar_timing_protocol.json"
DRIVER = D1 / "scalar_timing_main.rs"
RATIONAL = ROOT / "src/arithmetic/rational128.rs"
ADAPTERS = {"scalar.rs": "limb_trials", "small.rs": "native_trials"}
SOURCE_FILES = (PROTOCOL, DRIVER, D1 / "integer.rs", *(D1 / path for path in ADAPTERS), RATIONAL, ORACLE,
                Path(__file__))
HEADER = b"id\tshift_denominator\titerations\texpected_squared_residual\tretained_bits"
LANES = ("checked-i128", "fixed-limbs")
COMMIT = "4eb161250e340c8f48f66e2b929ef4a5bed7c181"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def identity():
    sources = {str(path.relative_to(ROOT)): sha256(path.read_bytes()) for path in SOURCE_FILES}
    encoded = json.dumps(sources, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
    return {"source_sha256": sources, "implementation_sha256": sha256(encoded),
            "protocol_sha256": sources[str(PROTOCOL.relative_to(ROOT))]}


def fixture_stream(protocol):
    normal = subprocess.check_output([sys.executable, "-B", str(ORACLE)])
    optimized = subprocess.check_output([sys.executable, "-B", "-O", str(ORACLE)])
    require(normal == optimized, "optimized reference output changed")
    oracle = json.loads(normal)["hilbert_13_residuals"]
    require(len(oracle) == len(protocol["workloads"]) == 3, "expected three exact workloads")
    require(tuple(protocol["lanes"]) == LANES and protocol["schema"] == 1, "invalid protocol schema")
    for key in ("warmup_trials", "measured_trials"):
        require(type(protocol[key]) is int and 0 < protocol[key] <= 32 and protocol[key] % 2 == 0,
                f"invalid rotation plan: {key}")
    cases = []
    for fixture, work in zip(oracle, protocol["workloads"], strict=True):
        shift = str(work["shift_denominator"])
        expected_shift = "1" if shift == "1" else f"1/{shift}"
        require(fixture["shift"] == expected_shift and fixture["order"] == protocol["order"]
                and fixture["factor_columns"] == protocol["factor_columns"]
                and fixture["criterion"] == "Inconclusive", f"incorrect exact fixture: {work['id']}")
        cases.append({**work, "expected_squared_residual": fixture["residual_squared"],
                      "retained_bits": fixture["largest_reduced_component_bits"]})
    lines = [HEADER]
    for work in cases:
        keys = ("id", "shift_denominator", "iterations_per_trial", "expected_squared_residual", "retained_bits")
        lines.append("\t".join(str(work[key]) for key in keys).encode("ascii"))
    stream = b"\n".join(lines) + b"\n"
    require(sha256(stream) == protocol["fixture_sha256"], "pinned exact scalar fixtures changed")
    return stream, cases


def compile_driver(temp, protocol):
    rustc = ("rustc", f"+{protocol['rust']}")
    compiler = subprocess.check_output([*rustc, "-vV"], text=True).splitlines()
    require(f"host: {protocol['target']}" in compiler and f"commit-hash: {COMMIT}" in compiler
            and f"release: {protocol['rust']}" in compiler and protocol["opt_level"] == 3,
            "unexpected scalar timing compiler, target, or profile")
    driver_dir = temp / "verification" / "d1"
    rational_dir = temp / "src" / "arithmetic"
    driver_dir.mkdir(parents=True)
    rational_dir.mkdir(parents=True)
    (rational_dir / RATIONAL.name).write_bytes(RATIONAL.read_bytes())
    for source in (DRIVER, D1 / "integer.rs"):
        (driver_dir / source.name).write_bytes(source.read_bytes())
    for path, adapter in ADAPTERS.items():
        # Append one macro invocation inside each untouched backend's scope.
        (driver_dir / path).write_bytes((D1 / path).read_bytes() + f"\n{adapter}!();\n".encode("ascii"))
    binary = temp / "scalar-timing"
    subprocess.run([*rustc, "--edition=2021", "--target", protocol["target"], "-C", "opt-level=3",
                    "-D", "warnings", str(driver_dir / DRIVER.name), "-o", str(binary)], check=True)
    return binary, compiler


def parse_result(raw, cases, protocol, measured):
    rows = iter(line.split("\t") for line in raw.decode("utf-8").splitlines())
    require(next(rows) == ["scalar-timing", "1", str(protocol["limb_bits"]), str(protocol["limb_capacity_bits"])],
            "unexpected scalar binary header")
    trials = protocol["measured_trials"] if measured else 1
    start = protocol["warmup_trials"] if measured else 0
    results = {}
    for work in cases:
        name = work["id"]
        iterations = work["iterations_per_trial"] if measured else 1
        result = {"fixture": work, "lanes": {lane: {"samples": []} for lane in LANES}}
        for trial in range(trials):
            first = (start + trial) % len(LANES)
            for lane in LANES[first:] + LANES[:first]:
                tag, observed, backend, round_index, count, elapsed, retained, scratch, size = next(rows)
                require((tag, observed, backend, int(round_index), int(count)) == ("trial", name, lane, trial, iterations),
                        f"scalar timing row mismatch: {name} {lane}")
                retained, scratch, size = int(retained), int(scratch), int(size)
                capacity = protocol["i128_bits"] if lane == "checked-i128" else protocol["limb_capacity_bits"]
                require(retained == work["retained_bits"] and retained <= scratch <= capacity and size > 0,
                        "invalid observed scalar widths")
                duration = int(elapsed) if measured else None
                require(duration > 0 if measured else elapsed == "-", "unexpected residual timing value")
                lane_result = result["lanes"][lane]
                instrumentation = {"retained_bits": retained, "scratch_bits": scratch, "rational_slot_bytes": size}
                require(lane_result.setdefault("instrumentation", instrumentation) == instrumentation,
                        "scalar instrumentation changed across trials")
                lane_result["samples"].append({"iterations": iterations, "residual_ns": duration})
        if measured:
            for details in result["lanes"].values():
                samples = [sample["residual_ns"] / iterations for sample in details["samples"]]
                details["residual_ns_per_iteration"] = {"min": min(samples), "median": median(samples), "max": max(samples)}
        results[name] = result
    require(next(rows, None) is None, "unexpected extra scalar timing rows")
    return results


def check_controls(binary, stream):
    header, first, second, third = stream.splitlines()
    bad = first.split(b"\t")
    bad[3] = b"1"
    for rows, message in (
        ((header, b"\t".join(bad), second, third), b"did not match the pinned exact residual"),
        ((header, first, first, third), b"duplicate or empty scalar fixture ID"),
    ):
        result = subprocess.run([binary, "--dry"], input=b"\n".join(rows) + b"\n", capture_output=True, check=False)
        require(result.returncode == 1 and message in result.stderr, "scalar timing negative control was accepted")
    return ["wrong_exact_residual", "duplicate_fixture"]


def pinned_worker(protocol):
    require(sys.platform == "linux" and platform.machine() == "x86_64", "unexpected scalar timing host")
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    require(os.sched_getaffinity(0) == {cpu}, "scalar benchmark CPU affinity did not apply")
    for stanza in Path("/proc/cpuinfo").read_text(encoding="utf-8").split("\n\n"):
        fields = {key.strip(): value.strip() for line in stanza.splitlines()
                  for key, separator, value in [line.partition(":")] if separator}
        if fields.get("processor") == str(cpu):
            model = fields.get("model name")
            require(model == protocol["cpu_model"], "scalar timing host CPU model differs")
            return {"platform": platform.platform(), "cpu": cpu, "cpu_model": model}
    raise ValueError("could not identify scalar benchmark worker CPU")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true")
    parser.add_argument("--protocol-sha256")
    parser.add_argument("--implementation-sha256")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    pin = identity()
    if args.measure and (args.json is None or args.protocol_sha256 != pin["protocol_sha256"]
                         or args.implementation_sha256 != pin["implementation_sha256"]):
        parser.error("--measure requires the exact two dry-run digests and --json")
    protocol = json.loads(PROTOCOL.read_bytes())
    stream, cases = fixture_stream(protocol)
    host = pinned_worker(protocol) if args.measure else None
    with tempfile.TemporaryDirectory(prefix="encabulator-h13-timing-") as directory:
        binary, compiler = compile_driver(Path(directory), protocol)
        flags = (("--measure", str(protocol["warmup_trials"]), str(protocol["measured_trials"]))
                 if args.measure else ("--dry",))
        raw = subprocess.check_output([binary, *flags], input=stream)
        results = parse_result(raw, cases, protocol, args.measure)
        controls = check_controls(binary, stream)
    require(pin == identity(), "scalar timing source or protocol changed during replay")
    report = {"measured": args.measure, **pin, "protocol": protocol, "compiler": compiler, "host": host,
              "untimed_controls": controls, "cases": results}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    kind = "measurements" if args.measure else "dry checks"
    print(f"D1 matched scalar {kind} passed on {len(results)} workloads across {len(LANES)} lanes")
    print(f"Protocol SHA-256 {pin['protocol_sha256']}")
    print(f"Implementation SHA-256 {pin['implementation_sha256']}")


if __name__ == "__main__":
    main()
