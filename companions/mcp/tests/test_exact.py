"""Portable exact operations and their rejection boundaries."""
from fractions import Fraction
from itertools import combinations_with_replacement
from math import isqrt
import unittest

from encabulator_mcp import exact, registry


def mobius(n):
    value = 1
    for p in range(2, isqrt(n) + 1):
        if n % (p*p) == 0:
            return 0
        if n % p == 0:
            n //= p
            value *= -1
    return -value if n > 1 else value


class ExactTools(unittest.TestCase):
    def test_examples(self):
        for name, args in exact.EXAMPLES.items():
            with self.subTest(name=name):
                parsed = registry.model(name).model_validate(args)
                self.assertIsInstance(registry.TOOLS[name](**parsed.model_dump()), dict)
        self.assertEqual(exact.exact_arithmetic("add", ["1/2", "1/3"])["value"], "5/6")

    def test_rationals(self):
        for op, value in [("min", "-1/4"), ("max", "3/2"), ("divide", "-6"),
                          ("subtract", "7/4"), ("multiply", "-3/8"), ("compare", "1")]:
            self.assertEqual(exact.exact_arithmetic(op, ["3/2", "-1/4"])["value"], value)
        self.assertEqual(exact.exact_arithmetic("power", ["1/2", -3])["value"], "8")
        for value in (True, 1.0, "2/4", 2**53, "-0", "1/0", "1e10", "9"*257):
            with self.assertRaises(ValueError):
                exact.exact_arithmetic("add", [value])
        for operation, operands in [("divide", [1, 0]), ("power", [0, -1]), ("power", [0, 0]),
                                    ("power", [2, 257]), ("power", ["9"*200, 200]),
                                    ("add", []), ("subtract", [1])]:
            with self.assertRaises(ValueError):
                exact.exact_arithmetic(operation, operands)

    def test_intervals(self):
        for op, bounds in [("add", ["-2", "6"]), ("subtract", ["-8", "0"]),
                           ("multiply", ["-16", "8"]), ("divide", ["-2", "1"]),
                           ("intersect", ["2", "2"])]:
            self.assertEqual(exact.exact_interval(op, [-4, 2], [2, 4])["interval"], bounds)
        self.assertEqual(exact.exact_interval("intersect", [0, 1], [2, 3])["interval"], [])
        for interval in ([0], [1, 0], [-1, 1], [0, 1]):
            with self.assertRaises(ValueError):
                exact.exact_interval("divide", [1, 1], interval)

    def test_polynomials(self):
        self.assertEqual(exact.exact_polynomial("derivative", [5]), {"coefficients": ["0"]})
        self.assertEqual(exact.exact_polynomial("evaluate", [1, -2, 1], point="1/2"), {"value": "1/4"})
        self.assertEqual(exact.exact_polynomial("multiply", [-1, 1], [1, 1])["coefficients"],
                         ["-1", "0", "1"])
        self.assertEqual(exact.exact_polynomial("divmod", [1, 0, 1], [-1, 1, 0]),
                         {"quotient": ["1", "1"], "remainder": ["2"]})
        self.assertEqual(exact.exact_polynomial("gcd", [-1, 0, 1], [3, -3])["coefficients"],
                         ["-1", "1"])
        for args in [("divmod", [1], [0, 0]), ("gcd", [0], [0]), ("evaluate", [1]),
                     ("derivative", [1], [0]), ("multiply", [1], [])]:
            with self.assertRaises(ValueError):
                exact.exact_polynomial(*args)

    def test_matrices(self):
        matrix = [[0, "1/2"], [-2, 3]]
        self.assertEqual(exact.exact_matrix("determinant", matrix)["value"], "1")
        inverse = exact.exact_matrix("inverse", matrix)["matrix"]
        self.assertEqual(exact.exact_matrix("multiply", matrix, other=inverse)["matrix"],
                         [["1", "0"], ["0", "1"]])
        self.assertEqual(exact.exact_matrix("gram", [[1, 2, 3]])["matrix"],
                         [["1", "2", "3"], ["2", "4", "6"], ["3", "6", "9"]])
        self.assertEqual(exact.exact_matrix("rank", [[1, 2], [2, 4]])["rank"], 1)
        self.assertEqual(exact.exact_matrix("inverse", [[0]])["kind"], "singular")
        for args in [("inverse", [[1, 2]]), ("solve", [[0]]), ("rank", [[1], [2, 3]]),
                     ("rank", []), ("rank", [[0]*25]), ("multiply", [[0]], None, [[1], [2]])]:
            with self.assertRaises(ValueError):
                exact.exact_matrix(*args)

    def test_linear_witnesses(self):
        self.assertEqual(exact.exact_matrix("solve", [[1], [2]], [2, 4])["solution"], ["2"])
        result = exact.exact_matrix("solve", [[1], [2]], [2, 5])
        self.assertEqual(result["kind"], "inconsistent")
        a, b = map(Fraction, result["left"])
        self.assertEqual(a + 2*b, 0)
        self.assertNotEqual(2*a + 5*b, 0)
        result = exact.exact_matrix("solve", [[1, 2]], [3])
        self.assertEqual(result["kind"], "nonunique")
        self.assertEqual(result["direction"], ["-2", "1"])
        result = exact.exact_matrix("observe", [[1, 2]], [3], target=[2, 4])
        self.assertEqual((result["kind"], result["value"]), ("forced", "6"))
        result = exact.exact_matrix("observe", [[1, 2]], [3], target=[1, 1])
        self.assertEqual(result["kind"], "ambiguous")

    def test_threshold(self):
        self.assertEqual(exact.threshold_determinant([], [])["value"], 1)
        for size in range(1, 4):
            rows = list(map(list, combinations_with_replacement([2, 1, 0], size)))
            for x in rows:
                for y in rows:
                    matrix = [[int(b < a) for b in y] for a in x]
                    self.assertEqual(exact.threshold_determinant(x, y)["value"],
                                     int(exact.exact_matrix("determinant", matrix)["value"]))
        with self.assertRaises(ValueError):
            exact.threshold_determinant([1, 2], [1, 0])

    def test_signed_cells(self):
        for p, q in [(5, 4), (9, 8), (31, 30)]:
            expected = [sum(mobius(n) for n in range(k*k + 1, (p*k*k + q-1)//q))
                        for k in range(32)]
            self.assertEqual(exact.signed_mobius_sums(32, p, q)["sums"], expected)
        for args in [(False,), (3,), (6,), (8192,), (4, 1, 1), (4, 2, 1), (4, 1, 0)]:
            with self.assertRaises(ValueError):
                exact.signed_mobius_sums(*args)


if __name__ == "__main__":
    unittest.main()
