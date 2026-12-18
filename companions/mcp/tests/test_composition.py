"""Portable composition, exact discovery and retention through MCP arguments."""
from copy import deepcopy
import json
from typing import get_args
import unittest

from encabulator_mcp import composition as m
from encabulator_mcp import registry


class CompositionTests(unittest.TestCase):
    def test_examples_are_wire_calls(self):
        for name, example in m.EXAMPLES.items():
            with self.subTest(name=name):
                arguments = registry.model(name).model_validate(example, strict=True).model_dump()
                result = registry.TOOLS[name](**arguments)
                self.assertEqual(result, json.loads(json.dumps(result, allow_nan=False)))
                self.assertIn(result.get("status", "established"), ("accepted", "verified", "established"))
        for changes in ({"max_work": False}, {"weight_runs": [[1.0, "0"]]},
                        {"policy": "external"}, {"weightsFile": "/tmp/x"}):
            with self.assertRaises(ValueError):
                registry.model("search_strategy").model_validate({**m.EXAMPLES["search_strategy"], **changes})

    def test_scope_and_ordered_batch(self):
        graph = m.EXAMPLES["compose_analysis"]["graph"]
        result = m.compose_analysis(graph)
        self.assertEqual(result["conclusion"]["strict_upper"], "10")
        replay = m.check_analysis_graph(graph, result["evidence"], scope=True)
        self.assertEqual(replay["scope"]["result"]["claim_sha256"], result["claim_sha256"])
        self.assertEqual([x["id"] for x in replay["scope"]["nodes"][-2]["depends_on"]], ["left", "right"])
        graphs = [graph, m.EXAMPLES["check_analysis_graph"]["graph"], graph]
        batch = m.analysis_graph_batch(graphs)
        self.assertEqual(m.analysis_graph_batch(graphs, batch["proofs"])["results"], batch["results"])
        with self.assertRaises(ValueError):
            m.analysis_graph_batch(graphs, batch["proofs"][1:] + batch["proofs"][:1])
        mutated = deepcopy(graph)
        mutated["nodes"][-1]["parameters"]["strict_upper"] = "11"
        with self.assertRaises(ValueError):
            m.check_analysis_graph(mutated, result["evidence"])
        with self.assertRaises(ValueError):
            m.compose_analysis(dict(graph, nodes=list(reversed(graph["nodes"]))))

    def test_conditional_graph(self):
        goal = m.analytic.analytical_examples("weil-direction")["goals"][0]
        graph = dict(m._LEAF, nodes=[{"id": "direction", "goal": goal}], target="direction")
        report = m.compose_analysis(graph)
        self.assertEqual(report["status"], "conditional")
        self.assertTrue(report["unresolved"])
        self.assertEqual(report["unresolved"], m.check_analysis_graph(graph, report["evidence"])["unresolved"])

    def test_refined_weil_and_portable_child(self):
        params = {"lower": "277429/100000000000000000000000000000000",
                  "upper": "27743/10000000000000000000000000000000"}
        graph = dict(m._LEAF, target="floor", nodes=[
            {"id": "source", "goal": {"kind": "canonical-weil-source", "aperture": "49/4"}},
            {"id": "floor", "rule": "weil-spectrum-bracket", "parents": ["source"], "parameters": params}])
        report = m.compose_analysis(graph, refine_steps=2)
        self.assertNotEqual(graph, report["graph"])
        check = m.check_analysis_graph(report["graph"], report["evidence"], slack="1/1" + "0"*33)
        self.assertEqual(check["portable_child"]["replay"]["status"], "established")
        with self.assertRaises(ValueError):
            m.check_analysis_graph(graph, report["evidence"])

    def test_filter_bounds_even_for_equal_endpoints(self):
        goal = deepcopy(m.EXAMPLES["positive_real_filter"]["goal"])
        goal["problem"].update(columns=3, rowMajor=["2", "0", "1", "-2", "0", "1"])
        key = m.analytic._api().digest(goal)
        cert = dict(a=["1", "0", "1"], sign="-1", value="1", upper="1",
                    boundary=dict(kind="bernsteinV1", left=0, right=0, square=["0", "1"],
                                  residual=["2"], tree="0"),
                    lower=[dict(sign="-1", value="1", box=[[1, "1"]], contacts=[["0", "1"]]),
                           dict(sign="1", value="1", box=[[0, "1"]], contacts=[["-1", "1/2"], ["1", "1/2"]])])
        evidence = {"format": "encabulator/analysis/1", "target": key, "proofs": {key: cert}}
        with self.assertRaises(ValueError):
            m.positive_real_filter(goal, evidence)
        result = m.positive_real_filter(goal, evidence, allow_bounds=True)
        self.assertEqual(result["portable"]["policy"], "bounds")
        self.assertEqual(result["portable_replay"]["status"], "established")

    def test_quotient_routes_and_stale_evidence(self):
        original = m._OBSERVABLE
        reduced = m.discover_quotient(original, route="quotient", pivot="growth", free_columns=True,
                                      integer_dots=True, prepared_columns=True)
        self.assertEqual(reduced["evidence"], m.discover_quotient(original, route="direct")["evidence"])
        route = reduced["route_evidence"]
        self.assertEqual(route, m.discover_quotient(m._QUOTIENT)["evidence"])
        second = dict(original, word=[0, 0, 0])
        replay = m.discover_quotient(second, reuse=route)
        self.assertEqual(replay["evidence"]["certificate"]["value"], "24")
        self.assertEqual(m.check_quotient(second, replay["evidence"], route)["route"]["status"], "accepted")
        self.assertEqual(m.check_quotient(original, replay["evidence"])["status"], "rejected")
        changed = deepcopy(route)
        changed["certificate"]["actions"][0][0][0] = "3"
        self.assertEqual(m.check_quotient(original, reduced["evidence"], changed)["status"], "rejected")
        with self.assertRaises(ValueError):
            m.discover_quotient(original, reuse=changed)
        self.assertEqual(m.discover_quotient(dict(original, target=["0", "1"]))["kind"], "ambiguous")
        self.assertEqual(m.discover_quotient(dict(original, rows=[["0", "0"]]))["kind"], "inconsistent")
        self.assertEqual(m.discover_quotient(original, max_work=1)["status"], "open")
        self.assertEqual(m.discover_quotient(original, max_bits=1)["status"], "open")

    def test_strategy_scheduler_and_reuse(self):
        m.discovery._engine()
        from strategy import engine
        self.assertEqual(set(get_args(m.Policy)), set(engine.ALL_POLICIES))
        original = dict(m._OBSERVABLE, word=[0, 0, 0])
        result = m.search_strategy(original, policy="quotient-growth")
        second = m.search_strategy(m._OBSERVABLE, policy="quotient-growth", knowledge=result["knowledge"])
        self.assertEqual(second["result"]["value"], "12")
        self.assertEqual(m.search_strategy(original, max_total_work=1)["status"], "open")
        self.assertEqual(m.replay_strategy(original, result["evidence"], max_work=1)["status"], "open")

    def test_noncommuting_products_and_chronological_slots(self):
        # A shear and a swap separate the two word conventions on the first basis vector.
        operators = [[["1", "1"], ["0", "1"]], [["0", "1"], ["1", "0"]]]
        observable = dict(m._OBSERVABLE, operators=operators, rows=[["1", "0"], ["0", "1"]],
                          rhs=["1", "0"], word=[0, 1])
        for route in ("direct", "quotient"):
            proof = m.discover_quotient(observable, route=route)["evidence"]
            self.assertEqual(proof["certificate"]["value"], "1")
        self.assertEqual(m.search_strategy(observable)["result"]["value"], "1")
        self.assertEqual(m.search_strategy(dict(observable, word=[1, 0]))["result"]["value"], "0")
        words = dict(m._WORDS, dimension=2, operators=operators, initial=["1", "0"], masks=[[0], [1]])
        self.assertEqual(m.search_strategy(words)["result"]["value"], ["0", "1"])

    def test_stream_and_retained_records(self):
        args = m.EXAMPLES["search_strategy"]
        result = m.search_strategy(**args)
        self.assertEqual(result["result"]["value"], ["10"])
        self.assertEqual(result["result"], m.search_strategy(dict(m._WORDS, weights=["1", "2", "-1", "0"]))["result"])
        self.assertEqual(m.replay_strategy(**args, evidence=result["evidence"])["status"], "accepted")
        replay = m.search_strategy(**args, knowledge=result["knowledge"])
        self.assertEqual(replay["attempts"][0]["route"], "research_replay")
        changed = dict(problem=m._WORDS, weight_runs=[[4, "1"]])
        self.assertEqual(m.replay_strategy(**changed, evidence=result["evidence"])["status"], "rejected")
        retry = m.search_strategy(**changed, knowledge=result["knowledge"])
        self.assertEqual(retry["attempts"][0]["status"], "rejected")
        self.assertEqual(retry["result"]["value"], ["25"])
        for runs in ([[4, "1/1"]], [[5, "1"]], [[True, "2"]], [[0, "1"]], [[1 << 20, "1234"]]):
            with self.assertRaises(ValueError):
                m.search_strategy(m._WORDS, weight_runs=runs)
        with self.assertRaises(ValueError):
            m.search_strategy(dict(m._WORDS, weightStream={}))
