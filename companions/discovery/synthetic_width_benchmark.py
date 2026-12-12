"""Fixed, synthetic width qualification; not a cryptographic key-recovery tool."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
WIDTHS = (16, 32, 64, 128, 256, 512)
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


def write(path, value):
    path.write_text(json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8")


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


def discover(path, route, work=WORK, bits=BITS):
    return invoke("discover.py", path, "--route", route,
                  "--max-work", work, "--max-bits", bits)


def replay(directory, name, problem, evidence, *, reject=False):
    goal_path = directory / (name + ".goal.json")
    proof_path = directory / (name + ".proof.json")
    write(goal_path, problem)
    write(proof_path, evidence)
    report = invoke("verify.py", goal_path, proof_path, code=2 if reject else 0)
    require(report["status"] == ("rejected" if reject else "accepted"),
            f"{name}: wrong replay disposition")
    return report


def run_case(directory, width):
    problem, expected, input_bits = fixture(width)
    goal_path = directory / f"{width}.json"
    write(goal_path, problem)
    results = []
    for route in ("direct", "quotient"):
        report = discover(goal_path, route)
        require(report["status"] == "candidate", f"{width}/{route}: {report}")
        evidence = report["evidence"]
        cert = evidence["certificate"]
        require(cert["kind"] == "forced" and cert["value"] == str(expected),
                f"{width}/{route}: original-coordinate oracle mismatch")
        checked = replay(directory, f"{width}-{route}", problem, evidence)
        require(checked["kind"] == "forced", "forced result did not replay")
        rank = None
        if route == "quotient":
            sub = report["route_evidence"]
            original = {k: problem[k] for k in ("dimension", "operators")}
            original.update(kind="quotient", outputs=[problem["target"]])
            require(sub["problem"] == original, "quotient target substitution")
            rank = len(sub["evidence"]["certificate"]["basis"])
            require(rank == 2, "wrong planted quotient dimension")
            require(replay(directory, f"{width}-quotient-subgoal", original,
                           sub["evidence"])["kind"] == "quotient",
                    "quotient failed independent replay")
        else:
            require("route_evidence" not in report, "direct baseline used a quotient")
        wrong = copy.deepcopy(evidence)
        wrong["certificate"]["value"] = str(expected + 1)
        replay(directory, f"{width}-{route}-wrong-value", problem, wrong, reject=True)
        other = copy.deepcopy(problem)
        other["rhs"][0] = str(int(other["rhs"][0]) + 1)
        replay(directory, f"{width}-{route}-wrong-goal", other, evidence, reject=True)
        results.append({
            "route": route, "status": "verified_synthetic_observable",
            "quotient_rank": rank, "operations": report["metrics"]["operations"],
            "peak_rational_bits": report["metrics"]["peak_bits"],
            "constructor_wall_ns": report["metrics"]["wall_ns"],
            "replay_wall_ns": checked["verify_wall_ns"],
            "wrong_value_rejected": True, "wrong_goal_rejected": True,
        })

    controls = {}
    for kind in ("ambiguous", "inconsistent"):
        other = copy.deepcopy(problem)
        if kind == "ambiguous":
            other["rows"] = other["rows"][:1]
            other["rhs"] = other["rhs"][:1]
        else:
            other["rhs"][2] = str(int(other["rhs"][2]) + 1)
        path = directory / f"{width}-{kind}-input.json"
        write(path, other)
        report = discover(path, "direct")
        require(report["status"] == "candidate", f"{kind}: missing candidate")
        checked = replay(directory, f"{width}-{kind}", other, report["evidence"])
        require(checked["kind"] == kind, f"{kind}: incorrect disposition")
        controls[kind] = "verified_not_recovered"
    for label, kwargs in (("width_refusal", {"bits": width - 1}),
                          ("work_refusal", {"work": 0})):
        stopped = discover(goal_path, "direct", **kwargs)
        require(stopped["status"] == "open" and "evidence" not in stopped,
                f"{label}: stopped search emitted a certificate")
        controls[label] = stopped["reason"]
    return {"planted_coordinate_bits": width, "maximum_input_bits": input_bits,
            "observable_value_bits": abs(expected).bit_length(),
            "routes": results, "controls": controls}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="optional JSON qualification report")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="encab-width-") as temp:
        rows = [run_case(Path(temp), width) for width in WIDTHS]
    result = {
        "format": "encabulator-synthetic-width-v1",
        "scope": "exact rational observables only; not cryptographic security bits",
        "budgets": {"max_work": WORK, "max_bits": BITS},
        "cases": rows,
    }
    if args.out:
        write(args.out, result)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
