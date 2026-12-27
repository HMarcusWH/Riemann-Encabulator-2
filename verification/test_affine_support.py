"""AF1–AF6. The pinned evidence is checked without a native executable."""

import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from fractions import Fraction as Q
from itertools import combinations, permutations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "qa/integration/beilinson-soule"
sys.path[:0] = [str(HERE), str(BASE / "relations")]
import check_graph_periods as exact
import check_linear as linear
import cube12 as cube

CLI = os.environ.get("ENCABULATOR_LINEAR")


def doc(rows):
    return {
        "rows": len(rows),
        "columns": len(rows[0]),
        "entries": [
            [i, j, str(x)] for i, r in enumerate(rows) for j, x in enumerate(r) if x
        ],
    }


def source(name):
    entries = json.loads((BASE / "affine_sources.json").read_bytes())["entries"]
    (entry,) = [v for v in entries if v["id"] == name]
    out = []
    for item in entry["inputs"] + [entry["certificate"]]:
        raw = (BASE / item["file"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise ValueError("fixture changed")
        out.append(json.loads(raw))
    if linear.sha256(out[-1]) != entry["certificate"]["sha256_of_certificate_json"]:
        raise ValueError("certificate changed")
    return out


def panels(n):
    flags = list(permutations(range(n)))
    index = {x: i for i, x in enumerate(flags)}
    parity, entries = [], []
    for i, x in enumerate(flags):
        parity.append((-1) ** sum(a > b for a, b in combinations(x, 2)))
        for k in range(n - 1):
            t = list(x)
            t[k], t[k + 1] = t[k + 1], t[k]
            j = index[tuple(t)]
            if j > i:
                r = len(entries) // 2
                entries.extend([[r, c, str((-1) ** ((-k) % n))] for c in (i, j)])
    return {
        "rows": len(entries) // 2,
        "columns": len(flags),
        "entries": entries,
    }, parity


class FixtureReplay(unittest.TestCase):
    def test_cube(self):
        matrix, rhs, solve = source("w3-cube")
        self.assertEqual(
            linear.check(solve, matrix=matrix, rhs=rhs)["verdict"], "solution"
        )
        rows = [[0] * 24 for _ in range(64)]
        for j, (X, Y) in enumerate(cube.cube_columns()):
            for x in X:
                for i in X:
                    rows[i * 8 + x][j] -= 1
                for i in Y:
                    rows[i * 8 + x][j] += 1
        self.assertEqual(doc(rows)["entries"], matrix["entries"])
        target = [0] * 64
        for base, sign in ((0, -1), (4, 1)):
            for mask, w in enumerate((1, -1, -1, 1)):
                target[8 * (base + mask) + base] = sign * w
        self.assertEqual(linear.vector(rhs, 64), target)
        x = linear.sparse(solve["certificate"]["solution"], 24)
        vectors = [
            [
                0,
                0,
                1,
                1,
                -1,
                -1,
                -1,
                1,
                0,
                -1,
                0,
                1,
                1,
                0,
                -1,
                0,
                1,
                -1,
                -1,
                -1,
                1,
                1,
                0,
                0,
            ],
            [
                1,
                1,
                0,
                0,
                -1,
                -1,
                -1,
                0,
                1,
                -1,
                1,
                0,
                0,
                1,
                -1,
                1,
                0,
                -1,
                -1,
                -1,
                0,
                0,
                1,
                1,
            ],
        ]
        minor = {
            "rows": [*range(13), 14, 16, 17, 18, 19, 20, 21, 36, 37],
            "columns": [*range(21), 22],
        }
        self.assertEqual(
            linear.determinant(
                [[rows[i][j] for j in minor["columns"]] for i in minor["rows"]]
            ),
            -2,
        )
        rank = {
            "rank": 22,
            "prime": 2147483647,
            "minor": minor,
            "kernel": {
                "free_columns": [21, 23],
                "vectors": [linear.sparse_text(d) for d in vectors],
            },
        }
        _, basis = linear.check_rank(linear.Matrix(matrix), rank)
        self.assertEqual(linear.arrangement_bound(x, basis, "histogram"), 12)
        self.assertEqual(linear.arrangement_bound(x, basis, "plane"), 12)

    def test_apartment(self):
        j, s, gap = source("rank-six")
        self.assertEqual(linear.check(gap, matrix=j, second=s)["gap"], 0)
        self.assertEqual(gap["certificate"]["J"]["rank"], 719)
        minor = gap["certificate"]["J"]["minor"]
        self.assertTrue(linear._unit_incidence_minor(linear.Matrix(j), minor["rows"], minor["columns"]))
        a, eps = panels(6)
        self.assertEqual(a["entries"], j["entries"])
        self.assertEqual(doc([[sign] for sign in eps])["entries"], s["entries"])
        for mod, want in ((720, 719), (3, 480), (1, 0)):
            self.assertEqual(
                linear.arrangement_bound(
                    [Q(i % mod * t) for i, t in enumerate(eps)],
                    [list(map(Q, eps))],
                    "histogram",
                ),
                want,
            )

    def test_unit_incidence_minors(self):
        # Check every accepted ternary two-entry minor against an exact
        # determinant. Include arbitrary signs and multiple components.
        rows = [r for r in product((-1, 0, 1), repeat=3) if 0 in r]
        for matrix in product(rows, repeat=3):
            m = linear.Matrix(doc(matrix))
            if linear._unit_incidence_minor(m, [2, 0, 1], [1, 2, 0]):
                self.assertEqual(abs(linear.determinant(matrix)), 1)

        # An unselected fraction changes the scaling of the whole row.
        scaled = linear.Matrix(doc([[1, Q(1, 2)]]))
        self.assertFalse(linear._unit_incidence_minor(scaled, [0], [0]))
        for a in ([[2]], [[1, 1], [1, -1]], [[1, 1], [1, 1]]):
            indices = list(range(len(a)))
            self.assertFalse(linear._unit_incidence_minor(linear.Matrix(doc(a)), indices, indices))

    def test_unreached_component_gets_full_rank_check(self):
        cert = {"rank": 2, "prime": 2147483647, "minor": {"rows": [0, 1], "columns": [0, 1]}}
        self.assertEqual(linear.check_rank(linear.Matrix(doc([[1, 1], [1, -1]])), cert), (2, None))
        with self.assertRaisesRegex(linear.Rejected, "minor is singular"):
            linear.check_rank(linear.Matrix(doc([[1, 1], [1, 1]])), cert)

    def test_compiled(self):
        table = cube.compile_rule()
        self.assertEqual(
            cube.encode(table),
            (BASE / "relations/cube12-compiled-v1.json").read_bytes(),
        )
        integers = cube.ref.Group(0, lambda x, y: x + y, lambda x: -x)
        for a, b, c, d, e, z in product((-1, 0, 1), repeat=6):
            cubic = (a, b, c), (a + b + c - d - e, d, e), z
            cube.column4(integers, cubic, table, formal=True)
        for p, counts in ((3, (8, 14, 7)), (5, (72, 42, 70))):
            self.assertEqual(cube.compare(p, table), counts)
        A, keys = cube.ref.prime_cubics(5)
        key = keys[0]
        with self.assertRaises(ValueError):
            cube.column4(A, key, table, allowed=[])
        with self.assertRaises(ValueError):
            cube.column4(integers, ((1, 1, 1), (3, 4, 5), 0), table)
        for edge in (next(iter(table)), next(k for k in table if k[0][0] == k[0][1])):
            wrong = table.copy()
            del wrong[edge]
            group = cube.ref.free(6)
            a, b, c, d, e, z = (tuple(int(i == j) for j in range(6)) for i in range(6))
            t = (a, b, c), (d, e, group.sub(group.total((a, b, c)), group.add(d, e))), z
            with self.assertRaisesRegex(ValueError, "tensor mismatch"):
                cube.column4(group, t, wrong)
            wrong[edge] = -table[edge]
            with self.assertRaisesRegex(ValueError, "tensor mismatch"):
                cube.column4(group, t, wrong)
            value = wrong.pop(edge)
            wrong[edge[::-1]] = -value
            with self.assertRaisesRegex(ValueError, "tensor mismatch"):
                cube.column4(group, t, wrong)
            if edge[0][0] == edge[0][1]:
                wrong[edge[0][:1], edge[1]] = value
                with self.assertRaisesRegex(ValueError, "multiplicity"):
                    cube.column4(group, t, wrong)

    def test_plane(self):
        for x in ((0, 0, -1), (1, 1, 3)):
            dirs = [list(map(Q, v)) for v in ((1, 0, 1), (0, 1, 1))]
            self.assertEqual(
                linear.arrangement_bound(list(map(Q, x)), dirs, "histogram"), 0
            )
            self.assertEqual(
                linear.arrangement_bound(list(map(Q, x)), dirs, "plane"), 1
            )


@unittest.skipUnless(CLI, "set ENCABULATOR_LINEAR to the native CLI")
class NativeAffine(unittest.TestCase):
    def run_case(self, matrix, rhs, charged=None):
        with tempfile.TemporaryDirectory() as d:
            m, b, c, p = [Path(d) / x for x in "mbcp"]
            for file, data in ((m, matrix), (b, rhs), (c, charged)):
                file.write_text(json.dumps(data))
            files = [m, b] + ([] if charged is None else ["--charged-columns", c])
            out = json.loads(
                subprocess.check_output([CLI, "affine-support", *files, "--out", p])
            )
            cert = json.loads(p.read_bytes())
            self.assertEqual(
                linear.check(cert, matrix=matrix, rhs=rhs, charged_columns=charged),
                out["replay"],
            )
            self.assertEqual(
                json.loads(subprocess.check_output([CLI, "check", p, *files]))[
                    "replay"
                ],
                out["replay"],
            )
            return cert["certificate"]

    def test_relative(self):
        a = doc([[1, 0, 0, 1, 0, 1], [1, 0, 0, 0, 1, 0], [1, 2, -1, 0, 0, 0]])
        self.assertEqual(self.run_case(a, [0, 0, 1], [0, 1, 2])["objective"], 1)
        self.assertEqual(self.run_case(a, [1, 0, 0], [0, 1, 2])["objective"], 0)
        self.assertEqual(self.run_case(a, [0, 0, 1], [])["objective"], 0)
        b = self.run_case(doc([[1, 1, 0], [1, 0, 1], [1, 0, 0]]), [0, 0, 1], [0])
        self.assertEqual((b["objective"], b["support"]), (1, [0, 1, 2]))
        a["rows"] += 1
        self.assertEqual(
            self.run_case(a, [0, 0, 1, 1], [0, 1, 2])["status"], "inconsistent"
        )
        self.assertEqual(self.run_case(doc([[1] * 4]), [1])["status"], "feasible")

    def test_fixed_cost(self):
        # x = (1, 2, 7, 0) + t (2, 4, 0, 1).
        a, b = doc([[1, 0, 0, -2], [0, 1, 0, -4], [0, 0, 1, 0]]), [1, 2, 7]
        proof = self.run_case(a, b, [0, 1, 2])
        self.assertEqual(
            (proof["objective"], proof["solution"]), (1, [[2, "7"], [3, "-1/2"]])
        )
        fixed = doc([[1, 0]])
        for charged in (None, [0], []):
            self.assertEqual(
                self.run_case(fixed, [3], charged)["objective"], int(charged != [])
            )
        self.assertEqual(self.run_case(doc([[0, 0]]), [1])["status"], "inconsistent")
        a = doc([[1], [1]])
        certificate = self.run_case(a, [1, 2])
        certificate["witness"] = [[0, "1"]]
        with self.assertRaises(linear.Rejected):
            linear.check_affine_support(linear.Matrix(a), [1, 2], [0], certificate)

    def test_planar_and_tamper(self):
        a, b = doc([[1] * 3]), [1]
        c = self.run_case(a, b)
        self.assertEqual((c["method"], c["objective"]), ("plane", 1))
        m = linear.Matrix(a)
        for key, value in (
            ("method", "histogram"),
            ("parameters", [[0, "1"]]),
            ("support", []),
            ("objective", 2),
            ("solution", [[1, "2/2"]]),
            ("charged_support", [False]),
        ):
            with self.assertRaises(linear.Rejected):
                linear.check_affine_support(m, b, [0, 1, 2], {**c, key: value})
        bad = deepcopy(c)
        bad["kernel_certificate"]["kernel"]["vectors"].pop()
        with self.assertRaises(linear.Rejected):
            linear.check_affine_support(m, b, [0, 1, 2], bad)

    def test_real(self):
        a, b, _ = source("w3-cube")
        self.assertEqual(self.run_case(a, b)["objective"], 12)
        for n in range(3, 7):
            a, eps = panels(n)
            m = linear.Matrix(a)
            for mod in (len(eps), 3, 1):
                rhs = list(
                    map(int, m.apply([s * (i % mod) for i, s in enumerate(eps)]))
                )
                self.assertEqual(
                    self.run_case(a, rhs)["objective"], len(eps) - len(eps) // mod
                )
            if n == 6:
                original = list(map(int, m.apply([s * i for i, s in enumerate(eps)])))
                for k in (0, 900, 1799):
                    rhs = original.copy()
                    rhs[k] += 1
                    self.assertEqual(self.run_case(a, rhs)["status"], "inconsistent")

    def test_differential(self):
        rng = random.Random(755)
        for _ in range(64):
            rows = [[rng.randrange(-2, 3) for _ in range(4)] for _ in range(3)]
            m = linear.Matrix(doc(rows))
            b = list(map(int, m.apply([rng.randrange(-2, 3) for _ in range(4)])))
            charged = [j for j in range(4) if rng.randrange(2)]
            free = sorted(set(range(4)) - set(charged))
            cols = exact.columns([[Q(v) for v in r] for r in rows])
            answer = next(
                k
                for k in range(len(charged) + 1)
                if any(
                    exact.in_span([cols[j] for j in free + list(t)], list(map(Q, b)))
                    for t in combinations(charged, k)
                )
            )
            result = self.run_case(doc(rows), b, charged)
            if result["status"] == "optimal":
                self.assertEqual(result["objective"], answer)
            else:
                self.assertGreaterEqual(result["objective"], answer)
                self.assertGreater(
                    len(charged)
                    - exact.rank(cols)
                    + exact.rank([cols[j] for j in free]),
                    2,
                )


class RelatedFiniteCases(unittest.TestCase):
    def test_cuts(self):
        import af5_controls as controls

        for n, counts in (
            (4, (4, 6, 2, 4, 2, 0)),
            (5, (6, 12, 9, 6, 6, 0)),
            (6, (7, 19, 27, 7, 12, 0)),
        ):
            j, s = controls.cut_complex(n)
            self.assertEqual(controls.replay_cuts(j, s), counts)
            i, k = next(
                (i, k)
                for i, row in enumerate(j)
                for k, v in enumerate(row)
                if abs(v) > 1 and any(s[k])
            )
            for value in (1 if j[i][k] > 0 else -1, -j[i][k]):
                bad = deepcopy(j)
                bad[i][k] = value
                with self.assertRaises(ValueError):
                    controls.replay_cuts(bad, s)
        self.assertEqual(controls.matched_quartic(), [2, 9, 16, 4, 18, 5, 19, 12])
        with self.assertRaises(ValueError):
            controls.matched_quartic(reverse_slot=9)

    def test_image(self):
        import check_affine_cases as cases

        signs = [[1, 0, 0], [0, -1, 0], [0, 0, 1]]
        goal = {
            "T": [[1, 0, 0], [0, 1, 0], [0, 0, 0]],
            "R": [[0, 1, 0]],
            "source": signs,
            "intermediate": signs,
            "target": [[-1]],
            "D": [[1, 0, 0]],
            "L": [[1], [0], [0]],
            "relations": [],
            "decomposable": [[1, 0, 0]],
        }
        claim = cases.signed_image(goal)
        self.assertEqual(cases.check_signed_image(goal, claim)["odd_image_rank"], 1)
        self.assertTrue(claim["induced_odd_map_surjective"])
        self.assertFalse(claim["target_zero"])
        zero = cases.signed_image({**goal, "R": [[0, 0, 0]]})
        self.assertTrue(zero["induced_odd_map_zero"])
        self.assertFalse(zero["odd_domain_zero"] or zero["induced_odd_map_surjective"])
        with self.assertRaises(ValueError):
            cases.signed_image({**goal, "target": [[1]]})
        signs[2][2] = -1
        with self.assertRaisesRegex(ValueError, "descent"):
            cases.signed_image({**goal, "R": [[0, 1, 1]]})

    def test_quadratic_dependency(self):
        import check_affine_cases as cases

        def check(g):
            return cases.check_quadratic_dependency(
                g,
                {
                    "goal_sha256": cases.digest(g),
                    "source": "70ad208b24cc9705f9b3b37f71b89f5e28d5c7dc:roadmap/SWAP.md",
                },
            )

        for goal in (
            {
                "characteristic": 0,
                "field": "C/R",
                "involution": "conjugation",
                "weight": 1,
            },
            {
                "characteristic": 2,
                "field": "Frac(Omega tensor_c Omega)/fixed",
                "involution": "swap",
                "weight": 3,
            },
        ):
            self.assertIn("all_characteristics", check(goal)["open"])
            for key, value in (
                ("weight", 0),
                ("characteristic", 4),
                ("involution", "duality"),
            ):
                with self.assertRaises(ValueError):
                    check({**goal, key: value})

    def test_relative_chain(self):
        import check_affine_cases as cases

        a = doc([[1, 0], [0, 1], [0, 1]])
        goal = {
            "incidence": a,
            "boundary": [0, 1, 1],
            "charged_columns": [0],
            "absent_rows": [0],
            "next": doc([[0, 1, -1]]),
        }
        evidence = {
            "kind": "affine_support",
            "format": linear.CERTIFICATE_FORMAT,
            "matrix_sha256": linear.Matrix(a).digest(),
            "rhs_sha256": linear.sha256([[1, "1"], [2, "1"]]),
            "charged_columns_sha256": linear.sha256(
                {"field": "Q", "length": 2, "charged_columns": [0]}
            ),
            "certificate": {
                "status": "optimal",
                "method": "zero_cost",
                "solution": [[1, "1"]],
                "support": [1],
                "charged_support": [],
                "objective": 0,
                "lower_bound": 0,
            },
        }
        result = cases.check_relative(goal, evidence)
        self.assertFalse(result["total_optimality_proved"])
        self.assertEqual(result["objective"], 0)
        for override in (
            {"absent_rows": [1]},
            {"next": doc([[0, 1, 1]])},
            {"boundary": [0, 0, 1]},
        ):
            with self.assertRaises(ValueError):
                cases.check_relative(dict(goal, **override), evidence)

    def test_retraction(self):
        import check_affine_cases as cases

        panel = doc([[1, 1]])
        identity = doc([[1, 0], [0, 1]])
        args = (panel, [1], panel, [1], doc([[1]]))
        cases.check_retraction(*args, identity, None, None)
        for h in (doc([[2, 0], [-1, 1]]), doc([[2, 0], [0, 1]])):
            with self.assertRaises(ValueError):
                cases.check_retraction(*args, h, None, None)

    def test_finite_ledger(self):
        import check_affine_cases as cases

        goal = {
            "cycle_id": "toy",
            "number_field": "Q",
            "model_pin": "toy/v1",
            "basis": ["a"],
            "boundary": [1],
            "excluded_places": ["2"],
            "good_reduction": ["smooth"],
            "coefficient_field": "Q",
            "sign": -1,
            "action_id": "flip",
            "origin": "formal",
            "primitive_evidence": "pending",
            "normalization": "unit",
            "rank": 6,
            "slope_bound": 0,
            "cost_unit": "simple",
        }
        place = {
            "place_id": "3",
            "p": 3,
            "f": 1,
            "q": 3,
            "definition_field": "F3",
            "minimum_field": "F3",
            "reduction": doc([[1]]),
            "receipts": {"smooth": "toy/3"},
            "collisions": [[0, 1], [0, -1], [1, 1]],
            "incidence": doc([[1, 1]]),
            "charged_columns": [1],
        }

        def packet(g, p):
            return {
                "cycle_sha256": cases.digest(g),
                "packets": [
                    {
                        "place_sha256": cases.digest(p),
                        "solution": [[0, "1/3"], [1, "1/3"], [2, "1"]],
                        "minimum": None,
                    }
                ],
            }

        evidence = packet(goal, place)
        result = cases.check_places(dict(goal, places=[place]), evidence)
        self.assertEqual(result["width"], 10)
        self.assertEqual(result["scope"], "finite_observations")
        self.assertEqual(result["observations"][0]["collected"], 1)
        for change in (
            {"p": 4, "q": 4},
            {"q": 9},
            {"place_id": "2"},
            {"receipts": {}},
            {"collisions": [[0, 1], [0, 1], [1, 1]]},
        ):
            p = {**place, **change}
            with self.assertRaises(ValueError):
                cases.check_places(dict(goal, places=[p]), packet(goal, p))
        with self.assertRaises(ValueError):
            cases.check_places(
                dict(goal, model_pin="different", places=[place]), evidence
            )
        with self.assertRaises(ValueError):
            cases.check_places(
                dict(goal, places=[place, place]),
                dict(evidence, packets=evidence["packets"] * 2),
            )
        square = dict(goal, origin="pontryagin_square")
        with self.assertRaises(ValueError):
            cases.check_places(dict(square, places=[place]), packet(square, place))

    def test_circle_quotient(self):
        import check_affine_cases as cases

        goal = {
            "P6": [[-1]],
            "P5": [[-1, 0, 0], [0, -1, 0], [0, 0, -1]],
            "P4": [[-1, 0], [0, -1]],
            "d6": [[0], [1], [0]],
            "d5": [[1, 0, 1], [0, 0, 0]],
            "m": [[0, 1]],
            "Z": [[1, 0, 0]],
            "input": [0, 0, 1],
            "image": [[0, 0, 1]],
            "generators": [[1]],
        }
        result = cases.circle_quotient(goal)
        self.assertEqual(result["middle_gap"], 1)
        self.assertFalse(result["literal_cycle"] or result["image_zero"])
        self.assertTrue(
            result["moment_zero"] and result["generated"] and result["ker_m_equals_dZ"]
        )
        self.assertFalse(cases.circle_quotient({**goal, "generators": []})["generated"])
        with self.assertRaises(ValueError):
            cases.circle_quotient({**goal, "m": [[1, 0]]})
        with self.assertRaises(ValueError):
            cases.circle_quotient({**goal, "d6": [[1], [1], [0]]})
