"""Independent checker for encabulator/distinguish-models-v1 evidence (issue #52, U6b).

    python3 -IB verification/check_distinguish_models.py PROBLEM.json EVIDENCE.json

The problem is a finite candidate list, exact observations and a menu of allowed queries.
Candidates are all monic scalar laws (ascending taps ending in 1, seeded by the first
observations) or all finite models (u[k] = c A^k x). A query asks for the value at one
index and has an exact nonnegative cost.

The checker recomputes every prediction it needs and the objective. It trusts no supplied
value.

- **Eliminations.** A candidate is eliminated at its first observed index whose prediction
  differs. The record names that index, the observed value and the prediction.
- **Two survivors.** The chosen query separates them and minimizes (cost, index, id) among
  separating queries. `optimal` needs every query with a smaller key evaluated.
- **Three or more.** The chosen query minimizes (largest group, cost, index, id), grouping by
  exact predicted value. `optimal` needs the whole menu evaluated.
- **Other outcomes.** `best_known` (partial evaluation, with coverage), `open` (partial evaluation
  with no separator yet), `indistinguishable_on_menu`
  (every query agrees on the survivors; this is no proof of equivalence),
  `single_survivor` and `no_survivor` (conditional on the original list; the unexplained
  observations are named).
- **Basis.** Predictions of scalar laws are forecasts conditional on each candidate law.
  Predictions of supplied models are exact for those models. Neither says that the source
  follows any candidate.
"""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys

PROBLEM = "encabulator/distinguish-models-problem-v1"
EVIDENCE = "encabulator/distinguish-models-v1"
MAX_CANDIDATES = 64
MAX_QUERIES = 128
MAX_INDEX = 4095
MAX_ORDER = 64
MAX_BITS = 16384
WORK = 2_000_000
ID = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
_RATIONAL = re.compile(r"^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$")
_INTEGER = re.compile(r"^(0|-?[1-9][0-9]*)$")
BASIS = {"law": "conditional_on_candidate_law", "model": "supplied_model"}


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def exact(doc, keys, optional=(), what="record"):
    require(isinstance(doc, dict), f"{what} must be an object")
    require(set(keys) <= set(doc) <= set(keys) | set(optional), f"{what} needs {sorted(keys)}, has {sorted(doc)}")
    return doc


def text(q):
    q = Fraction(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def rational(value):
    require(isinstance(value, str) and _RATIONAL.match(value), "values are canonical rational strings")
    q = Fraction(value)
    require(text(q) == value, "fractions must be reduced, with denominator above 1")
    require(max(abs(q.numerator), q.denominator).bit_length() <= MAX_BITS, "a rational exceeds 16,384 bits")
    return q


def integer(value):
    require(isinstance(value, str) and _INTEGER.match(value) and len(value) <= 41, "model entries are decimal strings")
    return int(value)


def read_problem(doc):
    exact(doc, ("format", "prefix", "candidates", "menu"), optional=("observations",), what="problem")
    require(doc["format"] == PROBLEM, "unknown problem format")
    prefix = doc["prefix"]
    require(isinstance(prefix, list) and len(prefix) <= MAX_INDEX + 1, "the prefix is a list of values")
    observed = {k: rational(v) for k, v in enumerate(prefix)}
    extra = doc.get("observations", [])
    require(isinstance(extra, list), "observations are [index, value] pairs")
    for item in extra:
        require(isinstance(item, list) and len(item) == 2 and type(item[0]) is int and 0 <= item[0] <= MAX_INDEX,
                "an observation is [index, value] with index 0 to 4,095")
        require(item[0] not in observed, "an index is observed twice")
        observed[item[0]] = rational(item[1])
    candidates = doc["candidates"]
    require(isinstance(candidates, list) and 2 <= len(candidates) <= MAX_CANDIDATES, "2 to 64 candidates")
    kinds, ids, parsed = set(), set(), []
    for cand in candidates:
        require(isinstance(cand, dict) and "id" in cand, "a candidate has an id")
        require(isinstance(cand["id"], str) and ID.match(cand["id"]) and cand["id"] not in ids, "candidate ids are distinct")
        ids.add(cand["id"])
        if "taps" in cand:
            exact(cand, ("id", "taps"), what="law candidate")
            taps = [rational(t) for t in cand["taps"]] if isinstance(cand["taps"], list) else None
            require(taps and 2 <= len(taps) <= MAX_ORDER + 1 and taps[-1] == 1, "taps are ascending and monic")
            order = len(taps) - 1
            require(all(k in observed for k in range(order)), f"candidate {cand['id']} lacks its {order} seed values")
            kinds.add("law")
            parsed.append((cand["id"], "law", taps))
        else:
            exact(cand, ("id", "model"), what="model candidate")
            m = exact(cand["model"], ("matrix", "output", "initial"), what="model")
            A = m["matrix"]
            require(isinstance(A, list) and 1 <= len(A) <= MAX_ORDER and all(isinstance(r, list) and len(r) == len(A) for r in A),
                    "a model matrix is square, dimension 1 to 64")
            require(isinstance(m["output"], list) and isinstance(m["initial"], list)
                    and len(m["output"]) == len(m["initial"]) == len(A), "output and initial have length n")
            kinds.add("model")
            parsed.append((cand["id"], "model", ([[integer(v) for v in r] for r in A],
                                                  [integer(v) for v in m["output"]], [integer(v) for v in m["initial"]])))
    require(len(kinds) == 1, "the candidates are all laws or all models")
    menu = doc["menu"]
    require(isinstance(menu, list) and 1 <= len(menu) <= MAX_QUERIES, "1 to 128 queries")
    qids, indices, queries = set(), set(), []
    for q in menu:
        exact(q, ("id", "index", "cost"), what="query")
        require(isinstance(q["id"], str) and ID.match(q["id"]) and q["id"] not in qids, "query ids are distinct")
        require(type(q["index"]) is int and 0 <= q["index"] <= MAX_INDEX and q["index"] not in indices,
                "query indices are distinct, 0 to 4,095")
        qids.add(q["id"])
        indices.add(q["index"])
        cost = rational(q["cost"])
        require(cost >= 0, "costs are nonnegative")
        queries.append((q["id"], q["index"], cost))
    return observed, parsed, kinds.pop(), queries


class Predictor:
    """Exact values of every candidate, computed once up to the largest index needed."""

    def __init__(self, candidates, observed, top, limit=WORK):
        self.values, spent = {}, 0
        for cid, kind, data in candidates:
            if kind == "law":
                taps = data
                order = len(taps) - 1
                seq = [observed[k] for k in range(order)]
                spent += (top + 1) * order
                require(spent <= limit, "the prediction replay exceeds 2,000,000 work units")
                while len(seq) <= top:
                    seq.append(-sum((t * s for t, s in zip(taps, seq[-order:])), Fraction(0)))
                    require(abs(seq[-1].numerator).bit_length() <= MAX_BITS, "a prediction exceeds 16,384 bits")
            else:
                A, c, x = data
                n = len(A)
                spent += (top + 1) * n * n
                require(spent <= limit, "the prediction replay exceeds 2,000,000 work units")
                seq, state = [], list(x)
                for _ in range(top + 1):
                    seq.append(Fraction(sum(a * b for a, b in zip(c, state))))
                    state = [sum(a * b for a, b in zip(row, state)) for row in A]
                    require(max((abs(v).bit_length() for v in state), default=0) <= MAX_BITS, "a state exceeds 16,384 bits")
            self.values[cid] = seq
        self.work = spent

    def at(self, cid, k):
        return self.values[cid][k]


def eliminations(pred, candidates, observed):
    out = {}
    for cid, _, _ in candidates:
        for k in sorted(observed):
            if pred.at(cid, k) != observed[k]:
                out[cid] = (k, observed[k], pred.at(cid, k))
                break
    return out


def groups(pred, survivors, k):
    buckets = {}
    for cid in survivors:
        buckets.setdefault(pred.at(cid, k), []).append(cid)
    return list(buckets.values())


def key(pred, survivors, query):
    """The objective of one query, or None when it does not separate the survivors at all."""
    qid, k, cost = query
    sizes = groups(pred, survivors, k)
    if len(sizes) == 1:
        return None
    if len(survivors) == 2:
        return (cost, k, qid)
    return (max(len(g) for g in sizes), cost, k, qid)


def check(problem, evidence):
    observed, candidates, kind, queries = read_problem(problem)
    top = max([max(observed, default=0)] + [q[1] for q in queries])
    pred = Predictor(candidates, observed, top)
    return check_menu(problem, evidence, observed, candidates, kind, queries, pred)


def check_menu(problem, evidence, observed, candidates, kind, queries, pred):
    """Shared finite-menu replay. Both checkers build their own predictor from the retained problem."""
    exact(evidence, ("format", "problem_sha256", "scope", "assumptions", "status", "basis", "survivors",
                     "eliminated", "evaluated", "predictions"), optional=("chosen", "unexplained"), what="evidence")
    require(evidence["format"] == EVIDENCE, "unknown evidence format")
    require(evidence["problem_sha256"] == digest(problem), "the evidence answers another problem")
    require(evidence["assumptions"] == [], "the candidate list is the stated scope, not an assumption")
    require(evidence["scope"] == "finite candidate list and menu", "wrong scope")
    require(evidence["basis"] == BASIS[kind], f"predictions of {kind}s are {BASIS[kind]}")
    by_id = {q[0]: q for q in queries}
    evaluated = evidence["evaluated"]
    require(isinstance(evaluated, list) and all(type(q) is str and q in by_id for q in evaluated)
            and len(set(evaluated)) == len(evaluated),
            "evaluated queries are distinct menu ids")
    require(evaluated == [q[0] for q in queries if q[0] in set(evaluated)], "evaluated queries keep menu order")
    gone = eliminations(pred, candidates, observed)
    expected_gone = [{"id": cid, "index": k, "observed": text(o), "predicted": text(p)}
                     for cid, (k, o, p) in ((c, gone[c]) for c, _, _ in candidates if c in gone)]
    require(canonical(evidence["eliminated"]) == canonical(expected_gone), "the eliminations differ from the first mismatches")
    survivors = [cid for cid, _, _ in candidates if cid not in gone]
    require(evidence["survivors"] == survivors, "the survivors differ")
    table = evidence["predictions"]
    require(isinstance(table, list) and len(table) == len(evaluated), "one prediction row per evaluated query")
    for row, qid in zip(table, evaluated):
        exact(row, ("query", "values"), what="prediction row")
        require(row["query"] == qid, "prediction rows follow the evaluated order, without repeats")
        require(row["values"] == [text(pred.at(cid, by_id[qid][1])) for cid in survivors],
                f"the predictions for {qid} differ")
    status = evidence["status"]
    result = {"status": status, "survivors": survivors, "eliminated": [e["id"] for e in expected_gone],
              "basis": BASIS[kind], "evaluated": len(evaluated), "menu": len(queries)}
    if len(survivors) < 2:
        require(status == ("single_survivor" if survivors else "no_survivor"), "fewer than two candidates survive")
        require("chosen" not in evidence, "nothing is chosen without two survivors")
        require(not evaluated and ("unexplained" in evidence) == (not survivors), "wrong terminal evidence")
        if not survivors:
            unexplained = sorted({k for k, _, _ in gone.values()})
            require(canonical(evidence.get("unexplained")) == canonical([[k, text(observed[k])] for k in unexplained]),
                    "the unexplained observations are named")
            result["unexplained"] = evidence["unexplained"]
        result["scope"] = "conditional on the original candidate list"
        return result
    require("unexplained" not in evidence, "unexplained observations only when no candidate survives")
    keys = {qid: key(pred, survivors, by_id[qid]) for qid in evaluated}
    if status == "indistinguishable_on_menu":
        require(len(evaluated) == len(queries), "indistinguishability needs the whole menu")
        require(all(len(groups(pred, survivors, q[1])) == 1 for q in queries), "a query separates the survivors")
        require("chosen" not in evidence, "nothing is chosen")
        result["scope"] = "this menu only; agreement on a finite menu is not equivalence"
        return result
    if status == "open":
        require(len(evaluated) < len(queries), "an open result evaluated part of the menu")
        require("chosen" not in evidence and all(k is None for k in keys.values()),
                "an open result found no separating query")
        result.update(coverage=f"{len(evaluated)} of {len(queries)} queries", scope="incomplete evaluation")
        return result
    chosen = evidence.get("chosen")
    exact(chosen, ("query", "score", "partition"), what="chosen")
    qid = chosen["query"]
    require(type(qid) is str and qid in keys and keys[qid] is not None, "the chosen query was not evaluated or does not separate")
    best = min((k for k in keys.values() if k is not None))
    require(keys[qid] == best, "a cheaper or tie-preferred evaluated query exists")
    score = keys[qid]
    require(canonical(chosen["score"]) == canonical(score_json(score)), "the score is not the recomputed objective")
    require(chosen["partition"] == groups(pred, survivors, by_id[qid][1]), "the partition differs")
    if status == "optimal":
        if len(survivors) == 2:
            for q in queries:  # every query preferred to the winner must be evaluated
                if (q[2], q[1], q[0]) < score:
                    require(q[0] in keys, f"query {q[0]} is cheaper and was not evaluated")
        else:
            require(len(evaluated) == len(queries), "a minimax optimum needs every query evaluated")
        # The checker evaluates the whole menu itself as a final guard.
        full = [key(pred, survivors, q) for q in queries]
        require(min(k for k in full if k is not None) == score, "an omitted query beats the chosen one")
    else:
        require(status == "best_known", "unknown status")
        result["coverage"] = f"{len(evaluated)} of {len(queries)} queries"
    result.update(chosen=qid, score=chosen["score"], partition=chosen["partition"],
                  scope="finite menu; predictions " + BASIS[kind].replace("_", " "))
    return result


def score_json(score):
    return [text(v) if isinstance(v, Fraction) else v for v in score]


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def strict_load(data):
    def pairs(items):
        keys_ = [k for k, _ in items]
        require(len(keys_) == len(set(keys_)), "duplicate JSON keys")
        return dict(items)

    def no_float(_):
        raise Rejected("floats are not allowed")
    return json.loads(data, object_pairs_hook=pairs, parse_float=no_float)


def main(argv):
    if len(argv) != 2:
        print(__doc__ or "usage: PROBLEM.json EVIDENCE.json", file=sys.stderr)
        return 2
    try:
        result = check(strict_load(Path(argv[0]).read_bytes()), strict_load(Path(argv[1]).read_bytes()))
    except (Rejected, json.JSONDecodeError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
