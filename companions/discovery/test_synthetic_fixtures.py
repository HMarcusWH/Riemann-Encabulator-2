"""Algebraic checks of the fixed inputs without a constructor or verifier."""

from fractions import Fraction
from hashlib import sha256
import json
import unittest

from synthetic_fixtures import WIDTHS, cases


def dot(left, right):
    return sum(x * y for x, y in zip(left, right, strict=True))


def action(row, matrix):
    return [dot(row, column) for column in zip(*matrix, strict=True)]


class SyntheticFixtureTests(unittest.TestCase):
    def test_fixed_corpus(self):
        self.assertEqual(WIDTHS, (16, 32, 64, 128, 256, 512))
        problems = []
        identifiers = set()
        structures = {}
        for width in WIDTHS:
            batch = list(cases(width))
            self.assertEqual(sorted(c["rank"] for c in batch), [2, 2, 3])
            self.assertEqual(len({c["family"] for c in batch}), 3)
            for case in batch:
                family = case["family"]
                self.assertTrue(family.isascii())
                self.assertEqual(case["case_id"], f"{family}-{width}")
                identifiers.add(case["case_id"])
                problem = case["problem"]
                problems.append(problem)
                structure = {k: v for k, v in problem.items() if k != "rhs"}
                self.assertEqual(structures.setdefault(family, structure), structure)
        self.assertEqual(len(identifiers), 18)
        self.assertEqual(len(structures), 3)
        # Pin the ordered public corpus so a seed change requires explicit review.
        encoded = json.dumps(problems, sort_keys=True, separators=(",", ":")).encode("ascii")
        self.assertEqual(sha256(encoded).hexdigest(),
                         "a331dd5ac1aad48767e674fd1a70aa24f86ed1280275a890436eba6fff0bbb6e")

    def test_witnesses_and_controls(self):
        for width in WIDTHS:
            for case in cases(width):
                with self.subTest(case=case["case_id"]):
                    self.check_case(width, case)

    def check_case(self, width, case):
        problem = case["problem"]
        rank = case["rank"]
        n = problem["dimension"]
        self.assertEqual(n, 2 * rank)
        scalars = [problem["target"], problem["rhs"], *problem["rows"]]
        for matrix in problem["operators"]:
            scalars.extend(matrix)
        values = [x for vector in scalars for x in vector]
        self.assertTrue(all(x == str(int(x)) for x in values))
        self.assertEqual(case["input_bits"], max(int(x).bit_length() for x in values))

        rows = [list(map(int, row)) for row in problem["rows"]]
        rhs = list(map(int, problem["rhs"]))
        basis = rows[:-1]
        self.assertEqual(len(basis), rank)
        self.assertEqual(rows[-1], [sum(column) for column in zip(*basis, strict=True)])
        self.assertEqual(rhs[-1], sum(rhs[:-1]))
        for i, row in enumerate(basis):
            self.assertEqual([j for j in range(rank) if row[j]], [i])

        # The leading diagonal minor determines the only possible coefficients.
        def coordinates(row):
            weights = [Fraction(row[i], basis[i][i]) for i in range(rank)]
            self.assertEqual(action(weights, basis), row)
            return weights

        operators = [[list(map(int, row)) for row in matrix] for matrix in problem["operators"]]
        target = list(map(int, problem["target"]))
        # Closure gives the upper bound. Successive images under operator zero
        # have a triangular minor of order rank, proving the matching lower bound.
        for matrix in operators:
            for row in basis:
                coordinates(action(row, matrix))
        image = target
        for i in range(rank):
            weights = coordinates(image)
            self.assertNotEqual(weights[i], 0)
            self.assertFalse(any(weights[i + 1:]))
            image = action(image, operators[0])

        effective = target
        for index in problem["word"]:
            effective = action(effective, operators[index])
        weights = coordinates(effective)
        self.assertTrue(any(weights[1:]))  # First observation alone is ambiguous.
        self.assertTrue(any(x.denominator > 1 for x in weights))
        self.assertEqual(dot(weights, rhs[:-1]), case["expected"])

        self.assertNotEqual(case["point"][0], case["alternate"][0])
        for point in (case["point"], case["alternate"]):
            self.assertGreater(point[0], 0)
            self.assertTrue(all(x.bit_length() == width for x in point))
            self.assertNotIn(point[0], map(abs, rhs))
            self.assertEqual([dot(row, point) for row in rows], rhs)
            self.assertEqual(dot(effective, point), case["expected"])


if __name__ == "__main__":
    unittest.main()
