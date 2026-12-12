"""Independent known-answer tests for the spectral analysis profile."""

import copy
import contextlib
import io
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
from fractions import Fraction
from unittest.mock import patch

import analysis_cli
import positivity
import spectral


def solve(goal):
    cert = spectral.propose(goal)
    return spectral.verify(goal, cert)


def diagonal(polys, interval=("-2", "2"), change=None):
    n = len(polys)
    if change is None:
        change = [[int(i == j) for j in range(n)] for i in range(n)]
    coefficients = []
    for k in range(max(map(len, polys))):
        values = [p[k] if k < len(p) else 0 for p in polys]
        matrix = [[str(sum(values[r] * change[r][i] * change[r][j] for r in range(n)))
                   for j in range(n)] for i in range(n)]
        coefficients.append(matrix)
    return {"kind": "spectral-inertia", "interval": list(interval), "coefficients": coefficients}


class SpectralTests(unittest.TestCase):
    def test_permanent_kernel_and_irrational_boundaries(self):
        goal = spectral.samples()[0]
        cert = spectral.propose(goal)
        profile = spectral.verify(goal, cert)
        self.assertEqual(profile["genericRank"], 2)
        self.assertEqual([c["inertia"] for c in profile["openCells"]],
                         [[2, 0, 1], [1, 1, 1], [2, 0, 1]])
        for bounds in cert["boxes"]:
            a, b = map(Fraction, bounds)
            self.assertLess((a * a - 2) * (b * b - 2), 0)
        for point in profile["exceptional"]:
            self.assertEqual(point, {"inertia": [1, 0, 2], "contactOrders": [1]})

    def test_dense_congruences_with_prescribed_partial_multiplicities(self):
        for seed in range(7):
            rng = random.Random(seed)
            # Unit triangular changes are invertible over the rationals.
            change = [[rng.randrange(-4, 5) if j > i else int(j == i)
                       for j in range(4)] for i in range(4)]
            polys = [[0, -1], [0, 0, 1], [0, 0, 0, 0, -1], [0]]
            profile = solve(diagonal(polys, change=change))
            self.assertEqual(profile["exceptional"], [
                {"inertia": [0, 0, 4], "contactOrders": [1, 2, 4]}])
            self.assertEqual([c["inertia"] for c in profile["openCells"]],
                             [[2, 1, 1], [1, 2, 1]])

    def test_repeated_algebraic_crossings_and_ambiguous_signs(self):
        # Opposing linear branches in (t² - 2) cancel in the trace.
        profile = solve(diagonal([[-2, 0, 1], [2, 0, -1], [4, 0, -4, 0, 1], [0, 1]]))
        self.assertEqual([p["inertia"] for p in profile["exceptional"]],
                         [[0, 1, 3], [2, 1, 1], [1, 0, 3]])
        self.assertEqual([p["contactOrders"] for p in profile["exceptional"]],
                         [[1, 1, 2], [1], [1, 1, 2]])

    def test_rational_endpoints_zero_and_nontrivial_high_order_touch(self):
        profile = solve(diagonal([[-4, 0, 1], [0, 0, 1]]))
        self.assertEqual([p["contactOrders"] for p in profile["endpoints"]], [[1], [1]])
        self.assertEqual(profile["exceptional"], [{"inertia": [0, 1, 1], "contactOrders": [2]}])
        high = solve(diagonal([[0] * 16 + [1]]))
        self.assertEqual(high["exceptional"][0]["contactOrders"], [16])
        self.assertEqual(solve(diagonal([[0], [0]]))["openCells"][0]["inertia"], [0, 0, 2])

    def test_close_simple_roots_without_sampling(self):
        profile = solve(diagonal([[0, 1], [Fraction(-1, 50000003), 1]], ("-1", "1")))
        self.assertEqual([c["inertia"] for c in profile["openCells"]],
                         [[0, 2, 0], [1, 1, 0], [2, 0, 0]])

    def test_reject_false_algebraic_coverage_and_source_mutations(self):
        goal = spectral.samples()[0]
        cert = spectral.propose(goal)
        for mutation in ("omission", "wrong-root", "order", "endpoint", "charpoly", "hash"):
            changed = copy.deepcopy(cert)
            if mutation == "omission":
                changed["boxes"].pop()
            elif mutation == "wrong-root":
                changed["boxes"][0] = ["-1", "-1"]
            elif mutation == "order":
                changed["result"]["exceptional"][0]["contactOrders"] = [2]
            elif mutation == "endpoint":
                changed["result"]["endpoints"][0]["inertia"][0] = True
            elif mutation == "charpoly":
                changed["charpoly"][1][0] = "32"
            else:
                changed["source"] = "0" * 64
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                spectral.verify(goal, changed)
        goal["interval"][0] = "-3"
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)

    def test_invalid_domains(self):
        for goal in [diagonal([[1]], ("0", "0")), diagonal([[1], [1], [1]] * 3),
                     diagonal([[1, 2]] * 7), diagonal([[1] * 18]),
                     diagonal([[1] * 14, [1] * 14]),
                     dict(diagonal([[1]]), coefficients=[[["3/3"]]]),
                     dict(diagonal([[1]]), coefficients=[[[True]]]),
                     dict(spectral.samples()[1], typo=1)]:
            with self.subTest(goal=goal), self.assertRaises(ValueError):
                spectral.propose(goal)
        with self.assertRaises(spectral.RationalWidthLimit):
            spectral.propose(diagonal([[2**99]]))
        dense = spectral.samples()[1]
        dense["coefficients"][0][0][1] = "42"
        with self.assertRaises(ValueError):
            spectral.propose(dense)

    def test_capacity_report_keeps_false_evidence_distinct(self):
        goal = diagonal([[2]])
        evidence = analysis_cli.construct(goal)
        with TemporaryDirectory() as work:
            target = Path(work) / "goal.json"
            proof = Path(work) / "proof.json"
            target.write_bytes(analysis_cli.wire(goal))

            def replay(candidate, bits):
                proof.write_bytes(analysis_cli.wire(candidate))
                response = io.StringIO()
                with patch("sys.argv", ["analysis_cli", "verify", str(target), str(proof)]), \
                        patch("spectral.MAX_BITS", bits), contextlib.redirect_stdout(response):
                    analysis_cli.main()
                return json.loads(response.getvalue())

            self.assertEqual(replay(evidence, 1)["capacity"], {
                "kind": "rational-width", "stage": "exact-arithmetic",
                "limit_bits": 1, "observed_bits": 2})
            self.assertEqual(replay(evidence, 2)["status"], "established")
            for bad in ("2/2", "1"):
                altered = copy.deepcopy(evidence)
                next(iter(altered["proofs"].values()))["charpoly"][1][0] = bad
                self.assertEqual(replay(altered, 2)["status"], "rejected")

    def test_positivity_reuses_rows_but_rechecks_each_covered_interval(self):
        goal = positivity.samples()[0]
        cells = []
        for interval in (["-3", "0"], ["0", "3"]):
            source = positivity._pencil(goal, interval)
            cells.append({"interval": interval, "proof": spectral.propose(source)})
        with patch("spectral._check_characteristic", wraps=spectral._check_characteristic) as check:
            self.assertEqual(positivity.verify(goal, {"cells": cells})["coverage_cells"], 2)
            self.assertEqual(check.call_count, 1)
        cells[1]["proof"]["source"] = cells[0]["proof"]["source"]
        with self.assertRaisesRegex(ValueError, "source mismatch"):
            positivity.verify(goal, {"cells": cells})

    def test_noncommuting_blocks_pass_and_false_claim_fails(self):
        goal = spectral.samples()[2]
        self.assertEqual(solve(goal)["kind"], "psd")
        cert = spectral.propose(goal)
        cert["result"]["principalMinors"][2][0] = "-1"
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)
        goal["coupling"][0][0] = "1"
        with self.assertRaisesRegex(ValueError, "unresolved"):
            spectral.propose(goal)

    def test_sharp_scalar_boundary(self):
        # epsilon=5, eta=3, gamma*=2, C=-1, two equal couplings of 2.
        goal = {"kind": "spectral-complement", "core": [["2", "0"], ["0", "2"]],
                "coupling": [["2"], ["2"]], "shift": [["5"]], "perturbation": [["-1"]],
                "residualSquared": [["9"]], "gamma": "2"}
        self.assertEqual(solve(goal)["principalMinors"], [["0", "0", "0"], ["0"], ["0"]])
        goal["core"][0][0] = "19/10"
        with self.assertRaisesRegex(ValueError, "unresolved"):
            spectral.propose(goal)

    def test_permuted_semidefinite_factor_and_legacy_replay(self):
        goal = {"kind": "spectral-complement", "gamma": "1",
                "core": [["1", "0", "0", "0"], ["0", "2", "1", "0"],
                         ["0", "1", "2", "0"], ["0", "0", "0", "1"]],
                "coupling": [["0"]] * 4, "shift": [["1"]], "perturbation": [["0"]],
                "residualSquared": [["0"]]}
        cert = spectral.propose(goal)
        self.assertEqual(cert["result"]["format"], "permuted-ldl/1")
        self.assertEqual(cert["result"]["factors"][0]["permutation"], [1, 0, 2, 3])
        self.assertEqual(spectral.verify(goal, cert), cert["result"])
        legacy = dict(cert, result=spectral._complement_minors(spectral._budget_matrices(goal)))
        self.assertEqual(spectral.verify(goal, legacy), legacy["result"])
        altered = copy.deepcopy(goal)
        altered["core"][0][3] = altered["core"][3][0] = "1"
        with self.assertRaisesRegex(ValueError, "does not reconstruct"):
            spectral.verify(altered, dict(cert, source=spectral._source(altered)))

    def test_singular_base_and_punctured_response(self):
        goal = spectral.samples()[3]
        result = solve(goal)
        self.assertEqual(result["point"]["scalar"], "0")
        self.assertEqual(result["scalar"], {"order": 0, "series": ["1", "0", "0", "0"]})
        self.assertEqual(result["vector"][0]["order"], -1)
        self.assertEqual(result["schur"], {"zero": True})
        goal["coefficients"][0] = [["0", "1"], ["1", "1"]]
        goal["coefficients"][1] = [["0", "0"], ["0", "0"]]
        result = solve(goal)
        self.assertEqual(result["point"], {"range": "incompatible"})
        self.assertEqual(result["scalar"]["order"], -2)
        cert = spectral.propose(goal)
        cert["witness"]["kernel"] = ["0"]
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)

    def test_regular_base_recurrence_and_cubic_normalization(self):
        goal = {"kind": "spectral-schur-germ", "base": "1",
                "coefficients": [[["2", "1"], ["1", "0"]], [["-1", "0"], ["0", "0"]]]}
        result = solve(goal)
        self.assertEqual(result["vector"], [{"order": 0, "series": ["1", "1", "1", "1"]}])
        self.assertEqual(result["point"]["vector"], ["1"])
        cert = spectral.propose(goal)
        cert["result"]["scalar"]["series"][3] = "6"
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)
        cert = spectral.propose(goal)
        cert["polynomials"][0][0] = "20"
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)
        goal["coefficients"] = [[["0", "1"], ["1", "0"]]]
        with self.assertRaisesRegex(ValueError, "identically singular"):
            spectral.propose(goal)


if __name__ == "__main__":
    unittest.main()
