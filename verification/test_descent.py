"""Finite descent witnesses for defect four and three (issue #52, B10).

    python3 -IB -m unittest discover -s verification -p test_descent.py

Replays the stored witnesses and runs the rejection controls of the B10 trace library:
- a reused mark, failed simplicity and a surviving defect-four row;
- a line meeting a marked flag and a point outside the zero divisor;
- a wrong reversal and touching fibres;
- an evaluation pencil, a three-fibre filling, a wrong filling and a stale cone point;
- missing premises.
"""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "qa" / "integration" / "beilinson-soule" / "descent"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cd = load("check_descent", "verification/check_descent.py")
proposer = load("descent_proposer", "companions/discovery/descent.py")
EXAMPLES = proposer.examples()


class LineCalculus(unittest.TestCase):
    def test_reversal_keeps_delta_and_faces_never_raise_it(self):
        p = cd.Presentation(4, "abcd", {"O": (0, "abcd"), "M": (2, ""), "K": (1, "ab")}, "O")
        for x in "abcd":
            q = p.reverse(x)
            self.assertEqual({k: q.delta(k) for k in q.lines}, {k: p.delta(k) for k in p.lines})
            self.assertEqual(q.reverse(x).twist(1).lines["O"][0], 0, "a double reversal is a twist by -x")
            for i in range(4):
                for side in ("modify", "forget"):
                    f = p.face(i, side)
                    for k in p.lines:
                        self.assertIn(p.delta(k) - f.delta(k), (0, 1))

    def test_defect_four_faces(self):
        r = cd.check(EXAMPLES["defect4-prepend"])
        self.assertEqual((r["corrections"], r["added_rows"], r["max_output_defect"]), (2, 18, 3))
        self.assertEqual(r["terms"][1]["added_faces"][0]["coefficient"], -2)
        self.assertEqual(cd.check(EXAMPLES["defect4-double-zero"])["terms"][0]["point"], "z")

    def test_evaluation_and_reorientation(self):
        self.assertEqual(cd.check(EXAMPLES["evaluation-prepend"])["max_output_defect"], 2)
        r = cd.check(EXAMPLES["two-pair"])
        self.assertEqual((r["sign"], r["evaluation_presentation"]["distinguished"]), (1, "N"))
        self.assertEqual(r["evaluation_presentation"]["lines"]["P"], {"degree": 2, "aligned": []})
        self.assertEqual(cd.check(EXAMPLES["two-pair-ramified"])["ramified_fibres"], [0, 1])


class Refusals(unittest.TestCase):
    def refuse(self, name, change, why):
        doc = copy.deepcopy(EXAMPLES[name])
        change(doc)
        with self.assertRaises(cd.Rejected) as caught:
            cd.check(doc)
        self.assertIn(why, str(caught.exception))

    def test_prepend(self):
        cell = lambda d: d["cells"][0]  # noqa: E731
        self.refuse("defect4-prepend", lambda d: cell(d).update(point="a", zeros=["a", "w"]), "reused mark")
        self.refuse("defect4-prepend", lambda d: cell(d).update(point="v"), "not a zero")
        self.refuse("defect4-prepend", lambda d: cell(d)["cell"]["lines"]["M"].update(aligned=["a"]),
                    "below the claimed")
        self.refuse("defect4-prepend", lambda d: cell(d)["cell"]["lines"]["M"].update(degree=1), "degree two")
        self.refuse("defect4-prepend", lambda d: cell(d)["cell"]["lines"].update(K={"degree": 1, "aligned": ["a", "b", "c"]}),
                    "below the claimed")
        self.refuse("defect4-prepend", lambda d: cell(d)["cell"]["lines"]["O"].update(aligned=["a", "b", "c"]),
                    "not aligned")
        self.refuse("defect4-prepend", lambda d: d["premises"].remove("zero-of-M-to-A"), "omits the premises")
        self.refuse("defect4-prepend", lambda d: d.update(source="elsewhere"), "pinned")

    def test_failed_simplicity(self):
        # With consistent lines r <= p always holds, so this guard is reached only directly.
        with self.assertRaisesRegex(cd.Rejected, "simplicity fails"):
            cd.simple(cd.Presentation(5, "zabcd", {"O": (0, "zabcd")}, "O"))
        with self.assertRaisesRegex(cd.Rejected, "reuses a mark"):
            cd.simple(cd.Presentation(4, "zzbcd", {"O": (0, "zbcd")}, "O"))

    def test_surviving_defect_four_row(self):
        cube = cd.Presentation(4, "zabcd", {"O": (0, "zabcd"), "M": (2, "")}, "O")
        bounds = [f.bound() for _, i, side, f in cd.cube_faces(cube) if (i, side) != (0, "forget")]
        self.assertEqual(bounds.count(4), 4, "without M at z every deletion of an old mark keeps defect four")
        original = cd.Presentation.bound
        cd.Presentation.bound = lambda self: 4  # a face that keeps defect four must be refused
        try:
            with self.assertRaisesRegex(cd.Rejected, "keeps defect 4"):
                cd.prepend(cd.read_presentation(proposer.aligned_cell("abcd", 4)), 4, "M", "z", ["z", "w"])
        finally:
            cd.Presentation.bound = original

    def test_reorientation(self):
        self.refuse("two-pair", lambda d: d.update(reverse=["a", "d"]), "one of the two pairs")
        self.refuse("two-pair", lambda d: d.update(fibres=[["a", "b", "c"], ["d", "e", "c"]]), "not disjoint")
        self.refuse("two-pair", lambda d: d.update(fibres=[["a", "a", "c"], ["d", "e", "f"]]), "two distinct")
        self.refuse("two-pair", lambda d: d.update(point="a", zeros=["a"]), "reused mark")

    def test_fixed_pencil(self):
        self.refuse("fixed-pencil", lambda d: d["pencil"].update(evaluation=True), "nonevaluation")
        self.refuse("fixed-pencil", lambda d: d["filling"][0].__setitem__(1, "7"), "boundary b")
        self.refuse("fixed-pencil", lambda d: d.update(fresh_point="p1"), "not fresh")
        self.refuse("fixed-pencil", lambda d: d["filling"].append([["p1", "q1", "r1", "s1"], 1]), "three fibres")
        self.refuse("fixed-pencil", lambda d: d["pencil"]["fibres"].append(["p1", "x", "y"]), "two fibres")
        self.refuse("fixed-pencil", lambda d: d["chain"].append([["p1", "p1", "q1", "q2"], 1]), "repeats a mark")

    def test_residual_is_not_reduced(self):
        r = cd.check(EXAMPLES["fixed-pencil-residual"])
        self.assertEqual((r["status"], len(r["residual_rows"])), ("residual", 4))

    def test_strict_load(self):
        for text in (b'{"a":1,"a":2}', b'{"a":1.5}'):
            with self.assertRaises(cd.Rejected):
                cd.strict_load(text)


class Fixtures(unittest.TestCase):
    def test_replay(self):
        manifest = json.loads((FIXTURES / "manifest.json").read_bytes())
        self.assertEqual(sorted(c["name"] for c in manifest["cases"]), sorted(EXAMPLES))
        for case in manifest["cases"]:
            doc = cd.strict_load((FIXTURES / f"{case['name']}.witness.json").read_bytes())
            got = cd.check(doc)
            want = json.loads((FIXTURES / f"{case['name']}.result.json").read_bytes())
            self.assertEqual(got, want, case["name"])

    def test_cli_and_adapter(self):
        path = FIXTURES / "two-pair.witness.json"
        run = subprocess.run([sys.executable, "-IB", str(ROOT / "verification" / "check_descent.py"), str(path)],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout)
        rc = load("research_case", "companions/discovery/research_case.py")
        adapter = rc.ADAPTERS["descent_witness"]
        doc = EXAMPLES["fixed-pencil"]
        conclusion, assumptions, _ = adapter.check(doc, adapter.propose(doc, {}, {}), {}, {}, {})
        self.assertEqual((conclusion["status"], conclusion["remaining"]), ("reduced", 1))
        self.assertEqual(sorted(assumptions), sorted(cd.GEOMETRIC["fixed_pencil"]))

    def test_obligations_name_the_replay(self):
        cr = load("check_relative_image", "verification/check_relative_image.py")
        by_rule = {o["rule"]: o for o in cr.OPEN_OBLIGATIONS}
        for rule in ("defect4_prepend", "defect3_local"):
            self.assertEqual(by_rule[rule]["finite_replay"], "verification/check_descent.py")
            self.assertEqual(by_rule[rule]["status"], "open")


if __name__ == "__main__":
    unittest.main()
