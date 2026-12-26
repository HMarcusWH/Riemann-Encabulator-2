"""Cross-check native proposals, model proofs, frozen transfers and refusal paths."""

import json
import os
import unittest

from pydantic import ValidationError

from encabulator_mcp import discovery, laws, registry


class LawSchemaTests(unittest.TestCase):
    def test_examples_are_strict_wire_arguments(self):
        for name, args in laws.EXAMPLES.items():
            with self.subTest(name=name):
                runtime = {"historical_capability": "research", "law_min_support": "base"}.get(name, "native")
                self.assertEqual(laws.OPTIONAL[name], runtime)
                model = registry.model(name)
                model.model_validate(json.loads(json.dumps(args)), strict=True)
                self.assertIs(model.model_json_schema()["additionalProperties"], False)

    def test_malformed_requests_are_refused(self):
        orbit = laws.EXAMPLES["native_orbit"]
        for name, args in (
            ("native_conjecture", {"terms": [1, 2]}),
            ("native_conjecture", {"terms": ["-0", "03"]}),
            ("native_orbit", {**orbit, "model": {**orbit["model"], "path": "/tmp/foo"}}),
            ("native_transfer", {"taps": ["1"], "target": orbit["model"]}),
            ("native_recurrence_study", {"generation": "../other"}),
            ("historical_capability", {"generation": 8, "arm": "C", "held_out": "../other"}),
            ("native_law_bank", {"models": {"a": orbit["model"]}, "snapshot": "zzz"}),
            ("native_analytic_batch", {"queries": [{"operation": "other", "values": []}]}),
        ):
            with self.subTest(name=name, args=args), self.assertRaises(ValidationError):
                registry.model(name).model_validate(args, strict=True)

    def test_all_archived_prefixes_pass_independent_admission(self):
        sources = set()
        wide_count = 0
        for generation in laws._DIGESTS:
            models, refs, terms, wide = laws._generation(generation, None)
            self.assertEqual(len(models), 50 if generation == "final" else 8)
            self.assertEqual(models.keys(), refs.keys())
            self.assertEqual(models.keys(), terms.keys())
            self.assertTrue(all(len(y) == 32 for y in terms.values()))
            for source, prefix in terms.items():
                proposal = discovery.fit_recurrence(prefix)
                self.assertEqual(proposal["coefficients"], [str(-int(x)) for x in refs[source][:-1]])
            sources.update(models)
            wide_count += len(wide)
        self.assertEqual(len(sources), 130)
        self.assertEqual(wide_count, 10)
        with self.assertRaises(ValueError):
            laws._generation("07", "unknown")


@unittest.skipUnless(os.environ.get("ENCABULATOR_ACCUMULATE") and os.environ.get("ENCABULATOR_SOURCE"),
                     "installed accumulation worker and research checkout required")
class HistoricalPolicyTests(unittest.TestCase):
    def test_width_stop_remains_open(self):
        from random import Random
        rng = Random(72)
        model = dict(matrix=[[str(rng.randrange(10**38, 10**39)) for _ in range(10)] for _ in range(10)],
                     initial=["1"] * 10, output=["1"] * 10)
        result = laws.historical_capability(10, "C", model=model)
        self.assertEqual(result["prediction"]["error"], "width")
        self.assertEqual(result["status"], "open")
        self.assertFalse(result["verified"])

    def test_exact_frozen_decisions(self):
        source = "4439d495135cd7110e23d0fb"
        _, refs, _, _ = laws._generation("final", source)
        self.assertEqual(laws.historical_capability(7, "C", held_out=source)["status"], "miss")
        for arm in "ABCD":
            with self.subTest(arm=arm):
                result = laws.historical_capability(8, arm, held_out=source)
                self.assertEqual(result["verified"], arm in "CD")
                if result["verified"]:
                    self.assertEqual(result["taps"], refs[source])
                if arm == "C":
                    self.assertEqual(result["prediction"]["via"], "62d884a295c642a1")

    def test_historical_first_match_can_be_nonminimal(self):
        doubling = {"matrix": [["2"]], "initial": ["1"], "output": ["1"]}
        proposal = laws.historical_capability(8, "C", terms=[str(2**k) for k in range(32)])
        self.assertEqual(proposal["status"], "proposed")
        checked = laws.historical_capability(8, "C", model=doubling)
        self.assertEqual(checked["taps"], proposal["taps"])
        self.assertEqual(checked["status"], "rejected")
        self.assertIsNone(checked["certificate"])
        with self.assertRaises(ValueError):
            laws.historical_capability(8, "A", model=doubling, terms=["1"] * 32)
        with self.assertRaises(ValueError):
            laws.historical_capability(8, "A", held_out="0" * 24)


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "native executable required")
class NativeLawTests(unittest.TestCase):
    def test_reduction_and_proof_scopes(self):
        args = laws.EXAMPLES["native_observable"]
        proof = laws.native_observable(**args)
        self.assertEqual(proof["terms"], laws.EXAMPLES["native_conjecture"]["terms"])
        self.assertEqual(proof["basis"], [["1", "1"], ["2", "3"]])
        self.assertEqual(proof["scope"], "all_initial_states")
        self.assertEqual(laws.native_observable(**args, taps=proof["taps"]), proof)
        doubling = ["-2", "1"]
        self.assertEqual(laws.native_observable(**args, taps=doubling)["status"], "rejected")
        model = {**laws.EXAMPLES["native_orbit"]["model"], "initial": ["5", "0"]}
        self.assertTrue(laws.native_orbit(model, doubling)["minimal"])
        multiple = laws.native_orbit(model, proof["taps"])
        self.assertEqual(multiple["status"], "verified")
        self.assertFalse(multiple["minimal"])
        self.assertEqual(laws.native_orbit({**model, "initial": ["0", "1"]}, doubling)["status"],
                         "rejected")
        self.assertEqual(laws.native_observable([["1"]], ["0"])["taps"], ["1"])

    def test_saved_laws_fallback_support_and_failed_prediction(self):
        terms = laws.EXAMPLES["native_conjecture"]["terms"]
        self.assertEqual(laws.native_conjecture(terms)["route"], "hankel")
        self.assertEqual(laws.native_conjecture(terms, bounded_order=2)["route"], "bounded")
        self.assertEqual(laws.native_conjecture(terms, bounded_order=1)["route"], "fallback")
        self.assertEqual(laws.native_conjecture(terms, max_order=1)["status"], "open")
        fit = laws.native_conjecture(["1", "2", "4", "8"], saved=[["2", "-3", "1"], ["-2", "1"]])
        self.assertEqual((fit["status"], fit["route"], fit["stored_index"]), ("proposed", "stored", 1))
        sparse = laws.native_conjecture(["1", "0", "3", "0", "9"], powers=[0, 2])
        self.assertEqual(sparse["taps"], ["-3", "0", "1"])
        with self.assertRaises(ValueError):
            laws.native_conjecture(terms, saved=[], powers=[0, 1])
        # These first two samples fit doubling. The third term of this model is 5.
        model = {"matrix": [["0", "1"], ["1", "2"]], "output": ["1", "0"], "initial": ["1", "2"]}
        self.assertEqual(laws.native_transfer(["-2", "1"], model, count=2)["status"], "rejected")

    def test_filter_and_transfer(self):
        filtered = laws.native_filter(**laws.EXAMPLES["native_filter"])
        self.assertEqual(filtered["residual"], ["1", "3", "9"])
        self.assertEqual(filtered["product"], ["6", "-5", "1"])
        result = laws.native_transfer(**laws.EXAMPLES["native_transfer"])
        self.assertEqual(result["factor"], ["-3", "1"])
        self.assertEqual(result["taps"], filtered["product"])
        self.assertTrue(result["minimal"])

    def test_snapshot_revalidation_and_corruption(self):
        args = laws.EXAMPLES["native_law_bank"]
        result = laws.native_law_bank(**args)
        snapshot = result["snapshot"]
        self.assertEqual(laws.native_law_bank(args["models"], snapshot=snapshot), result)
        altered = snapshot[:-2] + "00"
        self.assertEqual(laws.native_law_bank(args["models"], snapshot=altered)["status"], "rejected")
        for bad in (altered, snapshot[:-2], "00" + snapshot[2:]):
            with self.assertRaises(ValueError):
                laws.native_law_bank(**args, snapshot=bad)
        new_model = {**args["models"]["mixed"], "initial": ["1", "0"]}
        stale = laws.native_law_bank({"mixed": new_model}, snapshot=snapshot)
        self.assertEqual(stale, {"status": "rejected", "source": "mixed"})
        with self.assertRaises(ValueError):
            laws.native_law_bank({"other": new_model}, snapshot=snapshot)

    def test_replay_every_generation_and_transfer_to_held_out_model(self):
        cases = {}
        for generation in laws._DIGESTS:
            result = laws.native_recurrence_study(generation)
            expected = 50 if generation == "final" else 8
            self.assertEqual(result["count"], expected)
            self.assertEqual(result["alterations_rejected"], expected)
            replay = laws.native_law_bank(result["models"], snapshot=result["snapshot"])
            self.assertEqual(replay["laws"], result["laws"])
            cases[generation] = result
        g7, g8, held = "9816f2782ce5ba026f3d4dcc", "9cdeeeb393ddcdd0a48b70b8", "4439d495135cd7110e23d0fb"
        first = laws.native_transfer(cases["07"]["laws"][g7], cases["08"]["models"][g8], max_order=2)
        self.assertEqual(first["factor"], ["-1", "0", "1"])
        self.assertEqual(first["taps"], cases["08"]["laws"][g8])
        self.assertTrue(first["minimal"])
        last = laws.native_transfer(first["taps"], cases["final"]["models"][held], method="support")
        self.assertEqual(last["powers"], list(range(0, 15, 2)))
        self.assertEqual(last["taps"], cases["final"]["laws"][held])
        self.assertTrue(last["minimal"])

    def test_checked_arithmetic_and_input_failures(self):
        wide = str(2**100)
        self.assertEqual(laws.native_observable([["1"]], [wide], ["1"], count=2)["terms"], [wide, wide])
        with self.assertRaises(ValueError):
            laws.native_observable([[wide]], ["1"], ["1"], count=3)
        with self.assertRaises(ValueError):
            laws.native_orbit({"matrix": [["1"]], "initial": ["1"], "output": ["1", "0"]}, ["1"])
        with self.assertRaises(ValueError):
            laws.native_filter(["-1", "1"], ["1"])

    def test_orbit_validity_and_minimality_are_separate(self):
        """U4: an overflow in the minimality check never erases a proved validity."""
        k = str(((1 << 31) - 1) << 95)
        diag = [["2", "0"], ["0", "3"]]
        f4 = {"matrix": diag, "output": [k, k], "initial": ["1", "1"]}
        self.assertTrue(laws.native_orbit(f4, ["6", "-5", "1"])["minimal"])
        both = str(((1 << 31) - 1) * ((1 << 32) - 5))
        cases = [
            (f4, ["6", "-5", "1"], ("verified", "holds", "holds", True)),
            ({"matrix": diag, "output": ["1", "1"], "initial": ["1", "0"]}, ["6", "-5", "1"],
             ("verified", "holds", "fails", False)),
            ({"matrix": diag, "output": ["0", "0"], "initial": ["1", "1"]}, ["-2", "1"],
             ("verified", "holds", "fails", False)),
            ({"matrix": diag, "output": ["1", "1"], "initial": ["0", "1"]}, ["-2", "1"],
             ("rejected", "fails", "not_run", False)),
            ({"matrix": [["1"]], "output": [both], "initial": [str(2**127 - 1)]}, ["-1", "1"],
             ("verified", "holds", "open", None)),
            ({"matrix": [[str(2**127 - 1)]], "output": ["1"], "initial": ["2"]}, ["-1", "1"],
             ("open", "open", "not_run", None)),
        ]
        for model, taps, (status, validity, minimality, minimal) in cases:
            with self.subTest(taps=taps, minimality=minimality):
                out = laws.native_orbit(model, taps, detail=True)
                self.assertEqual((out["status"], out["validity"], out["minimality"], out.get("minimal")),
                                 (status, validity, minimality, minimal))
                if minimal is None:  # the strict Boolean contract still refuses an unknown verdict
                    with self.assertRaises(ValueError):
                        laws.native_orbit(model, taps)
                else:
                    plain = laws.native_orbit(model, taps)
                    self.assertEqual((plain["status"], plain["minimal"]), (status, minimal))
                    self.assertNotIn("validity", plain)
        for model, taps in (({"matrix": [["1", "0"]], "output": ["1"], "initial": ["1"]}, ["-1", "1"]),
                            ({"matrix": diag, "output": ["1", "1"], "initial": ["1", "1"]}, ["6", "-5", "2"])):
            with self.assertRaises(ValueError):
                laws.native_orbit(model, taps, detail=True)

    def test_analytic_operations_and_row_level_refusals(self):
        queries = laws.EXAMPLES["native_analytic_batch"]["queries"] + [
            {"operation": "psd-budget", "values": ["5", "3", "1"]},
            {"operation": "psd-budget", "values": ["5", "3", "3/3"]},
            {"operation": "psd-budget", "values": ["5", "3", str(2**127)]},
            {"operation": "hidden-rank", "values": ["1000000000", "100", "100", "100", "1/100"]},
        ]
        rows = laws.native_analytic_batch(queries)["results"]
        self.assertEqual([r["status"] for r in rows], [
            "conditional", "conditional", "decided", "infeasible",
            "inconclusive", "invalid-input", "arithmetic-limit", "decided"])
        self.assertEqual(rows[0]["rank_lower"], "3")
        self.assertTrue(rows[1]["sufficient"])
        self.assertFalse(rows[2]["feasible"])
        self.assertIsNone(rows[3]["minimum_rank"])
        self.assertEqual(rows[-1]["minimum_rank"], "999900")
