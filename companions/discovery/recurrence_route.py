"""Select a recurrence proposal by scope. Keep routing diagnostics separate from the checked law."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]


def module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


judge = module("_recurrence_judge", "verification/check_recurrence_route.py")
solver = module("_support_solver", "companions/discovery/law_support.py")
law = judge.law
STRATEGIES = ("auto", "transfer", "support", "fixed", "ratio", "hankel", "observable")


def routes(p, n, length):
    """Stable order within each stage by shape, then by original bank slot."""
    cap = p["degree_cap"]
    stored = sorted(enumerate(p.get("stored", [])), key=lambda pair: (len(pair[1]), pair[0]))
    def bank(method):
        for slot, raw in stored:
            selected = [i for i, t in enumerate(raw) if t != "0"]
            yield method, len(raw)-1, slot, selected

    yield from bank("transfer")
    if n:
        yield from bank("support")
    fixed = p.get("fixed_order", min(1, cap))
    yield "fixed", fixed, None, list(range(fixed+1))
    if not n and cap:
        # Numerator degree up to three, denominator monic. Require extra observations.
        for denominator in range(4):
            if length >= 6 + denominator:
                yield "ratio", denominator, None, []
    if not n:
        yield from bank("support")
    direct = "observable" if p["scope"] == "all_states" else "hankel"
    for d in range(min(cap, n or length // 2)+1):
        yield direct, d, None, list(range(d+1))


def fit_constant(u, n, d, positions):
    rows = n or len(u)-d
    cols = [law.column(u, rows, i) for i in positions]
    matrix = [list(row) for row in zip(*cols[:-1])] if len(cols) > 1 else [[] for _ in range(rows)]
    result, _ = solver.solve(matrix, [-x for x in cols[-1]])
    if result is None:
        return None
    taps = ["0"] * d + ["1"]
    for i, value in zip(positions, result):
        taps[i] = law.text(value)
    return {"taps": taps}


def fit_ratio(u, degree):
    # u[i]*P(i) - u[i+1]*(Q(i)-i^degree) = u[i+1]*i^degree
    matrix = [[a * i**j for j in range(4)] + [-b * i**j for j in range(degree)]
              for i, (a, b) in enumerate(zip(u, u[1:]))]
    result, _ = solver.solve(matrix, [b * i**degree for i, b in enumerate(u[1:])])
    if result is None:
        return None
    return {"numerator": list(map(law.text, result[:4])),
            "denominator": list(map(law.text, result[4:])) + ["1"]}


def propose(problem, limits=None, strategy="auto"):
    limits = {} if limits is None else limits
    law.exact(limits, (), ("work",))
    budget = law.natural(limits.get("work", law.WORK), law.WORK+1, "work")
    law.require(strategy in STRATEGIES, "unknown strategy")
    source, n, setup = judge.inputs(problem)
    report = {"scope": problem["scope"], "strategy": strategy, "attempts": [],
              "work_limit": budget, "remaining": budget, "status": "open", "checked": False}
    if setup > budget:
        report["reason"] = "input_work_limit"
        return report
    report["remaining"] -= setup
    try:
        u = judge.data(problem, source, n)
    except law.Rejected as exc:
        report["reason"] = str(exc)
        return report
    values = [x for row in u for x in row] if problem["scope"] == "all_states" else u
    height = max(abs(x.numerator).bit_length() for x in values) + sum(
        x.denominator.bit_length() for x in values if x.denominator > 1)
    cap = problem["degree_cap"]
    for method, d, slot, positions in routes(problem, n, len(u)):
        if strategy not in ("auto", method):
            continue
        if strategy == "auto" and method in ("observable", "hankel") and d == problem.get("fixed_order", min(1, cap)):
            continue
        attempt = {"route": method, "degree": d, "work": 0}
        if slot is not None:
            attempt["slot"] = slot
        report["attempts"].append(attempt)
        ratio = method == "ratio"
        if not ratio and (d > cap or (not n and d >= len(u))):
            attempt["outcome"] = "outside_target"
            continue
        rows = n or len(u)
        width = 4+d if ratio else len(positions)-1
        # Screen the first target equation before paying for another full model replay.
        if method == "transfer":
            cost = 4*(d+1)
            if cost > report["remaining"]:
                attempt["outcome"] = "work_limit"
                continue
            report["remaining"] -= cost
            attempt["work"] = cost
            taps = judge.coefficients(problem["stored"][slot], cap)
            first = [row[0] for row in u] if problem["scope"] == "all_states" else u
            if height + 5120 <= law.MAX_BITS and sum(a*b for a, b in zip(taps, first)):
                attempt["outcome"] = "screen_mismatch"
                continue
        # Reserve an independent full replay on the retained goal.
        cost = setup + 4*rows*(10 if ratio else d+1) + 2*(d+1)
        if method != "transfer":
            cost += 4*rows*(width+1)**2
            # Bound intermediate minor sizes before entering exact elimination.
            if 4*(width+1)*(height + (32 if ratio else 8)) > law.MAX_BITS:
                attempt["outcome"] = "arithmetic_capacity"
                continue
        if cost > report["remaining"]:
            attempt["outcome"] = "work_limit"
            continue
        report["remaining"] -= cost
        attempt["work"] += cost
        if method == "transfer":
            rule = {"taps": problem["stored"][slot]}
        elif ratio:
            rule = fit_ratio(u, d)
        else:
            rule = fit_constant(u, n, d, positions)
        if rule is None:
            attempt["outcome"] = "no_fit"
            continue
        proof = {"format": judge.EVIDENCE, "problem_sha256": law.digest(problem),
                 "scope": problem["scope"], "assumptions": [], "law": rule}
        try:
            verdict = judge.check(problem, proof)
        except law.Rejected as error:
            attempt.update(outcome="rejected", reason=str(error))
            continue
        attempt["outcome"] = verdict["status"]
        report.update(verdict, route=method, evidence=proof)
        return report
    report["reason"] = "no_admitted_route" if not report["attempts"] else "no_checked_candidate"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--strategy", choices=STRATEGIES, default="auto")
    parser.add_argument("--work", type=int, default=law.WORK)
    args = parser.parse_args()
    try:
        report = propose(judge.load(args.problem), {"work": args.work}, args.strategy)
        if report["checked"]:
            with args.out.open("xb") as stream:
                stream.write(law.canonical(report.pop("evidence")))
        print(json.dumps(report, sort_keys=True))
    except (ValueError, RecursionError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
