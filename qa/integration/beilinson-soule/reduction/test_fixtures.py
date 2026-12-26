"""Replay the committed batch-reduction fixtures without native code or research code.

    python3 -IB qa/integration/beilinson-soule/reduction/test_fixtures.py

Checks the manifest digests, replays every certificate with check_linear.py,
rejects every negative certificate, checks the whole-kernel cases (certified
kernel basis, J S = 0, g = 0), reconstructs the split window in original
symbols, compares it with the literal presentation after the factor permutation,
and shows why the case check matters: the cropped problem has a valid linear
certificate, and a mutated exterior coordinate with rebuilt digests replays as a
different problem. With ENCABULATOR_LINEAR set, it also compares canonical matrix
digests with the Rust command.
"""
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "verification")]
import check_linear  # noqa: E402
import replay  # noqa: E402
import sparse_columns  # noqa: E402

MANIFEST = json.loads((HERE / "manifest.json").read_bytes())
CASES = {c["id"]: c for c in MANIFEST["cases"]}


def load(name):
    return json.loads((HERE / name).read_bytes())


def inputs(case):
    return load(case["S"]["file"]), load(case["T"]["file"])


class Manifest(unittest.TestCase):
    def test_files_match_their_records(self):
        for case in MANIFEST["cases"]:
            for key in ("S", "T"):
                record = case[key]
                data = (HERE / record["file"]).read_bytes().rstrip(b"\n")
                m = check_linear.Matrix(json.loads(data))
                with self.subTest(case=case["id"], matrix=key):
                    self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])
                    self.assertEqual(m.digest(), record["sha256"])
                    self.assertEqual((m.rows, m.columns, len(m.entries)),
                                     (record["rows"], record["columns"], record["nonzeros"]))
            cert = HERE / case["certificate"]["file"]
            self.assertEqual(hashlib.sha256(cert.read_bytes()).hexdigest(), case["certificate"]["sha256"])

    def test_every_certificate_replays_to_its_invariants(self):
        for case in MANIFEST["cases"]:
            S, T = inputs(case)
            with self.subTest(case=case["id"]):
                out = check_linear.check(load(case["certificate"]["file"]), matrix=S, second=T)
                self.assertEqual({k: out[k] for k in case["expected"]}, case["expected"])

    def test_every_negative_is_rejected(self):
        count = 0
        for case in MANIFEST["cases"]:
            S, T = inputs(case)
            for bad in case.get("negative", ()):
                with self.subTest(case=case["id"], file=bad["file"]), self.assertRaises(check_linear.Rejected):
                    check_linear.check(load(bad["file"]), matrix=S, second=T)
                count += 1
        self.assertEqual(count, 4)

    def test_answers_of_the_plan(self):
        expected = {"exterior-row": 1, "exterior-row-closed": 0, "prime-multiple": 1, "dual-update": 2,
                    "square-diagonal": 0, "square-one-triangle": 1, "annulus": 1, "local-c4": 0, "local-c6": 0,
                    "w3-deg2-F2": 0, "split-r12": 5, "literal-r12": 5}
        self.assertEqual({k: CASES[k]["expected"]["residual_dimension"] for k in expected}, expected)
        self.assertEqual([CASES[k]["T"]["columns"] for k in ("local-c4", "local-c6", "w3-deg2-F2")], [5, 26, 8])
        closed = load(CASES["exterior-row-closed"]["certificate"]["file"])["certificate"]
        self.assertEqual(closed["X"]["entries"], [[0, 0, "1"], [1, 0, "-1"]])
        update = load(CASES["dual-update"]["certificate"]["file"])["certificate"]
        self.assertEqual([e for e in update["C"]["entries"] if e[1] == 2], [[0, 2, "2"], [1, 2, "1"]])
        square = load(CASES["square-diagonal"]["certificate"]["file"])["certificate"]
        self.assertEqual(square["X"]["entries"], [[0, 0, "1"], [1, 0, "1"]])
        r13 = MANIFEST["regenerated"]["split-r13"]
        self.assertEqual((r13["S"]["rows"], r13["S"]["columns"], r13["S"]["nonzeros"]), (881, 4952, 78216))
        r12 = CASES["split-r12"]["S"]
        self.assertEqual((r12["rows"], r12["columns"], r12["nonzeros"]), (244, 912, 14332))


class Consequences(unittest.TestCase):
    def test_combinations(self):
        # Annulus: the boundaries are obstructed, their signed difference reduces through the faces.
        body = load(CASES["annulus"]["certificate"]["file"])["certificate"]
        S, T = (check_linear.Matrix(m) for m in inputs(CASES["annulus"]))
        reduces = []
        for a in ([1, 0, 0], [0, 1, 0], [1, -1, 0], [1, 1, 0], [0, 0, 1]):
            w = check_linear.reduction_combination(body, a)
            reduces.append(w is not None)
            if w is not None:
                Ta = [sum(Fraction(x) * col for x, col in zip(a, row)) for row in dense(T)]
                self.assertEqual(S.apply(w), Ta)
        self.assertEqual(reduces[:3] + reduces[4:], [False, False, True, True])
        # Repeated targets: 0 - 1 is zero and 0 + 2 is the relation; 0 - 2 is obstructed.
        body = load(CASES["repeated-targets"]["certificate"]["file"])["certificate"]
        self.assertIsNotNone(check_linear.reduction_combination(body, [1, -1, 0, 0, 0]))
        self.assertIsNotNone(check_linear.reduction_combination(body, [1, 0, 1, 0, 0]))
        self.assertIsNone(check_linear.reduction_combination(body, [1, 0, -1, 0, 0]))

    def test_whole_kernel_cases(self):
        for name in ("local-c4", "local-c6", "w3-deg2-F2"):
            case = CASES[name]
            J, S = load(case["J"]["file"]), load(case["S"]["file"])
            kernel = load(case["kernel_certificate"])
            with self.subTest(case=name):
                rank = check_linear.check(kernel, matrix=J)["rank"]
                self.assertEqual(J["columns"] - rank, case["T"]["columns"])
                Jm, Sm = check_linear.Matrix(J), check_linear.Matrix(S)
                for column in transpose(Sm):
                    self.assertFalse(any(Jm.apply(column)), "J S must vanish")
                self.assertEqual(case["expected"]["residual_dimension"], 0)


def dense(m):
    a = [[Fraction(0)] * m.columns for _ in range(m.rows)]
    for i, j, v in m.entries:
        a[i][j] = v
    return a


def transpose(m):
    cols = [[Fraction(0)] * m.rows for _ in range(m.columns)]
    for i, j, v in m.entries:
        cols[j][i] = v
    return cols


class SplitWindow(unittest.TestCase):
    case = CASES["split-r12"]

    def test_reconstruction_in_original_symbols(self):
        doc, cert = load(self.case["case"]), load(self.case["certificate"]["file"])
        S_doc, T_doc = inputs(self.case)
        S, T = replay.bind(doc, cert, S_doc, T_doc, self.case)
        symbols, originals, targets = replay.regenerate(doc, S, T)
        corrections, pullbacks = replay.reconstruct(doc, cert["certificate"], symbols, originals, targets)
        self.assertEqual((len(originals), len(targets), len(pullbacks)), (912, 15, 5))
        self.assertGreater(sum(c["degree_one"] + c["three_term"] for c in corrections), 0)

    def test_cropped_problem_needs_the_case_check(self):
        cropped = CASES["split-r12-cropped"]
        S_doc, T_doc = inputs(cropped)
        cert = load(cropped["certificate"]["file"])
        # The linear certificate is valid for the cropped problem and claims every target reduces.
        out = check_linear.check(cert, matrix=S_doc, second=T_doc)
        self.assertEqual(out["residual_dimension"], 0)
        # The case manifest asks about split-r12; the case check rejects the cropped inputs.
        with self.assertRaisesRegex(replay.CaseRejected, "differs"):
            replay.bind(load(self.case["case"]), cert, S_doc, T_doc, self.case)

    def test_mutated_exterior_coordinate(self):
        S_doc, T_doc = inputs(self.case)
        cert = load(self.case["certificate"]["file"])
        body = cert["certificate"]
        target_rows = {i for i, _, _ in T_doc["entries"]}
        dual_rows = {i for _, i, _ in body["Y"]["entries"]}
        k = next(n for n, (i, _, _) in enumerate(S_doc["entries"]) if i not in target_rows and i in dual_rows)
        mutated = json.loads(json.dumps(S_doc))
        i, j, v = mutated["entries"][k]
        mutated["entries"][k] = [i, j, check_linear.text(Fraction(v) + 1) if Fraction(v) != -1 else "1"]
        fresh = dict(cert, S_sha256=check_linear.Matrix(mutated).digest())
        with self.assertRaises(check_linear.Rejected):
            check_linear.check(fresh, matrix=mutated, second=T_doc)
        with self.assertRaises(replay.CaseRejected):
            replay.bind(load(self.case["case"]), fresh, mutated, T_doc, self.case)

    def test_literal_presentation_after_factor_permutation(self):
        split, lit = load(self.case["case"]), load(CASES["literal-r12"]["case"])
        self.assertEqual((split["group"]["mods"], lit["group"]["mods"]), ([2, 0], [0, 2]))
        symbols = [replay.tupled(k) for k in split["symbols"]]
        split_targets = {symbols[s] for s in split["targets"]}
        literal_targets = {permute(replay.tupled(k)) for k in lit["targets"]}
        self.assertEqual(split_targets, literal_targets)
        self.assertEqual(CASES["literal-r12"]["expected"]["residual_dimension"],
                         self.case["expected"]["residual_dimension"])
        self.assertNotEqual(CASES["literal-r12"]["S"]["rows"], self.case["S"]["rows"])


def permute(key):
    """Swap the two group factors of a symbol key, then restore the research normal forms."""
    def element(a):
        return (a[1], a[0])

    def vertex(v):
        if v == "P":
            return v
        x, y = element(v[1]), element(v[2])
        return ("pair", min(x, y), max(x, y))
    (z1, z2), z3 = key
    return (tuple(sorted((vertex(z1), vertex(z2)), key=repr)), vertex(z3))


class SparseExport(unittest.TestCase):
    def test_exact_values_and_layout(self):
        labels = ["c", "a", "b"]
        doc, digest = sparse_columns.export(labels, [
            {"a": Fraction(1, 2), "b": "-2/3"},
            [("c", 1), ("c", -1), ("a", 3)],   # duplicate labels cancel exactly
            {},                                 # an empty column stays in the shape
            {"b": 0},                           # an actual zero is removed
        ])
        self.assertEqual(doc["entries"], [[1, 0, "1/2"], [1, 1, "3"], [2, 0, "-2/3"]])
        self.assertEqual((doc["rows"], doc["columns"]), (3, 4))
        self.assertEqual(digest, check_linear.Matrix(doc).digest())
        for bad in (0.5, True, "2/4", "1/1"):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                sparse_columns.export(["a"], [{"a": bad}])
        with self.assertRaises(ValueError):
            sparse_columns.export(["a"], [{"z": 1}])
        empty, _ = sparse_columns.export([], [{}, {}])
        self.assertEqual((empty["rows"], empty["columns"], empty["entries"]), (0, 2, []))

    def test_row_permutations_change_only_the_order(self):
        rng = random.Random(52)
        labels = list("abcdef")
        columns = [{x: Fraction(rng.randint(-3, 3), rng.randint(1, 3)) for x in rng.sample(labels, 3)}
                   for _ in range(5)]
        base, _ = sparse_columns.export(labels, columns)
        shuffled = labels[:]
        rng.shuffle(shuffled)
        other, _ = sparse_columns.export(shuffled, columns)
        back = {(labels[i], j): v for i, j, v in base["entries"]}
        self.assertEqual(back, {(shuffled[i], j): v for i, j, v in other["entries"]})

    @unittest.skipUnless(os.environ.get("ENCABULATOR_LINEAR"), "needs the native command")
    def test_digests_agree_with_rust(self):
        doc, digest = sparse_columns.export(["x", "y", "z"], [{"x": "1/2", "y": -2}, {}, {"z": "-2/3", "x": 7}])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "m.json"
            path.write_text(json.dumps(doc))
            out = subprocess.run([os.environ["ENCABULATOR_LINEAR"], "rank", str(path)],
                                 capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout)["matrix_sha256"], digest)


if __name__ == "__main__":
    unittest.main()
