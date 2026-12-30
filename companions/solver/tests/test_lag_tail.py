"""Independent finite and tail checks against the archived B11 comparison."""
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "companions/discovery"))
from composition_calculus import bounds

PARAMS = ("diagonal", "divisor", "slope", "offset", "input_base", "weight_base", "start", "stop")


class LagTail(unittest.TestCase):
    def test_matched_questions(self):
        path = ROOT / "verification/measurements/2026-12-30-peers/peer.json"
        cases = json.loads(path.read_bytes())["cases"]
        for name in ("default", "later"):
            ref = cases["B11-" + name]["proof"]
            result = bounds(*(ref["question"][key] for key in PARAMS))
            self.assertEqual(result["coarse"], ref["upper"])
            self.assertEqual(result["prefix"], ref["worst_prefix"])
            self.assertEqual(result["prefix_majorant"], ref["refined_upper"])
            lower, upper = map(Q, result["worst_case"])
            self.assertLess(Q(ref["worst_prefix"]), lower)
            self.assertLess(lower, upper)
            self.assertLess(upper, Q(ref["refined_upper"]))

    def test_prefix_is_attained(self):
        result = bounds(-1, 2, 3, 1, 16, 32, 0, 8)
        candidates = {}
        for signs in product([-1, 1], repeat=8):
            xs = []
            for n, sign in enumerate(signs):
                xs.append(-(sign * 16**n + ((3*n+1)*xs[n//2] if n else 0)))
            candidates[signs] = sum(Q(abs(v), 32**j) for j, v in enumerate(xs))
        self.assertEqual(len(candidates), 256)
        self.assertEqual(max(candidates.values()), Q(result["prefix"]))
        self.assertEqual(candidates[tuple(result["signs"])], max(candidates.values()))

    def test_longer_prefix_and_independent_envelope(self):
        # At 512 the remaining uniform tail is smaller than the tightest
        # projected correction in this panel, including k=11 and B/W=18/32.
        # A longer forward series plus the unavoidable response after 512.
        # The independent upper at 512 also includes the entire lag correction.
        seen = 0
        for d, k, a, b, B, W, H in product(
            [-1, 1], [2, 3, 4, 11], [-3, 0, 4], [-1, 0, 2], [16, 18], [32, 33], [8, 11, 64]
        ):
            result = bounds(d, k, a, b, B, W, 3, H)
            lo, hi = map(Q, result["worst_case"])
            h = []
            for j in range(512):
                h.append(B**j + (abs(a*j+b)*h[j//k] if j else 0))
            # Accumulate on a common denominator to keep the large check cheap.
            numerator = 0
            for term in h[3:]:
                numerator = numerator*W + term
            value = Q(numerator, W**(len(h)-1))
            tail = Q(B, W)**512/(1-Q(B, W))
            gain = Q(B, B-2*abs(a)-abs(b))
            self.assertLessEqual(lo, value+tail)
            self.assertLessEqual(value+gain*tail, hi)
            self.assertLessEqual(hi, Q(result["prefix_majorant"]))
            self.assertLessEqual(Q(result["prefix_majorant"]), Q(result["coarse"]))
            if not (a or b):
                self.assertEqual(lo, hi)
            seen += 1
        self.assertEqual(seen, 864)

    def test_reject_out_of_domain(self):
        args = [-1, 2, 3, 1, 16, 32, 8, 64]
        for i, bad in ((0, True), (0, 2), (1, 1), (2, 8), (3, -10),
                       (4, 7), (5, 16), (6, -1), (7, 8), (7, 257)):
            changed = args.copy()
            changed[i] = bad
            with self.assertRaises(ValueError):
                bounds(*changed)


if __name__ == "__main__":
    unittest.main()
