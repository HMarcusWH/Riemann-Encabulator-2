"""Independently verify one strategy proof with a caller-owned original."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from strategy.check import admit
from strategy.common import BudgetStop, EVIDENCE_BYTES, MAX_BITS, MAX_WORK, read
from strategy.research_budget import budget, is_stream


def export_filter(path, problem, evidence, result):
    """Package only an accepted optimum. The receiver separately retains its expected goal."""
    from analysis.positive_real import Capacity, encode_optimum
    from strategy.problems import filter_problem
    if problem["kind"] != "positiveRealHingeV1" or evidence["proof"]["rule"] != "filter_optimum":
        raise ValueError("portable filter export requires a filter optimum")
    try:
        encoded = encode_optimum(filter_problem(problem), evidence["proof"]["certificate"], result["result"])
    except Capacity as error:
        raise BudgetStop(str(error)) from error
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
    parser.add_argument("--weights-file", type=Path,
                        help="read a dense word-weight stream bound by the caller's weightStream descriptor")
    args = parser.parse_args()
    before = perf_counter_ns()
    try:
        problem = read(args.problem)
        evidence = read(args.evidence, EVIDENCE_BYTES)
        meter = budget(args.max_work, args.max_bits, None, stream=is_stream(problem))
        result = admit(problem, evidence, meter, weights_file=args.weights_file)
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
