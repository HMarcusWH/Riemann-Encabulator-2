"""Fixed, synthetic width qualification; not a cryptographic key-recovery tool."""
import argparse
from contextlib import redirect_stdout
import copy
import csv
from fractions import Fraction
import io
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import discover as constructor
import verify as verifier
from synthetic_fixtures import WIDTHS, cases

HERE = Path(__file__).resolve().parent
BASELINE = HERE / "synthetic-width-baseline.csv"
WIDTH_STOP = "normalized rational width"
WORK_STOP = "rational operation budget"
WORK = 100_000
BITS = 4096
OPERATORS = [
    [[-4, 0, -11, 2], [3, 1, 7, -1], [1, 0, 3, 0], [0, 2, -3, 2]],
    [[4, 0, 7, -3], [-2, 1, -4, 1], [-1, 1, -3, 3], [1, 2, -1, 4]],
]
ROWS = [[1, 3, -1, 2], [1, -2, 4, -3], [-1, 7, -9, 8]]
TARGET = [1, 1, 1, 0]
WORD = [0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 1, 0]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def write(path, value):
    path.write_bytes(canonical(value) + b"\n")


def invoke(script, *args, code=0):
    proc = subprocess.run([sys.executable, "-B", str(HERE / script), *map(str, args)],
                          cwd=HERE, capture_output=True, encoding="utf-8", timeout=15)
    require(proc.returncode == code,
            f"{script}: expected exit {code}, got {proc.returncode}: {proc.stderr} {proc.stdout}")
    return json.loads(proc.stdout)


def strings(rows):
    return [[str(v) for v in row] for row in rows]


def dot(left, right):
    return sum(a * b for a, b in zip(left, right, strict=True))


def fixture(width):
    raw = hashlib.shake_256(f"encabulator-width-v1:{width}".encode("ascii")).digest(64)
    plant = (1 << (width - 1)) + (int.from_bytes(raw, "big") % (1 << (width - 2)))
    point = [plant, -3, 5, 7]
    rhs = [dot(row, point) for row in ROWS]
    # Independent forward oracle in the original coordinates, not discovery or replay.
    row = TARGET[:]
    for index in WORD:
        operator = OPERATORS[index]
        row = [sum(row[i] * operator[i][j] for i in range(4)) for j in range(4)]
    expected = dot(row, point)
    require(plant.bit_length() == width, "incorrect planted coordinate width")
    # The first two observations span the third; the final target is not a
    # multiple of the first observation. These identities define the controls.
    require(ROWS[2] == [a - 2 * b for a, b in zip(ROWS[0], ROWS[1], strict=True)],
            "observation control relation changed")
    require(row[1] * ROWS[0][0] != row[0] * ROWS[0][1], "ambiguity control changed")
    return {
        "kind": "observable", "dimension": 4,
        "operators": [strings(op) for op in OPERATORS],
        "rows": strings(ROWS), "rhs": [str(v) for v in rhs],
        "target": [str(v) for v in TARGET], "word": WORD[:],
    }, expected, max(abs(v).bit_length() for v in rhs)


def local_cli(main, *args, code=0):
    """Run the same wire-level CLI in process for repeated control probes."""
    stream = io.StringIO()
    with redirect_stdout(stream):
        result = main(list(map(str, args)))
    require(result == code, f"{main.__module__}: unexpected exit {result}: {stream.getvalue()}")
    return json.loads(stream.getvalue())


def discover(path, route, work=WORK, bits=BITS, *, isolated=False):
    args = (path, "--route", route, "--max-work", work, "--max-bits", bits)
    if isolated:
        return invoke("discover.py", *args)
    return local_cli(constructor.main, *args)


def replay(directory, problem, evidence, *, reason=None, isolated=False):
    goal_path, proof_path = directory / "goal.json", directory / "proof.json"
    write(goal_path, problem)
    write(proof_path, evidence)
    code = 2 if reason else 0
    if isolated:
        report = invoke("verify.py", goal_path, proof_path, code=code)
    else:
        report = local_cli(verifier.main, goal_path, proof_path, code=code)
    if reason:
        require(report == {"status": "rejected", "category": "malformed/invalid", "reason": reason},
                f"expected rejection for {reason!r}, got {report}")
    else:
        require(report["status"] == "accepted" and report["kind"] == evidence["certificate"]["kind"]
                and report["problem_sha256"] == hashlib.sha256(canonical(problem)).hexdigest(),
                f"replay did not confirm the original problem: {report}")
    return report


def stopped(report, reason):
    require(report["status"] == "open" and report.get("reason") == reason
            and "evidence" not in report and "route_evidence" not in report,
            f"expected a clean stop for {reason!r}, got {report}")
    return {key: report["metrics"][key] for key in ("operations", "peak_bits")}


def boundaries(path, route, report, input_bits):
    work, peak = (report["metrics"][key] for key in ("operations", "peak_bits"))
    require(work > 1 and peak > input_bits, "fixture cannot exercise an arithmetic stop")
    exact = discover(path, route, work, peak)
    require(exact["status"] == "candidate" and exact.get("evidence") == report["evidence"]
            and exact.get("route_evidence") == report.get("route_evidence")
            and exact["metrics"]["operations"] == work and exact["metrics"]["peak_bits"] == peak,
            "exact limits changed the result or the work performed")
    narrow = stopped(discover(path, route, work, peak - 1), WIDTH_STOP)
    short = stopped(discover(path, route, work - 1, peak), WORK_STOP)
    require(0 < narrow["operations"] <= work and narrow["peak_bits"] == peak,
            "one-bit stop did not occur at the first over-limit arithmetic result")
    require(short["operations"] == work - 1 and short["peak_bits"] <= peak,
            "one-operation stop charged the wrong amount")
    require(stopped(discover(path, route, bits=input_bits - 1), WIDTH_STOP)
            == {"operations": 0, "peak_bits": input_bits}, "input width control failed")
    require(stopped(discover(path, route, work=0), WORK_STOP)
            == {"operations": 0, "peak_bits": input_bits}, "zero work control failed")
    return {"exact": "identical", "one_bit_short": narrow, "one_operation_short": short,
            "input_too_wide": WIDTH_STOP, "zero_work": WORK_STOP}


def increment(values):
    values[0] = str(Fraction(values[0]) + 1)


def challenge(directory, problem, evidence, subgoal):
    rejected = {}

    def reject(label, goal, candidate, reason):
        rejected[label] = replay(directory, goal, candidate, reason=reason)["reason"]

    wrong = copy.deepcopy(evidence)
    wrong["certificate"]["value"] = str(int(wrong["certificate"]["value"]) + 1)
    reject("value", problem, wrong, "incorrect certified value")
    wrong = copy.deepcopy(evidence)
    increment(wrong["certificate"]["lambda"])
    reject("estimator", problem, wrong, "estimator does not reproduce the effective target")
    changed = copy.deepcopy(problem)
    increment(changed["rhs"])
    reject("substitution", changed, evidence, "evidence belongs to a different original problem")
    rebound = {**evidence, "problem_sha256": hashlib.sha256(canonical(changed)).hexdigest()}
    reject("rebound", changed, rebound, "point does not satisfy original observations")
    if subgoal:
        wrong = copy.deepcopy(subgoal["evidence"])
        increment(wrong["certificate"]["actions"][0][0])
        reject("action", subgoal["problem"], wrong, "reduced action fails the intertwining identity")
        wrong = copy.deepcopy(subgoal["evidence"])
        increment(wrong["certificate"]["output_map"][0])
        reject("output_map", subgoal["problem"], wrong, "output map loses an original output")
    return rejected


def reversed_order(directory, problem, route, original):
    """Reorder equations without changing the feasible set or any scalar."""
    other = {**problem, "rows": problem["rows"][::-1], "rhs": problem["rhs"][::-1]}
    path = directory / "reversed.json"
    write(path, other)
    reordered = discover(path, route)
    require(reordered["status"] == "candidate"
            and reordered.get("route_evidence") == original.get("route_evidence"),
            "reordering observations changed the operator subgoal")
    evidence = reordered["evidence"]
    replay(directory, other, evidence)
    old = original["evidence"]
    require(evidence["certificate"]["kind"] == "forced"
            and evidence["certificate"]["value"] == old["certificate"]["value"],
            "reordering observations changed the observable")
    # Derive a second valid certificate directly from the first one. Changing
    # the digest alone must not repair the misaligned estimator in these cases.
    transported = copy.deepcopy(old)
    transported["problem_sha256"] = evidence["problem_sha256"]
    reason = "estimator does not reproduce the effective target"
    replay(directory, other, transported, reason=reason)
    transported["certificate"]["lambda"].reverse()
    replay(directory, other, transported)

    before, after = original["metrics"], reordered["metrics"]
    limits = {}
    for metric, option, reason in (("operations", "work", WORK_STOP), ("peak_bits", "bits", WIDTH_STOP)):
        probe = discover(path, route, **{option: before[metric]})
        if after[metric] > before[metric]:
            stopped(probe, reason)
            limits[option] = "open"
        else:
            require(probe["status"] == "candidate" and probe["evidence"] == evidence
                    and probe.get("route_evidence") == reordered.get("route_evidence"),
                    "reordering probe changed evidence within budget")
            limits[option] = "verified"
    return {"operations": after["operations"], "peak_bits": after["peak_bits"],
            "original_limits": limits, "evidence": evidence,
            "misaligned_estimator_rejected": True, "transported_estimator_verified": True}


def run_route(directory, path, case, route):
    problem = case["problem"]
    report = discover(path, route, isolated=True)
    require(report["status"] == "candidate", f"{route}: {report}")
    evidence = report["evidence"]
    cert = evidence["certificate"]
    require(cert["kind"] == "forced" and cert["value"] == str(case["expected"]),
            f"{route}: original-coordinate oracle mismatch")
    checked = replay(directory, problem, evidence, isolated=True)
    sub = report.get("route_evidence")
    if route == "quotient":
        original = {k: problem[k] for k in ("dimension", "operators")}
        original.update(kind="quotient", outputs=[problem["target"]])
        require(sub and sub["problem"] == original, "quotient target substitution")
        require(len(sub["evidence"]["certificate"]["basis"]) == case["rank"],
                "wrong planted quotient dimension")
        subcheck = replay(directory, original, sub["evidence"], isolated=True)
        require(subcheck["kind"] == "quotient", "quotient failed independent replay")
    else:
        require("route_evidence" not in report, "direct baseline used a quotient")
    # Positive control: the point need only be feasible. Two distinct witnesses
    # should both pass with exactly the same estimator and certified value.
    for name in ("point", "alternate"):
        if name in case:
            witness = copy.deepcopy(evidence)
            witness["certificate"]["point"] = list(map(str, case[name]))
            replay(directory, problem, witness)
    return {
        "route": route, "status": "verified_synthetic_observable",
        "quotient_rank": case["rank"] if sub else None,
        "operations": report["metrics"]["operations"],
        "peak_rational_bits": report["metrics"]["peak_bits"],
        "constructor_wall_ns": report["metrics"]["wall_ns"],
        "replay_wall_ns": checked["verify_wall_ns"],
        "quotient_replay_wall_ns": subcheck["verify_wall_ns"] if sub else None,
        "evidence": evidence, "route_evidence": sub,
        "rejections": challenge(directory, problem, evidence, sub),
        "limits": boundaries(path, route, report, case["input_bits"]),
        "reversed_order": reversed_order(directory, problem, route, report),
    }


def classify(directory, problem, label, kind):
    other = copy.deepcopy(problem)
    if label == "first_row_only":
        other["rows"], other["rhs"] = other["rows"][:1], other["rhs"][:1]
    elif label == "coordinate_zero":
        other.update(target=["1"] + ["0"] * (other["dimension"] - 1), word=[])
    else:
        other["rhs"][-1] = str(int(other["rhs"][-1]) + 1)
    path = directory / "control.json"
    write(path, other)
    report = discover(path, "direct")
    require(report["status"] == "candidate", f"{label}: missing candidate")
    evidence = report["evidence"]
    require(replay(directory, other, evidence)["kind"] == kind, f"{label}: wrong disposition")
    wrong = copy.deepcopy(evidence)
    field, reason = (("direction", "direction leaves the effective target fixed")
                     if kind == "ambiguous" else ("left", "left vector does not contradict b"))
    wrong["certificate"][field] = ["0"] * len(wrong["certificate"][field])
    replay(directory, other, wrong, reason=reason)
    return {"kind": kind, "problem": other, "evidence": evidence, "zero_witness_rejected": reason}


def run_case(directory, width, case):
    path = directory / "original.json"
    problem = case["problem"]
    write(path, problem)
    routes = [run_route(directory, path, case, route) for route in ("direct", "quotient")]
    controls = {"first_row_only": classify(directory, problem, "first_row_only", "ambiguous"),
                "contradiction": classify(directory, problem, "contradiction", "inconsistent")}
    if "alternate" in case:
        controls["coordinate_zero"] = classify(directory, problem, "coordinate_zero", "ambiguous")
    return {"case_id": case["case_id"], "family": case["family"], "rank": case["rank"],
            "planted_coordinate_bits": width, "maximum_input_bits": case["input_bits"],
            "observable_value_bits": abs(case["expected"]).bit_length(),
            "problem": problem, "routes": routes, "controls": controls,
            "witnesses": [list(map(str, case[k])) for k in ("point", "alternate") if k in case]}


def reference(width):
    problem, expected, bits = fixture(width)
    return {"case_id": f"reference-{width}", "family": "reference", "rank": 2,
            "problem": problem, "expected": expected, "input_bits": bits}


def legacy(row):
    # Keep the existing --out v1 field layout for callers.
    result = {k: row[k] for k in ("planted_coordinate_bits", "maximum_input_bits",
                                  "observable_value_bits")}
    result["routes"] = [
        {**{k: route[k] for k in ("route", "status", "quotient_rank", "operations",
                                  "peak_rational_bits", "constructor_wall_ns", "replay_wall_ns")},
         "wrong_value_rejected": True, "wrong_goal_rejected": True}
        for route in row["routes"]]
    result["controls"] = {"ambiguous": "verified_not_recovered", "inconsistent": "verified_not_recovered",
                          "width_refusal": WIDTH_STOP, "work_refusal": WORK_STOP}
    return result


def table(rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("case_id", "route", "dimension", "rank", "word_length", "coordinate_bits",
                     "input_bits", "value_bits", "peak_bits", "operations", "bit_stop_operation",
                     "work_stop_operation", "coordinate_query", "primary_rejections", "evidence_bytes",
                     "reversed_operations", "reversed_peak_bits", "original_work_cap", "original_bit_cap",
                     "quotient_evidence_bytes", "goal_sha256", "result_sha256"))
    for row in rows:
        problem = row["problem"]
        common = {k: v for k, v in row.items() if k != "routes"}
        for route in row["routes"]:
            limits, sub = route["limits"], route["route_evidence"]
            reversed_rows = route["reversed_order"]
            digest = hashlib.sha256(canonical({**common, "route": route})).hexdigest()
            writer.writerow((row["case_id"], route["route"], problem["dimension"], row["rank"],
                             len(problem["word"]), row["planted_coordinate_bits"],
                             row["maximum_input_bits"], row["observable_value_bits"],
                             route["peak_rational_bits"], route["operations"],
                             limits["one_bit_short"]["operations"],
                             limits["one_operation_short"]["operations"],
                             row["controls"].get("coordinate_zero", {}).get("kind", "unqueried"),
                             len(route["rejections"]), len(canonical(route["evidence"])),
                             reversed_rows["operations"], reversed_rows["peak_bits"],
                             reversed_rows["original_limits"]["work"], reversed_rows["original_limits"]["bits"],
                             len(canonical(sub["evidence"])) if sub else 0,
                             route["evidence"]["problem_sha256"], digest))
    return stream.getvalue().encode("ascii")


def publish_study(folder, result, check_baseline):
    result = copy.deepcopy(result)
    rows = result["cases"]
    # Preserve raw time observations separately so the evidence is reproducible.
    timings = [{"case_id": row["case_id"], "route": route["route"],
                "constructor_wall_ns": route.pop("constructor_wall_ns"),
                "primary_replay_wall_ns": route.pop("replay_wall_ns"),
                "quotient_replay_wall_ns": route.pop("quotient_replay_wall_ns")}
               for row in rows for route in row["routes"]]
    summary = table(rows)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.csv").write_bytes(summary)
    write(folder / "evidence.json", result)
    write(folder / "timings.json", timings)
    if check_baseline:
        require(BASELINE.read_bytes() == summary,
                f"study differs from {BASELINE.name}, compare it with {folder / 'results.csv'}")
    return hashlib.sha256(summary).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--out", type=Path, help="write the original six-case v1 JSON report")
    output.add_argument("--study", type=Path, help="write the full v2 study to this directory")
    parser.add_argument("--check-baseline", action="store_true", help="compare v2 with the tracked CSV")
    args = parser.parse_args()
    if args.check_baseline and not args.study:
        parser.error("--check-baseline requires --study")
    rows = []
    with tempfile.TemporaryDirectory(prefix="encab-width-") as temp:
        for width in WIDTHS:
            batch = [reference(width)]
            if args.study:
                batch.extend(cases(width))
            for case in batch:
                try:
                    row = run_case(Path(temp), width, case)
                except Exception as error:
                    raise RuntimeError(f"qualification failed for {case['case_id']}") from error
                rows.append(row if args.study else legacy(row))
    result = {
        "format": "encabulator-synthetic-width-v2" if args.study else "encabulator-synthetic-width-v1",
        "scope": "exact rational observables only; not cryptographic security bits",
        "budgets": {"max_work": WORK, "max_bits": BITS},
        "cases": rows,
    }
    if args.study:
        digest = publish_study(args.study, result, args.check_baseline)
        print(f"Verified {len(rows)} synthetic problems and {2 * len(rows)} route results. "
              f"CSV SHA-256 {digest}")
    else:
        if args.out:
            write(args.out, result)
        print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
