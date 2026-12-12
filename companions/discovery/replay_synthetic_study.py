"""Replay a v2 evidence.json offline against the tracked synthetic width baseline."""

import argparse
import csv
from pathlib import Path
import sys

import verify
from verify import fields, items, problem_digest, require


BASELINE = Path(__file__).resolve().with_name("synthetic-width-baseline.csv")
HEADER = {
    "format": "encabulator-synthetic-width-v2",
    "scope": "exact rational observables only; not cryptographic security bits",
    "budgets": {"max_work": 100_000, "max_bits": 4096},
}


def authenticate(case, pair):
    """Bind the goal and both complete route records before using any witnesses."""
    fields(case, "case_id", "family", "rank", "planted_coordinate_bits", "maximum_input_bits",
           "observable_value_bits", "problem", "routes", "controls", "witnesses")
    common = {k: v for k, v in case.items() if k != "routes"}
    goal = problem_digest(case["problem"])
    routes = items(case["routes"], 2, "routes")
    for route, ref, name in zip(routes, pair, ("direct", "quotient"), strict=True):
        require(type(route) is dict and route.get("route") == ref["route"] == name
                and case["case_id"] == ref["case_id"], "unexpected case or route order")
        require(goal == ref["goal_sha256"], "original problem differs from baseline")
        require(problem_digest({**common, "route": route}) == ref["result_sha256"],
                f"{ref['case_id']}/{name} differs from baseline")


def replay_case(case):
    """Reconstruct every related query from the authenticated original."""
    count = 0

    def check(goal, evidence, kind):
        nonlocal count
        require(verify.verify(goal, evidence)["kind"] == kind, "wrong certificate kind")
        count += 1

    goal = case["problem"]
    n, rows, rhs = goal["dimension"], goal["rows"], goal["rhs"]
    reversed_goal = {**goal, "rows": rows[::-1], "rhs": rhs[::-1]}
    witnesses = items(case["witnesses"], 0 if case["family"] == "reference" else 2, "witnesses")
    if witnesses:
        require(witnesses[0][0] != witnesses[1][0], "coordinate zero did not change")
    for route in case["routes"]:
        evidence = route["evidence"]
        check(goal, evidence, "forced")
        cert = evidence["certificate"]
        sub = route["route_evidence"]
        if route["route"] == "quotient":
            quotient = {"kind": "quotient", "dimension": n, "operators": goal["operators"],
                        "outputs": [goal["target"]]}
            require(sub["problem"] == quotient, "substituted quotient query")
            check(quotient, sub["evidence"], "quotient")
        else:
            require(sub is None, "unexpected direct subgoal")
        for point in witnesses:
            check(goal, {**evidence, "certificate": {**cert, "point": point}}, "forced")
        check(reversed_goal, route["reversed_order"]["evidence"], "forced")
        check(reversed_goal, {"problem_sha256": problem_digest(reversed_goal),
                              "certificate": {**cert, "lambda": cert["lambda"][::-1]}}, "forced")

    queries = {
        "first_row_only": {**goal, "rows": rows[:1], "rhs": rhs[:1]},
        "contradiction": {**goal, "rhs": rhs[:-1] + [str(int(rhs[-1]) + 1)]},
    }
    if witnesses:
        queries["coordinate_zero"] = {**goal, "target": ["1"] + ["0"] * (n - 1), "word": []}
    fields(case["controls"], *queries)
    for label, query in queries.items():
        control = case["controls"][label]
        require(control["problem"] == query, "substituted control query")
        check(query, control["evidence"], "inconsistent" if label == "contradiction" else "ambiguous")
    return count


def replay(path):
    study = verify.read_json(path, verify.MAX_EVIDENCE_BYTES)
    fields(study, *HEADER, "cases")
    require(all(study[k] == v for k, v in HEADER.items()), "unexpected study header")
    cases = items(study["cases"], 24, "cases")
    with BASELINE.open(encoding="ascii", newline="") as stream:
        baseline = items(list(csv.DictReader(stream)), 48, "baseline rows")
    total = 0
    for i, case in enumerate(cases):
        authenticate(case, baseline[2 * i:2 * i + 2])
        total += replay_case(case)
    return total


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, help="path to the v2 evidence.json")
    args = parser.parse_args(argv)
    try:
        count = replay(args.evidence)
    except (OSError, ValueError, RecursionError, csv.Error, KeyError) as error:
        print(f"Study rejected: {error}", file=sys.stderr)
        return 2
    print(f"Replayed {count} certificate checks across 24 cases and 48 route results.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
