"""Replay a bounded set of native verifier controls with the independent Fraction oracle."""

import argparse
import json
from pathlib import Path

from check_proof_v1 import ReplayError, canonical, read_wire, replay


def check_pair(proof, goal, *, allow_filter=False):
    # Missing files and unexpected oracle exceptions must abort the run, even
    # when the harness expects a rejection. Never pass expectations to replay.
    if not proof.is_file() or not goal.is_file():
        raise FileNotFoundError(f"incomplete oracle pair {proof.stem}")
    try:
        result = replay(read_wire(proof), read_wire(goal), allow_filter=allow_filter)
    except ReplayError:
        return None
    return canonical(result).decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("count", type=int)
    parser.add_argument("--allow-filter", action="store_true", help="permit standalone positive-real filter proofs")
    args = parser.parse_args()
    if not 1 <= args.count <= 128:
        parser.error("expected 1 to 128 pairs")
    results = [check_pair(args.directory / f"{i}.proof", args.directory / f"{i}.goal", allow_filter=args.allow_filter)
               for i in range(args.count)]
    print(json.dumps(results))


if __name__ == "__main__":
    main()
