"""Finite witness, adversarial and independent reconstruction tests for #52."""

from copy import deepcopy
from importlib.util import find_spec
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
REL = ROOT / "qa/integration/beilinson-soule/relations"
sys.path[:0] = [str(REL), str(ROOT / "verification"), str(ROOT / "companions/discovery")]
import check_linear as linear
import check_relation_maps as maps
import correction
import direct16
import one_pair
import law_support
import research_case
import graph_chain
import check_affine_cases


def doc(rows, cols, *entries):
    return dict(rows=rows, columns=cols, entries=[list(a) for a in entries])


class FiniteTests(unittest.TestCase):
    def test_translate_charts(self):
        for weight in (3, 4):
            goal = graph_chain.pilot(weight)
            evidence, result = graph_chain.solve(goal)
            self.assertEqual((result["r_n"], result["conclusion"]), (0, "matrix_only"))
            adapter = research_case.ADAPTERS["graph_chain_translate"]
            self.assertEqual(adapter.check(goal, evidence, {}, {}, {})[1], sorted(result["open_obligations"]))
            withheld = dict(goal, dictionary=[])
            partial, inconclusive = graph_chain.solve(withheld)
            self.assertEqual(inconclusive["conclusion"], "inconclusive")
            self.assertEqual(adapter.check(withheld, partial, {}, {}, {})[1], sorted(result["open_obligations"]))
            broken = deepcopy(goal)
            broken["cycles"][1][0][0] *= -1
            with self.assertRaisesRegex(ValueError, "not closed"):
                graph_chain.matrices(broken)
            broken = deepcopy(goal)
            broken["dictionary"][0][0][1][0][1] = 4
            with self.assertRaisesRegex(ValueError, "degenerates"):
                graph_chain.matrices(broken)
            evidence["T"]["entries"].pop()
            with self.assertRaises(research_case.Rejected):
                adapter.check(goal, evidence, {}, {}, {})

    def test_dependency_is_not_discharged(self):
        goal = dict(characteristic=0, field="C/R", involution="conjugation", weight=3)
        evidence = dict(
            goal_sha256=check_affine_cases.digest(goal),
            source="70ad208b24cc9705f9b3b37f71b89f5e28d5c7dc:roadmap/SWAP.md",
        )
        adapter = research_case.ADAPTERS["quadratic_dependency"]
        _, pending, _ = adapter.check(goal, evidence, {}, {}, {})
        self.assertIn("odd_vanishing", pending)
        self.assertIn("quadratic_reduction", pending)

    def test_exactness(self):
        m = doc(1, 2, (0, 0, "1/2"))
        s = doc(2, 2, (1, 0, "1"))
        c = {
            "r": 1,
            "M": {"rows": [0], "columns": [0], "prime": 3},
            "S": {"rows": [1], "columns": [0], "prime": 5},
        }
        self.assertEqual(linear.check_exactness(linear.Matrix(m), linear.Matrix(s), c)["rank_S"], 1)
        cert = dict(format=linear.CERTIFICATE_FORMAT, kind="exactness", certificate=c,
                    M_sha256=linear.Matrix(m).digest(), S_sha256=linear.Matrix(s).digest())
        with self.assertRaisesRegex(ValueError, "only M and S"):
            linear.check(cert, m, s, old_columns=[9])
        with self.assertRaises(linear.Refused):
            linear.check(cert, m, dict(s, columns=4_000_001))
        with self.assertRaises(linear.Refused):
            linear.check(cert, doc(1,2,(0,0,1 << 16384)), s)
        for tag, k, v in [("M", "prime", 2), ("S", "prime", 9), ("S", "columns", [1]), ("S", "rows", [1, 1])]:
            bad = deepcopy(c)
            bad[tag][k] = v
            with self.assertRaises(ValueError):
                linear.check_exactness(linear.Matrix(m), linear.Matrix(s), bad)
        # Existing minors still work, but the last column no longer composes to zero.
        s["entries"].insert(0, [0, 1, "1"])
        with self.assertRaisesRegex(ValueError, "composite"):
            linear.check_exactness(linear.Matrix(m), linear.Matrix(s), c)

    def test_pullback(self):
        goal = dict(
            labels=["a", "b"],
            images=[["a", [[0, "4"], [0, "-3"]]], ["b", [[0, "1"]]]],
            dimension=1,
            relations=doc(2, 1, (0, 0, 1), (1, 0, -1)),
            targets=doc(2, 1, (0, 0, 8)),
        )
        proof = dict(functional=["1"], pairing=["8"], downstairs=doc(1, 1), factors=doc(1, 1))
        adapter = research_case.ADAPTERS["pullback"]
        self.assertEqual(adapter.check(goal, proof, {}, {}, {})[0]["obstructed"], [0])
        goal["relations"]["entries"][1][2] = 1
        with self.assertRaises(ValueError):
            maps.pullback(goal, proof)

    def test_projected_equality_does_not_imply_membership(self):
        s = doc(2, 1, (0, 0, 1), (1, 0, 1))
        goal = dict(rows=[[1, 1], [0, 1]], columns=[[0, 1]], parity=1, relations=s, targets=s)
        evidence = dict(
            section=s, projection=doc(1, 2, (0, 0, "1/2"), (0, 1, "1/2")), coefficients=doc(1, 1, (0, 0, 1))
        )
        self.assertTrue(maps.symmetry(goal, evidence)["full_membership"])
        with self.assertRaisesRegex(ValueError, "remainder"):
            maps.symmetry(dict(goal, targets=doc(2, 1, (0, 0, 2))), evidence)
        with self.assertRaisesRegex(ValueError, "projector"):
            maps.symmetry(goal, dict(evidence, section=doc(2, 1, (0, 0, 2))))

    def test_cyclic_products(self):
        for orders, dim in [
            ([1], 0),
            ([2], 0),
            ([3], 1),
            ([4], 5),
            ([2, 2], 6),
            ([5], 12),
            ([6], 26),
            ([8], 75),
            ([2, 2, 2], 84),
            ([3, 3], 112),
        ]:
            goal = dict(
                orders=orders,
                directions=[dict(order=orders[0], image=[1 % orders[0]] + [0] * (len(orders) - 1))],
            )
            value = maps.character_table(goal)
            self.assertEqual(maps.characters(goal, value)["dimension"], dim)
            self.assertTrue(all(x[0] == 0 for x in value["allowed"]))
            if dim:
                value["orbits"][0][1] += 1
                with self.assertRaises(ValueError):
                    maps.characters(goal, value)
        with self.assertRaises(ValueError):
            maps.character_table(dict(orders=[3], directions=[dict(order=2, image=[1])]))

    def test_minimal_lp(self):
        goal = dict(
            matrix=doc(3, 1, (0, 0, 1), (1, 0, -1), (2, 0, 1)), rhs=[1, -2, 7], labels=["a", "b", "c"]
        )
        proof = dict(multiplier=[1, 1, 0], support=["a", "b"], deletions=[[2], [1]])
        self.assertEqual(maps.lp_conflict(goal, proof)["status"], "inclusion_minimal")
        with self.assertRaises(ValueError):
            maps.lp_conflict(goal, dict(proof, deletions=[[0], [1]]))

    def test_batch_goal_is_independent(self):
        with self.assertRaises(research_case.Rejected):
            research_case.TranslateRank().check({"T": {}}, {"T": {}}, {}, {}, {})

    def test_lattice_and_all_states(self):
        a, b, _ = law_support.integral_point([[2, 3]], [1], 10000)
        self.assertIsNone(b)
        self.assertEqual(2 * a[0] + 3 * a[1], 1)
        a, b, _ = law_support.integral_point([[4, 6]], [1], 10000)
        self.assertIsNone(a)
        self.assertEqual(b, ["2", ["1"]])
        checker = law_support.checker()
        p = dict(
            format=checker.PROBLEM,
            degree_cap=2,
            max_terms=3,
            domain="Z",
            scope="all_states",
            model=dict(matrix=[["1", "0"], ["0", "2"]], initial=["1", "0"], output=["1", "1"]),
        )
        for scope, degree in [("given_initial_state", 1), ("all_states", 2)]:
            p["scope"] = scope
            e = law_support.propose(p)
            self.assertEqual(checker.check(p, e)["winner"]["degree"], degree)
            with self.assertRaises(ValueError):
                checker.check(p, dict(e, scope="other"))

    def test_correction(self):
        correction.held_out()
        self.assertEqual(correction.field_example(), (50, 77, 0))
        a, terms = direct16.prime_cubics(5)
        v = direct16.kernel(a, terms)[1][0]
        _, q, l = direct16.correct(a, v)
        with self.assertRaisesRegex(ValueError, "field label"):
            correction.replay(5, v, q, {**l, (6, 7, 8): 1, (7, 6, 8): -1})
        with self.assertRaisesRegex(ValueError, "field label"):
            correction.replay(5, v, {**q, ((0, 5), (1, 6)): 1, ((5, 0), (1, 6)): -1}, l)
        with self.assertRaises(ValueError):
            correction.replay(5, {(t[0], t[1], (t[2] + 1) % 6): v[t] for t in v}, q, l)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_LINEAR"), "needs native CLI")
    def test_native(self):
        import tempfile

        for p, expected in [(3, (16, 16, 8, 1)), (5, (36, 54, 72, 2)), (7, (64, 128, 328, 3))]:
            self.assertEqual(correction.local(p), expected)
            with tempfile.TemporaryDirectory() as work:
                one_pair.run(p, Path(work) / str(p))

    @unittest.skipUnless(find_spec("flint"), "python-flint required")
    def test_track_s(self):
        import check_track

        data = json.loads((REL / "track-s.json").read_bytes())
        self.assertEqual(check_track.check(data), dict(solve=98, direct=119))
        for mutation in ("duplicate", "chart", "zero", "solve", "missing"):
            with self.subTest(mutation=mutation), self.assertRaises((ValueError, KeyError)):
                case = deepcopy(data)
                rows = case["records"]
                if mutation == "duplicate":
                    rows[1] = rows[0]
                elif mutation == "chart":
                    a, b = rows[0]["analysis"], rows[3]["analysis"]
                    a["components"], b["components"] = b["components"], a["components"]
                elif mutation == "zero":
                    rows[0]["stratum"]["Z"].pop()
                elif mutation == "solve":
                    a, b = rows[:2]
                    a["solve"], b["solve"] = b["solve"], a["solve"]
                else:
                    rows.pop()
                check_track.check(case)

    @unittest.skipUnless(find_spec("flint"), "python-flint required")
    def test_split(self):
        for p in (0, 5):
            g = dict(characteristic=p, arguments=[[[0, 1], [1]], [[2], [1]], [[1], [1]]], evaluation=None)
            proof = dict(terms=maps.substitution_table(g))
            self.assertEqual(maps.substitution(g, proof)["degrees"].count(2), 1)
            proof["terms"][-1]["weight"] = 0
            with self.assertRaises(ValueError):
                maps.substitution(g, proof)
            with self.assertRaises(ValueError):
                maps.substitution_table(dict(g, evaluation=0))
