"""Finite solver with a corrected cache policy alongside the frozen experiment."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CA = HERE.parents[1] / "accumulation/ca"


def load(name):
    spec = importlib.util.spec_from_file_location("ca_" + name, CA / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pending(solved, added):
    # A previous optimum can be retained iff its witness is still feasible.
    return [row for row, (_, candidate, _) in solved.items()
            if abs(D.dot(candidate, added)) > 1]


def solve(rule, r, mode):
    cuts = D.initial(rule, r)
    todo = D.functionals(r, mode)
    solved = {}
    for _ in range(50):
        columns = list(cuts)
        matrix = D.np.array(columns, dtype=float)
        for row in todo:
            solved[row] = D.lp(row, columns, matrix)
        winner = max(solved, key=lambda row: solved[row][0])
        value, candidate, _ = solved[winner]
        worst, word = D.separate(rule, r, candidate)
        if worst == 1:
            upper = {",".join(D.ds(row)): [[cuts[columns[i]], str(q)] for i, q in dual.items()]
                     for row, (_, _, dual) in solved.items()}
            return dict(rule=rule, r=r, limit=36*r, mode=mode, constant=str(value),
                        upper=upper, witness=D.ds(candidate), tight=",".join(D.ds(winner)))
        added = D.defect(word, rule, r)
        require(worst > 1 and added not in cuts, "duplicate or invalid cut")
        cuts[added] = word
        todo = pending(solved, added)
        require(winner in todo, "winner must be recomputed")
    raise ArithmeticError("cut limit reached")


def replay():
    raw = (CA / "discover.py").read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == (CA / "SEARCH.sha256").read_text().split()[0],
            "historical proposer changed")
    # Deterministic regression, independent of the installed LP pivot order.
    entries = {"top": (3, [3], {}), "lower": (2, [2], {}), "valid": (1, [1], {})}
    require(pending(entries, [1]) == ["top", "lower"], "stale lower-scoring solution")
    original = json.loads((CA / "certificates.json").read_bytes())
    require(len(original) == 14, "finite cases missing")
    for goal in [*original, dict(rule=35, r=4, mode="anchored", constant="22/3")]:
        result = solve(goal["rule"], goal["r"], goal["mode"])
        V.accept(result)
        require(result["constant"] == goal["constant"], "incorrect optimum")
    print("Finite stability: 14 original optima, Rule 35 at width four = 22/3, cache control passed")


if not __debug__:
    raise RuntimeError("Run with assertions enabled for the archived LP proposer")
D, V = load("discover"), load("verify")
if __name__ == "__main__":
    replay()
