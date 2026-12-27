"""Compare paired planner calls with independent rational elimination on 240 models.

Run from the checkout with the installed wheel and its native bridge configured:
    python -IB companions/mcp/tests/audit_recurrence.py

The fixed seed covers dimensions 1–5 and entries from -2 through 2. Each model
gets a random budget and a full direct scan. These are finite controls.
"""

from collections import Counter
from fractions import Fraction
import json
from random import Random

from encabulator_mcp.backends import configure
from encabulator_mcp.recurrence_planner import native_plan_recurrence


def oracle(matrix, state, output):
    """Find the first dependent shifted column. The n shifts suffice by Cayley–Hamilton."""
    n = len(state)
    terms = []
    for _ in range(2 * n):
        terms.append(sum(a * b for a, b in zip(output, state)))
        state = [sum(a * b for a, b in zip(row, state)) for row in matrix]
    for degree in range(n + 1):
        rows = [list(map(Fraction, terms[i:i + degree + 1])) for i in range(n)]
        for j in range(degree):
            pivot = next(k for k in range(j, n) if rows[k][j])
            rows[j], rows[pivot] = rows[pivot], rows[j]
            rows[j] = [x / rows[j][j] for x in rows[j]]
            for k in range(n):
                if k != j:
                    rows[k] = [x - rows[k][j] * y for x, y in zip(rows[k], rows[j])]
        if not any(row[-1] for row in rows[degree:]):
            return [str(-row[-1]) for row in rows[:degree]] + ["1"]
    raise AssertionError("no relation through the state dimension")


def audit(seed=50126):
    rng = Random(seed)
    totals = {"restricted": Counter(), "full": Counter()}
    for index in range(240):
        n = rng.randint(1, 5)

        def vector():
            return [rng.randint(-2, 2) for _ in range(n)]

        matrix, state, output = [vector() for _ in range(n)], vector(), vector()
        taps = oracle(matrix, state, output)
        target = dict(matrix=[list(map(str, row)) for row in matrix],
                      initial=list(map(str, state)), output=list(map(str, output)))
        source = dict(id="doubling", model=dict(matrix=[["2"]], initial=["1"], output=["1"]),
                      taps=["-2", "1"], transform=("filter", "support")[index % 2])
        restricted = rng.randint(0, n + 2), rng.randint(2, 2*n + 3), rng.randint(1, 2*n + 4)
        for mode, (cap, count, budget) in (("restricted", restricted), ("full", (n, 2*n, n + 1))):
            result = native_plan_recurrence(target, cap, count, source=source, fit_budget=budget, compare=True)
            direct = result["comparison"]["direct"]
            affordable = len(taps) <= min(cap + 1, budget, 1 + count // 2)
            for arm in (result, direct):
                work = arm["work"]
                if (not 0 <= work["systems"] <= budget or work["remaining"] != budget - work["systems"]
                        or (arm["checked"] and (arm["taps"] != taps or len(taps) > cap + 1))
                        or (affordable and not arm["checked"])):
                    raise AssertionError((seed, index, mode, target, taps, arm))
            if direct["checked"] and not result["checked"]:
                raise AssertionError((seed, index, mode, "transfer lost a direct solution"))
            totals[mode][result["comparison"]["outcome"]] += 1
    return dict(seed=seed, models=240, trials=480, outcomes=totals)


if __name__ == "__main__":
    configure()
    print(json.dumps(audit(), sort_keys=True))
