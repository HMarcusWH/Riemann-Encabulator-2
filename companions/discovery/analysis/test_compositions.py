from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest

import analysis_cli as api
import comb
import minrank
import nesting
import positivity
import rankbound
import ray
import sectors
import spectral


class AggregateOptimality(unittest.TestCase):
    def test_finite_grid(self):
        # For integer caps and total, traces on this grid contain the continuous
        # optimum: a clipped endpoint or a multiple of 1/(r+p).
        rng = random.Random(20261211)
        for _ in range(1000):
            n = rng.randint(1, 7)
            p = rng.randint(0, n)
            a, t, f = rng.randint(0, 10), rng.randint(-2, 13), rng.randint(0, 48)
            g = {"kind": "hidden-rank", "n": n, "p": p,
                 "a": str(a), "T": str(t), "F": str(f)}
            result = minrank.verify(g, minrank.propose(g))
            expected = None
            for rank in range(n - p + 1):
                scale = max(1, rank + p)
                for j in range(min(a, max(0, t)) * scale + 1):
                    y = Q(j, scale)
                    z = max(0, t) - y
                    if (not p and z) or (not rank and y):
                        continue
                    if y**2 / max(1, rank) + z**2 / max(1, p) <= f:
                        expected = rank
                        break
                if expected is not None:
                    break
            self.assertEqual(result["feasible"], expected is not None, g)
            self.assertEqual(result.get("minimum_rank"), expected, g)

    def test_factor_rank_and_minimum(self):
        rng = random.Random(235017)
        for _ in range(200):
            n = rng.randint(1, 6)
            g = {"kind": "trace-rank", "dimension": n}
            for tag in ("signal", "plus", "minus"):
                g[tag] = [[str(Q(rng.randint(-3, 3), rng.randint(1, 3))) for _ in range(n)]
                          for _ in range(rng.randint(0, n + 1))]
            result = api.replay(g, api.construct(g))["results"][0]
            self.assertEqual(result["rank_lower"], result["aggregate_optimum"]["minimum_rank"])

    def test_strict_dual_and_attainment(self):
        g = minrank.samples()[0]
        cert = minrank.propose(g)
        self.assertEqual(minrank.verify(g, cert)["minimum_rank"], 3)
        for changes in [{"rank": 2}, {"signal_trace": "4"}, {"dual": ["0", "0"]},
                        {"dual": ["2", "1"]}, {"rank": True}]:
            with self.assertRaises(ValueError):
                minrank.verify(g, dict(cert, **changes))
        for g in (minrank.samples()[1], dict(g, a="0", p=0)):
            self.assertFalse(minrank.verify(g, minrank.propose(g))["feasible"])


class CompositionChecks(unittest.TestCase):
    def test_cyclotomic_product_cache_is_bounded_and_per_ring(self):
        for n in (16, 64):
            table, product = comb.chebyshev_ring(n)
            zero = (0,) * (n // 4)
            signed = tuple(-x for x in table[1])
            self.assertEqual(product(zero, signed), zero)
            self.assertEqual(product(signed, table[0]), tuple(2*x for x in signed))
            hits = product.cache_info().hits
            product(signed, table[0])
            self.assertGreater(product.cache_info().hits, hits)
            for i in range(2*comb.MAX_PRODUCTS):
                product((i, *zero[1:]), signed)
            self.assertEqual(product.cache_info().currsize, comb.MAX_PRODUCTS)
            self.assertLess(comb.chebyshev_ring(n)[1].cache_info().currsize, comb.MAX_PRODUCTS)

    def test_both_cyclotomic_embeddings(self):
        for g in comb.samples():
            cert = comb.propose(g)
            result = comb.verify(g, cert)
            self.assertTrue(result["positive_off_grid"] and result["negative_off_grid"])
            self.assertGreater(Q(result["lift"]["off_lattice_negative_sinc2_mass_lower"]), 0)
            self.assertEqual(result["lift"]["status"], "conditional")
            for i in (0, g["spacing_inverse"] + 1):
                bad = deepcopy(cert)
                bad["half_weights"][i][0] += 1
                with self.assertRaises(ValueError):
                    comb.verify(g, bad)

    def test_rays(self):
        g, zero = ray.samples()
        cert = ray.propose(g)
        self.assertEqual(ray.verify(g, cert)["sign"], 1)
        self.assertTrue(ray.verify(zero, ray.propose(zero))["identically_zero"])
        for changes in [{"cutoff": 1}, {"orders": [0, 0, 0]}, {"cutoff": False}]:
            with self.assertRaises(ValueError):
                ray.verify(g, dict(cert, **changes))
        hard = dict(g, terms=[["1/10000000", 0, "1"], ["0", 0, "2"]])
        with self.assertRaises(ArithmeticError):
            ray.propose(hard)

    def test_nesting(self):
        for k in range(1, 24):
            g = nesting.extremizer(k)
            r = nesting.verify(g, nesting.propose(g))
            self.assertEqual(Q(r["upper_sq"]), Q(4*k, 2*k+1)**2)
            self.assertTrue(r["attained"])
        g["operator"][0][1] = "0"
        with self.assertRaises(ValueError):
            nesting.propose(g)

    def test_sectors(self):
        for g in sectors.samples():
            cert = sectors.propose(g)
            output = sectors.verify(g, cert)
            dense = {**g, "kind": "spectral-inertia"}
            del dense["metric"]
            direct = spectral.verify(dense, spectral.propose(dense))
            for key in ("endpoints", "exceptional", "openCells"):
                signs = lambda p: [x["inertia"] for x in p[key]]
                self.assertEqual(signs(output["profile"]), signs(direct))
            cert["blocks"].clear()
            with self.assertRaises(ValueError):
                sectors.verify(g, cert)
        self.assertEqual(output["unique_sector_proofs"], 1)

    def test_cell_restriction(self):
        g = positivity.samples()[0]
        left = positivity.propose(dict(g, interval=["-4", "0"]))
        right = positivity.propose(dict(g, interval=["0", "5"]))
        both = {"cells": left["cells"] + right["cells"]}
        self.assertEqual(positivity.verify(g, both)["coverage_cells"], 2)
        for goal, proof in ((dict(g, strict=True), both), (g, left), (g, right)):
            with self.assertRaises(ValueError):
                positivity.verify(goal, proof)

    def test_wire_limits(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "case.json"
            for malformed in ['{"x":1,"x":2}', '[0.5]', 'NaN', '9'*641]:
                path.write_text(malformed, encoding="ascii")
                with self.assertRaises((ArithmeticError, ValueError)):
                    api.read(path, 2048)
            with self.assertRaises(ArithmeticError):
                api.read(path, 3)

    def test_shared_proof(self):
        goals = rankbound.samples()
        g = {"kind": "all", "goals": [*goals, goals[0]]}
        cert = api.construct(g)
        result = api.replay(g, cert)
        self.assertEqual((result["requested_goals"], result["unique_goals"]), (4, 3))
        with self.assertRaises(ValueError):
            api.replay(dict(g, goals=goals), cert)
        cert["proofs"]["extra"] = {}
        with self.assertRaises(ValueError):
            api.replay(g, cert)


if __name__ == "__main__":
    unittest.main()
