"""Research adapter tests against the bundled engine and records."""

from copy import deepcopy
from importlib.util import find_spec
import json
import sys
import unittest
from unittest.mock import patch

from encabulator_mcp import research as api


class Research(unittest.TestCase):
    def test_examples_are_real_queries_and_json(self):
        for name, args in api.EXAMPLES.items():
            if name in api.OPTIONAL:
                continue
            with self.subTest(name=name):
                result = getattr(api, name)(**args)
                self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)

    def test_case_summary_is_inventory_only(self):
        from encabulator_mcp.failures import ToolFailure
        args = api.EXAMPLES["case_summary"]
        result = api.case_summary(**args)
        self.assertEqual((result["kind"], result["replayed"]), ("inventory", False))
        self.assertEqual(result["nodes"][0]["goal_matches"], True)
        other = json.loads(json.dumps(args["expected"]))
        other["nodes"]["lp"]["goal_sha256"] = "e" * 64
        self.assertFalse(api.case_summary(args["manifest"], other)["nodes"][0]["goal_matches"])
        bad = json.loads(json.dumps(args["manifest"]))
        bad["nodes"][0]["adapter"] = "shell"
        with self.assertRaisesRegex(ToolFailure, "unknown adapter"):
            api.case_summary(bad, args["expected"])
        cyclic = json.loads(json.dumps(args["manifest"]))
        cyclic["nodes"][0]["parents"] = [{"id": "lp", "conclusion": "lp", "transformation": "self"}]
        with self.assertRaisesRegex(ToolFailure, "cycle"):
            api.case_summary(cyclic, args["expected"])
        huge = dict(args["manifest"], source_revision="x" * (1 << 20))
        with self.assertRaisesRegex(ToolFailure, "1 MiB"):
            api.case_summary(huge, args["expected"])

    def test_case_summary_checks_manifest_metadata(self):
        from encabulator_mcp.failures import Code, ToolFailure
        args = api.EXAMPLES["case_summary"]
        for edit in (lambda m: m["producers"].update(research_case=True),
                     lambda m: m["producers"].update(research_case=77),
                     lambda m: m["producers"].update(linear_program=2),
                     lambda m: m["nodes"][0]["goal_ref"].update(format="evidence"),
                     lambda m: m["nodes"][0]["evidence_ref"].update(bytes=3),
                     lambda m: m["objects"].pop("c" * 64),
                     lambda m: m.update(roots=["absent"])):
            manifest = deepcopy(args["manifest"])
            edit(manifest)
            with self.subTest(manifest=manifest):
                with self.assertRaises(ToolFailure) as error:
                    api.case_summary(manifest, args["expected"])
                self.assertEqual(error.exception.code, Code.INVALID)
        wrong = deepcopy(args["expected"])
        wrong["nodes"]["lp"]["adapter"] = "linear_certificate"
        self.assertFalse(api.case_summary(args["manifest"], wrong)["nodes"][0]["goal_matches"])

    def test_rule90(self):
        self.assertEqual(api.rule90_intersection([15, 23, 27]),
                         {"sites": [-11, -9, 9, 11], "count": 4, "fraction_of_first": "1/4"})
        self.assertEqual(api.rule90_intersection([0, 1])["sites"], [])
        self.assertIsNone(api.rule90_intersection([2**31 - 1])["sites"])
        self.assertEqual(api.rule90_spectrum(21)["minima"], [0, 3])
        self.assertEqual(api.rule90_spectrum(73)["conductor"], 2)
        self.assertEqual(api.rule90_spectrum(85)["conductor"], 3)
        self.assertEqual(api.rule90_spectrum(4)["exponents"], [])
        self.assertEqual(api.rule90_spectrum(7)["exponents"], [0])
        self.assertEqual(api.stern_moments(3, 4, 1)["terms"], ["1", "2", "10", "56", "316"])
        self.assertEqual(api.stern_moments(3, 2)["terms"], ["1", "3", "21"])

    def test_graph(self):
        self.assertTrue(api.graph_stack(11, [5, 341])["all_heights"])
        witness = api.graph_stack(11, [5, 199, 341])
        self.assertFalse(witness["all_heights"])
        self.assertEqual((witness["Z"], witness["word"]), (23, [199, 5, 341, 199]))

    def test_integer_prefix(self):
        self.assertEqual(api.prefix_continuations(**api.EXAMPLES["prefix_continuations"]),
                         {"base": "1860", "step": "231", "excluded": None, "target_possible": False})
        for y in (0, 1, 2):
            result = api.prefix_continuations([1, 0, 1, 0], [0, 0, 0, 1], target=y)
            self.assertEqual(result["target_possible"], y != 1)
            self.assertEqual(result["excluded"], "1")

    def test_spectral(self):
        self.assertEqual(api.spectral_tail_rank(4, 1, "3", "12", "84")["rank"], 3)
        self.assertEqual(api.spectral_tail_rank(4, 1, "3", "12", "84", "1")["rank"], 1)
        self.assertIsNone(api.spectral_tail_rank(4, 1, "3", "12", "0")["rank"])
        answer = api.spectral_tail_rank(7, 1, "6", "14", "83/2", "1/2", other=[[3, "3"]])
        self.assertEqual((answer["rank"], answer["status"]), (2, "verified"))

    def test_lookup(self):
        archived = api.stability_certificate(43, 2, "anchored", "finite")
        self.assertEqual(archived["status"], "lookup_only")
        self.assertEqual(archived["critical_length_limit"], 72)
        self.assertEqual(archived["constant"], "72/35")
        reflected = api.stability_certificate(84, 5, "anchored", "all")
        self.assertTrue(reflected["reflected"])
        self.assertEqual(reflected["certificate_rule"], 14)
        self.assertIsNone(reflected["critical_length_limit"])
        self.assertEqual(reflected["constant"], "11")

    @unittest.skipUnless(find_spec("scipy") and find_spec("numpy"),
                         "numerical proposer requires NumPy and SciPy")
    def test_replay(self):
        for rule, width, scope, expected in [(43, 2, "finite", "72/35"), (43, 2, "all", "2"),
                                              (84, 5, "all", "11"), (35, 4, "finite", "22/3")]:
            result = api.replay_stability(rule, width, "anchored", scope)
            self.assertEqual((result["status"], result["constant"]), ("verified", expected))

    @unittest.skipUnless(find_spec("scipy") and find_spec("numpy"), "requires NumPy and SciPy")
    def test_replay_without_resource(self):
        # Load the numerical libraries before temporarily masking resource.
        api._load("finite", "replay")
        with patch.dict(sys.modules, {"resource": None}):
            for scope in ("finite", "all"):
                result = api.replay_stability(35, 4, "anchored", scope)
                self.assertEqual((result["status"], result["constant"]), ("verified", "22/3"))
                self.assertIsNone(sys.modules["resource"])

    def test_rejections(self):
        for function, args in [
            (api.rule90_intersection, ([],)),
            (api.rule90_intersection, ([False],)),
            (api.rule90_intersection, ([1] * 65,)),
            (api.rule90_spectrum, (4097,)),
            (api.stern_moments, (1, 1000000)),
            (api.graph_stack, (5, [32])),
            (api.graph_stack, (5.0, [1])),
            (api.graph_stack, (6, [1])),
            (api.prefix_continuations, ([1, 0], [1, 0, 2])),
            (api.spectral_tail_rank, (4, 1, "3", "12", "1e100000000")),
            (api.spectral_tail_rank, (4, 1, "3", "12", "84", "2/2")),
            (api.spectral_tail_rank, (4, 1, "3", "12", "84", "0", 2, [[1, "1e99999"]])),
            (api.stability_certificate, (170, 2, "best", "all")),
            (api.stability_certificate, (35, 4, "anchored", "finite")),
        ]:
            with self.subTest(function=function.__name__, args=args), self.assertRaises(ValueError):
                function(*args)


if __name__ == "__main__":
    unittest.main()
