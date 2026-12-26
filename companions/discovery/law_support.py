"""Propose the fewest-term monic law of one integer orbit, with a certificate of optimality (issue #52, U6a).

    python3 -B companions/discovery/law_support.py PROBLEM.json --out EVIDENCE.json

Candidates are enumerated by term count, then degree, then lexicographic support. At degree
d the moment columns are D_i = (u[i], ..., u[i + n - 1]) with u[k] = c A^k x, computed once
for all degrees. Each support S that contains d is either excluded by a row met once, a
left witness y with y D_S = e_d, or (over Z) a unique nonintegral solution; otherwise its
kernel gives the winner. The exclusions are kept, so verification/check_law_support.py can
replay the claim "no cheaper law" without searching. A work limit returns the cheapest
known law and the proven lower bound, with optimality unresolved.
"""
import argparse
from fractions import Fraction
from itertools import combinations
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
WORK = 2_000_000


class WorkLimit(RuntimeError):
    def __init__(self, phase, spent):
        super().__init__(f"work limit reached in {phase} after {spent} units")
        self.phase, self.spent = phase, spent


def checker():
    spec = importlib.util.spec_from_file_location("_law_checker", ROOT / "verification" / "check_law_support.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def text(q):
    q = Fraction(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def solve(rows, rhs):
    """One solution of rows x = rhs over Q, or None. Also returns the pivot columns."""
    m = len(rows[0]) if rows else 0
    a = [[Fraction(v) for v in r] + [Fraction(b)] for r, b in zip(rows, rhs)]
    pivots, r = [], 0
    for col in range(m):
        p = next((i for i in range(r, len(a)) if a[i][col]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        a[r] = [v / a[r][col] for v in a[r]]
        for i in range(len(a)):
            if i != r and a[i][col]:
                f = a[i][col]
                a[i] = [v - f * w for v, w in zip(a[i], a[r])]
        pivots.append(col)
        r += 1
    if any(row[m] for row in a[r:]):
        return None, pivots
    x = [Fraction(0)] * m
    for i, col in enumerate(pivots):
        x[col] = a[i][m]
    return x, pivots


def independent_rows(cols_matrix):
    """Rows of a full-column-rank matrix giving a nonzero square minor, or None."""
    k = len(cols_matrix[0]) if cols_matrix else 0
    if k == 0:
        return []
    chosen, basis = [], []
    for r, row in enumerate(cols_matrix):
        trial = basis + [row]
        _, pivots = solve([list(col) for col in zip(*trial)], [0] * k)  # rank of the chosen rows
        if len(pivots) == len(trial):
            basis, chosen = trial, chosen + [r]
            if len(chosen) == k:
                return chosen
    return None


def integral_point(matrix, rhs, budget):
    """Integer diagonalization. Return a point or a modular left obstruction."""
    m,k=len(matrix),len(matrix[0])
    rows=[list(r)+[v]+[int(i==j) for j in range(m)] for i,(r,v) in enumerate(zip(matrix,rhs))]
    change=[[int(i==j) for j in range(k)] for i in range(k)]
    work=0
    def charge(values):
        nonlocal work
        work+=len(values)
        if work>budget or any(abs(x).bit_length()>13500 for x in values):
            raise WorkLimit("lattice",work)
    rank=0
    for i in range(min(m,k)):
        pivot=next(((r,c) for r in range(i,m) for c in range(i,k) if rows[r][c]),None)
        if pivot is None:
            break
        r,c=pivot
        rows[i],rows[r]=rows[r],rows[i]
        for a in rows+change:
            a[i],a[c]=a[c],a[i]
        # Each restart strictly decreases the nonzero pivot in absolute value.
        while True:
            for j in range(i+1,m):
                if rows[j][i]:
                    q=rows[j][i]//rows[i][i]
                    rows[j]=[a-q*b for a,b in zip(rows[j],rows[i])]
                    charge(rows[j])
                    if rows[j][i]:
                        rows[j],rows[i]=rows[i],rows[j]
                        break
            else:
                for j in range(i+1,k):
                    if rows[i][j]:
                        q=rows[i][j]//rows[i][i]
                        for a in rows+change:
                            a[j]-=q*a[i]
                        charge([a[j] for a in rows+change])
                        if rows[i][j]:
                            for a in rows+change:
                                a[i],a[j]=a[j],a[i]
                            break
                else:
                    break
        rank+=1
        modulus=abs(rows[i][i])
        if rows[i][k]%modulus:
            return None, [str(modulus),[str(a%modulus) for a in rows[i][k+1:]]],work
    z=[rows[i][k]//rows[i][i] for i in range(rank)]
    answer=[sum(a*b for a,b in zip(row,z)) for row in change]
    charge(answer)
    if any(sum(a*b for a,b in zip(r,answer))!=v for r,v in zip(matrix,rhs)):
        raise ValueError("the lattice input must be rationally consistent")
    return answer,None,work


def propose(problem, limits=None):
    c = checker()
    A, out, x, cap, terms, domain = c.read_problem(problem)
    n = len(A)
    u = c.orbit_data(A, out, x, cap, problem["scope"])
    limit = (limits or {}).get("work", WORK)
    spent = 0
    cols = {d: [c.column(u, n, i) for i in range(d + 1)] for d in range(cap + 1)}
    live = {d: [i for i in range(d + 1) if any(cols[d][i])] for d in range(cap + 1)}
    exclusions = [{"degree": d, "through": 0, "records": [], "counts": []} for d in range(cap + 1)]
    base = {"format": c.EVIDENCE, "problem_sha256": c.digest(problem),
            "scope": problem["scope"], "assumptions": []}
    incumbent = cheap_incumbent(u, n, cap, terms, domain, c)

    def finish(status, winner=None, interrupted=None):
        doc = dict(base, status=status, exclusions=exclusions)
        if winner:
            doc["winner"] = winner
        if interrupted:
            doc["interrupted"] = interrupted
        return doc

    for k in range(1, terms + 1):
        for d in range(cap + 1):
            if k > d + 1:
                continue
            record = exclusions[d]
            if d not in live[d]:  # t^d annihilates the orbit: a one-term law
                return finish("optimal", winner(d, [Fraction(0)] * d + [Fraction(1)]))
            mark, tested = len(record["records"]), 0

            def unfinished():  # a level is recorded only when complete
                del record["records"][mark:]
            for subset in combinations(live[d], k):
                if d not in subset:
                    continue
                tested += 1
                spent += n * k * k + n
                if spent > limit:
                    unfinished()
                    return interrupted_result(finish, incumbent, "search", spent)
                lonely = c.single_row(cols[d], subset)
                if lonely is not None:
                    record["records"].append(["single", lonely])
                    continue
                # Is e_d (restricted to S) in the row space of D_S? Solve y D_S = e_S.
                rows = [[cols[d][i][r] for r in range(n)] for i in subset]
                y, _ = solve(rows, [1 if i == d else 0 for i in subset])
                if y is not None:
                    record["records"].append(["span", [[r, text(v)] for r, v in enumerate(y) if v]])
                    continue
                # Otherwise some kernel vector of D_S has v_d = 1: the monic solution on S.
                rest = [i for i in subset if i != d]
                system = [[cols[d][i][r] for i in rest] for r in range(n)]
                sol, pivots = solve(system, [-cols[d][d][r] for r in range(n)])
                taps = [Fraction(0)] * (d + 1)
                taps[d] = Fraction(1)
                for i, v in zip(rest, sol):
                    taps[i] = v
                if domain == "Q" or all(t.denominator == 1 for t in taps):
                    unfinished()
                    return finish("optimal", winner(d, taps))
                if len(pivots) == len(rest):  # unique, and not integral
                    record["records"].append(["unique", {"rows": independent_rows(system),
                                                         "taps": [text(t) for t in taps]}])
                    continue
                try:
                    point, obstruction, work = integral_point(system, [-a for a in cols[d][d]], limit-spent)
                except WorkLimit as error:
                    unfinished()
                    return interrupted_result(finish, incumbent, error.phase, spent+error.spent)
                spent += work
                if point is None:
                    record["records"].append(["modular", obstruction])
                    continue
                unfinished()
                for i, v in zip(rest,point):
                    taps[i]=Fraction(v)
                return finish("optimal", winner(d,taps))
            record["counts"].append(tested)
            record["through"] = k
    return finish("excluded_through")


def interrupted_result(finish, incumbent, phase, spent):
    interrupted = {"phase": phase, "work": spent}
    if incumbent:
        return finish("best_known", incumbent, interrupted)
    return finish("open", None, interrupted)


def winner(d, taps):
    return {"degree": d, "support": [i for i, t in enumerate(taps) if t], "taps": [text(t) for t in taps]}


def cheap_incumbent(u, n, cap, terms, domain, c):
    """The lowest-degree law within the caps, if one exists: a fallback when the search stops."""
    columns = [c.column(u,n,i) for i in range(cap+1)]
    for d in range(cap + 1):
        system = [[columns[i][j] for i in range(d)] for j in range(n)]
        sol, _ = solve(system, [-columns[d][j] for j in range(n)]) if d else (
            ([], []) if not any(columns[0]) else (None, []))
        if sol is None:
            continue
        taps = [Fraction(v) for v in sol] + [Fraction(1)]
        if sum(1 for t in taps if t) <= terms and (domain == "Q" or all(t.denominator == 1 for t in taps)):
            return winner(d, taps)
        return None
    return None


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("problem", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    c = checker()
    problem = c.strict_load(a.problem.read_bytes())
    evidence = propose(problem)
    replay = c.check(problem, evidence)
    with a.out.open("xb") as stream:
        stream.write(canonical(evidence))
    print(json.dumps(replay, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
