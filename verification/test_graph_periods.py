"""Finite graph periods, character projections and induced maps (issue #52, B4).

    python3 -IB -m unittest discover -s verification -p test_graph_periods.py

Replays the stored fixtures and runs the B4 controls: the PARITY section 7 labels and their
mutations, the synthetic six-component graph and its doubled form, kernel coverage with an
omitted generator, the zero-loop kinds, the polynomial-period rule, AF5 descent and the AF5
small exact control, and the refusals.
"""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "qa" / "integration" / "beilinson-soule" / "graph-periods"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gp = load("check_graph_periods", "verification/check_graph_periods.py")
proposer = load("graph_periods_proposer", "companions/discovery/graph_periods.py")
EXAMPLES = proposer.examples()


def run(name):
    return gp.evaluate(EXAMPLES[name])


class Labels(unittest.TestCase):
    def test_separation(self):
        out = gp.labels(32)
        self.assertEqual((out["status"], out["indices"], out["tuples"]), ("finite_label_separation", 32, 1152))
        self.assertEqual(out["identity_coefficient_of_e"], "1/3")
        self.assertIn("no walk is shown to close", out["scope"])

    def test_mutations_are_detected(self):
        for kwargs, why in (({"order": "PQ"}, "six factors"), ({"indices": [1, 2, 2, 3]}, "occurs 2 times"),
                            ({"third_inverse": False}, "occurs 0 times")):
            with self.assertRaises(gp.Rejected) as caught:
                gp.labels(**kwargs)
            self.assertIn(why, str(caught.exception))

    def test_orders(self):
        self.assertEqual(gp.power(gp.P_MATRIX, 3), ((-1, 0), (0, -1)))
        self.assertEqual(gp.power(gp.Q_MATRIX, 3), ((1, 0), (0, 1)))


class Synthetic(unittest.TestCase):
    def test_single_graph_ranks(self):
        dims = {s: run(f"single-{s}")["cycle_sector_dimension"] for s in ("all", "odd", "faithful")}
        self.assertEqual(dims, {"all": 6, "odd": 3, "faithful": 2})

    def test_doubled_graph(self):
        r = run("doubled-faithful-all-pairs")
        self.assertEqual((r["cycle_sector_dimension"], r["kernel_dimension"], r["image_dimension"]), (4, 2, 2))
        self.assertEqual(r["kernel"], "equals the span of the supplied zero loops")
        self.assertEqual(run("doubled-faithful-two-pairs")["zero_loop_span"], 2)
        one = run("doubled-faithful-one-pair")
        self.assertEqual((one["zero_loop_span"], one["kernel"]),
                         (1, "the supplied zero loops span a proper subspace of the kernel"))

    def test_zero_period_map(self):
        r = run("doubled-zero-period-map")
        self.assertEqual((r["image_dimension"], r["kernel_dimension"], r["zero_loop_span"]), (0, 4, 2))
        self.assertNotEqual(r["kernel"], "equals the span of the supplied zero loops")

    def test_zero_kinds(self):
        r = run("relation-kills-loop")
        self.assertEqual([z["kind"] for z in r["zero_loops"]], ["killed_by_supplied_relation", "stabilizer_matrix"])
        self.assertEqual(r["zero_loops"][0]["graph_loop"], "verified_cycle_chain")
        self.assertIsNone(r["zero_loops"][1]["graph_loop"])
        self.assertEqual((r["image_dimension"], r["kernel_dimension"]), (3, 3))

    def test_cycle_quotient(self):
        g = copy.deepcopy(EXAMPLES["single-all"])
        g["cycle_quotient"] = {"id": "z-minus-shift3",
                               "relations": [[int(i == c) - int(i == (c + 3) % 6) for i in range(6)] for c in range(6)]}
        g["target_relations"] = copy.deepcopy(g["cycle_quotient"]["relations"])
        r = gp.evaluate(g)
        self.assertEqual((r["cycle_quotient"], r["cycle_sector_dimension"], r["image_dimension"]),
                         ("z-minus-shift3", 3, 3))
        g["cycle_quotient"]["relations"] = [[1, 0, 0, 0, 0, 0]]
        with self.assertRaisesRegex(gp.Rejected, "preserve the quotient"):
            gp.evaluate(g)

    def test_levels(self):
        a, b = {"level_id": "f"}, {"level_id": "g"}
        self.assertEqual(gp.compare_levels(a, dict(a)), {"levels": "same"})
        with self.assertRaisesRegex(gp.Rejected, "no identification"):
            gp.compare_levels(a, b)
        self.assertEqual(gp.compare_levels(a, b, {"from": "f", "to": "g", "evidence": "x"})["levels"], "identified")


class Polynomial(unittest.TestCase):
    def test_rule(self):
        r = run("polynomial-period")
        self.assertEqual(r["dependencies"], sorted(gp.POLYNOMIAL_DEPENDENCIES))
        base = EXAMPLES["polynomial-period"]
        for change, why in ((lambda z, g: z.pop("frame"), "needs a frame"),
                            (lambda z, g: z.update(frame={"pfaffian": [1]}), "Pfaffian"),
                            (lambda z, g: z["frame"].pop("extended_automorphism"), "extended automorphism"),
                            (lambda z, g: g.update(premises=gp.POLYNOMIAL_DEPENDENCIES[:3]), "premises")):
            g = copy.deepcopy(base)
            change(g["known_zero_loops"][0], g)
            with self.assertRaises(gp.Rejected) as caught:
                gp.evaluate(g)
            self.assertIn(why, str(caught.exception))


class Transgression(unittest.TestCase):
    def test_missing_maps(self):
        g = copy.deepcopy(EXAMPLES["transgression-identity"])
        g["primitive_map"] = None
        self.assertEqual(gp.evaluate(g)["transgression"], {"status": "not supplied", "missing": ["primitive_map"]})

    def test_identity(self):
        t = run("transgression-identity")["transgression"]
        self.assertEqual((t["descent"], t["tested_intersection_dimension"], t["primitive_value_rank"], t["surjective"],
                          t["induced_map_zero"], t["target_zero"]), (True, 2, 2, True, False, False))

    def test_failed_descent(self):
        t = run("transgression-failed-descent")["transgression"]
        self.assertFalse(t["descent"])
        self.assertIsNotNone(t["descent_counterexample"])
        self.assertIsNone(t["induced_map_zero"])

    def test_loop_outside_image(self):
        t = run("transgression-loop-outside-image")["transgression"]
        self.assertFalse(t["periods_in_transgression_image"])
        self.assertEqual((t["domain_dimension"], t["tested_intersection_dimension"]), (3, 3))

    def test_af5_small_control(self):
        t = run("af5-small-control")["transgression"]
        self.assertEqual((t["primitive_value_rank"], t["induced_map_zero"], t["surjective"]), (1, False, True))
        z = run("af5-zero-primitive")["transgression"]
        self.assertEqual((z["domain_dimension"], z["induced_map_zero"], z["target_zero"]), (1, True, False))
        self.assertFalse(run("af5-descent-mutation")["transgression"]["descent"])
        with self.assertRaisesRegex(gp.Rejected, "not iota-equivariant"):
            gp.evaluate(proposer.small_control([0, 1, 0], source=[[1, 0, 0], [0, 1, 0], [0, 0, 1]]))


class Refusals(unittest.TestCase):
    def mutate(self, name, change, why):
        g = copy.deepcopy(EXAMPLES[name])
        change(g)
        with self.assertRaises(gp.Rejected) as caught:
            gp.evaluate(g)
        self.assertIn(why, str(caught.exception))

    def test_graph(self):
        self.mutate("single-all", lambda g: g["walks"].update({"z0.0": [["x0.0", 1], ["y0.1", -1]]}), "starts at")
        self.mutate("single-all", lambda g: g["walks"].update({"z0.0": [["x0.0", 1]]}), "does not close")
        self.mutate("single-all", lambda g: g["cycle_basis"].pop(), "kernel incomplete")
        self.mutate("single-all", lambda g: g["edges"].append(dict(g["edges"][0])), "unique")

    def test_actions(self):
        self.mutate("single-all", lambda g: g["actions"]["iota"]["edges"].update({"x0.0": ["x0.3", -1]}),
                    "orientation")
        self.mutate("single-all", lambda g: g["actions"]["iota"]["edges"].update({"x0.0": ["y0.3", 1]}), "bijection")
        self.mutate("single-all", lambda g: g.update(relators=g["relators"] + [[["sigma", 2]]]), "does not act")
        self.mutate("single-faithful", lambda g: g["actions"].pop("sigma"), "a word letter")
        self.mutate("single-faithful", lambda g: (g["actions"].pop("sigma"), g.update(relators=[[["iota", 2]]])),
                    "needs sigma")

    def test_periods(self):
        def skew(g):
            g["period_map"]["matrix"][0][0] = 2
        self.mutate("single-all", skew, "equivariant")
        self.mutate("doubled-faithful-all-pairs",
                    lambda g: g["known_zero_loops"].append({"walk": "z0.0", "reason": "computed"}), "outside the target")
        self.mutate("relation-kills-loop", lambda g: g.update(target_relations=[[1, -1, 0, 0, 0, 0]]), "invariant")

    def test_documents(self):
        g = EXAMPLES["single-odd"]
        claims = proposer.prove(g)
        bad = copy.deepcopy(claims)
        bad["result"]["kernel_dimension"] = 1
        with self.assertRaises(gp.Rejected):
            gp.check(g, bad)
        with self.assertRaises(gp.Rejected):
            gp.check(EXAMPLES["single-all"], claims)
        for text in (b'{"a":1,"a":2}', b'{"a":1.5}'):
            with self.assertRaises(gp.Rejected):
                gp.strict_load(text)


class Fixtures(unittest.TestCase):
    def test_replay(self):
        manifest = json.loads((FIXTURES / "manifest.json").read_bytes())
        self.assertEqual(len(manifest["cases"]), len(EXAMPLES))
        for case in manifest["cases"]:
            g = gp.strict_load((FIXTURES / f"{case['name']}.goal.json").read_bytes())
            c = gp.strict_load((FIXTURES / f"{case['name']}.claims.json").read_bytes())
            self.assertEqual(gp.check(g, c), c["result"], case["name"])
        self.assertEqual(json.loads((FIXTURES / "labels.json").read_bytes()), gp.labels(32))

    def test_cli_and_adapter(self):
        name = "doubled-faithful-all-pairs"
        cmd = [sys.executable, "-IB", str(ROOT / "verification" / "check_graph_periods.py"),
               str(FIXTURES / f"{name}.goal.json"), str(FIXTURES / f"{name}.claims.json")]
        self.assertEqual(subprocess.run(cmd, capture_output=True, check=False).returncode, 0)
        labels = subprocess.run([sys.executable, "-IB", str(ROOT / "verification" / "check_graph_periods.py"),
                                 "--labels", "4"], capture_output=True, text=True, check=False)
        self.assertEqual(json.loads(labels.stdout)["status"], "finite_label_separation")
        rc = load("research_case", "companions/discovery/research_case.py")
        adapter = rc.ADAPTERS["graph_periods"]
        g = EXAMPLES["polynomial-period"]
        conclusion, assumptions, _ = adapter.check(g, adapter.propose(g, {}, {}), {}, {}, {})
        self.assertEqual((conclusion["kernel_dimension"], conclusion["kernel_covered"]), (2, False))
        self.assertEqual(sorted(assumptions), sorted(gp.POLYNOMIAL_DEPENDENCIES))


if __name__ == "__main__":
    unittest.main()
