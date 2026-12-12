from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

import routing


class RoutingTests(TestCase):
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
