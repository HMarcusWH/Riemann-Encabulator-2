"""Check an operator-word menu against caller-owned finite rational models."""

import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PROBLEM = "encabulator/operator-words-problem-v1"


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


c = load("_menu_replay", "verification/check_distinguish_models.py")
v = load("_quotient_replay", "companions/discovery/verify.py")


def read_file(path, limit):
    with Path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    c.require(len(raw) <= limit, "input exceeds byte cap")
    return c.strict_load(raw)


def word(raw, count):
    v.length_at_most(raw, v.MAX_WORD, "operator word")
    return tuple(v.index(i, 0, count, "operator") for i in raw)


def identifier(obj, used):
    name = obj["id"]
    c.require(type(name) is str and c.ID.fullmatch(name) and name not in used, "bad or repeated id")
    used.add(name)
    return name


def read_problem(problem):
    c.require(len(c.canonical(problem)) <= v.MAX_PROBLEM_BYTES, "problem exceeds byte cap")
    v.fields(problem, "format", "candidates", "observations", "menu")
    c.require(problem["format"] == PROBLEM, "wrong problem format")
    c.require(v.length_at_most(problem["candidates"], c.MAX_CANDIDATES, "models") >= 2, "need two models")
    models, ids, count = [], set(), None
    for model in problem["candidates"]:
        v.fields(model, "id", "operators", "output", "initial")
        cid = identifier(model, ids)
        n = v.length_at_most(model["output"], v.MAX_DIMENSION, "output")
        _, _, operators, outputs = v.parse_problem({"kind": "quotient", "dimension": n,
                                                    "operators": model["operators"], "outputs": [model["output"]]})
        initial = v.vector(model["initial"], n, v.PROBLEM_DIGITS)
        if count is None:
            count = len(operators)
        c.require(count and len(operators) == count, "all models need the same nonempty operator alphabet")
        models.append((cid, "model", (operators, outputs[0], initial)))

    observed, queries, seen, ids = {}, [], set(), set()
    v.length_at_most(problem["observations"], c.MAX_INDEX + 1, "observations")
    for item in problem["observations"]:
        w, value = v.items(item, 2, "observation")
        k = word(w, count)
        c.require(k not in observed, "duplicate observation")
        observed[k] = v.rational(value, v.PROBLEM_DIGITS)
    c.require(v.length_at_most(problem["menu"], c.MAX_QUERIES, "menu"), "empty menu")
    for query in problem["menu"]:
        c.exact(query, ("id", "word"), optional=("cost",))
        k = word(query["word"], count)
        cost = v.rational(query.get("cost", "1"), v.PROBLEM_DIGITS)
        c.require(k not in seen and cost >= 0, "duplicate query or negative cost")
        seen.add(k)
        queries.append((identifier(query, ids), k, cost))

    words = set(observed) | seen
    # Bound both independent traversals before allocating even one product.
    work = sum(len(output) ** 2 for _, _, (_, output, _) in models) * sum(map(len, words))
    work += len(words) * sum(len(output) for _, _, (_, output, _) in models)
    c.require(work <= c.WORK, "operator replay exceeds 2,000,000 work units")
    return observed, models, queries


class Predictor:
    """Apply the output row on the right, retaining the preceding path for shared prefixes."""

    def __init__(self, models):
        self.data = {cid: data for cid, _, data in models}
        self.paths = {}
        self.values = {}

    def at(self, cid, w):
        if (cid, w) not in self.values:
            operators, output, initial = self.data[cid]
            last, rows = self.paths.get(cid, ((), [output]))
            shared = 0
            while shared < min(len(last), len(w)) and w[shared] == last[shared]:
                shared += 1
            del rows[shared + 1:]
            for op in w[shared:]:
                rows.append(v.right_action(rows[-1], operators[op]))
            self.paths[cid] = w, rows
            self.values[cid, w] = v.dot(rows[-1], initial)
        return self.values[cid, w]


def check(problem, evidence):
    c.require(len(c.canonical(evidence)) <= v.MAX_EVIDENCE_BYTES, "evidence exceeds byte cap")
    observed, models, queries = read_problem(problem)
    return c.check_menu(problem, evidence, observed, models, "model", queries, Predictor(models))


def main(argv):
    if len(argv) != 2:
        print("usage: check_operator_words.py PROBLEM EVIDENCE", file=sys.stderr)
        return 2
    try:
        result = check(read_file(argv[0], v.MAX_PROBLEM_BYTES), read_file(argv[1], v.MAX_EVIDENCE_BYTES))
    except (ValueError, RecursionError, OSError) as exc:
        print(json.dumps({"checked": False, "reason": str(exc)}))
        return 1
    print(json.dumps(dict(result, checked=True), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
