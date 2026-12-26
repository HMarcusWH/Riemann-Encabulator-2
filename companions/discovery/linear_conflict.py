"""Propose a minimal conflict and the allowed one-edit repairs of an exact linear system (issue #52, U9a).

    python3 -B companions/discovery/linear_conflict.py propose PROBLEM.json --out EVIDENCE.json [--smallest]
    python3 -B companions/discovery/linear_conflict.py recurrence 1,2,9,8,16 --multiplier 2 --out PROBLEM.json

The proposer solves A x = b exactly. On a contradiction it starts from the support of the
left witness y (y A = 0, y b != 0) and runs one deletion pass: a row is dropped only when
the smaller system is still inconsistent, and kept only with a feasible deletion point.
That single pass gives an inclusion-minimal set. Under repair = "rhs_one" every editable
row is tried on the full original system. verification/check_linear_conflict.py replays
the evidence without searching. Standard library only.
"""
import argparse
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = 2_000_000


class WorkLimit(RuntimeError):
    def __init__(self, phase, spent):
        super().__init__(f"work limit reached in {phase} after {spent} units")
        self.phase, self.spent = phase, spent


class Budget:
    def __init__(self, limit=WORK):
        self.limit, self.spent = limit, 0

    def charge(self, units, phase):
        self.spent += units
        if self.spent > self.limit:
            raise WorkLimit(phase, self.spent)


def checker():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_conflict_checker", ROOT / "verification" / "check_linear_conflict.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def solve(A, b, rows, budget, phase):
    """Point of the rows, or a left witness {row: y} with y A = 0 and y b != 0."""
    n = len(A[0]) if A else 0
    work = [(list(A[i]) + [b[i]], {i: Fraction(1)}) for i in rows]
    budget.charge(len(work) * (n + 1), phase)
    pivots, done = [], []
    for col in range(n):
        k = next((t for t in range(len(work)) if work[t][0][col] != 0), None)
        if k is None:
            continue
        row, combo = work.pop(k)
        p = row[col]
        row = [v / p for v in row]
        combo = {r: v / p for r, v in combo.items()}
        budget.charge(len(work) * (n + 1 + len(combo)), phase)
        for t, (other, oc) in enumerate(work):
            f = other[col]
            if f:
                other = [a - f * c for a, c in zip(other, row)]
                merged = dict(oc)
                for r, v in combo.items():
                    merged[r] = merged.get(r, 0) - f * v
                work[t] = (other, {r: v for r, v in merged.items() if v})
        for t, (other, oc) in enumerate(done):
            f = other[col]
            if f:
                other = [a - f * c for a, c in zip(other, row)]
                merged = dict(oc)
                for r, v in combo.items():
                    merged[r] = merged.get(r, 0) - f * v
                done[t] = (other, {r: v for r, v in merged.items() if v})
        done.append((row, combo))
        pivots.append(col)
    for row, combo in work:  # rows reduced to 0 = c
        if row[n] != 0:
            return None, combo
    x = [Fraction(0)] * n
    for (row, _), col in zip(done, pivots):
        x[col] = row[n]
    return x, None


def read(problem):
    c = checker()
    ids, A, b, protected, repair = c.read_problem(problem)
    return c, ids, A, b, protected, repair


def text(q):
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def multiplier(y, ids, b=None):
    """Sparse [id, value] pairs; a left witness is scaled so that y b = -1."""
    if b is not None:
        scale = -1 / sum((v * b[i] for i, v in y.items()), Fraction(0))
        y = {i: v * scale for i, v in y.items()}
    return [[ids[i], text(v)] for i, v in sorted(y.items()) if v]


def propose(problem, limits=None, smallest=False):
    """Evidence for the problem. Never edits the problem."""
    c, ids, A, b, protected, repair = read(problem)
    budget = Budget((limits or {}).get("work", WORK))
    everything = list(range(len(ids)))
    base = {"format": c.EVIDENCE, "problem_sha256": c.digest(problem),
            "scope": "exact rational equations; rows as labelled", "assumptions": []}
    x, y = solve(A, b, everything, budget, "solve")
    if y is None:
        return dict(base, status="consistent", point=[text(v) for v in x]), {"work": budget.spent}
    support = sorted(y)
    deletion_points, status = {}, "inclusion_minimal"
    try:
        for r in list(support):
            rest = [i for i in support if i != r]
            point, witness = solve(A, b, rest, budget, "deletion")
            if witness is not None:
                support = rest  # still inconsistent without r: drop it
            else:
                deletion_points[ids[r]] = [text(v) for v in point]
    except WorkLimit as stop:
        status, interrupted = "conflict_found", stop
    else:
        interrupted = None
    _, y = solve(A, b, support, Budget(), "final witness")
    for r in support:  # prefer a point of the whole system without r, when one exists
        if ids[r] in deletion_points:
            point, _ = solve(A, b, [i for i in everything if i != r], Budget(), "deletion point")
            if point is not None:
                deletion_points[ids[r]] = [text(v) for v in point]
    evidence = dict(base, status=status, conflict={
        "support": [ids[i] for i in support], "multiplier": multiplier(y, ids, b),
        "deletion_points": {k: v for k, v in deletion_points.items() if k in {ids[i] for i in support}}})
    report = {"work": budget.spent}
    if interrupted:
        report["interrupted"] = {"phase": interrupted.phase, "work": interrupted.spent}
    if smallest and status != "inclusion_minimal":
        report["smallest"] = "not attempted: the deletion pass was interrupted"
    elif smallest:
        try:
            found = smallest_conflict(A, b, ids, len(support), budget)
        except WorkLimit as stop:
            found = None
            report["smallest"] = f"not completed: {stop}"
        else:
            if found is None:
                report["smallest"] = "not attempted: more than 4,096 subsets"
        if found is not None:
            rows, points, y_small, deletions = found
            evidence["conflict"] = {"support": [ids[i] for i in rows], "multiplier": multiplier(y_small, ids, b),
                                    "deletion_points": deletions}
            evidence["smallest"] = {"points": points}
    if repair == "rhs_one":
        evidence["repair"] = repairs(A, b, ids, protected, budget)
    return evidence, report


def smallest_conflict(A, b, ids, upper, budget):
    """The first conflict in size order, and points for every subset one row smaller."""
    n = len(ids)
    for size in range(1, upper + 1):
        below = list(combinations(range(n), size - 1))
        if len(below) > 4096:
            return None
        for rows in combinations(range(n), size):
            point, witness = solve(A, b, list(rows), budget, "smallest")
            if witness is None:
                continue
            points = []
            for sub in below:
                p, w = solve(A, b, list(sub), budget, "smallest")
                if w is not None:
                    raise RuntimeError("a smaller conflict appeared after the size scan")
                points.append([text(v) for v in p])
            deletions = {}
            for r in rows:
                p, _ = solve(A, b, [i for i in rows if i != r], budget, "smallest")
                deletions[ids[r]] = [text(v) for v in p]
            return list(rows), points, witness, deletions
    return None


def repairs(A, b, ids, protected, budget):
    n = len(A[0])
    everything = list(range(len(ids)))
    locations = []
    for i in everything:
        if ids[i] in protected:
            continue
        rest = [k for k in everything if k != i]
        x, y = solve(A, b, rest, budget, "repair")
        if y is not None:
            locations.append({"id": ids[i], "status": "excluded", "witness": multiplier(y, ids, b)})
            continue
        value = sum((a * v for a, v in zip(A[i], x)), Fraction(0))
        # Is a_i in the row span of the other rows? Solve lambda A_rest = a_i.
        At = [[A[k][j] for k in rest] for j in range(n)]
        lam, _ = solve(At, list(A[i]), list(range(n)), budget, "uniqueness")
        if lam is not None:
            uniqueness = {"kind": "row_span", "lambda": [[ids[rest[t]], text(v)] for t, v in enumerate(lam) if v]}
        else:
            # A direction d with A_rest d = 0 and a_i d = 1 moves the forced value.
            rows = [list(A[k]) for k in rest] + [list(A[i])]
            d, _ = solve(rows, [Fraction(0)] * len(rest) + [Fraction(1)], list(range(len(rows))), budget, "free")
            uniqueness = {"kind": "free", "second_point": [text(u + v) for u, v in zip(x, d)]}
        locations.append({"id": ids[i], "status": "repairable", "point": [text(v) for v in x],
                          "value": text(value), "uniqueness": uniqueness})
    repaired = [loc for loc in locations if loc["status"] == "repairable"]
    if not repaired:
        verdict = "no_allowed_repair"
    elif len(repaired) == 1 and repaired[0]["uniqueness"]["kind"] == "row_span":
        verdict = "unique_repair"
    else:
        verdict = "alternatives"
    return {"mode": "rhs_one", "locations": locations, "verdict": verdict}


def recurrence_problem(observations, multiplier_value, protected_windows=True):
    """Observations o_k = obs_k (editable) and windows o_(k+1) - m o_k = 0 (protected).

    A shared observation is one variable, so an edit to it changes every window it enters.
    """
    m = Fraction(multiplier_value)
    rows = [{"id": f"obs{k}", "coefficients": [[k, 1]], "rhs": v} for k, v in enumerate(observations)]
    for k in range(len(observations) - 1):
        rows.append({"id": f"win{k}", "coefficients": [[k, text(-m)], [k + 1, 1]], "rhs": 0})
    protected = [r["id"] for r in rows if r["id"].startswith("win")] if protected_windows else []
    residuals = [observations[k + 1] - m * observations[k] for k in range(len(observations) - 1)]
    return {"format": "encabulator/linear-conflict-problem-v1", "columns": len(observations), "rows": rows,
            "protected": protected, "repair": "rhs_one"}, [text(r) for r in residuals]


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("propose")
    p.add_argument("problem", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--smallest", action="store_true", help="also prove the smallest cardinality, if feasible")
    r = sub.add_parser("recurrence")
    r.add_argument("observations")
    r.add_argument("--multiplier", required=True)
    r.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.command == "recurrence":
        problem, residuals = recurrence_problem([int(v) for v in a.observations.split(",")], a.multiplier)
        a.out.open("xb").write(canonical(problem))
        print(json.dumps({"residuals": residuals, "out": str(a.out)}))
        return 0
    c = checker()
    problem = c.strict_load(a.problem.read_bytes())
    evidence, report = propose(problem, smallest=a.smallest)
    replay = c.check(problem, evidence)  # never publish unchecked evidence
    with a.out.open("xb") as stream:
        stream.write(canonical(evidence))
    print(json.dumps({"replay": replay, **report}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
