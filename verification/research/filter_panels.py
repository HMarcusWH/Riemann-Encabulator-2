"""Replay the two field experiments on generated inputs. Requires NumPy and SciPy."""
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "companions/discovery"), str(ROOT / "verification")]

from check_proof_v1 import replay
from qa.integration.filter import regenerate
from strategy.check import admit
from strategy.engine import solve
from analysis.positive_real import encode_optimum
from analysis.positive_real_lp import recover

# Require every previously certified instance. Extra successful searches are welcome.
# The historical 9/8 targets come directly from the independent pinned inventory.
RATIOS = {
    (33, 32): {16: "0", 32: "0", 128: "19", 256: "0", 512: "1"},
    (17, 16): {16: "0", 32: "0", 64: "1", 512: "2", 1024: "21", 4096: "2798522/6367"},
    (13, 12): {16: "0", 32: "0"},
    (9, 8): {},
    (7, 6): {16: "4", 32: "37/2", 64: "313/6", 128: "55290/493"},
    (6, 5): {16: "1", 32: "47/4", 64: "75/11"},
    (5, 4): {16: "0", 32: "0", 64: "0", 128: "4", 256: "9", 512: "467/5",
             1024: "24542/43", 2048: "5331257/1592"},
}


def check(condition, case):
    if not condition:
        raise ValueError(f"field regression at {case}")


def verify(problem, witness, value):
    goal = dict(type="positiveRealFilterOptimum", value=value,
                problemSha256=hashlib.sha256(regenerate.wire(problem)).hexdigest())
    packet = encode_optimum(problem, witness, goal)
    check(replay(json.loads(packet), goal, allow_filter=True) == goal, goal)
    return hashlib.sha256(packet).hexdigest()


def small():
    rng = random.Random(20261215)
    proofs = hashlib.sha256()
    for i in range(1000):
        matrix = [(rng.randint(-25, 25), rng.randint(-25, 25)) for _ in range(rng.randint(3, 16))]
        # The degree-one feasible set is [-1,1]. Check every affine breakpoint.
        x = {Q(-1), Q(1)} | {Q(-c, m) for c, m in matrix if m and abs(c) <= abs(m)}
        value = min(sum(max(0, s*(c+m*t)) for c, m in matrix) for s in (-1, 1) for t in x)
        p = regenerate.problem(matrix)
        request = dict(p, dimension=2)
        result = solve(request, "auto", 2_000_000, 12_288, policy="research")
        check(result["status"] == "verified" and result["result"]["value"] == str(value), i)
        evidence = result["evidence"]
        check(admit(request, evidence)["result"] == result["result"], i)
        proofs.update(bytes.fromhex(verify(p, evidence["proof"]["certificate"], str(value))))
    return dict(seed=20261215, verified=1000, orderedProofDigestsSha256=proofs.hexdigest())


def scales():
    pinned = json.loads((ROOT / "qa/integration/filter/expected.json").read_bytes())
    check(set(pinned) == set(map(str, range(4, 13))), "historical cases")
    records = []
    for (u, v), expected in RATIOS.items():
        table = regenerate.cells(4096, u, v)
        for exponent in range(4, 13):
            h = 1 << exponent
            matrix = regenerate.coefficients(table, exponent)
            problem = regenerate.problem(matrix)
            answer = recover(matrix)
            case = dict(height=h, ratio=f"{u}/{v}", status=answer["status"], attempts=answer["attempts"])
            required = pinned[str(exponent)]["goal"]["value"] if (u, v) == (9, 8) else expected.get(h)
            if answer["status"] == "verified":
                value = answer["goal"]["value"]
                check(required is None or value == required, case)
                case.update(value=value, proofSha256=verify(problem, answer["witness"], value))
            else:
                check(required is None and answer["status"] == "open" and
                      "witness" not in answer and "goal" not in answer, case)
            records.append(case)
    return records


if __name__ == "__main__":
    print(json.dumps(dict(small=small(), scales=scales()), indent=2, sort_keys=True))
