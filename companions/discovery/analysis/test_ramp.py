"""Independent Decimal series checks and adversarial exact certificate tests."""

from copy import deepcopy
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
import unittest

import analysis_cli
import ramp


GAMMA = D("0.57721566490153286060651209008240243104215933593992359880576723")
SUPPORT = [(2, 2), (3, 3), (4, 2), (5, 5), (7, 7), (8, 2), (9, 3), (11, 11),
           (13, 13), (16, 2), (17, 17), (19, 19), (23, 23), (25, 5), (27, 3),
           (29, 29), (31, 31), (32, 2), (37, 37), (41, 41), (43, 43), (47, 47),
           (49, 7), (53, 53), (59, 59), (61, 61), (64, 2), (67, 67), (71, 71),
           (73, 73), (79, 79), (81, 3), (83, 83), (89, 89), (97, 97),
           (101, 101), (103, 103), (107, 107), (109, 109), (113, 113),
           (121, 11), (125, 5)]


def reference_integral(left, right, first_moment=False):
    """Separate numerical reference using integer panels and midpoint series."""
    with localcontext() as context:
        context.prec = 78
        total = D(0)
        logs = {p: D(p).ln() for _, p in SUPPORT}
        for x in range(left, right):
            midpoint = D(x) + D("0.5")
            halfwidth = 1 / (2 * midpoint)
            active = [(n, logs[p]) for n, p in SUPPORT if n <= x]
            constant = 1 + GAMMA - midpoint.ln()
            constant += sum(weight * (D(1) / n - 1 / midpoint) for n, weight in active)
            beta = sum(weight for _, weight in active) / midpoint
            series = [constant] + [(-1) ** k * (D(1) / k - beta) for k in range(1, 68)]
            for order in range(0, len(series), 2):
                if first_moment:
                    coefficient = sum(series[k] * (-1) ** (order - k) for k in range(order + 1))
                    coefficient /= midpoint
                else:
                    coefficient = sum(series[k] * series[order - k] for k in range(order + 1))
                total += coefficient * halfwidth ** order / (order + 1)
        return Q(total)


class LiteralRampTest(unittest.TestCase):
    def test_constants_and_support(self):
        low, high = ramp._gamma()
        self.assertLess(low, Q(GAMMA))
        self.assertGreater(high, Q(GAMMA))
        self.assertLess(high - low, Q(1, 10 ** 31))
        self.assertEqual(ramp._scan(125), [list(pair) for pair in SUPPORT])
        self.assertEqual(ramp._enumerate(125), ramp._scan(125))
        with localcontext() as context:
            context.prec = 70
            for n in range(1, 126):
                low, high = ramp._log(n)
                self.assertLessEqual(low, Q(D(n).ln()))
                self.assertGreaterEqual(high, Q(D(n).ln()))

    def test_independent_series_and_bounds(self):
        for goal in ramp.samples():
            source = ramp.propose(goal)
            result = ramp.verify(goal, source)
            self.assertIs(result["canonicalPowerWindow"], True)
            lower, upper = map(Q, result["interval"])
            ref = reference_integral(goal["lower"], goal["upper"])
            self.assertLess(lower, ref)
            self.assertGreater(upper, ref)
            self.assertLess(upper - lower, Q(1, 10 ** 28))

    def test_support_and_positive_cell_coverage(self):
        goal = ramp.samples()[0]
        cert = ramp.propose(goal)
        self.assertEqual(cert["events"], [list(pair) for pair in SUPPORT[:6]])
        self.assertEqual([(c["left"], c["right"]) for c in cert["cells"]],
                         [(4, 5), (5, 7), (7, 8)])
        full = dict(goal, lower=1, upper=125)
        self.assertFalse(ramp.verify(full, ramp.propose(full))["canonicalPowerWindow"])
        for panel in ramp.propose(full)["cells"]:
            self.assertGreater(min(Q(box[0]) for box in panel["endpointG"]), 0)

    def test_extended_canonical_window(self):
        goal = {"kind": "literal-ramp-energy", "lower": 25, "upper": 125}
        cert = ramp.propose(goal)
        result = ramp.verify(goal, cert)
        self.assertIs(result["canonicalPowerWindow"], True)
        self.assertEqual(result["cells"], 28)
        self.assertEqual(result["primePowers"], 42)
        self.assertEqual(cert["events"][-1], [125, 5])
        lower, upper = map(Q, result["interval"])
        ref = reference_integral(25, 125)
        self.assertLess(lower, ref)
        self.assertGreater(upper, ref)
        self.assertLess(upper - lower, Q(3, 10 ** 28))
        del cert["events"][-1]
        with self.assertRaises(ValueError):
            ramp.verify(goal, cert)

    def test_literal_moment_replay(self):
        for start, stop, tolerance in ((1, 125, Q(1, 10**17)), (50, 125, Q(1, 10**28))):
            goal = {"kind": "literal-ramp-moment", "lower": start, "upper": stop}
            receipt = analysis_cli.construct(goal)
            result = analysis_cli.replay(goal, receipt)["results"][0]
            lower, upper = map(Q, result["interval"])
            reference = reference_integral(start, stop, first_moment=True)
            # The first midpoint series at x=1 has only 67 terms, so check an
            # independent numerical tolerance there. Later panels converge faster.
            if start == 1:
                self.assertLess(abs(lower - reference), tolerance)
                self.assertLess(abs(upper - reference), tolerance)
            else:
                self.assertLess(lower, reference)
                self.assertGreater(upper, reference)
                self.assertLess(upper - lower, tolerance)
        # A true strict bound that the energy bound on the same window misses.
        strict_upper = Q(443, 20000)
        self.assertLess(upper, strict_upper)
        energy_goal = dict(goal, kind="literal-ramp-energy")
        energy_cert = ramp.propose(energy_goal)
        energy_upper = Q(ramp.verify(energy_goal, energy_cert)["interval"][1])
        self.assertGreater(energy_upper * (Q(1, 50) - Q(1, 125)), strict_upper**2)
        with self.assertRaises(ValueError):
            ramp.verify(goal, energy_cert)
        proof = receipt["proofs"][analysis_cli.digest(goal)]
        proof["cells"][0]["mass"] = ["0", "0"]
        with self.assertRaises(ValueError):
            analysis_cli.replay(goal, receipt)

    def test_stale_and_modified_evidence(self):
        goal = ramp.samples()[0]
        cert = ramp.propose(goal)
        with self.assertRaises(ValueError):
            ramp.verify(dict(goal, upper=9), cert)
        for route, value in ((("pin",), "stale"), (("gamma", 0), "0"),
                             (("cells", 1, "right"), 8), (("cells", 0, "mass", 1), "0"),
                             (("events", 2, 1), 4), (("window", 0), 4.0),
                             (("events",), cert["events"][:-1]),
                             (("cells",), cert["cells"][:-1]), (("extra",), 1)):
            mutated = deepcopy(cert)
            field = mutated
            for key in route[:-1]:
                field = field[key]
            field[route[-1]] = value
            with self.assertRaises(ValueError):
                ramp.verify(goal, mutated)

    def test_scope(self):
        goal = ramp.samples()[0]
        for patch in ({"lower": 0}, {"lower": True}, {"upper": 126}, {"upper": 4},
                      {"kind": "weighted-energy"}, {"p": "3/2"}, {"upper": 8.0}):
            with self.assertRaises(ValueError):
                ramp.propose(dict(goal, **patch))


if __name__ == "__main__":
    unittest.main()
