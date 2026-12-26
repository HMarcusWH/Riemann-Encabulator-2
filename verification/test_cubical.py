"""Signed cubical boundaries and reduction traces (issue #52, B3).

    python3 -IB -m unittest discover -s verification -p test_cubical.py

The committed fixtures replay with check_cubical.py alone. The adverse controls of the B3
specification mutate those fixtures and must be refused. Property tests compare the
displayed B_C and R_C with the face table, equations (6)-(7) with the face-table boundary,
and d4 d5 = 0 on random formal five-cells.
"""
from collections import Counter
import copy
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "qa" / "integration" / "beilinson-soule" / "cubical"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ck = load("check_cubical", "verification/check_cubical.py")
MANIFEST = json.loads((FIXTURES / "manifest.json").read_bytes())
RESULTS = {c["name"]: c for c in MANIFEST["cases"]}


def trace(name):
    return json.loads((FIXTURES / f"{name}.trace.json").read_bytes())


def space(marks=range(-8, 9), domain=None):
    return ck.Space(ck.Group(domain or {"group": "integer"}), list(marks))


class Fixtures(unittest.TestCase):
    def test_replay_and_manifest(self):
        for name, case in RESULTS.items():
            doc = json.loads((FIXTURES / (f"{name}.json" if name.endswith(".flat") else f"{name}.trace.json")).read_bytes())
            self.assertEqual(ck.digest(doc), case["trace_sha256"], name)
            result = ck.check(doc)
            if "thinning" in case["result"]:
                result["thinning"] = case["result"]["thinning"]
            self.assertEqual(result, case["result"], name)

    def test_statuses(self):
        status = {n: c["result"]["status"] for n, c in RESULTS.items()}
        self.assertEqual(status["b0-witness"], "residual")
        self.assertEqual(status["mixed-zero-totals.flat"], "flat")
        self.assertTrue(all(s == "reduced" for n, s in status.items() if n not in ("b0-witness", "mixed-zero-totals.flat")))

    def test_pilot_fillings(self):
        """(-3, 3), (-2, 2), (-1, 1) at zero: both differences and a half-integral combination."""
        for name, slots in (("pilot-first", ["2", "0", "-2"]), ("pilot-second", ["-2", "2", "0"]),
                            ("pilot-half", ["1", "-1", "0"])):
            doc = trace(name)
            coefficients = sorted(q for step in doc["phases"][1]["steps"] for _, q in step["columns"])
            want = {"pilot-first": ["-1", "1"], "pilot-second": ["-1", "1"], "pilot-half": ["-1/2", "1/2"]}[name]
            self.assertEqual(coefficients, want, name)
            r = RESULTS[name]["result"]
            self.assertEqual(r["conditional_on"], ["defect3-q-faces", "j-face-identification"])
            self.assertEqual((r["flattened"]["raw_support"], r["flattened"]["max_output_defect"]), (2, 3))

    def test_nonzero_lower_chain_and_double_root(self):
        double = RESULTS["double-root"]["result"]
        self.assertEqual([p["steps"] for p in double["phases"]], [1, 0, 5])
        self.assertEqual(double["quadruple"]["representative"]["lower_terms"], 25)
        boundary = RESULTS["boundary-T"]["result"]
        self.assertEqual([p["steps"] for p in boundary["phases"]], [2, 0, 7])
        self.assertEqual(boundary["conditional_on"], [], "formal reductions use no premise")

    def test_b0_witness_residual(self):
        """The nine-sum Laurent cycle keeps all 35 blocks of nonzero total, as B1 does."""
        r = RESULTS["b0-witness"]["result"]
        self.assertEqual(r["quadruple"]["blocks"], 35)
        self.assertEqual(len(r["residual"]["blocks"]), 35)
        self.assertEqual(r["separation"]["reason"], "more than eight sums")
        b1 = json.loads((ROOT / "qa/integration/beilinson-soule/odd-sums/block-quotient-full.json").read_bytes())
        self.assertEqual(len(b1["certificate"]["fixed_class"]["active_blocks"]), 35)
        self.assertIn("nonzero total", r["missing_premise"])
        totals = Counter(b["total"] for b in r["residual"]["blocks"])
        self.assertNotIn("0", totals)

    def test_synthetic_controls(self):
        linear = load("check_linear", "verification/check_linear.py")
        controls = json.loads((FIXTURES / "synthetic-controls.json").read_bytes())
        self.assertEqual(linear.check(controls["gap"], matrix=controls["J"], second=controls["S_plus_v"]), {"gap": 0})
        blocked, cancelled = controls["blocked"], controls["cancelled"]
        self.assertEqual(linear.check(blocked["certificate"], matrix=blocked["matrix"], rhs=blocked["rhs"]),
                         {"verdict": "inconsistent"})
        self.assertEqual(linear.check(cancelled["certificate"], matrix=cancelled["matrix"], rhs=cancelled["rhs"]),
                         {"verdict": "solution"})
        self.assertIn("never counted as geometric fillings", controls["note"])


class AdverseControls(unittest.TestCase):
    def refuse(self, name, mutate, reason):
        doc = copy.deepcopy(trace(name))
        mutate(doc)
        with self.assertRaises(ck.Rejected) as caught:
            ck.check(doc)
        self.assertIn(reason, str(caught.exception))

    def test_invalid_repeated_mark(self):
        def repeat(doc):
            cell = next(c for c in doc["cell_basis"] if c["family"] == "T" and c["degree"] == 4)
            cell["marks"][1] = cell["marks"][0]
        self.refuse("boundary-T", repeat, "repeated mark")

    def test_dropped_lower_face(self):
        self.refuse("double-root", lambda d: d["phases"][2]["steps"][0]["columns"].pop(), "does not decrease the key")

        def last(doc):
            doc["phases"][2]["steps"][-1]["columns"].pop()
        self.refuse("double-root", last, "does not")

    def test_dropped_q_face(self):
        def drop(doc):
            k = next(i for i, r in enumerate(doc["face_maps"]["records"]) if r["side"] == "modify" and r["mark_index"] == 3)
            doc["face_maps"]["records"].pop(k)
        self.refuse("pilot-first", drop, "is missing")

    def test_sign_flips(self):
        def face(doc):
            r = next(r for r in doc["face_maps"]["records"] if r["target"] and r["mark_index"] == 2)
            r["sign"] = -r["sign"]
        self.refuse("pilot-first", face, "differs from DEFECT (8)")

        def column(doc):
            col = doc["phases"][1]["steps"][0]["columns"][0]
            col[1] = str(-Fraction(col[1]))
        self.refuse("pilot-first", column, "")

        def orientation(doc):
            doc["cell_basis"][0]["orientation"] *= -1
        self.refuse("pilot-first", orientation, "the orientation is")

    def test_forged_identification(self):
        def forge(doc):
            ident = doc["identifications"][0]
            right = dict(next(c for c in doc["cell_basis"] if c["id"] == ident["right"]))
            right["id"], right["parameters"] = "forged", dict(right["parameters"], t=4)  # J_t = J_u, u != s - t
            doc["cell_basis"].append(right)
            ident["right"] = "forged"
        self.refuse("pilot-first", forge, "is not of the form")

        def negative(doc):
            doc["identifications"][0]["sign"] = -1
        self.refuse("pilot-first", negative, "sign +1")

    def test_unauthorized_premise(self):
        self.refuse("pilot-first", lambda d: d["premises"].pop(0), "not an authorized premise")

    def test_hidden_exterior_row(self):
        """A term whose only rows carry the label 100, outside every window: d4 z is checked in full."""
        def hide(doc):
            doc["cell_basis"].append({"id": "x", "degree": 4, "family": "F", "parameters": {"t": 100},
                                      "orientation": 1, "marks": [-3, -2, 2, 3], "defect": 1})
            doc["input_cycle"].append(["x", "1"])
        self.refuse("pilot-first", hide, "d4 z is not zero")

    def test_mark_outside_window(self):
        def outside(doc):
            doc["ordered_marks"] = [m for m in doc["ordered_marks"] if m != 3]
        self.refuse("pilot-first", outside, "outside the declared ordered marks")

    def test_grouped_cancellation(self):
        """Q_t alone adds J_t and raises the key; the completed group Q_t - Q_t' decreases it."""
        def split(doc):
            step = doc["phases"][1]["steps"][0]
            doc["phases"][1]["steps"] = [{"columns": [c]} for c in step["columns"]]
        self.refuse("pilot-first", split, "does not decrease the key")
        keys = RESULTS["pilot-first"]["result"]["phases"][1]["keys"]
        self.assertEqual(keys, [[0, 8], [0, 0]])

    def test_residual_cannot_be_declared_reduced(self):
        self.refuse("b0-witness", lambda d: d.__setitem__("claim", {"status": "reduced"}), "does not reduce")

        def forged(doc):
            doc["claim"]["blocks"] = doc["claim"]["blocks"][1:]
        self.refuse("b0-witness", forged, "residual blocks differ")

    def test_phase_order_and_families(self):
        self.refuse("boundary-T", lambda d: d["phases"].reverse(), "in that order")

        def wrong_family(doc):
            doc["phases"][0]["steps"].append(copy.deepcopy(doc["phases"][2]["steps"][0]))
        self.refuse("boundary-T", wrong_family, "not allowed")

    def test_input_defect(self):
        def geometric_input(doc):
            j = next(c for c in doc["cell_basis"] if c["family"] == "J")
            doc["input_cycle"].append([j["id"], "1"])
        self.refuse("pilot-first", geometric_input, "defect at most two")


class Dictionary(unittest.TestCase):
    def test_displayed_formulas_match_face_table(self):
        sp, rng = space(), random.Random(3)
        for _ in range(200):
            a, b, x, y = rng.sample(range(-8, 9), 4)
            key, sign = sp.key("T", (a, b), (a, b, x, y))
            faces = Counter()
            for _, k, s in ck.formal_faces(sp, key):
                faces[k] += sign * s
            self.assertEqual(ck.collect3(sp, faces), ck.collect3(sp, ck.c_formulas(sp, a, b, x, y)))

    def test_d4_d5_zero(self):
        sp, rng = space(), random.Random(5)
        for _ in range(300):
            marks = rng.sample(range(-8, 9), 5)
            roots = rng.sample(range(-8, 9), 2) if rng.random() < 0.7 else [marks[0], marks[0]]
            for family, params in (("T", roots), ("F", rng.randrange(-20, 20))):
                key, _ = sp.key(family, params, marks)
                image = Counter()
                for _, k, s in ck.formal_faces(sp, key):
                    image[k] += s
                self.assertFalse(ck.boundary4(sp, {k: v for k, v in image.items() if v}), key)

    def test_equations_6_7_agree_with_face_table(self):
        sp, rng = space(range(-6, 7)), random.Random(7)
        for _ in range(150):
            c = Counter()
            for _ in range(rng.randrange(1, 5)):
                a, b, x, y = rng.sample(range(-6, 7), 4)
                key, sign = sp.key("T", (a, b), (a, b, x, y))
                c[key] += sign * rng.choice([1, -1, 2])
            c = {k: v for k, v in c.items() if v}
            if c:
                report, slots, _ = ck.quadruple(sp, c)  # raises if the two forms disagree
                self.assertEqual(report["B_C_zero"], slots is not None)

    def test_relation_3_classes(self):
        sp = space()
        rep = ck.classes(sp, [("T", (1, 5), (1, 2, 3))])
        # T(1, 5; 1, 2, 3) = T(1, 2 + 3 - 5; 1, 2, 3) = T(0, 1; 1, 2, 3).
        self.assertEqual(rep[("T", (1, 5), (1, 2, 3))], rep[("T", (0, 1), (1, 2, 3))])
        both = ck.classes(sp, [("T", (1, 2), (1, 2, 3))])
        self.assertEqual(len({both[k] for k in both}), 1)
        self.assertEqual(len(both), 3, "with two marked roots all three pairs inside the marks are identified")

    def test_forced_zero_class(self):
        ident = ck.Identified()
        a, b = ("J", "a"), ("J", "b")
        ident.union(a, b, 1)
        ident.union(b, a, -1)
        self.assertEqual(len(ident.zero), 1)
        self.assertEqual(ident.collect({a: 1, b: 2}), {})

    def test_groups(self):
        cyclic = trace("cyclic-13")
        table = [[(i + j) % 13 for j in range(13)] for i in range(13)]
        as_table = dict(copy.deepcopy(cyclic), domain={"group": "table", "order": 13, "zero": 0, "add": table})
        self.assertEqual(ck.check(as_table)["status"], "reduced")
        with self.assertRaises(ck.Rejected):
            ck.Group({"group": "table", "order": 2, "zero": 0, "add": [[0, 1], [1, 1]]})
        with self.assertRaises(ck.Rejected):
            ck.Group({"group": "cyclic", "modulus": 13}).label(13)


class Guards(unittest.TestCase):
    def test_eight_sum_separation(self):
        self.assertTrue(ck.separation([], [1])["separated"])
        self.assertTrue(ck.separation([(5,)], [1])["separated"])
        three = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        self.assertTrue(ck.separation(three, (1, 2, 4))["separated"])
        collision = ck.separation(three, (1, 1, 0))
        self.assertFalse(collision["separated"])
        self.assertIn("collision after specialization", collision["reason"])
        eight = [(k,) for k in range(8)]
        self.assertEqual(ck.separation(eight, [1])["permutations"], 40320)
        self.assertFalse(ck.separation([(), ()], [])["separated"], "a finite-only group fails the free projection")
        with self.assertRaises(ck.Rejected):
            ck.separation([(k,) for k in range(9)], [1])

    def test_stable_corner_reversal(self):
        g = ck.Group({"group": "integer"})
        ok = {"pairs": [[1, 2], [4, 5]], "lambda": 6, "result": [[1, 2], [4, 5]], "other_flags": None}
        self.assertEqual(ck.reversal(ok, g)["status"], "checked")
        moved = {"pairs": [[0, 2], [3, 5]], "lambda": 5, "result": [[0, 2], [3, 5]], "other_flags": None}
        self.assertEqual(ck.reversal(moved, g)["result"], [[0, 2], [3, 5]])
        double = {"pairs": [[1, 1], [3, 5]], "lambda": 5, "result": [[0, 2], [4, 4]], "other_flags": None}
        self.assertEqual(ck.reversal(double, g)["status"], "checked")
        cases = {
            "intersecting": ({"pairs": [[1, 2], [2, 5]], "lambda": 5, "result": [], "other_flags": None}, "intersect"),
            "repeated label": ({"pairs": [[1, 1], [1, 3]], "lambda": 3, "result": [], "other_flags": None}, "intersect"),
            "triangle": ({"pairs": [[1, 2], [2, 3], [1, 3]], "lambda": 4, "result": [], "other_flags": None}, "intersect"),
            "invalid transport": ({"pairs": [[1, 2], [4, 5]], "lambda": 6, "result": [[1, 3], [4, 5]],
                                   "other_flags": None}, "transported pairs"),
            "odd total": ({"pairs": [[1, 2], [4, 6]], "lambda": 6, "result": [], "other_flags": None}, "2 lambda"),
        }
        for name, (doc, reason) in cases.items():
            with self.assertRaises(ck.Rejected, msg=name) as caught:
                ck.reversal(doc, g)
            self.assertIn(reason, str(caught.exception), name)
        flags = {"pairs": [[1, 2], [4, 5], [7, 9]], "lambda": 6, "result": [[1, 2], [4, 5]], "other_flags": {}}
        self.assertEqual(ck.reversal(flags, g)["status"], "conditional")

    def test_fixed_mark_bound(self):
        b = ck.fixed_mark_bound(6, 3, ["field", "good-place"])
        self.assertEqual(b["bound"], 4 * 15 * 4 ** 4)
        self.assertEqual(b["missing"], ["fixed-set", "comparison", "stable-corner"])


class Thinning(unittest.TestCase):
    def test_dependent_columns_are_thinned(self):
        cubical = load("cubical", "companions/discovery/cubical.py")
        doc = copy.deepcopy(json.loads((FIXTURES / "mixed-zero-totals.flat.json").read_bytes()))
        # Add the six forget faces of F(50; -6, -5, -4, -3, -2, -1) with alternating signs: a zero boundary.
        marks = [-6, -5, -4, -3, -2, -1]
        for i in range(6):
            cid = f"extra{i}"
            face = marks[:i] + marks[i + 1:]
            doc["cell_basis"].append({"id": cid, "degree": 5, "family": "F", "parameters": {"t": 50},
                                      "orientation": 1, "marks": face, "defect": 1})
            doc["claim"]["chain"].append([cid, "1" if i % 2 == 0 else "-1"])
        self.assertEqual(ck.check(doc)["status"], "flat")
        flat, sizes = cubical.thin(doc)
        self.assertEqual(sizes["columns"], 19)
        self.assertLessEqual(sizes["support"], sizes["rank"])
        self.assertLess(sizes["rank"], sizes["columns"])
        self.assertEqual(ck.check(flat)["status"], "flat")


class Commands(unittest.TestCase):
    def test_cli(self):
        run = subprocess.run([sys.executable, "-IB", str(ROOT / "verification" / "check_cubical.py"),
                              str(FIXTURES / "pilot-first.trace.json")], capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn('"status":"reduced"', run.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "t.json"
            run = subprocess.run([sys.executable, "-IB", str(ROOT / "companions" / "discovery" / "cubical.py"), "reduce",
                                  str(FIXTURES / "double-root.problem.json"), "--out", str(out)],
                                 capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertEqual(out.read_bytes(), (FIXTURES / "double-root.trace.json").read_bytes())

    def test_u7_adapter(self):
        rc = load("research_case", "companions/discovery/research_case.py")
        problem = json.loads((FIXTURES / "pilot-half.problem.json").read_bytes())
        adapter = rc.ADAPTERS["signed_cubical_trace"]
        evidence = adapter.propose({"problem": problem}, {}, {})
        conclusion, assumptions, cost = adapter.check({"problem": problem}, evidence, {}, {}, {})
        self.assertEqual((conclusion["type"], assumptions, cost),
                         ("cubical-reduced", ["defect3-q-faces", "j-face-identification"], 2))
        other = copy.deepcopy(problem)
        other["input_cycle"][0][1] = "3"
        with self.assertRaises(rc.Rejected):
            adapter.check({"problem": other}, evidence, {}, {}, {})


if __name__ == "__main__":
    unittest.main()
