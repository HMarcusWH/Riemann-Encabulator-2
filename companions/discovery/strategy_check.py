"""Independently verify one strategy proof with a caller-owned original."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from strategy.check import admit
from strategy.common import Budget, BudgetStop, EVIDENCE_BYTES, MAX_BITS, MAX_WORK, read


def export_filter(path, problem, evidence, result):
    """Package only an accepted optimum. The receiver separately retains its expected goal."""
    from strategy.problems import filter_problem
    if problem["kind"] != "positiveRealHingeV1" or evidence["proof"]["rule"] != "filter_optimum":
        raise ValueError("portable filter export requires a filter optimum")
    packet = dict(format="riemann-encabulator/proof-v1", conclusion="Q", statement=result["result"],
                  steps=[dict(id="P", rule="positiveRealFilterProblem", premises=[],
                              witness=filter_problem(problem)),
                         dict(id="Q", rule="positiveRealFilterOptimum", premises=["P"],
                              witness=evidence["proof"]["certificate"])])
    encoded = (json.dumps(packet, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if len(encoded) > 1_048_576:
        raise BudgetStop("portable proof exceeds wire limit")
    with path.open("xb") as out:
        out.write(encoded)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("problem", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--max-work", type=int, default=MAX_WORK)
    parser.add_argument("--max-bits", type=int, default=MAX_BITS)
    parser.add_argument("--export-filter", type=Path, metavar="NEW_FILE",
                        help="encode the independently checked optimum as a portable proof-v1")
    args = parser.parse_args()
    before = perf_counter_ns()
    try:
        problem = read(args.problem)
        evidence = read(args.evidence, EVIDENCE_BYTES)
        result = admit(problem, evidence, Budget(args.max_work, args.max_bits))
        if args.export_filter:
            export_filter(args.export_filter, problem, evidence, result)
    except BudgetStop as error:
        result = {"status": "open", "reason": str(error)}
    except (ValueError, OSError, RecursionError) as error:
        result = {"status": "rejected", "reason": str(error)}
    result["verification_wall_ns"] = perf_counter_ns() - before
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0 if result["status"] == "accepted" else 2


if __name__ == "__main__":
    sys.exit(main())
