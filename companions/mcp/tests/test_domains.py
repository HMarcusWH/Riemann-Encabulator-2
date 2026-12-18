"""Domain coverage, source identity, exact serialization and worker boundaries."""

from copy import deepcopy
import json
import unittest

from encabulator_mcp import domains as d
from encabulator_mcp import proofs, registry


def example(domain):
    return deepcopy(d.domain_catalog(domain)["example"])


def call(domain, op, *args, **kwargs):
    return d.domain_call(domain, op, list(args), **kwargs)["result"]


class DomainCatalog(unittest.TestCase):
    def test_examples_are_strict_wire_arguments(self):
        full = d.domain_catalog()
        self.assertEqual(full["count"], 149)
        self.assertEqual(set(full["domains"]), set(d._EXAMPLES))
        for domain in full["domains"]:
            with self.subTest(domain=domain):
                sample = example(domain)
                registry.model("domain_call").model_validate(sample, strict=True)
                self.assertIn(sample["operation"], full["domains"][domain])
        with self.assertRaises(ValueError):
            registry.model("domain_call").model_validate({**example("finite"), "path": "local"})

    def test_reject_unsafe_inputs_before_launch(self):
        with self.assertRaises(ValueError):
            d.domain_catalog("../exact")
        for domain, operation, args in (
            ("algebra", "__proto__", []),
            ("../proof-runtime", "verify", []),
            ("finite", "constructor", []),
            ("finite", "expectation", [["1"]]),
            ("finite", "expectation", [["1"], ["1"], "extra"]),
            ("finite", "expectation", [["1"], [2**53]]),
            ("finite", "expectation", [["1"], [0.1]]),
            ("word-compression", "evaluateWordSum", [{}, {"weightsFile": "/tmp/external"}]),
            ("word-stream", "readStream", ["/tmp/external"]),
            ("word-stream", "readStream", []),
            ("algebra", "readPolynomial", [{"__proto__": {}}]),
        ):
            with self.subTest(domain=domain, operation=operation), self.assertRaises(ValueError):
                d.domain_call(domain, operation, args)
        with self.assertRaises(ValueError):
            d.domain_call(**example("finite"), weight_runs=[[1, "1"]])


class DomainOperations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            d._check_node()
        except ValueError as exc:
            raise unittest.SkipTest(str(exc)) from exc

    def test_manifest_matches_packaged_exports(self):
        # Compare with actual exported functions, including aliases and generators.
        inspect = b"""
          import {readdirSync} from 'node:fs';
          import {join} from 'node:path';
          import {pathToFileURL} from 'node:url';
          const path = process.argv[2], result = {};
          for (const file of readdirSync(path)) {
            if (!file.endsWith('.mjs') || file.endsWith('.test.mjs')) continue;
            const ns = await import(pathToFileURL(join(path, file)));
            result[file.slice(0,-4)] = Object.fromEntries(
              Object.entries(ns).filter(([,fn]) => typeof fn === 'function').map(([k,fn]) => [k,fn.length]));
          }
          process.stdout.write(JSON.stringify(result));
        """
        raw = d._node("--jitless", "--input-type=module", "-", str(d._RUNTIME / "domains"), data=inspect)
        exported = json.loads(raw)
        self.assertEqual({key: sorted(value) for key, value in exported.items()},
                         {key: sorted(value) for key, value in d._MANIFEST.items()})
        for domain, operations in exported.items():
            for name, arity in operations.items():
                with self.subTest(domain=domain, operation=name):
                    signature = d._MANIFEST[domain][name]
                    # Function.length stops at the first default argument. Some
                    # optional budgets are forwarded to a defaulting helper.
                    required = sum(not arg.endswith("?") for arg in signature)
                    self.assertFalse(any(arg.endswith("?") for arg in signature[:required]))
                    if name == "readStream":
                        self.assertEqual((signature, arity), ([], 4))  # private path and callbacks
                    else:
                        self.assertLessEqual(required, arity)
                        self.assertLessEqual(arity, len(signature))

    def test_all_domain_examples(self):
        results = {}
        for domain in d._MANIFEST:
            with self.subTest(domain=domain):
                got = d.domain_call(**example(domain))
                self.assertEqual(got, json.loads(json.dumps(got, allow_nan=False)))
                results[domain] = got["result"]
        self.assertEqual(results["finite"], "3")
        self.assertIs(results["restricted-pairs"], False)
        self.assertEqual(results["source"]["enclosure"], ["1/3", "1/3"])
        self.assertEqual(results["source-analytic"]["enclosure"], ["2", "2"])
        self.assertEqual(results["signed-correlation"][0]["target"]["rows"], 2)
        self.assertEqual(results["weighted-graphs"]["edges"][0]["weight"], "2/3")
        self.assertEqual(results["word-compression"]["value"], ["25"])

    def test_exact_polynomials_and_graph_replay(self):
        large = "99999999999999999999999999999999"
        self.assertEqual(call("algebra", "evaluate", ["1/3", "1"], large), str(3 * int(large) + 1) + "/3")
        self.assertEqual(call("algebra", "dividePolynomial", ["-1", "0", "1"], ["1", "1"]),
                         {"quotient": ["-1", "1"], "remainder": []})
        self.assertEqual(call("algebra", "monic", ["1", "2"]), ["1/2", "1"])
        roots = d.domain_call(**example("algebra"))["result"]
        for root in roots:
            self.assertTrue(call("algebra", "verifyRealRoot", root))
        graph = example("shortest-paths")
        witness = d.domain_call(**graph)["result"]
        self.assertTrue(call("shortest-paths", "verifyShortestPath", *graph["args"], witness))
        self.assertFalse(call("shortest-paths", "verifyShortestPath", *graph["args"], dict(witness, cost="1")))
        with self.assertRaises(ValueError):
            call("weighted-graphs", "graphWork", 4, [1, 4])
        self.assertEqual(call("weighted-graphs", "graphWork", 4, [1, 3])["used"], 4)

    def test_immutable_text_inputs(self):
        args = example("source")["args"]
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            call("source", "integratePinnedPolynomial", args[0] + " ", *args[1:])
        goal = d.domain_call(**example("typed-target"))["result"]
        text = proofs._wire(proofs.EXAMPLES["admit_proof"]["proof"]).decode()
        result = call("typed-target", "prepareTypedGoal", goal["goal"], text)
        self.assertEqual(result["goalSha256"], goal["goalSha256"])
        self.assertEqual(result["admission"]["status"], "established")

    def test_filter_meters_and_streamed_replay(self):
        self.assertEqual(call("positive-real", "filterArithmetic", {}, ["1/2"])["work"], 1)
        problem, proof = example("positive-real")["args"]
        self.assertEqual(call("positive-real", "evaluatePositiveReal", problem, proof, True)["upper"], "1")
        duals = [dict(sign="1", moments=["2", "1"], evidence={"value": "1", "contacts": [["1", "1"]]})]
        self.assertTrue(call("filter-bernstein", "checkContactBounds", duals, "1"))
        inputs = example("word-compression")
        result = d.domain_call(**inputs)["result"]
        witness = {k: result[k] for k in ("split", "value")}
        args = ["word-compression", "verifyWordSum", *inputs["args"], witness]
        self.assertTrue(call(*args, weight_runs=inputs["weight_runs"]))
        self.assertFalse(call(*args, weight_runs=[[4, "0"]]))
        with self.assertRaises(ValueError):
            call("word-compression", "evaluateWordSum", dict(inputs["args"][0], weightStream={}))

    def test_helpers_enforce_their_callers_preconditions(self):
        stream = call("word-stream", "readStream", weight_runs=[[4, "1"]])
        stream.pop("work")
        layout = call("word-stream", "streamLayout", stream, 4, [[0, 1], [0, 1]], 1)
        self.assertEqual((layout["split"], layout["size"]), (1, 2))
        for slots, dimension in (([], 1), ([[0, 1]], 1), ([[0, 0], [1, 2]], 1),
                                 ([[0, 1], [1, 8]], 1), ([[0, 1], [1, 2]], 0)):
            with self.subTest(slots=slots, dimension=dimension), self.assertRaises(ValueError):
                call("word-stream", "streamLayout", stream, 4, slots, dimension)
        self.assertEqual(call("weighted-graphs", "vertex", 1, 2, "source"), 1)
        with self.assertRaises(ValueError):
            call("weighted-graphs", "vertex", 1, "2", "source")
        with self.assertRaises(ValueError):
            call("positive-real", "filterArithmetic", False)
        with self.assertRaises(ValueError):
            call("filter-bernstein", "checkBernstein", *example("filter-bernstein")["args"],
                 {"maxDimension": 1})
        dual = dict(sign="1", moments=["2", "1"], evidence={"value": "1", "contacts": [["1", "1"]]})
        with self.assertRaises(ValueError):
            call("filter-bernstein", "checkContactBounds", [dual, dual], "1")

    def test_bounds_and_conditional_claims_remain_distinct(self):
        problem = dict(example("positive-real")["args"][0], columns=3,
                       rowMajor=["2", "0", "1", "-2", "0", "1"])
        witness = dict(a=["1", "0", "1"], sign="-1", value="1", upper="1",
                       boundary=example("filter-bernstein")["args"][1],
                       lower=[dict(sign="-1", value="1", box=[[1, "1"]], contacts=[["0", "1"]]),
                              dict(sign="1", value="1", box=[[0, "1"]],
                                   contacts=[["-1", "1/2"], ["1", "1/2"]])])
        self.assertEqual(call("positive-real", "evaluateBounds", problem, witness),
                         {"lower": "1", "upper": "1"})
        case = dict(prime=3, c="1", d="0", w="0", pairs=[dict(u="1", exponent=1, upperOrder=2)])
        self.assertEqual(call("restricted-pairs", "pairedGains", case)["status"], "conditional")
