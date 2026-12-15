"""Discover a verified route for a finite exact mathematical problem."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
import tracemalloc

from strategy import research_budget
from strategy.common import BudgetStop, EVIDENCE_BYTES, MAX_BITS, read
from strategy.engine import ALL_POLICIES, MODES, quotient_knowledge, solve


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("problem", type=Path)
    parser.add_argument("--mode", choices=MODES, default="auto")
    parser.add_argument("--policy", choices=ALL_POLICIES, default="qualified")
    parser.add_argument("--max-work", type=int, default=2_000_000)
    parser.add_argument("--max-total-work", type=int,
                        help="additional cap on search, auxiliary and logical admission work")
    parser.add_argument("--max-bits", type=int, default=MAX_BITS)
    parser.add_argument("--max-attempts", type=int, default=120)
    parser.add_argument("--knowledge", type=Path)
    parser.add_argument("--write-evidence", type=Path)
    parser.add_argument("--write-knowledge", type=Path,
                        help="retain the independently checked original and proof for explicit reuse")
    parser.add_argument("--measure-memory", action="store_true",
                        help="report Python allocations with tracing overhead")
    parser.add_argument("--weights-file", type=Path,
                        help="read a dense word-weight stream bound by the caller's weightStream descriptor")
    args = parser.parse_args()
    if not 1 <= args.max_attempts <= 256:
        parser.error("max-attempts must be between 1 and 256")
    if args.measure_memory:
        tracemalloc.start()
    try:
        problem = read(args.problem)
        known = read(args.knowledge, EVIDENCE_BYTES) if args.knowledge else None
        report = solve(problem, args.mode, args.max_work, args.max_bits, known,
                       args.max_attempts, args.policy, max_total_work=args.max_total_work,
                       weights_file=args.weights_file)
        if args.write_evidence and report["status"] == "verified":
            with args.write_evidence.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(report["evidence"], stream, sort_keys=True, separators=(",", ":"))
                stream.write("\n")
        if args.write_knowledge and report["status"] == "verified":
            entry = (quotient_knowledge(problem, report["auxiliary"]) if "auxiliary" in report
                     else {"problem": problem, "evidence": report["evidence"]})
            if problem["kind"] in research_budget.KINDS:
                entry = research_budget.knowledge(problem, report["evidence"], args.policy)
            if len(json.dumps(entry, separators=(",", ":"), ensure_ascii=True)) + 1 > EVIDENCE_BYTES:
                raise BudgetStop("knowledge byte limit")
            with args.write_knowledge.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(entry,
                          stream, sort_keys=True, separators=(",", ":"))
                stream.write("\n")
    except BudgetStop as error:
        report = {"status": "open", "reason": str(error)}
    except (ValueError, OSError, RecursionError) as error:
        report = {"status": "unsupported", "reason": str(error)}
    if args.measure_memory:
        _, peak = tracemalloc.get_traced_memory()
        report["python_peak_bytes"] = peak
        tracemalloc.stop()
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    return 2 if report["status"] == "unsupported" else 0


if __name__ == "__main__":
    sys.exit(main())
