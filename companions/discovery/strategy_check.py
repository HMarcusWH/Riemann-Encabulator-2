"""Independently verify one strategy proof with a caller-owned original."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from strategy.check import admit
from strategy.common import Budget, BudgetStop, EVIDENCE_BYTES, MAX_BITS, MAX_WORK, read


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("problem", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--max-work", type=int, default=MAX_WORK)
    parser.add_argument("--max-bits", type=int, default=MAX_BITS)
    args = parser.parse_args()
    before = perf_counter_ns()
    try:
        result = admit(read(args.problem), read(args.evidence, EVIDENCE_BYTES),
                       Budget(args.max_work, args.max_bits))
    except BudgetStop as error:
        result = {"status": "open", "reason": str(error)}
    except (ValueError, OSError, RecursionError) as error:
        result = {"status": "rejected", "reason": str(error)}
    result["verification_wall_ns"] = perf_counter_ns() - before
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0 if result["status"] == "accepted" else 2


if __name__ == "__main__":
    sys.exit(main())
