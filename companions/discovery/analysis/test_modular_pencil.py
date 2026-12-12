"""Finite field proposals still pass through the independent exact verifier."""
import contextlib
from copy import deepcopy
from fractions import Fraction as Q
import io
import json
from math import isqrt, prod
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import analysis_cli as api
import modular_pencil as mp
import spectral
from test_spectral import diagonal


class ModularPencil(unittest.TestCase):
    def contrast(self, goal, budget=len(mp.PRIMES)):
        reference = api.construct(goal)
        with patch("spectral._check_characteristic", wraps=spectral._check_characteristic) as check:
            proposed, result = mp.construct_checked(goal, budget)
            check.assert_called_once()
        self.assertEqual(api.wire(proposed), api.wire(reference))
        self.assertEqual(result["status"], "established")
        return result["proposal"]

    def test_prime_table(self):
        self.assertEqual(len(mp.PRIMES), len(set(mp.PRIMES)))
        for p in mp.PRIMES:
            self.assertTrue(spectral.MAX_TOTAL < p < 2**30)
            self.assertTrue(all(p % k for k in range(2, isqrt(p)+1)))

    def test_zero_rank_degree_drop_repeats_and_nonzero_contacts(self):
        for goal in [*spectral.samples()[:2], diagonal([[0], [0]]),
                     diagonal([[2, 0, 0], [2, 0, 0], [0, 0, 0]]),
                     diagonal([[-2, 0, 1]] * 3), diagonal([[0, -3], [0, 3], [0, 0, 1]]),
                     diagonal([[0, 0, 0, 0, 1]] * 6), diagonal([[0]*16 + [1]])]:
            stats = self.contrast(goal)
            self.assertEqual(stats["method"], "modular")
            self.assertEqual(stats["used_primes"], list(mp.PRIMES[:1]))

    def test_skip_denominator_primes_and_preserve_degree(self):
        p = mp.PRIMES[0]
        goal = diagonal([[Q(1, p), Q(-2, p)], [1]])
        stats = self.contrast(goal)
        self.assertEqual(stats["skipped_primes"], [p])
        self.assertGreater(len(stats["used_primes"]), 1)
        self.assertNotIn(p, stats["used_primes"])
        # A leading term vanishes in the first field only.
        stats = self.contrast(diagonal([[1, -p]]))
        self.assertEqual(len(stats["used_primes"]), 2)

    def test_budget_falls_back_before_modular_work(self):
        p = mp.PRIMES[0]
        with patch("modular_pencil._residues", side_effect=AssertionError):
            for goal in [diagonal([[2**92]]), diagonal([[Q(1, p)]])]:
                stats = self.contrast(goal, 1)
                self.assertEqual(stats["fallback"], "prime-budget")
                self.assertEqual(stats["used_primes"], [])
                self.assertEqual(stats["method"], "rational")
            matrix = [["0"] * 6 for _ in range(6)]
            denominators = iter((*mp.PRIMES, 109))
            for i in range(6):
                for j in range(i+1):
                    matrix[i][j] = matrix[j][i] = str(Q(1, next(denominators, 1)))
            stats = self.contrast(dict(kind="spectral-inertia", interval=["0", "1"], coefficients=[matrix]))
            self.assertEqual(stats["fallback"], "denominator-budget")

    def test_product_of_primes_is_no_proof(self):
        goal = diagonal([[2**35], [3], [5]])
        with patch("spectral._propose_rows", side_effect=AssertionError):
            proof, result = mp.construct_checked(goal)
        primes = result["proposal"]["used_primes"]
        self.assertGreater(len(primes), 1)
        altered = deepcopy(proof)
        row = altered["proofs"][api.digest(goal)]["charpoly"][-1]
        old = int(row[0])
        row[0] = str(old + prod(primes))
        for p in primes:
            self.assertEqual(old % p, int(row[0]) % p)
        with self.assertRaisesRegex(ValueError, "wrong characteristic polynomial"):
            api.replay(goal, altered)

    def test_seeded_interpolation(self):
        rng = random.Random(307)
        for _ in range(40):
            n = rng.randint(1, 6)
            degree = rng.randint(0, min(16, 24 // n))
            coeff = []
            for _ in range(degree+1):
                matrix = [[0] * n for _ in range(n)]
                for i in range(n):
                    for j in range(i+1):
                        matrix[i][j] = matrix[j][i] = Q(rng.randint(-200, 200), rng.randint(1, 7))
                coeff.append(matrix)
            stats = {"skipped_primes": []}
            rows = mp._modular_rows(coeff, len(mp.PRIMES), stats)
            self.assertEqual(rows, spectral._propose_rows(coeff))
            spectral._check_characteristic(coeff, rows)

    def test_domain_and_original_goal(self):
        goal = spectral.samples()[0]
        for budget in [0, True, 17, -1, "1"]:
            with self.assertRaises(ValueError):
                mp.construct_checked(goal, budget)
        for invalid in [dict(goal, extra=True), dict(goal, interval=["1", "1"]),
                        dict(kind="all", goals=[goal]), spectral.samples()[2]]:
            with self.assertRaises(ValueError):
                mp.construct_checked(invalid)
        with self.assertRaises(spectral.RationalWidthLimit):
            mp.construct_checked(diagonal([[2**96]]))
        packet, _ = mp.construct_checked(goal)
        with self.assertRaises(ValueError):
            api.replay(dict(goal, interval=["-1", "2"]), packet)

    def test_cli_writes_only_after_replay(self):
        goal = spectral.samples()[0]
        with TemporaryDirectory() as work:
            source, out = Path(work)/"in.json", Path(work)/"out.json"
            source.write_bytes(api.wire(goal))
            with patch("sys.argv", ["modular_pencil", str(source), str(out), "--compare"]):
                with patch("analysis_cli.replay", side_effect=ValueError("rejected")), \
                        contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(mp.main(), 2)
                self.assertFalse(out.exists())
                response = io.StringIO()
                with contextlib.redirect_stdout(response):
                    self.assertEqual(mp.main(), 0)
                self.assertTrue(json.loads(response.getvalue())["comparison"]["same_proof"])
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(mp.main(), 2)  # Existing output is preserved.
                self.assertEqual(out.read_bytes(), api.wire(api.construct(goal)))


if __name__ == "__main__":
    unittest.main()
