"""Independent finite checks of the integral benchmark and its residual."""
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
SPEC = spec_from_file_location("coordinator", ROOT/"companions/discovery/composition.py")
c = module_from_spec(SPEC)
SPEC.loader.exec_module(c)
review = c.v.load("check_solver")
limits = dict(max_attempts=1, max_bits=65536, construct_work=10000000, replay_work=100000)


def verify(native, goal, scope):
    objective = dict(conclusion={"decided": True}, scope=scope,
                     allowed_assumptions=[])
    if "method" in goal:
        objective["conclusion"] = {"type":goal["method"]}
    request = dict(goal=goal, objective=objective, mode="auto", limits=limits)
    result = native("solver", "solve", request)
    claim, _ = review.check(goal, result["evidence"])
    if not result["objective_met"] or claim != result["conclusion"]:
        raise ValueError(f"unverified {goal}")
    return claim


def homology(native, size, columns, ring):
    d = [["0"]*size + list(map(str, col)) for col in columns] + [["0"]*(2*size)]*size
    goal = dict(format="encabulator/solver-goal-v1", kind="chain.homology", method="based_homology",
                ring=ring, complex=dict(grading="cochain", degrees=[0]*size+[1]*size, d=d))
    claim = verify(native, goal, "finite_complex")
    if ring == "Z":
        wanted = [dict(degree=i, group=dict(free=0, torsion=["2"] if i else [])) for i in (0, 1)]
        if claim["groups"] != wanted:
            raise ValueError("integral torsion lost")
    elif claim["dimension"] != 0:
        raise ValueError("rational complex should be acyclic")


def member(native, columns, values, ring):
    def sparse(v):
        return [[f"c{i}", str(x)] for i,x in enumerate(v) if x]
    goal = dict(format="encabulator/solver-goal-v1", kind="relation.member", ring=ring,
                variables=[f"x{i}" for i in range(len(columns))],
                blocks=[dict(id="map", columns=list(map(sparse, columns)), target=sparse(values))])
    return verify(native, goal, "finite_dictionary")["member"]


def run(binary):
    native = c.backend(binary)
    d, reduced = [(1,1),(1,3)], [(2,)]
    for ring in ("Z", "Q"):
        homology(native, 2, d, ring)
        homology(native, 1, reduced, ring)
        for u,v in product(range(-3,4), repeat=2):
            expected = ring == "Q" or (v-u) % 2 == 0
            if (member(native,d,(u,v),ring) is not expected or
                    member(native,reduced,(v-u,),ring) is not expected):
                raise ValueError(f"bad compression on {ring}, {(u,v)}")
    print("PASS 4 homology and 196 membership replays, integral torsion and rational control")


if __name__ == "__main__":
    run(sys.argv[1])
