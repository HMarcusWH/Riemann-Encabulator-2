"""Rehearse or measure the pinned D1 matched exact solve trials."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from generate_scope import parse
from run_d1 import DRIVER, PROTOCOL as CAPACITY, ROOT, command, fixture_stream, require


PROTOCOL = ROOT / "verification/d1_timing_protocol.json"
LANES = ("fixed", "strided", "packed", "dixon")
WORKSPACE_FIELDS = ("reserved_cell_bytes", "peak_cell_payload_bytes", "shifted_slab_words")
SOURCE_PATHS = (
    "verification/d1/bareiss.rs", "verification/d1/determinant.rs", "verification/d1/dixon.rs", "verification/d1/integer.rs",
    "verification/d1/main.rs", "verification/d1/scalar.rs", "verification/d1/small.rs", "verification/d1/storage.rs",
    "verification/d1/timing.rs", "verification/d1_fixtures.py", "verification/d1_preview.py",
    "verification/generate_scope.py", "verification/run_d1.py", "verification/run_d1_timing.py",
    "verification/p16b2/rational128.rs",
)


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def identity(protocol_raw, protocol):
    git = ("git", "--no-replace-objects")
    command(*git, "merge-base", "--is-ancestor", protocol["capacity_commit"], "HEAD")
    source = {path: sha256((ROOT / path).read_bytes()) for path in SOURCE_PATHS}
    manifest = json.dumps(source, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
    revision = command(*git, "rev-parse", "HEAD", "HEAD^{tree}", capture_output=True, text=True).splitlines()
    return {"commit": revision[0], "tree": revision[1], "source_sha256": source,
            "implementation_sha256": sha256(manifest), "protocol_sha256": sha256(protocol_raw)}


def inputs(protocol):
    require(type(protocol["schema"]) is int and protocol["schema"] == 1, "timing protocol schema mismatch")
    require(tuple(protocol["lanes"]) == LANES, "timing lane order mismatch")
    for key in ("warmup_trials", "measured_trials"):
        value = protocol[key]
        require(type(value) is int and 0 < value <= 32 and value % len(LANES) == 0, f"invalid {key}")
    require(protocol["opt_level"] == 3 and protocol["worker_cpu"] == "single lowest allowed logical CPU",
            "unsupported timing build or CPU policy")
    capacity_raw = CAPACITY.read_bytes()
    require(sha256(capacity_raw) == protocol["capacity_protocol_sha256"], "D1 capacity protocol changed")
    capacity = parse(capacity_raw, str(CAPACITY))
    require(protocol["rust"] == capacity["rust"], "timing Rust version differs from the capacity replay")
    raw, rows = fixture_stream(capacity, "systems", ())
    header, *lines = raw.splitlines(keepends=True)
    by_id = {row["id"]: (row, line) for row, line in zip(rows, lines, strict=True)}
    require(len(by_id) == len(rows), "duplicate fixture in D1 systems")
    selected = {}
    chosen_lines = [b"iterations\t" + header]
    for workload in protocol["workloads"]:
        require(set(workload) == {"id", "iterations_per_trial"}, "timing workload fields differ")
        name, iterations = workload["id"], workload["iterations_per_trial"]
        require(name in by_id and name not in selected, f"invalid or duplicate timing workload {name}")
        require(type(iterations) is int and 1 <= iterations <= 512, "invalid timing workload iterations")
        row, line = by_id[name]
        m, n, k, rank, arank = (int(row[key]) for key in ("rows", "cols", "rhs_cols", "rank", "augmented_rank"))
        require(m == n == rank == arank and n > 0 and k > 0 and row["solution"] != "-",
                f"timing workload requires a full-rank solution: {name}")
        selected[name] = {"shape": [m, n, k], "iterations": iterations,
                          "fixture_sha256": sha256(line), "solution_sha256": sha256(row["solution"].encode("utf-8"))}
        chosen_lines.append(str(iterations).encode("ascii") + b"\t" + line)
    require(len(selected) > 0, "missing timing workloads")
    stream = b"".join(chosen_lines)
    require(sha256(stream) == protocol["selected_stream_sha256"], "timing fixture or iteration identity changed")
    return stream, selected, capacity


def duration(field, measured):
    if not measured:
        require(field == "-", "dry run unexpectedly reported a timing")
        return None
    result = int(field)
    require(result > 0, "timed trial returned a nonpositive duration")
    return result


def nearest_rank(values, percentile):
    return sorted(values)[(len(values) * percentile + 99) // 100 - 1]


def summarize(samples, iterations):
    result = {}
    for key in ("checked_solve_ns", "common_recheck_ns"):
        values = [(sample[key] + iterations - 1) // iterations for sample in samples]
        result[key + "_per_iteration"] = {
            "min": min(values), "p50": nearest_rank(values, 50),
            "p90": nearest_rank(values, 90), "max": max(values),
        }
    return result


def read_results(raw, selected, capacity, protocol, measured):
    rows = iter(line.split("\t") for line in raw.decode("utf-8").splitlines())
    tag, schema, integer_bytes, descriptor_bytes = next(rows)
    require(tag == "timing" and schema == str(protocol["schema"]), "unexpected timing report header")
    integer_bytes, descriptor_bytes = int(integer_bytes), int(descriptor_bytes)
    require(integer_bytes > 0 and descriptor_bytes > 0, "invalid timing report type extents")
    storage = capacity["storage"]
    per_cell = {"fixed": integer_bytes,
                "strided": descriptor_bytes + 8 * storage["strided_words_per_cell"],
                "packed": descriptor_bytes + 8 * storage["packed_words_per_cell_budget"]}
    trials = protocol["measured_trials"] if measured else 1
    cases = {}
    for name, info in selected.items():
        tag, fixture, m, n, k, parse_ns = next(rows)
        require(tag == "fixture" and fixture == name and list(map(int, (m, n, k))) == info["shape"],
                f"unexpected timing fixture header: {name}")
        m, n, k = info["shape"]
        iterations = info["iterations"] if measured else 1
        lane_data = {lane: {"samples": []} for lane in LANES}
        for trial in range(trials):
            start = (protocol["warmup_trials"] + trial) % len(LANES) if measured else 0
            for lane in LANES[start:] + LANES[:start]:
                tag, fixture, method, index, repeats, solve, recheck, *mem = next(rows)
                require((tag, fixture, method, int(index), int(repeats)) == ("trial", name, lane, trial, iterations),
                        f"timing join mismatch: {name} {lane} {trial}")
                memory = None
                if lane == "dixon":
                    require(mem == ["-"] * len(WORKSPACE_FIELDS), "Dixon memory was not instrumented")
                else:
                    memory = dict(zip(WORKSPACE_FIELDS, map(int, mem), strict=True))
                    require(memory["reserved_cell_bytes"] == m * (n + k) * per_cell[lane],
                            f"unexpected workspace extent: {name} {lane}")
                    require(0 <= memory["peak_cell_payload_bytes"] <= memory["reserved_cell_bytes"]
                            and memory["shifted_slab_words"] >= 0, f"invalid storage measurements: {name} {lane}")
                old = lane_data[lane].setdefault("instrumented_cells", memory)
                require(old == memory, f"unstable workspace count: {name} {lane}")
                lane_data[lane]["samples"].append({"iterations": iterations,
                    "checked_solve_ns": duration(solve, measured), "common_recheck_ns": duration(recheck, measured)})
        cells = [lane_data[lane]["instrumented_cells"] for lane in LANES if lane != "dixon"]
        require(len({cell["peak_cell_payload_bytes"] for cell in cells}) == 1, f"cell layouts changed arithmetic: {name}")
        if measured:
            for detail in lane_data.values():
                detail["latency_summary"] = summarize(detail["samples"], iterations)
        cases[name] = {**info, "shared_fixture_parse_ns": duration(parse_ns, measured),
                       "parsed_input_value_extent_bytes": m * (n + k) * integer_bytes,
                       "returned_rational_value_extent_bytes": 2 * n * k * integer_bytes,
                       "lanes": lane_data}
    require(next(rows, None) is None, "unexpected timing result rows")
    return cases


def dry_controls(binary, stream):
    header, first, *_ = stream.splitlines()
    wrong_solution = first.rsplit(b"\t", 1)[0] + b"\t123456789"
    duplicate = b"\n".join((header, first, first)) + b"\n"
    tampered = b"\n".join((header, wrong_solution)) + b"\n"
    for data, expected in ((tampered, b"solution mismatch"), (duplicate, b"distinct square full-rank")):
        got = subprocess.run([binary, "--timing-dry-run"], input=data, capture_output=True, cwd=ROOT, check=False)
        require(got.returncode == 1 and expected in got.stderr, "timing dry control was accepted")
    return ["wrong_independent_solution", "duplicate_fixture"]


def run(protocol, capacity, stream, selected, measured):
    rustc = ("rustc", f"+{protocol['rust']}")
    version = command(*rustc, "-vV", capture_output=True, text=True).splitlines()
    require(f"host: {protocol['target']}" in version and f"release: {protocol['rust']}" in version,
            "unexpected timing compiler or target")
    with tempfile.TemporaryDirectory(prefix="encabulator-d1-timing-") as temp_dir:
        binary = Path(temp_dir) / "d1"
        command(*rustc, "--edition=2021", "-D", "warnings", "-C", f"opt-level={protocol['opt_level']}",
                "--target", protocol["target"], str(DRIVER), "-o", binary)
        flags = ("--timing", str(protocol["warmup_trials"]), str(protocol["measured_trials"])) if measured else ("--timing-dry-run",)
        raw = command(binary, *flags, input=stream, capture_output=True)
        cases = read_results(raw, selected, capacity, protocol, measured)
        controls = [] if measured else dry_controls(binary, stream)
    return version, cases, controls


def host_identity(cpu):
    result = {"platform": platform.platform(), "worker_cpu": cpu, "cpu_model": None}
    if cpu is not None:
        for stanza in Path("/proc/cpuinfo").read_text(encoding="utf-8").split("\n\n"):
            fields = {key.strip(): value.strip() for line in stanza.splitlines()
                      for key, separator, value in [line.partition(":")] if separator}
            if fields.get("processor") == str(cpu):
                result["cpu_model"] = fields.get("model name")
                break
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measure", action="store_true", help="measure the digest-pinned protocol")
    parser.add_argument("--protocol-sha256")
    parser.add_argument("--implementation-sha256")
    parser.add_argument("--json", type=Path, help="write the timing or dry-run report")
    args = parser.parse_args()
    protocol_raw = PROTOCOL.read_bytes()
    protocol = parse(protocol_raw, str(PROTOCOL))
    pin = identity(protocol_raw, protocol)
    if args.measure and (args.json is None or args.protocol_sha256 != pin["protocol_sha256"]
                         or args.implementation_sha256 != pin["implementation_sha256"]):
        parser.error("--measure requires the exact two dry-run digests and --json")
    stream, selected, capacity = inputs(protocol)
    cpu = None
    if args.measure:
        cpu = min(os.sched_getaffinity(0))
        os.sched_setaffinity(0, {cpu})
        require(os.sched_getaffinity(0) == {cpu}, "timing worker CPU affinity did not apply")
    compiler, cases, controls = run(protocol, capacity, stream, selected, args.measure)
    require(pin == identity(PROTOCOL.read_bytes(), protocol), "timing source or protocol changed during replay")
    report = {"measured": args.measure, **pin, "protocol": protocol, "compiler": compiler, "host": host_identity(cpu),
              "dry_controls": controls, "cases": cases}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    mode = "measurements" if args.measure else "dry checks"
    print(f"D1 matched solve {mode} completed on {len(cases)} workloads across {len(LANES)} lanes")
    print(f"Protocol SHA-256 {pin['protocol_sha256']}")
    print(f"Implementation SHA-256 {pin['implementation_sha256']}")


if __name__ == "__main__":
    main()
