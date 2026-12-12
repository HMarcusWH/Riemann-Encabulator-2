"""Source and composition regressions against independently supplied plans."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as Q
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import matrix_bounds as mb
import proof_graph as graph
import weil

HERE=Path(__file__).parent


def example(name):
    return json.loads((HERE/"examples"/(name+".goal.json")).read_bytes())


class Composition(unittest.TestCase):
    def test_documented_rule_count_and_table(self):
        guide = (HERE.parents[2] / "INTEGRATED-BUILD.md").read_text(encoding="utf-8")
        self.assertIn(f"{len(graph.RULES)} typed graph rules", guide)
        table = (HERE / "GRAPH.md").read_text(encoding="utf-8")
        for rule in graph.RULES:
            self.assertIn(f"| {rule} |", table)

    def test_batch_deduplicates_construction_only(self):
        first = example("graph-positivity")
        second = example("graph-moment")
        for plans, distinct in (([first, second], 2), ([first, second, first], 2),
                                ([first] * graph.MAX_BATCH, 1)):
            with patch.object(graph, "_construct", wraps=graph._construct) as build:
                proofs, report = graph.construct_batch(plans)
                self.assertEqual(build.call_count, distinct)
            self.assertEqual([x["target"] for x in proofs], [graph.leaf.digest(p) for p in plans])
            self.assertEqual(report["cache_replayed"], 0)
            with patch.object(graph, "_verify", wraps=graph._verify) as verify:
                self.assertEqual(graph.verify_batch(plans, proofs)["results"], report["results"])
                self.assertEqual(verify.call_count, len(plans))
            if len(plans) > distinct:
                report["results"][-1]["conclusion"].clear()
                self.assertTrue(report["results"][0]["conclusion"])
                proofs[-1]["proofs"]["inertia"]["proofs"].clear()
                self.assertTrue(proofs[0]["proofs"]["inertia"]["proofs"])
                with self.assertRaises(ValueError):
                    graph.verify_batch(plans, proofs)

    def test_batch_counts_only_actual_persistent_replay(self):
        plan = example("graph-positivity")
        with TemporaryDirectory() as path:
            cache = graph.EvidenceCache(path)
            cold, first = graph.construct_batch([plan, plan], cache)
            warm, second = graph.construct_batch([plan, plan], cache)
            self.assertEqual(cold, warm)
            self.assertEqual(first["cache_replayed"], 0)
            self.assertEqual(second["cache_replayed"], len(plan["nodes"]))

    def test_batch_bytes_and_typed_identity(self):
        plan = example("graph-positivity")
        copy = deepcopy(plan)
        goal = copy["nodes"][0]["goal"]
        goal["interval"] = tuple(goal["interval"])
        self.assertEqual(graph.leaf.wire(plan), graph.leaf.wire(copy))
        with self.assertRaises(ValueError):
            graph.construct_batch([plan, copy])
        proofs, _ = graph.construct_batch([plan, plan])
        exact = len(graph.leaf.wire(proofs))
        with patch.object(graph.leaf, "EVIDENCE_BYTES", exact):
            graph.construct_batch([plan, plan])
            graph.verify_batch([plan, plan], proofs)
        with patch.object(graph.leaf, "EVIDENCE_BYTES", exact - 1):
            with self.assertRaisesRegex(ValueError, "batch evidence byte limit"):
                graph.construct_batch([plan, plan, {"invalid": True}])
            with self.assertRaisesRegex(ValueError, "batch evidence byte limit"):
                graph.verify_batch([plan, plan], proofs)

    def checked(self, plan):
        proof,hits=graph.construct(plan)
        self.assertEqual(hits,0)
        return proof,graph.verify(plan,proof)

    def test_spectral_fallback_and_transport(self):
        plan=example("graph-positivity")
        proof,receipt=self.checked(plan)
        self.assertEqual(receipt["status"],"established")
        self.assertTrue(receipt["conclusion"]["strict"])
        parent=proof["proofs"]["inertia"]
        self.assertEqual(next(iter(parent["proofs"].values()))["route"],"direct")
        for interval in (["-2","1"],["-1","-2"]):
            goal=deepcopy(plan)
            goal["nodes"][-1]["parameters"]["interval"]=interval
            reproved=dict(proof,target=graph.leaf.digest(goal))
            with self.assertRaises(ValueError):
                graph.verify(goal,reproved)
        negative=deepcopy(plan)
        negative["nodes"][0]["goal"]["coefficients"][0][0][0]="-1"
        with self.assertRaises(ValueError):
            graph.construct(negative)

    def test_energy_transport_and_explicit_gaps(self):
        plan=example("graph-moment")
        proof,receipt=self.checked(plan)
        self.assertEqual(receipt["conclusion"]["strict_upper"],"1/25")
        self.assertLess(Q(receipt["conclusion"]["squared_bound"]),Q(1,25)**2)
        for q in ["3/100", "-1/25"]:
            target=deepcopy(plan)
            target["nodes"][-1]["parameters"]["strict_upper"]=q
            with self.assertRaises(ValueError):
                graph.verify(target,dict(proof,target=graph.leaf.digest(target)))
        for start in [63,65]:
            gap=deepcopy(plan)
            gap["nodes"][1]["goal"]["lower"]=start
            with self.assertRaisesRegex(ValueError,"must be adjacent"):
                graph.construct(gap)

    def test_strict_subinterval_of_a_crossing(self):
        plan={"format":graph.GRAPH,"target":"positive","nodes":[
            {"id":"source","goal":{"kind":"spectral-inertia","interval":["-1","1"],
                                    "coefficients":[[["0"]],[["1"]]]}},
            {"id":"positive","rule":"inertia-to-positivity","parents":["source"],
             "parameters":{"interval":["1/2","1"],"strict":True}}]}
        _,receipt=self.checked(plan)
        self.assertEqual(receipt["conclusion"]["interval"],["1/2","1"])
        plan["nodes"][-1]["parameters"]["interval"]=["0","1"]
        with self.assertRaises(ValueError):
            graph.construct(plan)

    def test_unresolved_premises_inherit_exact_identity(self):
        goal=weil.samples()[3]
        goal["shift"]="-100"
        plan={"format":graph.GRAPH,"target":"positive","nodes":[
            {"id":"source","goal":goal},
            {"id":"positive","rule":"positive-weil-direction","parents":["source"],"parameters":{}}]}
        _,receipt=self.checked(plan)
        self.assertEqual(receipt["status"],"conditional")
        self.assertGreater(len(receipt["unresolved"]),0)
        self.assertTrue(all(item["subject_sha256"]==graph.leaf.digest(goal)
                            for item in receipt["unresolved"]))

    def test_missing_dangling_and_wrong_types(self):
        plan=example("graph-positivity")
        proof,_=self.checked(plan)
        for parents in (["positive"],["absent"],["inertia","inertia"]):
            bad=deepcopy(plan)
            bad["nodes"][-1]["parents"]=parents
            with self.assertRaises(ValueError):
                graph.plan(bad)
        bad=deepcopy(plan)
        bad["target"]="inertia"
        with self.assertRaisesRegex(ValueError,"unreferenced"):
            graph.plan(bad)
        wrong=example("graph-moment")
        wrong["nodes"][-1].update(rule="inertia-to-positivity",
                                  parameters={"interval":["50","125"],"strict":True})
        with self.assertRaisesRegex(ValueError,"inertia premise"):
            graph.construct(wrong)
        for target in ("wrong",graph.leaf.digest(plan)):
            bad=deepcopy(proof)
            bad["target"]=target
            bad["proofs"]["unused"]={}
            with self.assertRaises(ValueError):
                graph.verify(plan,bad)

    def test_cache_replays_and_rejects_relabelled_candidates(self):
        plan=example("graph-moment")
        with TemporaryDirectory() as tmp:
            cache=graph.EvidenceCache(tmp)
            first,hits=graph.construct(plan,cache)
            self.assertEqual(hits,0)
            second,hits=graph.construct(plan,graph.EvidenceCache(tmp))
            self.assertEqual(hits,4)
            self.assertEqual(second, first)
            address=cache.address(plan["nodes"][1],[])
            # Deliberately plant a well-formed proof of a different window at the expected address.
            address.write_bytes(graph.leaf.wire(first["proofs"]["prefix"]))
            repaired,hits=graph.construct(plan,cache)
            self.assertEqual(hits,3)
            self.assertEqual(repaired,first)
            expanded=deepcopy(plan)
            expanded["nodes"][-1]["parameters"]["strict_upper"]="1/20"
            _,hits=graph.construct(expanded,cache)
            self.assertEqual(hits,3)


class CacheDependencies(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.cache = graph.EvidenceCache(temporary.name)
        self.ramp = example("graph-moment")["nodes"][0]
        self.source = example("graph-weil")["nodes"][0]

    def modified(self, path, addition, fingerprints=None):
        if fingerprints is None:
            fingerprints = self.cache.fingerprints()
        sources = fingerprints.sources
        sources._bytes[path] = sources.read(path) + addition
        return fingerprints

    def test_test_only_and_unrelated_changes_keep_scoped_addresses(self):
        original = self.cache.address(self.ramp, [])
        changed = self.modified("analysis/test_ramp.py", b"\n# test-only revision\n")
        self.modified("analysis/ray.py", b"\n# unrelated profile revision\n", changed)
        self.assertIsNotNone(changed.scoped_paths("leaf:literal-ramp-energy"))
        self.assertEqual(self.cache.address(self.ramp, [], changed), original)

    def test_transitive_dependency_change_invalidates_selected_rules(self):
        original = self.cache.fingerprints()
        changed = self.modified("analysis/spectral.py", b"\n# exact inertia revision\n")
        for rule in ("leaf:uniform-positive", "edge:inertia-to-positivity"):
            self.assertIn("analysis/spectral.py", changed.scoped_paths(rule))
            self.assertNotEqual(original.identity(rule), changed.identity(rule))
        self.assertEqual(self.cache.address(self.ramp, [], original), self.cache.address(self.ramp, [], changed))

    def test_unaccounted_source_falls_back_to_broad_invalidation(self):
        changed = self.modified("analysis/ramp.py", b"\nimport unaccounted_source\n")
        self.assertIsNone(changed.scoped_paths("leaf:literal-ramp-energy"))
        changed_test = self.modified("analysis/ramp.py", b"\nimport unaccounted_source\n")
        self.modified("analysis/test_ramp.py", b"\n# broad fallback revision\n", changed_test)
        self.assertNotEqual(self.cache.address(self.ramp, [], changed),
                            self.cache.address(self.ramp, [], changed_test))
        dispatch = self.modified("analysis/proof_graph.py", b"\n# unchecked dispatch revision\n")
        self.assertIsNone(dispatch.scoped_paths("leaf:literal-ramp-energy"))

    def test_parent_evidence_identity_and_target_are_independent_inputs(self):
        plan = example("graph-moment")
        candidate, _ = graph.construct(plan)
        prefix, suffix, joined, target = plan["nodes"]
        parents = [graph._evaluate(node, [], candidate["proofs"][node["id"]]) for node in (prefix, suffix)]
        join = graph._evaluate(joined, parents, candidate["proofs"][joined["id"]])
        address = self.cache.address(target, [join])
        self.assertNotEqual(self.cache.address(target, [replace(join, digest="0" * 64)]), address)
        altered = deepcopy(target)
        altered["parameters"]["strict_upper"] = "1/20"
        self.assertNotEqual(self.cache.address(altered, [join]), address)

    def test_canonical_precision_and_interpreter_settings_bind_relevant_addresses(self):
        source = self.cache.address(self.source, [])
        ramp = self.cache.address(self.ramp, [])
        with patch.object(graph.weil_source, "SCALE", graph.weil_source.SCALE * 2):
            self.assertNotEqual(self.cache.address(self.source, []), source)
            self.assertEqual(self.cache.address(self.ramp, []), ramp)
        with patch("sys.get_int_max_str_digits", return_value=777):
            self.assertNotEqual(self.cache.address(self.ramp, []), ramp)


class Canonical(unittest.TestCase):
    def test_full_source_to_strict_bracket(self):
        plan=example("graph-weil")
        certificate,_=graph.construct(plan)
        result=graph.verify(plan,certificate)
        claim=result["conclusion"]
        self.assertEqual(result["status"],"established")
        self.assertEqual(claim["dimension"],9)
        self.assertEqual(Q(claim["lower_exclusive"]),Q(277429,10**32))
        self.assertEqual(Q(claim["upper_exclusive"]),Q(277430,10**32))
        for key in ["source","floor"]:
            bad=deepcopy(certificate)
            if key=="source":
                leaf=next(iter(bad["proofs"]["source"]["proofs"].values()))
                leaf["ledger"]={}
            else:
                bad["proofs"]["floor"]["D"][0]="1/2"
            with self.assertRaises(ValueError):
                graph.verify(plan,bad)
        bad=deepcopy(certificate)
        bad["proofs"]["floor"]["vector"]=["0"]*9
        with self.assertRaisesRegex(ValueError,"upper witness is zero"):
            graph.verify(plan,bad)
        goal,proof=graph.export_portable(plan,certificate,str(Q(1,10**33)))
        self.assertEqual(goal["type"],"positiveDefinite")
        self.assertEqual(proof["statement"],goal)

    def test_exact_row_budget(self):
        enclosure=[[["2","3"],["-1/4","1/4"]],[["-1/4","1/4"],["5","6"]]]
        # The cheap witness 1/2 < lambda_min < 4 includes every matrix in this box.
        cert=mb.prepare(enclosure,"1/2","4")
        result=mb.verify(enclosure,"1/2","4",cert)
        self.assertEqual(result["midpoint_error_row_sum"],"3/4")
        with self.assertRaises(ValueError):
            mb.verify(enclosure,"2","4",cert)

    def test_near_null_upper_witness_uses_more_precision(self):
        rows=[["1","1/3"],["1/3","1/9"]]
        enclosure=[[[x,x] for x in row] for row in rows]
        lower,upper=str(-Q(1,10**60)),str(Q(1,10**60))
        proof=mb.prepare(enclosure,lower,upper)
        claim=mb.verify(enclosure,lower,upper,proof)
        self.assertLess(Q(claim["rayleigh_upper"]),Q(upper))

    def test_batch_checks_distinct_targets_and_reuses_one_rebuilt_source(self):
        bracket = example("graph-weil")
        bounds = bracket["nodes"][-1]["parameters"]
        lower = deepcopy(bracket)
        lower["nodes"][-1].update(rule="weil-spectrum-lower", parameters={
            "lower": bounds["lower"], "factorization": mb.REVERSAL_FACTORS})
        upper = deepcopy(bracket)
        upper["nodes"][-1].update(rule="weil-spectrum-upper", parameters={"upper": bounds["upper"]})
        direction = deepcopy(bracket)
        direction["nodes"][-1].update(rule="canonical-weil-direction", parameters={
            "vector": ["1"] + ["0"] * 8, "sign": "positive"})
        plans = [lower, upper, direction]
        # Unit test the session independently of prime/Archimedean timing.
        original_rebuild = graph.weil_source._compute_source
        with patch.object(graph.weil_source, "_compute_source", wraps=original_rebuild) as rebuild:
            proofs, constructed = graph.construct_batch(plans)
            self.assertEqual(rebuild.call_count, 1)
            report = graph.verify_batch(plans, proofs)
            self.assertEqual(rebuild.call_count, 2)
        self.assertEqual(constructed["source_rebuilds"], 1)
        self.assertEqual(report, {"results": constructed["results"], "source_rebuilds": 1})
        self.assertTrue(all(result["status"] == "established" for result in report["results"]))
        self.assertEqual(graph.verify(lower, proofs[0]), report["results"][0])
        tampered = deepcopy(proofs)
        tampered[1]["proofs"]["source"]["proofs"].clear()
        with patch.object(graph.weil_source, "_compute_source", graph.weil_source._rebuild):
            with self.assertRaisesRegex(ValueError, "source transcript mismatch"):
                graph.verify_batch(plans, tampered)


if __name__=="__main__":
    unittest.main()
