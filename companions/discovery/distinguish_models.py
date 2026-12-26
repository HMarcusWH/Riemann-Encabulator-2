"""Choose the next observation that best separates candidate models (issue #52, U6b).

    python3 -B companions/discovery/distinguish_models.py propose PROBLEM.json --out EVIDENCE.json
    python3 -B companions/discovery/distinguish_models.py observe PROBLEM.json --index 5 --value 3 --out NEW.json

`propose` replays every candidate on the observations, keeps the survivors, and evaluates
the menu in order of preference. For two survivors that is (cost, index, id), so the
search stops at the first separating query. For three or more it evaluates every query and
minimizes (largest group, cost, index, id). A work limit gives `best_known` with coverage.
`observe` adds one measured value and keeps every other observation; `propose` then
rechecks the survivors. No interpolating model is added. verification/check_distinguish_models.py
replays the evidence.
"""
import argparse
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
WORK = 2_000_000


def checker():
    spec = importlib.util.spec_from_file_location("_distinguish_checker",
                                                  ROOT / "verification" / "check_distinguish_models.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def propose(problem, limits=None):
    c = checker()
    observed, candidates, kind, queries = c.read_problem(problem)
    limit = (limits or {}).get("work", WORK)
    budget_top = max([max(observed, default=0)] + [q[1] for q in queries])
    pred = c.Predictor(candidates, observed, budget_top)  # the checker's own replay bound
    return propose_menu(c, problem, limit, observed, candidates, kind, queries, pred)


def propose_menu(c, problem, limit, observed, candidates, kind, queries, pred):
    order = sorted(queries, key=lambda q: (q[2], q[1], q[0]))
    gone = c.eliminations(pred, candidates, observed)
    survivors = [cid for cid, _, _ in candidates if cid not in gone]
    base = {"format": c.EVIDENCE, "problem_sha256": c.digest(problem), "scope": "finite candidate list and menu",
            "assumptions": [], "basis": c.BASIS[kind], "survivors": survivors,
            "eliminated": [{"id": cid, "index": k, "observed": c.text(o), "predicted": c.text(p)}
                           for cid, (k, o, p) in ((x, gone[x]) for x, _, _ in candidates if x in gone)]}
    if len(survivors) < 2:
        doc = dict(base, status="single_survivor" if survivors else "no_survivor", evaluated=[], predictions=[])
        if not survivors:
            doc["unexplained"] = [[k, c.text(observed[k])] for k in sorted({k for k, _, _ in gone.values()})]
        return doc
    evaluated, best, spent, complete = set(), None, 0, True
    for q in (order if len(survivors) == 2 else queries):
        spent += len(survivors)
        if spent > limit:
            complete = False
            break
        evaluated.add(q[0])
        k = c.key(pred, survivors, q)
        if k is not None and (best is None or k < best[0]):
            best = (k, q)
        if len(survivors) == 2 and best is not None:
            break  # the first separator in preference order is the cheapest
    menu_order = [q for q in queries if q[0] in evaluated]
    doc = dict(base, evaluated=[q[0] for q in menu_order],
               predictions=[{"query": q[0], "values": [c.text(pred.at(cid, q[1])) for cid in survivors]}
                            for q in menu_order])
    if best is None:
        return dict(doc, status="indistinguishable_on_menu" if complete else "open")
    score, q = best
    doc["chosen"] = {"query": q[0], "score": c.score_json(score), "partition": c.groups(pred, survivors, q[1])}
    doc["status"] = "optimal" if complete else "best_known"
    return doc


def observe(problem, index, value):
    """A new problem with one more measured value. Every other observation is kept."""
    c = checker()
    observed, _, _, _ = c.read_problem(problem)
    if index in observed:
        raise c.Rejected(f"index {index} is already observed")
    new = json.loads(json.dumps(problem))
    new.setdefault("observations", []).append([index, c.text(Fraction(value))])
    new["observations"].sort(key=lambda item: item[0])
    c.read_problem(new)
    return new


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("propose")
    p.add_argument("problem", type=Path)
    p.add_argument("--out", type=Path, required=True)
    o = sub.add_parser("observe")
    o.add_argument("problem", type=Path)
    o.add_argument("--index", type=int, required=True)
    o.add_argument("--value", required=True)
    o.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    c = checker()
    problem = c.strict_load(a.problem.read_bytes())
    if a.command == "observe":
        with a.out.open("xb") as stream:
            stream.write(canonical(observe(problem, a.index, a.value)))
        return 0
    evidence = propose(problem)
    replay = c.check(problem, evidence)
    with a.out.open("xb") as stream:
        stream.write(canonical(evidence))
    print(json.dumps(replay, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
