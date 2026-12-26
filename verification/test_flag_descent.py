"""Cross-check cyclic orientations and the two-rank test without a geometric oracle."""
from copy import deepcopy
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_flag_descent as fd

DATA = HERE.parent / "qa" / "integration" / "beilinson-soule" / "flag-descent"


def load(name):
    return tuple(json.loads((DATA / f"{name}.{part}.json").read_bytes()) for part in ("goal", "evidence"))


def sign(seq):
    return (-1) ** sum(a > b for i, a in enumerate(seq) for b in seq[i + 1:])


def literal_sign(rank, omitted, step, offset):
    projected = [(offset + i - int(step < i)) % (rank - 1) for i in range(rank) if i != omitted]
    if len(set(projected)) != rank - 1:
        return 0
    return (-1) ** omitted * sign(projected)


def box():
    """Formal panel and chamber labels for the staircase of a unit five-cube.

    A simplicial face that skips an interior vertex has one partner of the
    same omitted type. Compute the exterior independently from oriented
    four-cubes. The split labels here encode only a finite incidence test.
    """
    def corners(start, steps):
        out = [start]
        for j in steps:
            out.append(out[-1] | (1 << j))
        return out

    def name(vertices):
        return ".".join(map(str, vertices))

    columns, target = [], []
    for p in permutations(range(5)):
        v = corners(0, p)
        faces = []
        for i in range(6):
            row = name(v[:i] + v[i + 1:])
            faces.append(["line", i, "free", 0, row] if i in (0, 5) else ["panel", row])
        columns.append(["free", name(v), faces])
    for axis in range(5):
        for end in (0, 1):
            for p in permutations(i for i in range(5) if i != axis):
                row = name(corners(end << axis, p))
                target.append(["free", row, (2 * end - 1) * (-1) ** axis * sign(p)])
    return dict(format=fd.GOAL, rank=6, columns=columns, target=target)


class FlagDescent(unittest.TestCase):
    def test_cyclic_rule_and_zero_lower_boundary_of_split_chamber(self):
        cases = 0
        for r in range(4, 13):
            for j in range(r):
                for offset in range(r - 1):
                    signs = [fd.line_sign(r, i, j, offset) for i in range(r)]
                    self.assertEqual(signs, [literal_sign(r, i, j, offset) for i in range(r)])
                    self.assertEqual(sum(map(abs, signs)), 2)
                    self.assertEqual(sum(signs), 0)
                    cases += r if offset == 0 else 0
        self.assertEqual(cases, 636)
        self.assertEqual(fd.line_sign(5, 0, 4), -1)
        self.assertEqual(fd.line_sign(5, 0, 4, 1), 1)
        self.assertEqual(fd.line_sign(64, 0, 63), 1)

    def test_portable_and_proposed_answers(self):
        for name, verdict in (("joint", "filled"), ("obstructed", "separated")):
            goal, evidence = load(name)
            with self.subTest(case=name):
                result = fd.check(goal, evidence)
                self.assertEqual(result["status"], verdict)
                self.assertEqual(result["conditional_on"], [fd.PREMISE])
                self.assertEqual((result["upper_rows"], result["lower_rows"]), (1, 3))
                self.assertEqual(fd.check(goal, fd.propose(goal))["status"], verdict)
                p = subprocess.run([sys.executable, "-IBOO", str(HERE / "check_flag_descent.py"),
                                    "check", str(DATA / f"{name}.goal.json"),
                                    str(DATA / f"{name}.evidence.json")],
                                   check=True, text=True, capture_output=True)
                self.assertEqual(json.loads(p.stdout), result)

    def test_separate_modules_exterior_rows_and_targets(self):
        goal, _ = load("joint")
        for path, replacement in (((0,), "other"), ((2, 0, 1), "different panel"),
                                  ((2, 2, 2), "free"), ((2, 5, 4), "other orbit")):
            modified = deepcopy(goal)
            obj = modified["columns"][1]
            for i in path[:-1]:
                obj = obj[i]
            obj[path[-1]] = replacement
            self.assertEqual(fd.check(modified, fd.propose(modified))["status"], "separated")
        goal["target"].append(["other", "absent", 1])
        self.assertEqual(fd.check(goal, fd.propose(goal))["status"], "separated")

    def test_cannot_discard_upper_equations(self):
        goal, _ = load("joint")
        # Only the panel label changes. Lower equations alone are identical.
        goal["columns"][1][2][0][1] = "Q"
        system = fd.compile_system(goal)
        self.assertEqual(system["matrix"]["entries"][:2], [[0, 0, "1"], [1, 1, "1"]])
        self.assertEqual(fd.check(goal, fd.propose(goal))["status"], "separated")

    def test_unit_box_and_missing_simplex(self):
        goal = box()
        proof = fd.propose(goal)
        result = fd.check(goal, proof)
        self.assertEqual((result["status"], result["upper_rows"], result["lower_rows"],
                          result["support"]), ("filled", 240, 240, 120))
        x = proof["solve"]["certificate"]["solution"]
        self.assertEqual(x, [[i, str(sign(p))] for i, p in enumerate(permutations(range(5)))])
        x[0][1] = "-1"
        with self.assertRaises(fd.Rejected):
            fd.check(goal, proof)
        goal["columns"].pop()
        self.assertEqual(fd.check(goal, fd.propose(goal))["status"], "separated")

    def test_failed_identity_and_stale_labels(self):
        for name, key in (("joint", "solution"), ("obstructed", "witness")):
            goal, evidence = load(name)
            goal["columns"][0][1] = "renamed"
            with self.assertRaisesRegex(fd.Rejected, "goal mismatch"):
                fd.check(goal, evidence)
            goal, evidence = load(name)
            evidence["solve"]["certificate"][key][0][1] = "-2"
            with self.assertRaises(fd.Rejected):
                fd.check(goal, evidence)

    def test_reject_ambiguous_faces_and_coefficients(self):
        goal, _ = load("joint")
        for bad in (["line", 1, "free", 0, None], ["line", 4, "free", 0, "target"],
                    ["line", True, "free", 0, "target"], ["line", 1, "free", 5, "target"],
                    ["split", [1, 5]], ["split", [2, 3]], ["panel", ""], ["ignored"]):
            goal["columns"][0][2][1] = bad
            with self.assertRaises(fd.Rejected):
                fd.compile_system(goal)
        goal, _ = load("joint")
        for bad in (0, True, 0.5, "2/4", "1e9", "1" * 257):
            goal["target"][0][-1] = bad
            with self.assertRaises(fd.Rejected):
                fd.compile_system(goal)

    def test_zero_and_limits(self):
        empty = dict(format=fd.GOAL, rank=6, target=[], columns=[])
        self.assertEqual(fd.check(empty, fd.propose(empty))["support"], 0)
        empty["target"] = [["free", "a", 1]]
        self.assertEqual(fd.check(empty, fd.propose(empty))["status"], "separated")
        goal, _ = load("joint")
        for bad in (dict(rank=65), dict(columns=goal["columns"] * 2),
                    dict(target=goal["target"] * 2), dict(columns=[None] * 4097)):
            with self.assertRaises(fd.Rejected):
                fd.compile_system(dict(goal, **bad))
        empty["target"] = [["free", str(i), 1] for i in range(1025)]
        with self.assertRaisesRegex(fd.Rejected, "proposal size"):
            fd.propose(empty)
        self.assertIsNone(fd.try_propose(empty))
        with self.assertRaises(fd.Rejected):
            fd.try_propose(dict(empty, rank=65))


def benchmark():
    """Compare just the face classifiers. Wall time is never an acceptance gate."""
    import platform
    import statistics
    import timeit

    print(platform.python_version(), platform.machine())
    for r in (6, 12, 48):
        cases = [(r, i, j, 0) for i in range(r) for j in range(r)]
        if [literal_sign(*x) for x in cases] != [fd.line_sign(*x) for x in cases]:
            raise RuntimeError("face classifiers disagree")
        n = max(1, 10000 // len(cases))
        for f in (literal_sign, fd.line_sign):
            elapsed = timeit.repeat(lambda: [f(*x) for x in cases], number=n, repeat=7)
            print(r, f.__name__, round(1e9 * statistics.median(elapsed) / (n * len(cases))), "ns/face")


if __name__ == "__main__":
    if sys.argv[1:] == ["--benchmark"]:
        benchmark()
    else:
        unittest.main()
