"""Sparse Laurent certificates and the PR 9 rule (issue #52, B2).

    python3 -IB -m unittest discover -s verification -p test_laurent.py

The committed fixtures replay with check_laurent.py alone. The adverse controls of the B2
specification are built here from those fixtures with fresh digests. The block test
re-expands the B0 block coefficients over all endpoint choices and signed permutations, and
compares the result with F, with J v = 0 and with the stored B1 certificate.
"""
from collections import Counter
import copy
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "qa" / "integration" / "beilinson-soule" / "laurent"
ODD_SUMS = ROOT / "qa" / "integration" / "beilinson-soule" / "odd-sums"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load("check_laurent", "verification/check_laurent.py")
MANIFEST = json.loads((FIXTURES / "manifest.json").read_bytes())
CASES = {c["name"]: c for c in MANIFEST["cases"]}


def read(name):
    case = CASES[name]
    return json.loads((FIXTURES / case["goal"]).read_bytes()), json.loads((FIXTURES / case["evidence"]).read_bytes())


def terms(doc):
    return {tuple(e): Fraction(c) for e, c in doc["terms"]}


def write(table, variables):
    return check.write_table(table, variables)


class Fixtures(unittest.TestCase):
    def test_cases_replay(self):
        for name, case in CASES.items():
            goal, evidence = read(name)
            self.assertEqual(check.digest(goal), case["goal_sha256"], name)
            result = check.check(goal, evidence)
            self.assertEqual((result["terms"], result["extrema"], result["checks"]),
                             (case["terms"], case["extrema"], case["checks"]), name)

    def test_specification_numbers(self):
        self.assertEqual(CASES["F-product"]["terms"], 1680)
        self.assertEqual(CASES["F-product"]["extrema"]["dividend"], [[-4, 4], [-5, 5], [-5, 5], [-5, 5]])
        self.assertEqual(CASES["D"]["extrema"]["dividend"], [[-4, 4], [-2, 2], [-2, 2], [-2, 2]])
        f = terms(read("F-product")[0]["dividend"])
        self.assertEqual({e[0] for e in f}, set(range(-4, 5)), "all nine T degrees")
        self.assertEqual(CASES["F-product"]["checks"]["dividend:zero_substitutions"], 8)
        # The quotient of F by D is the determinant: no T, labels -3..3.
        self.assertEqual(CASES["F-over-D"]["extrema"]["quotient"], [[0, 0], [-3, 3], [-3, 3], [-3, 3]])
        # Outside the rule: the box [-2, 2] holds two terms; the interior exponent 0 is missing.
        outside = terms(read("outside-rule")[0]["dividend"])
        self.assertEqual(sorted(outside), [(-2,), (2,)])

    def test_cli(self):
        case = CASES["D"]
        run = subprocess.run([sys.executable, "-IB", str(ROOT / "verification" / "check_laurent.py"),
                              str(FIXTURES / case["goal"]), str(FIXTURES / case["evidence"])],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "e.json"
            run = subprocess.run([sys.executable, "-IB", str(ROOT / "companions" / "discovery" / "laurent.py"),
                                  "prove", str(FIXTURES / case["goal"]), "--out", str(out)],
                                 capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(out.read_bytes(), (FIXTURES / case["evidence"]).read_bytes())


class AdverseControls(unittest.TestCase):
    """Each mutation gets a fresh goal digest, so only the mathematics can refuse it."""

    def refuse(self, name, mutate_goal=lambda g: None, mutate_evidence=lambda e: None, reason=None, at_read=False):
        goal, evidence = copy.deepcopy(read(name))
        mutate_goal(goal)
        mutate_evidence(evidence)
        evidence["goal_sha256"] = check.digest(goal)
        with self.assertRaises(check.Rejected) as caught:
            check.read_goal(goal) if at_read else check.check(goal, evidence)
        if reason:
            self.assertIn(reason, str(caught.exception))

    def test_removed_empty_factor(self):
        # Factor 1 is T - X_I^-1 for the empty mask, that is T - 1.
        self.assertEqual(read("D")[0]["factors"][1]["table"]["terms"], [[[0, 0, 0, 0], "-1"], [[1, 0, 0, 0], "1"]])
        self.refuse("D", lambda g: g["factors"].pop(1), reason="product differs")

    def test_changed_unit_shift(self):
        self.refuse("D", lambda g: g["factors"][0]["table"]["terms"][0].__setitem__(0, [-3, 2, 2, 2]),
                    reason="product differs")

    def test_swapped_variables_without_sign(self):
        def swap(g):
            f = terms(g["dividend"])
            g["dividend"] = write({(e[0], e[2], e[1], e[3]): c for e, c in f.items()}, g["variables"])
        self.refuse("F-product", swap, reason="product differs")

    def test_deleted_orientation(self):
        # Drop the factor X2 - X1.
        def drop(g):
            k = next(i for i, f in enumerate(g["factors"])
                     if f["table"]["terms"] == [[[0, 0, 1, 0], "1"], [[0, 1, 0, 0], "-1"]])
            g["factors"].pop(k)
        self.refuse("F-product", drop, reason="product differs")

    def test_cancelled_interior_monomials(self):
        def cancel(g):
            f = terms(g["dividend"])
            box = check.box(f)
            inner = [e for e in sorted(f) if all(lo < x < hi for x, (lo, hi) in zip(e, box))][:2]
            for e in inner:
                del f[e]
            self.assertEqual(check.box(f), box, "the box cannot see the cancellation")
            g["dividend"] = write(f, g["variables"])
        self.refuse("F-product", cancel, reason="product differs")

    def test_changed_coefficient(self):
        def bump(g):
            g["dividend"]["terms"][0][1] = str(Fraction(g["dividend"]["terms"][0][1]) + 1)
        self.refuse("F-product", bump, reason="product differs")

    def test_forged_quotient(self):
        def forge(e):
            e["quotient_or_null"]["terms"][0][1] = "2"
        self.refuse("F-over-D", mutate_evidence=forge, reason="product differs")

    def test_zero_divisor_and_negative_multiplicity(self):
        self.refuse("F-over-D", lambda g: g["factors"][1]["table"].__setitem__("terms", []), reason="zero", at_read=True)
        self.refuse("F-over-D", lambda g: g["factors"][1].__setitem__("multiplicity", -1), reason="positive",
                    at_read=True)

    def test_cyclic_group_is_refused(self):
        self.refuse("F-over-D", lambda g: g.__setitem__("group", {"cyclic": 7}), reason="zero divisors", at_read=True)

    def test_translated_seed_is_not_odd_about_zero(self):
        self.refuse("F-translated-over-D", lambda g: g["requested_checks"].append(["dividend", "joint_inversion"]),
                    reason="F(T^-1; X^-1) is not -F")

    def test_shape_errors(self):
        goal, _ = read("outside-rule")
        bad = copy.deepcopy(goal)
        bad["dividend"]["terms"].reverse()
        with self.assertRaises(check.Rejected):
            check.read_goal(bad)
        bad = copy.deepcopy(goal)
        bad["dividend"]["terms"][0][0] = [1 << 31]
        with self.assertRaises(check.Rejected):
            check.read_goal(bad)
        bad = copy.deepcopy(goal)
        bad["dividend"]["variables"] = ["Y"]
        with self.assertRaises(check.Rejected):
            check.read_goal(bad)
        with self.assertRaises(check.Rejected):
            check.strict_load(b'{"a": [1.0]}')


class Blocks(unittest.TestCase):
    """SUMS step 3: from block coefficients back to F, before any odd projection."""

    @classmethod
    def setUpClass(cls):
        cls.odd_sums = load("odd_sums", "qa/integration/beilinson-soule/odd_sums.py")
        cls.laurent = load("laurent", "companions/discovery/laurent.py")
        cls.f = {e: int(c) for e, c in terms(read("F-product")[0]["dividend"]).items()}
        cls.system = cls.odd_sums.system(dict(cls.odd_sums.ODD_GOAL, sector="full"))
        cls.values = [cls.f.get((s, *(p[0] for p in t)), 0) for s, t in cls.system["blocks"]]

    def test_reexpansion_is_all_of_f(self):
        table = self.laurent.blocks_to_table(self.system["blocks"], self.values)
        self.assertEqual(table, self.f, "every monomial of F, exterior ones included")
        self.assertEqual(sum(1 for v in self.values if v) * 48, 1680)

    def test_cycle_and_b1_certificate(self):
        v = [0] * len(self.system["J"])
        for k, x in enumerate(self.values):
            v[3 * k] = x
        out = Counter()
        for i, x in enumerate(v):
            for r, a in self.system["J"][i].items():
                out[r] += a * x
        self.assertFalse(any(out.values()), "J v = 0")
        linear = load("check_linear", "verification/check_linear.py")
        cert = json.loads((ODD_SUMS / "block-quotient-full.json").read_bytes())
        self.assertEqual(linear.sha256(linear.sparse_text([Fraction(x) for x in v])), cert["representative_sha256"])
        self.assertEqual([k for k, x in enumerate(self.values) if x], cert["certificate"]["fixed_class"]["active_blocks"])

    def test_odd_lift(self):
        # The odd representative is the projection of the full one; check it against the stored bytes.
        odd = self.odd_sums.system(self.odd_sums.ODD_GOAL)
        rep = json.loads((ODD_SUMS / "representative.json").read_bytes())
        self.assertEqual(rep, self.odd_sums.witness(odd, self.f))


class Case(unittest.TestCase):
    def test_u7_adapter(self):
        rc = load("research_case", "companions/discovery/research_case.py")
        goal, evidence = read("F-over-D")
        conclusion, assumptions, cost = rc.ADAPTERS["laurent_product"].check(goal, evidence, {}, {}, {})
        self.assertEqual((conclusion["type"], conclusion["terms"], assumptions, cost), ("laurent-exact_division", 1680, [], 1680))
        self.assertEqual(rc.ADAPTERS["laurent_product"].propose(goal, {}, {}), evidence)
        evidence = copy.deepcopy(evidence)
        evidence["quotient_or_null"]["terms"][0][1] = "2"
        with self.assertRaises(rc.Rejected):
            rc.ADAPTERS["laurent_product"].check(goal, evidence, {}, {}, {})


if __name__ == "__main__":
    unittest.main()
