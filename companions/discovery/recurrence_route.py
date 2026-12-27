"""Select a recurrence proposal by scope. Keep routing diagnostics separate from the checked law."""

import argparse
import importlib.util
import json
from fractions import Fraction
from math import gcd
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


def _scan_cost(n, degree, setup):
    # At most d(d+1)/2 eliminations on n+d+1 entries, plus initialization,
    # normalization and one independent replay at the largest allowed degree.
    return (2*(n+degree+1)*(degree+1)*(degree+2)
            + setup + 4*n*(degree+1) + 2*(degree+1))


def _schedule(problem, n, length, strategy, height, setup, remaining):
    """Protect one complete model scan whenever its worst-case cost fits."""
    ordinary = routes(problem, n, length)
    cap = min(n, problem["degree_cap"])
    scan = _scan_cost(n, cap, setup)
    if (strategy != "auto" or not n or scan > remaining
            or 4*(cap+1)*(height+8) > law.MAX_BITS):
        yield from ordinary
        return
    # Retain short, cheap hints when they cost less than the scan and cannot
    # consume its reserve. A large bank otherwise pays for many repeated fits.
    hints = [row for row in ordinary if row[0] in ("transfer", "support") and row[1] <= cap]
    refits = sum(setup + 4*n*(len(powers)**2 + d+1) + 2*(d+1)
                 for method, d, _, powers in hints if method == "support")
    screens = sum(setup + (4*n+6)*(d+1) for method, d, _, _ in hints if method == "transfer")
    if refits < scan and screens + refits + scan <= remaining:
        yield from hints
    direct = "observable" if problem["scope"] == "all_states" else "hankel"
    yield direct, cap, None, None


def _first_relation(u, n, cap):
    """Eliminate integer columns once, carrying their coordinates to recover taps."""
    basis = []
    for i in range(cap + 1):
        # A model column is c A^i for all states, or n scalar shifts for one state.
        row = law.column(u, n, i) + [0]*i + [1] + [0]*(cap-i)
        for pivot, other in basis:
            if row[pivot]:
                a, b = other[pivot], row[pivot]
                row = [a*x - b*y for x, y in zip(row, other)]
                divisor = gcd(*row)
                row = [x // divisor for x in row]
                if any(x.bit_length() > law.MAX_BITS for x in row):
                    raise ArithmeticError("model scan exceeded bit capacity")
        pivot = next((k for k in range(n) if row[k]), None)
        if pivot is None:
            return {"taps": [law.text(Fraction(x, row[n+i])) for x in row[n:n+i+1]]}
        basis.append((pivot, row))
    return None


def _integer_fit(matrix, rhs):
    """Solve integral sample equations over Q, leaving free coordinates zero.

    Eliminate below each pivot without fractions. Primitive rows stay within
    the minor bound charged before each fit. Only back substitution needs Q.
    """
    width = len(matrix[0])
    rows = [r + [b] for r, b in zip(matrix, rhs, strict=True)]
    pivots = []
    for col in range(width):
        k = len(pivots)
        lead = next((i for i in range(k, len(rows)) if rows[i][col]), None)
        if lead is None:
            continue
        rows[k], rows[lead] = rows[lead], rows[k]
        pivot = rows[k]
        for i in range(k+1, len(rows)):
            row = rows[i]
            if not row[col]:
                continue
            tail = [pivot[col]*row[j] - row[col]*pivot[j] for j in range(col+1, width+1)]
            divisor = gcd(*tail)
            if divisor > 1:
                tail = [v//divisor for v in tail]
            row[col:] = [0] + tail
        pivots.append(col)
    if any(row[-1] for row in rows[len(pivots):]):
        return None
    result = [Fraction(0)] * width
    for i in reversed(range(len(pivots))):
        col, row = pivots[i], rows[i]
        value = Fraction(row[-1]) - sum(row[j]*result[j] for j in range(col+1, width))
        result[col] = value / row[col]
    return result


def fit_constant(u, n, d, positions):
    rows = n or len(u)-d
    cols = [law.column(u, rows, i) for i in positions]
    matrix = [list(row) for row in zip(*cols[:-1])] if len(cols) > 1 else [[] for _ in range(rows)]
    rhs = [-x for x in cols[-1]]
    if not n and all(type(x) is int for x in u):
        result = _integer_fit(matrix, rhs)
    else:
        result, _ = solver.solve(matrix, rhs)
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
    rhs = [b * i**degree for i, b in enumerate(u[1:])]
    result = _integer_fit(matrix, rhs) if all(type(x) is int for x in u) else solver.solve(matrix, rhs)[0]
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
    if not n and all(x.denominator == 1 for x in u):
        u = [x.numerator for x in u]
    cap = problem["degree_cap"]
    schedule = _schedule(problem, n, len(u), strategy, height, setup, report["remaining"])
    for method, d, slot, positions in schedule:
        if strategy not in ("auto", method):
            continue
        scan = positions is None
        if (strategy == "auto" and not scan and method in ("observable", "hankel")
                and d == problem.get("fixed_order", min(1, cap))):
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
        if scan:
            cost = _scan_cost(n, d, setup)
            attempt["scan_through"] = d
        elif method != "transfer":
            width = 4+d if ratio else len(positions)-1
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
        elif scan:
            try:
                rule = _first_relation(u, n, d)
            except ArithmeticError:
                attempt["outcome"] = "arithmetic_capacity"
                continue
            if rule is not None:
                attempt["degree"] = len(rule["taps"]) - 1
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
