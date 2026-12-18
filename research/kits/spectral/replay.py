"""Reproduce the spectral kit with Python 3.12 and no third-party packages."""

from copy import deepcopy
from fractions import Fraction as Q
import importlib.util
from itertools import product
import json
from pathlib import Path
from random import Random


HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parents[2] / "companions" / "discovery" / "analysis"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = load(ANALYSIS / "minrank.py")
kit = load(HERE / "spectrum.py")


def expect(condition, message):
    if not condition:
        raise AssertionError(message)


def original():
    """Compare directly to the repository's existing proposer and verifier."""
    goals = base.samples()
    for n in range(1, 9):
        for p, a, t, f in product(range(n + 1), ["0", "1", "3/2", "4"],
                                  ["-1", "0", "1", "3", "7/3"], ["0", "1/2", "1", "3", "5"]):
            goals.append(dict(kind="hidden-rank", n=n, p=p, a=a, T=t, F=f))
    for raw in goals:
        old = base.verify(raw, base.propose(raw))
        goal = dict(n=raw["n"], p=raw["p"], a=raw["a"], T=raw["T"],
                    budget=raw["F"], power=2, other=[], tail="0")
        rank = kit.verify(goal, kit.propose(goal))
        expect((rank is not None) == old["feasible"], "original feasibility")
        expect(rank == old.get("minimum_rank"), "original minimum")
    return len(goals)


def all_subsets(n, p, total, groups):
    """Slow reference. Enumerate *every* subset and walk by steepest chord."""
    constraints = {0: Q(0), n: total}
    for selected in product((False, True), repeat=len(groups)):
        k, bound = p, total
        for take, (r, cap) in zip(selected, groups):
            if take:
                k += r
            elif r:
                bound -= cap
        if k <= n:
            constraints[k] = max(constraints.get(k, Q(0)), bound)
    if constraints[0] > 0:
        return None
    rates = []
    x, y = 0, Q(0)
    while x < n:
        slope, j = max(((b - y) / (k - x), k) for k, b in constraints.items() if k > x)
        rates += [slope] * (j - x)
        x, y = j, constraints[j]
    return rates


def check_slots(n, p, total, groups, rates):
    """Build a Schur–Horn diagonal independently by scalar water filling."""
    if rates is None:
        expect(p == 0 and sum(b for r, b in groups if r) < total, "false trace shortage")
        return
    caps = sorted([total] * p + [b / r for r, b in groups if r for _ in range(r)])
    left = total
    values = []
    for j, cap in enumerate(caps):
        allocated = min(cap, left / (len(caps) - j))
        values.append(allocated)
        left -= allocated
    expect(left == 0 and len(rates) == n and sum(rates) == total, "trace mismatch")
    values.reverse()
    for k in range(1, max(n, len(caps)) + 1):
        expect(sum(rates[:k]) >= sum(values[:k]), "Schur–Horn prefix")


def extended():
    rng = Random(231218)
    count = 0
    for _ in range(256):
        n = rng.randint(1, 8)
        p = rng.randint(0, n)
        a = Q(rng.randrange(9), rng.randint(1, 4))
        total = Q(rng.randrange(15), rng.randint(1, 3))
        tail = Q(rng.randrange(4), 3)
        extra = [(rng.randint(0, n), Q(rng.randrange(10), rng.randint(1, 4)))
                 for _ in range(rng.randrange(5))]
        power = rng.choice([1, 2, 3, 4, 8, 16])
        budget = Q(rng.randrange(50), rng.randint(1, 5))
        goal = dict(n=n, p=p, a=str(a), T=str(total), tail=str(tail), power=power,
                    budget=str(budget), other=[[r, str(b)] for r, b in extra])
        answer = None
        for rank in range(n + 1):
            groups = [(rank, a), (n, tail)] + extra
            ref = all_subsets(n, p, total, groups)
            check_slots(n, p, total, groups, ref)
            runs = kit.envelope(n, p, total, [(r, b) for r, b in groups if r])
            got = None if runs is None else [x for width, x in runs for _ in range(width)]
            expect(got == ref, "all-subsets disagreement")
            if ref is not None and sum(x**power for x in ref) <= budget and answer is None:
                answer = rank
            count += 1
        expect(kit.verify(goal, kit.propose(goal)) == answer, "rank search mismatch")
    return count


def reject(goal, proof):
    try:
        kit.verify(goal, proof)
    except ValueError:
        return 1
    raise AssertionError("incorrect receipt accepted")


def examples():
    records = json.loads((HERE / "examples.json").read_text(encoding="utf-8"))
    results = {"original": 3, "leak": 1, "multiple": 2, "cubic": 3,
               "overcomplete": 1, "incompatible": None,
               "original_billion": 999900, "leak_billion": 980001}
    expect(records.keys() == results.keys(), "example coverage")
    rejected = 0
    for name, rank in results.items():
        goal, proof = records[name]["goal"], records[name]["proof"]
        expect(kit.verify(goal, proof) == rank, "recorded result")
        expect(kit.propose(goal) == proof, "regeneration changed")
        print(name, "infeasible" if rank is None else rank)
        for key in ("attain", "exclude"):
            changed = deepcopy(proof)
            changed[key] = [] if proof[key] else "trace"
            rejected += reject(goal, changed)
        rejected += reject(goal, dict(proof, rank=True))
    goal, proof = records["leak"]["goal"], records["leak"]["proof"]
    # Preserve the trace but violate the forced first prefix.
    rejected += reject(goal, dict(proof, attain=[[4, "3"]]))
    # Feasible under the trace constraints, yet too peaked to be a least spectrum.
    rejected += reject(goal, dict(proof, attain=[[1, "8"], [1, "3"], [1, "3/4"], [1, "1/4"]]))
    rejected += reject(dict(goal, tail="0"), proof)
    rejected += reject(dict(goal, budget="367/3"), proof)  # predecessor feasible at equality
    return rejected


def inverse():
    comparisons = 0
    for n in range(1, 8):
        for p in range(n + 1):
            for r in range(n - p + 1):
                for a, t, f, tail in product([Q(0), Q(1), Q(9, 4)], [Q(0), Q(3)],
                                              [Q(0), Q(3, 2), Q(5), Q(9)],
                                              [Q(0), Q(1, 3), Q(2)]):
                    groups = [(n, tail)] + ([(r, a)] if r else [])
                    profile = kit.envelope(n, p, t, groups)
                    feasible = profile is not None and sum(k * x**2 for k, x in profile) <= f
                    expect(feasible == kit.permits_tail(n, p, r, a, t, f, tail),
                           "inverse tail disagreement")
                    comparisons += 1
    # Rational brackets around 6 - 4 sqrt(2), using only integer arithmetic.
    lo, hi = Q(343145, 10**6), Q(343146, 10**6)
    expect((6 - lo)**2 > 32 > (6 - hi)**2, "incorrect bracket")
    for tail, allowed in ((lo, False), (hi, True)):
        expect(kit.permits_tail(4, 1, 1, 3, 12, 84, tail) == allowed, "inverse bracket")
        goal = dict(n=4, p=1, a="3", T="12", tail=str(tail), power=2, budget="84", other=[])
        rank = kit.verify(goal, kit.propose(goal))
        expect((rank <= 1) == allowed, "forward bracket")
    return comparisons


def main():
    print("Mutations rejected", examples())
    print("Inverse leakage comparisons", inverse())
    print("Original hidden-rank cases checked", original())
    print("Capacities checked against all subsets and scalar slots", extended())


if __name__ == "__main__":
    main()
