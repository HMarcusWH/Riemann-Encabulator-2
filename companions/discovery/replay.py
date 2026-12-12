"""Verify a discovery report against the independently supplied original problem."""
from argparse import ArgumentParser
import json
import sys
import verify


def verify_report(problem, report):
    if type(report) is not dict or report.get("status") != "candidate":
        raise verify.VerificationError("report supplies no terminal candidate")
    receipt = verify.verify(problem, report.get("evidence"))
    if "route_evidence" in report:
        route = report["route_evidence"]
        if problem.get("kind") != "observable" or type(route) is not dict:
            raise verify.VerificationError("unexpected route evidence")
        source = {
            "kind": "quotient",
            "dimension": problem["dimension"],
            "operators": problem["operators"],
            "outputs": [problem["target"]],
        }
        if route.get("problem") != source:
            raise verify.VerificationError("quotient route has a different original subgoal")
        receipt["quotient"] = verify.verify(source, route.get("evidence"))
    return receipt


def read_report(path):
    cap = 2 * verify.MAX_EVIDENCE_BYTES + verify.MAX_PROBLEM_BYTES
    with open(path, "rb") as stream:
        contents = stream.read(cap + 1)
    if len(contents) > cap:
        raise verify.VerificationError("report exceeds the byte limit")

    def unique_keys(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise verify.VerificationError("duplicate report key")
        return result

    try:
        return json.loads(contents.decode("utf-8"), object_pairs_hook=unique_keys)
    except (UnicodeError, ValueError, RecursionError) as error:
        raise verify.VerificationError("invalid bounded UTF-8 report") from error


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("problem")
    parser.add_argument("report")
    args = parser.parse_args()
    try:
        problem = verify.read_json(args.problem, verify.MAX_PROBLEM_BYTES)
        report = read_report(args.report)
        result = verify_report(problem, report)
    except (verify.VerificationError, OSError) as error:
        print(json.dumps({"status": "rejected", "reason": str(error)}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
