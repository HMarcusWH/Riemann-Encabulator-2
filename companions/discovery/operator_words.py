"""Choose or add an operator-word observation in a caller-supplied finite menu."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("_operator_replay", ROOT / "verification/check_operator_words.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)
c, v = replay.c, replay.v
menu = replay.load("_index_queries", "companions/discovery/distinguish_models.py")


class Predictor:
    """Propagate the initial column from the last letter toward the first."""

    def __init__(self, models):
        self.data = {cid: data for cid, _, data in models}
        self.values = {}

    def at(self, cid, word):
        if (cid, word) not in self.values:
            operators, output, state = self.data[cid]
            for i in reversed(word):
                state = [v.dot(row, state) for row in operators[i]]
            self.values[cid, word] = v.dot(output, state)
        return self.values[cid, word]


def propose(problem, work=c.WORK):
    c.require(type(work) is int and 0 <= work <= c.WORK, "invalid evaluation budget")
    observed, models, queries = replay.read_problem(problem)
    raw = menu.propose_menu(c, problem, work, observed, models, "model", queries, Predictor(models))
    evidence = json.loads(c.canonical(raw))
    replay.check(problem, evidence)
    return evidence


def observe(problem, word, value):
    observed, models, _ = replay.read_problem(problem)
    key = replay.word(word, len(models[0][2][0]))
    c.require(key not in observed, "word already observed")
    updated = json.loads(c.canonical(problem))
    updated["observations"].append([word, value])
    updated["observations"].sort(key=lambda row: row[0])
    replay.read_problem(updated)
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    p = commands.add_parser("propose")
    p.add_argument("--work", type=int, default=c.WORK)
    o = commands.add_parser("observe")
    o.add_argument("--word", required=True)
    o.add_argument("--value", required=True)
    for cmd in (p, o):
        cmd.add_argument("problem", type=Path)
        cmd.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        problem = replay.read_file(args.problem, v.MAX_PROBLEM_BYTES)
        if args.action == "observe":
            result = observe(problem, c.strict_load(args.word), args.value)
        else:
            result = propose(problem, args.work)
        wire = c.canonical(result)
        with args.out.open("xb") as stream:
            stream.write(wire)
    except (ValueError, RecursionError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
