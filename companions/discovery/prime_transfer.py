"""Generate bounded single-prime transfer pilots and search via the linear proposer."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "verification"))
from check_prime_transfer import matrices, check_prime_transfer
from translate_rank import propose


def pilot(m, quadratic=False):
    return dict(model="Q(t)/single-prime-transfer-v1", weight=m, n=2,
                prime=[-2, 0, 1] if quadratic else [-2, 1],
                surface=[2, 3, 5, 7], dictionary=[[11, 13, 17, 19], [2, 3, 5, 7]])


def solve(goal):
    A, T, geometry = matrices(goal)
    case, r = propose(A, T, 2, 1)
    evidence = dict(A=A, T=T, geometry=geometry)
    if r < 2:
        w = evidence["witness"] = case["witness"]
        # The two translates have disjoint support and identical dictionaries.
        if r == 0:
            evidence["dependence"] = dict(a=[[0, "1"]], x=w["X"][0])
    return evidence, check_prime_transfer(goal, evidence)


if __name__ == "__main__":
    for m in (3, 4):
        for quadratic in (False, True):
            print(solve(pilot(m, quadratic))[1])
