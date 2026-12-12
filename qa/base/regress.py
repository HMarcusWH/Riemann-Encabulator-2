"""Re-solve previous strategy challenges. Supply the source root and Strategy-Evaluator directory."""
import argparse
import hashlib
import inspect
import json
from pathlib import Path
import sys


def main():
    arguments = argparse.ArgumentParser(description=__doc__)
    arguments.add_argument("source_root", type=Path)
    arguments.add_argument("strategy_evaluator", type=Path)
    args = arguments.parse_args()
    if not __debug__:
        raise SystemExit("Use ordinary Python for this experiment. The previous oracle uses assertions.")
    companion = args.source_root.resolve() / "companions/discovery"
    evaluator = args.strategy_evaluator.resolve()
    sys.path[:0] = [str(companion), str(evaluator / "discovery/strategy/lab")]
    from run import changed_witness, check_match
    from oracle import oracle
    from strategy.check import admit
    from strategy.engine import solve

    for function in (admit, solve):
        assert Path(inspect.getfile(function)).is_relative_to(companion)
    inputs = evaluator / "records/strategy-held"
    expected = json.loads(Path(__file__).with_name("regression.json").read_bytes())
    observations = []
    for item in json.loads((inputs / "index.private.json").read_bytes())["records"]:
        name = item["token"] + ".json"
        raw = (inputs / "inputs" / name).read_bytes()
        problem = json.loads(raw)
        report = solve(problem, "auto", 2_000_000, 12_288)
        reference = json.loads((evaluator / "records/strategy-held-results" / name).read_bytes())
        assert oracle(problem, item["expected"]) == reference["oracle"]
        assert report["status"] == "verified", name
        receipt = admit(problem, report["evidence"])["result"]
        assert receipt == report["result"]
        check_match(receipt, item["expected"])
        altered, mutation = changed_witness(report["evidence"])
        try:
            admit(problem, altered)
        except (ValueError, ArithmeticError):
            observations.append({
                "input_sha256": hashlib.sha256(raw).hexdigest(),
                "rule": report["evidence"]["proof"]["rule"],
                "accepted": True,
                "rejected_mutation": mutation,
            })
        else:
            raise ValueError("Checker accepted an altered witness")
    assert observations == expected
    print(f"Recomputed {len(observations)} accepted strategies and verified mutation rejections")


if __name__ == "__main__":
    main()
