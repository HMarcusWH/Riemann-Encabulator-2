"""Independent algebra and adversarial input tests for the bounded EA01/04 pilot."""

import copy
from fractions import Fraction as Q
import json
import random
import unittest

import weil


class PowerEnergy(unittest.TestCase):
    def test_exact_integrals(self):
        for goal, expected in zip(weil.samples(), ("8", "48")):
            cert = weil.propose(goal)
            result = weil.verify(goal, json.loads(json.dumps(cert)))
            self.assertEqual(result["interval"], [expected] * 2)
            self.assertTrue(result["exact"])

    def test_nondyadic_and_collapsed(self):
        goal = weil.samples()[2]
        result = weil.verify(goal, weil.propose(goal))
        lo, hi = map(Q, result["interval"])
        # Invert 4/3*(16 sqrt(2)-8) and compare squares.
        self.assertLess((Q(3, 4) * lo + 8) ** 2, 512)
        self.assertGreater((Q(3, 4) * hi + 8) ** 2, 512)
        self.assertLess(hi - lo, Q(2, 2 ** 80))
        for patch in ({"Y": "1"}, {"L": "1", "Y": "7/3"}):
            case = dict(goal, **patch)
            self.assertEqual(weil.verify(case, weil.propose(case))["interval"], ["0", "0"])

    def test_invalid_roots_and_scope(self):
        goal = weil.samples()[1]
        cert = weil.propose(goal)
        cert["floors"][1] = str(int(cert["floors"][1]) - 1)
        with self.assertRaises(ValueError):
            weil.verify(goal, cert)
        for patch in ({"bits": True}, {"bits": 200}, {"p": "0"}, {"p": "1/67"},
                      {"a": "0"}, {"L": "1/2"}, {"Y": "01"}, {"p": "4/2"},
                      {"Y": "18446744073709551616"}, {"cofinal": True}):
            case = dict(goal, **patch)
            with self.assertRaises(ValueError):
                weil.propose(case)

    def test_integer_powers_grid(self):
        for a in range(1, 5):
            for length in range(1, 5):
                for base in ("9/7", "16/3", "2", "77/47"):
                    goal = {"kind": "power-energy", "p": "1", "a": str(a),
                            "Y": base, "L": str(length), "bits": 49}
                    lo, hi = map(Q, weil.verify(goal, weil.propose(goal))["interval"])
                    reference = (Q(base) ** (length * a) - Q(base) ** a) / a
                    self.assertLessEqual(lo, reference)
                    self.assertGreaterEqual(hi, reference)


def dense_direction(goal, b):
    """Explicit matrix sum using supplied left endpoints and no commutator."""
    cutoff = len(goal["seed"]) - 1
    parity = 1 if goal["parity"] == "even" else -1
    axis = range(-cutoff, cutoff + 1)
    u = {n: Q(goal["seed"][abs(n)]) * (parity if n < 0 else 1) * (b + n ** 2)
         for n in axis}
    # The two rational sums encode the pole term after common factors.
    assert sum(u[n] / (b + n ** 2) for n in axis) == 0
    assert sum(n * u[n] / (b + n ** 2) for n in axis) == 0
    modes = {0: Q(0)}
    for n in range(1, cutoff + 1):
        modes[n] = sum(Q(goal[key][n - 1][0]) for key in ("archModes", "primeModes"))
        modes[-n] = -modes[n]
    norm = sum(x ** 2 for x in u.values())
    total = -(Q(goal["shift"]) + Q(goal["archScalar"][0])) * norm
    for i in axis:
        for j in axis:
            if i == j:
                entry = sum(Q(goal[key][abs(i)][0]) for key in ("archDiagonal", "primeDiagonal"))
            else:
                entry = (modes[j] - modes[i]) / (i - j)
            total -= u[i] * u[j] * entry
    return total, norm


class WeilDirections(unittest.TestCase):
    def test_pi_bracket_and_dense_direction(self):
        rng = random.Random(49133)
        known = Q("3.14159265358979323846264338327950288419716939937510")
        for parity in ("odd", "even"):
            for cutoff in (5, 6, 9, 12):
                goal = weil._example_direction(cutoff, parity)
                for key in ("archModes", "primeModes", "archDiagonal", "primeDiagonal"):
                    goal[key] = [[str(Q(rng.randint(-10, 10), 9))] * 2 for _ in goal[key]]
                goal["shift"] = "-3/5"
                goal["archScalar"] = ["5/6", "5/6"]
                aperture = Q(goal["aperture"])
                b = (aperture / (4 * known)) ** 2
                lo, hi = weil._physical_parameter(aperture)
                self.assertLessEqual(lo, (aperture / (4 * (known + Q(1, 10 ** 50)))) ** 2)
                self.assertGreaterEqual(hi, b)
                reference, norm = dense_direction(goal, b)
                result = weil.verify(goal, weil.propose(goal))
                self.assertEqual(result["status"], "conditional")
                for key, value in (("interval", reference), ("physicalNormSquared", norm)):
                    lower, upper = map(Q, result[key])
                    self.assertLessEqual(lower, value)
                    self.assertGreaterEqual(upper, value)

    def test_canonical_cutoffs_and_signs(self):
        for goal in weil.samples()[3:]:
            outcome = weil.verify(goal, weil.propose(goal))
            self.assertEqual(outcome["sign"], "negative")
            positive = dict(goal, shift="-10")
            self.assertEqual(weil.verify(positive, weil.propose(positive))["sign"], "positive")
            broad = dict(goal, archScalar=["-100", "100"])
            self.assertEqual(weil.verify(broad, weil.propose(broad))["sign"], "unresolved")

    def test_shared_mode_width_against_entrywise_boxes(self):
        for goal in weil.samples()[3:]:
            for key in ("archDiagonal", "primeDiagonal", "primeModes"):
                goal[key] = [["0", "0"] for _ in goal[key]]
            goal["archModes"] = [["-1", "1"] for _ in goal["archModes"]]
            goal["archScalar"] = ["0", "0"]
            outcome = weil.verify(goal, weil.propose(goal))
            norm_lo, norm_hi = map(Q, outcome["physicalNormSquared"])
            k = outcome["cutoff"]
            b_lo = weil._physical_parameter(Q(goal["aperture"]))[0]
            # Lower bound for the radius when every matrix entry has its
            # own independent copy of the uncertain modes.
            u = {i: abs(Q(goal["seed"][abs(i)])) * (b_lo + i * i)
                 for i in range(-k, k + 1)}
            radius = sum(u[i] * u[j] * (int(i != 0) + int(j != 0)) / abs(i - j)
                         for i in u for j in u if i != j)
            self.assertGreater(radius, 5 * norm_hi)
            self.assertLess(Q(outcome["interval"][1]), Q(11, 10) * norm_lo)
            shifted = dict(goal, shift="-2")
            self.assertEqual(weil.verify(shifted, weil.propose(shifted))["sign"], "positive")

    def test_invalid_inputs(self):
        goal = weil.samples()[4]
        for patch in ({"parity": "even"}, {"aperture": "1"}, {"aperture": "49"},
                      {"archModes": []}, {"archScalar": ["2", "1"]},
                      {"seed": ["0"] * 6}, {"seed": ["1"] + goal["seed"][1:]},
                      {"seed": goal["seed"][:-1] + ["13"]}, {"metric": "euclidean"}):
            with self.assertRaises(ValueError):
                weil.propose(dict(goal, **patch))

    def test_missing_channel_and_stale_certificates(self):
        goal = weil.samples()[3]
        cert = weil.propose(goal)
        for key in ("archScalar", "archDiagonal", "primeDiagonal", "primeModes", "archModes"):
            missing = dict(goal)
            del missing[key]
            with self.assertRaises(ValueError):
                weil.verify(missing, cert)
        for patch in ({"shift": "1"}, {"aperture": "14"}, {"archScalar": ["0", "0"]}):
            with self.assertRaises(ValueError):
                weil.verify(dict(goal, **patch), cert)
        for key in ("diagonalWeights", "modeWeights"):
            changed = copy.deepcopy(cert)
            changed[key][0][0] = "123456"
            with self.assertRaises(ValueError):
                weil.verify(goal, changed)
        with self.assertRaises(ValueError):
            weil.verify(goal, dict(cert, status="established"))


if __name__ == "__main__":
    unittest.main()
