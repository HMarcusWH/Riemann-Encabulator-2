"""The conditional disjoint-translate rank pilot (issue #52, B11): matrix smoke tests and refusals.

Standard library only.

    python3 -IB -m unittest discover -s verification -p 'test_bs10_11_translate.py' -v
"""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_translate_rank as ct  # noqa: E402


def matrix(columns, rows=3):
    return {"format": "encabulator/sparse-matrix-v1", "rows": rows, "columns": len(columns),
            "entries": sorted([i, j, "1"] for j, c in enumerate(columns) for i in c)}


def case(T, inputs=1, n=2, **extra):
    return dict({"format": "encabulator/translate-rank-case-v1", "mode": "rank_only", "n": n, "inputs": inputs,
                 "A": matrix([[0]]), "T": matrix(T)}, **extra)


class Smoke(unittest.TestCase):
    def test_residual_dimensions(self):
        for T, r in (([[0], [0]], 0), ([[1], [1]], 1), ([[1], [2]], 2)):
            with self.subTest(T=T):
                self.assertEqual(ct.check_case(case(T))["r_n"], r)

    def test_batch_with_a_dependence(self):
        result = ct.check_case(case([[0], [1], [0], [2]], inputs=2,
                                    dependence={"a": [[0, "1"]], "x": [[0, "1"]]}))
        self.assertEqual(result["r_n"], 2)
        self.assertIsNone(result["bounds"][0]["r_n_at_most"])
        self.assertEqual(result["conclusion"], "inconclusive")
        batch = case([[0], [1], [0], [2]], inputs=2, allow_conditional=True)
        self.assertEqual(ct.check_case(batch)["conclusion"], "inconclusive")

    def test_factorization_bound(self):
        # T = [e2, e2] = A*0 + L*[1, 1] with L = [e2]: r_n <= 1.
        w = {"X": [[], []], "L": matrix([[1]]), "Y": [[[0, "1"]], [[0, "1"]]]}
        result = ct.check_case(case([[1], [1]], witness=w))
        self.assertEqual((result["r_n"], result["bounds"][0]["r_n_at_most"]), (1, 1))
        self.assertEqual(result["conclusion"], "matrix_only")
        self.assertTrue(result["open_obligations"])

    def test_single_input_dependence(self):
        result = ct.check_case(case([[0], [0]], dependence={"a": [[0, "1"], [1, "-1"]], "x": []}))
        self.assertEqual(result["bounds"][0], {"route": "single_input_dependence", "r_n_at_most": 1})
        allowed = ct.check_case(case([[0], [0]], allow_conditional=True))
        self.assertEqual(allowed["conclusion"]["status"], "conditional")

    def test_full_rank_is_inconclusive(self):
        self.assertEqual(ct.check_case(case([[1], [2]]))["conclusion"], "inconclusive")


class Refusals(unittest.TestCase):
    def test_zero_dependence(self):
        with self.assertRaisesRegex(ct.Rejected, "zero dependence"):
            ct.check_case(case([[0], [0]], dependence={"a": [], "x": []}))

    def test_dropped_row(self):
        bad = case([[1], [1]])
        bad["T"]["rows"] = 2
        bad["T"]["entries"] = [e for e in bad["T"]["entries"] if e[0] < 2]
        with self.assertRaises(ct.Rejected):
            ct.check_case(bad)

    def test_bad_factorization(self):
        w = {"X": [[], []], "L": matrix([[1]]), "Y": [[[0, "1"]], [[0, "2"]]]}
        with self.assertRaisesRegex(ct.Rejected, "column 1"):
            ct.check_case(case([[1], [1]], witness=w))

    def test_too_many_l_columns(self):
        w = {"X": [[], []], "L": matrix([[1], [2]]), "Y": [[[0, "1"]], [[1, "1"]]]}
        with self.assertRaises(ct.Rejected):
            ct.check_case(case([[1], [2]], witness=w))

    def test_unknown_fields_and_zero_entries(self):
        with self.assertRaises(ct.Rejected):
            ct.check_case(case([[0], [0]], extra=1))
        bad = case([[0], [0]])
        bad["A"]["entries"][0][2] = "0"
        with self.assertRaises(ct.Rejected):
            ct.check_case(bad)

    def test_chain_pilot_is_blocked(self):
        doc = copy.deepcopy(case([[0], [0]]))
        doc["mode"] = "chain_pilot"
        result = ct.check_case(doc)
        self.assertEqual((result["status"], result["conclusion"]), ("blocked", None))
        self.assertTrue(any("CLOSURE" in o for o in result["open_obligations"]))


class Differential(unittest.TestCase):
    """The proposer's factorization witnesses replay in the independent checker."""

    def test_proposer_cases(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("_translate_rank", HERE.parent / "companions/discovery/translate_rank.py")
        tr = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tr)
        for T, inputs, r in (([[0], [0]], 1, 0), ([[1], [1]], 1, 1), ([[1], [2]], 1, 2), ([[0], [1], [0], [2]], 2, 2)):
            proposed, rank = tr.propose(matrix([[0]]), matrix(T), 2, inputs)
            result = ct.check_case(proposed)
            self.assertEqual((rank, result["r_n"]), (r, r))
            if "witness" in proposed:
                self.assertEqual(result["bounds"][0]["r_n_at_most"], r)


class Residues(unittest.TestCase):
    def test_diagonal_pattern_in_characteristics_two_and_three(self):
        for p in (2, 3):
            r = ct.residues(p, 4)
            self.assertEqual(r["residue_of_x1"], [[-1 if j == k else 0 for j in range(4)] for k in range(4)])
            self.assertTrue(r["production_rule"].startswith("refused"))

    def test_bounds(self):
        with self.assertRaises(ct.Rejected):
            ct.residues(4, 2)


if __name__ == "__main__":
    unittest.main()
