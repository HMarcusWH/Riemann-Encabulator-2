"""The indexed J S = 0 decision of check_linear.py (issue #52, U5).

    python3 -IB -m unittest discover -s verification -p test_zero_product.py -v
    python3 -IB verification/test_zero_product.py --benchmark

The row-indexed check is compared with the earlier column loop, kept in the
checker as product_is_zero_columns. --benchmark times only the product check on
J = [I I] and S = [I; -I], medians of three; it excludes parsing, ranks,
kernels, transport and startup.
"""
from fractions import Fraction
import importlib.util
from pathlib import Path
import random
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("check_linear", ROOT / "verification/check_linear.py")
linear = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(linear)


def matrix(rows, columns, entries):
    return linear.Matrix({"rows": rows, "columns": columns,
                          "entries": sorted([i, j, linear.text(v)] for (i, j), v in entries.items() if v)})


def identity_pair(n, last="-1"):
    """J = [I I] (n x 2n) and S = [I; -I] (2n x n), so J S = 0 unless the last entry changes."""
    J = matrix(n, 2 * n, {**{(i, i): 1 for i in range(n)}, **{(i, n + i): 1 for i in range(n)}})
    s = {**{(i, i): 1 for i in range(n)}, **{(n + i, i): -1 for i in range(n)}}
    s[(2 * n - 1, n - 1)] = Fraction(last)
    return J, matrix(2 * n, n, s)


def both(J, S):
    return linear.product_is_zero(J, S), linear.product_is_zero_columns(J, S)


class ZeroProduct(unittest.TestCase):
    def test_identity_pair_and_a_changed_final_entry(self):
        for n in (1, 2, 30):
            self.assertEqual(both(*identity_pair(n)), (True, True))
            self.assertEqual(both(*identity_pair(n, "-2")), (False, False))

    def test_random_rationals_agree_with_the_column_loop(self):
        rng = random.Random(52)
        zero = 0
        for _ in range(500):
            m, k, n = rng.randint(1, 5), rng.randint(1, 5), rng.randint(1, 5)
            values = [Fraction(rng.randint(-3, 3), rng.randint(1, 3)) for _ in range(4)]
            J = {(i, j): rng.choice(values) for i in range(m) for j in range(k) if rng.random() < 0.5}
            S = {(i, j): rng.choice(values) for i in range(k) for j in range(n) if rng.random() < 0.5}
            if rng.random() < 0.3:  # force a zero product: S in the kernel of J by a dependent column pair
                J = {(i, 0): 1 for i in range(m)} | {(i, 1): -1 for i in range(m)} if k >= 2 else J
                S = {(0, j): 1 for j in range(n)} | {(1, j): 1 for j in range(n)} if k >= 2 else S
            got = both(matrix(m, k, J), matrix(k, n, S))
            self.assertEqual(got[0], got[1], (J, S))
            zero += got[0]
        self.assertGreater(zero, 50)

    def test_long_cancellation_chain(self):
        """Row 0 of J S sums 2,000 terms whose partial sums grow to 1,999 and cancel only at the last."""
        n = 2000
        J = matrix(1, n, {(0, k): 1 for k in range(n)})
        chain = {(k, 0): 1 for k in range(n - 1)}
        self.assertEqual(both(J, matrix(n, 1, chain | {(n - 1, 0): -(n - 1)})), (True, True))
        self.assertEqual(both(J, matrix(n, 1, chain | {(n - 1, 0): Fraction(-(2 * n - 3), 2)})), (False, False))

    def test_empty_dimensions_rows_and_mismatched_shapes(self):
        self.assertEqual(both(matrix(0, 3, {}), matrix(3, 2, {(0, 0): 1})), (True, True))
        self.assertEqual(both(matrix(2, 0, {}), matrix(0, 4, {})), (True, True))
        self.assertEqual(both(matrix(3, 2, {(2, 1): 5}), matrix(2, 0, {})), (True, True))
        self.assertEqual(both(matrix(3, 2, {}), matrix(2, 2, {(0, 0): 1})), (True, True))
        with self.assertRaises(linear.Rejected):
            linear.product_is_zero(matrix(2, 3, {}), matrix(2, 2, {}))


def benchmark():
    print("| n | column loop (ms) | indexed (ms) |")
    print("| ---: | ---: | ---: |")
    for n in (120, 240, 480):
        J, S = identity_pair(n)
        times = {}
        for name, fn in (("columns", linear.product_is_zero_columns), ("indexed", linear.product_is_zero)):
            runs = []
            for _ in range(3):
                start = time.perf_counter()
                assert fn(J, S) is True
                runs.append(time.perf_counter() - start)
            times[name] = sorted(runs)[1] * 1000
        bad = identity_pair(n, "-2")
        if linear.product_is_zero(*bad) or linear.product_is_zero_columns(*bad):
            raise SystemExit("a changed final entry was not detected")
        print(f"| {n} | {times['columns']:.3f} | {times['indexed']:.3f} |")


def end_to_end():
    """Whole checks on stored #52 workloads, with each product routine in turn."""
    import json
    odd = ROOT / "qa/integration/beilinson-soule/odd-sums"
    load = lambda name: json.loads((odd / name).read_bytes())  # noqa: E731
    spec = importlib.util.spec_from_file_location("odd_sums", ROOT / "qa/integration/beilinson-soule/odd_sums.py")
    odd_sums = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(odd_sums)
    work = [("odd-sums gap", load("gap.json"), {"matrix": load("J.json"), "second": load("S.json")})]
    for sector in ("full", "odd"):
        docs = odd_sums.operands(sector)
        work.append((f"odd-sums block quotient, {sector}", load(f"block-quotient-{sector}.json"),
                     {"matrix": docs["J.json"], "second": docs["S.json"], "blocks": docs["blocks.json"],
                      "representative": docs["representative.json"]}))
    print("| workload | column loop (ms) | indexed (ms) |")
    print("| --- | ---: | ---: |")
    saved = linear.product_is_zero
    for label, cert, inputs in work:
        times = {}
        for name, fn in (("columns", linear.product_is_zero_columns), ("indexed", saved)):
            linear.product_is_zero = fn
            runs = []
            for _ in range(3):
                start = time.perf_counter()
                linear.check(cert, **inputs)
                runs.append(time.perf_counter() - start)
            times[name] = sorted(runs)[1] * 1000
        linear.product_is_zero = saved
        print(f"| {label} | {times['columns']:.1f} | {times['indexed']:.1f} |")


if __name__ == "__main__":
    if sys.argv[1:] == ["--end-to-end"]:
        end_to_end()
        sys.exit(0)
    if sys.argv[1:] == ["--benchmark"]:
        benchmark()
    else:
        unittest.main()
