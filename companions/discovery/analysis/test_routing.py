from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

import routing
import analysis_cli as api
import spectral


def width_probe(k):
    q, x = 1 << k, 1 << 80
    return {"kind": "spectral-auto", "interval": ["-1", "1"],
            "metric": [["1", "0"], ["0", "1"]],
            "coefficients": [[[str(x), str(-q)], [str(-q), str(1 - q*q + x)]]]}


class RoutingTests(TestCase):
    def test_derived_width_retries_on_identical_target(self):
        for k in (8, 10, 20, 25, 30, 35, 40, 47):
            with self.subTest(k=k):
                source = width_probe(k)
                attempts = {}
                evidence = api.construct(source, route_attempts=attempts)
                self.assertEqual(api.replay(source, evidence)["status"], "established")
                traces = attempts[api.digest(source)]
                self.assertEqual(traces[-1]["status"], "established")
                if k not in (8, 40):
                    self.assertEqual([x["route"] for x in traces], ["sectors", "direct"])
                    self.assertEqual(traces[0]["capacity"]["limit_bits"], 96)
                    self.assertGreater(traces[0]["capacity"]["observed_bits"], 96)

    def test_retries_derived_verification_width_only_during_proposal(self):
        goal = routing.samples()[0]
        cert = routing.propose(goal)
        with patch("routing.sectors._verify", side_effect=spectral.RationalWidthLimit("check", 7, 8)):
            self.assertEqual(routing.propose(goal)["route"], "direct")
            with self.assertRaises(spectral.RationalWidthLimit):
                routing.verify(goal, cert)

    def test_original_width_does_not_trigger_a_route(self):
        source = width_probe(49)
        attempts = []
        with self.assertRaises(spectral.RationalWidthLimit):
            routing.propose(source, attempts=attempts)
        self.assertEqual(attempts, [])

    def test_both_routes_exhausted_stays_open(self):
        with patch("routing.spectral._propose_inertia",
                   side_effect=spectral.RationalWidthLimit("direct", 120, 121)):
            with self.assertRaises(spectral.RationalWidthLimit) as caught:
                api.construct(width_probe(10))
        report = api.failure_report(caught.exception, proposing=True)
        self.assertEqual(report["status"], "open")
        self.assertEqual(report["capacity"]["stage"], "direct")
        self.assertEqual([(x["route"], x["capacity"]["observed_bits"]) for x in report["attempts"]],
                         [("sectors", 101), ("direct", 121)])

    def test_checked_sectors(self):
        source = routing.samples()[0]
        result = routing.verify(source, routing.propose(source))
        self.assertEqual(result["route"], "sectors")
        self.assertEqual(result["sizes"], [1, 1, 1])
        self.assertEqual(result["profile"]["genericRank"], 3)

    def test_direct_fallback_keeps_the_negative_eigenvalue(self):
        source = routing.samples()[1]
        result = routing.verify(source, routing.propose(source))
        self.assertEqual(result["route"], "direct")
        self.assertEqual(result["profile"]["genericRank"], 2)
        self.assertEqual(result["profile"]["openCells"][0]["inertia"], [1, 1, 0])

    def test_more_coefficient_matrices_than_sector_route_allows(self):
        source = routing.samples()[1]
        source["coefficients"] += [[["0", "0"], ["0", "0"]]] * 5
        result = routing.verify(source, routing.propose(source))
        self.assertEqual(result["route"], "direct")

    def test_changes_to_original_metric_or_route_are_rejected(self):
        source = routing.samples()[1]
        cert = routing.propose(source)
        changed = dict(source, metric=[["2", "0"], ["0", "2"]])
        with self.assertRaisesRegex(ValueError, "routed source mismatch"):
            routing.verify(changed, cert)
        with self.assertRaises(ValueError):
            routing.verify(source, dict(cert, route="sectors"))

    def test_changes_to_inertia_evidence_are_rejected(self):
        source = routing.samples()[1]
        cert = deepcopy(routing.propose(source))
        cert["proof"]["result"]["openCells"][0]["inertia"] = [2, 0, 0]
        with self.assertRaisesRegex(ValueError, "wrong spectral conclusion"):
            routing.verify(source, cert)

    def test_declines_invalid_metric(self):
        source = dict(routing.samples()[1], metric=[["-1", "0"], ["0", "1"]])
        with self.assertRaisesRegex(ValueError, "not positive definite"):
            routing.propose(source)

    def test_checker_failure_does_not_trigger_fallback(self):
        source = routing.samples()[0]
        with patch("routing.sectors._verify", side_effect=ValueError("test rejection")):
            with self.assertRaisesRegex(ValueError, "test rejection"):
                routing.propose(source)
