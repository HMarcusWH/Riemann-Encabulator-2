"""One proposal registry must deliver the same evidence from a worker, pack or local CLI."""
import asyncio
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
from typing import get_args
import unittest
from unittest.mock import patch

from encabulator_mcp import case_proposals, limits, registry, research_math, worker

rc = research_math._engine()
discovery = registry.ROOT / "companions/discovery"
producers = rc.load_module("_test_producers", discovery / "case_producers.py")
examples = rc.load_module("_test_case_inputs", Path(__file__).with_name("test_case_proposals.py"))


# Authorize the known premises of these fixtures independently of each generated answer.
CLOSURE = [
    "compatible chain comparison with the cycle model (BS CLOSURE section 3)",
    "disjointness of the translates of non-base residue supports (BS CLOSURE section 4)",
    "injectivity under purely transcendental extension (BS CLOSURE section 4)",
    "localization sequence and residue naturality (BS CLOSURE section 3)",
]
CUBICAL = ["defect3-q-faces", "j-face-identification"]
PERMITTED = {
    "gain_exclusion": ["excess-implies-cap-for-model-d4d6100452fc0ada349e0ede1beac257735db887c675379abf053f52ce78df78"],
    "flag_descent": ["flag-decompositions-and-orbit-labels-as-supplied"],
    "graph_chain_translate": CLOSURE,
    "prime_transfer": CLOSURE,
    "disjoint_translate_rank": ["closure-comparison-hypotheses"],
    "integer_sum_window": ["B5 derivation: F = D H with extrema shrinking T by four and each point by two (B2), then m_s orbits"],
    "signed_cubical_trace": CUBICAL,
    "cubical_lift": CUBICAL,
    "descent_witness": ["nonsplit-extension", "saturated-degree-two-line", "zero-of-M-to-A"],
    "reduction_obligations": ["base0", "base1", "conclusion", "coverage", "decrease",
                              "identity", "measure", "padding", "substitution"],
}


def oversized():
    """10^2000 (T^256 - 1) / (T - 1) has a 256-term quotient."""
    a = "1" + "0" * 2000
    divisor = dict(variables=["T"], terms=[[[0], "-1"], [[1], "1"]])
    goal = dict(format="encabulator/laurent-goal-v1", field="Q", group="integer", variables=["T"],
                operation="exact_division", dividend=dict(variables=["T"], terms=[[[0], "-" + a], [[256], a]]),
                factors=[dict(table=divisor, multiplicity=1)], requested_checks=[])
    return dict(adapter="laurent_product", goal=goal)


class Offline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = examples.fixtures()

    def test_round_trip(self):
        self.assertEqual(producers.DIRECT, set(get_args(case_proposals.Adapter)))
        self.assertEqual(producers.DIRECT, set(self.inputs))
        catalog = examples.call("case_adapters")["adapters"]
        self.assertEqual({row["adapter"] for row in catalog
                          if row.get("offline_proposal") == case_proposals.OFFLINE}, producers.DIRECT)
        goals = {}
        nodes = []
        replies = {}
        for name, args in self.inputs.items():
            if name in examples.NATIVE and not os.getenv("ENCABULATOR_NATIVE"):
                continue
            with self.subTest(adapter=name):
                reply = examples.call("case_propose", **args)
                replies[name] = reply
                goal = args["goal"]
                options = {k: v for k, v in args.items() if k not in ("goal", "adapter")}
                allowed = PERMITTED.get(name, [])
                self.assertEqual(reply["assumptions"], allowed)
                node = dict(id=name, adapter=name, adapter_version=1, parents=[], scope="finite input",
                            parameters={}, policy={}, goal=goal, evidence="propose",
                            allowed_assumptions=allowed)
                if options:
                    node["proposal"] = options
                nodes.append(node)
                goals[name] = dict(adapter=name, goal_sha256=rc.sha256(rc.canonical(goal)),
                                   allowed_assumptions=allowed, conclusion=examples.EXPECTED[name])
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            plan = dict(format=rc.PLAN, source_revision="test", nodes=nodes, roots=list(goals))
            path = folder / "plan.json"
            path.write_bytes(rc.canonical(plan))
            manifest, stats = rc.pack(path, folder / "case")
            self.assertEqual(stats["proposed"], len(nodes))
            for record in manifest["nodes"]:
                reference = replies[record["id"]]["evidence"]
                self.assertEqual(record["evidence_ref"]["sha256"], rc.sha256(rc.canonical(reference)), record["id"])
            moved = folder / "moved"
            (folder / "case").rename(moved)
            check = rc.check_case(moved, dict(format=rc.EXPECTED, requested=list(goals), nodes=goals))
            self.assertEqual(check["unresolved"], [])
            for row in check["nodes"]:
                self.assertEqual(row["conclusion"], replies[row["id"]]["conclusion"])

    def test_open_invalid_and_unavailable(self):
        goal = dict(format="encabulator/recurrence-route-problem-v1", scope="samples",
                    degree_cap=2, samples=["1", "0", "3", "0", "2", "2", "5", "7"])
        self.assertIsNone(producers.propose("recurrence_route", goal, {}))
        with self.assertRaises(ValueError):
            producers.propose("recurrence_route", goal, {"seeds": []})
        with self.assertRaises(ValueError):
            producers.propose("reduction_obligations", self.inputs["reduction_obligations"]["goal"], {})
        with patch.dict(os.environ, {"ENCABULATOR_NATIVE": ""}):
            for name in examples.NATIVE:
                with self.assertRaisesRegex(RuntimeError, "RUNTIME_UNAVAILABLE"):
                    producers.propose(name, self.inputs[name]["goal"], {})

    def test_effort_distinguishes_search_from_verification(self):
        for cells, checked in ((1, 2), (12, 4096), (13, None)):
            goal = dict(format="encabulator/simultaneous-lifts-v1", thresholds=[str(cells + 1), "1"],
                        cells=[[["0", "1"], ["1", "0"]]] * cells)
            reply = examples.call("case_propose", adapter="simultaneous_lifts", goal=goal)
            effort = reply["effort"]
            self.assertEqual(effort["search"], dict(unit="partial_assignments_visited", count=1))
            self.assertIsNone(effort["remaining_estimate"])
            if checked is None:
                self.assertEqual(reply["status"], "open")
                self.assertIsNone(effort["verification"])
            else:
                self.assertEqual(effort["verification"], dict(unit="assignments_checked", count=checked))

    def test_seed_provenance_in_cache(self):
        args = self.inputs["reduction_obligations"]
        node = dict(id="induction", adapter=args["adapter"], adapter_version=1, parents=[],
                    scope="finite input", parameters={}, policy={}, goal=args["goal"], evidence="propose",
                    proposal=dict(seeds=args["seeds"], source_revision=args["source_revision"]),
                    allowed_assumptions=PERMITTED["reduction_obligations"])
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            plan = dict(format=rc.PLAN, source_revision="test", nodes=[node], roots=["induction"])
            path = folder / "plan.json"
            path.write_bytes(rc.canonical(plan))
            rc.pack(path, folder / "first", folder / "cache")
            # A different valid source pin still checks the generic theorem.
            # A damaged cache must not silently replace the requested provenance.
            cached = next((folder / "cache").glob("*.json"))
            candidate = json.loads(cached.read_bytes())
            candidate["source"] = "f" * 40
            cached.write_bytes(rc.canonical(candidate))
            _, stats = rc.pack(path, folder / "repaired", folder / "cache")
            self.assertEqual(stats["cache_replayed"], 0)
            _, _, loaded = rc.read_case(folder / "repaired")
            self.assertEqual(loaded["induction"]["evidence"]["source"], args["source_revision"])
            node["proposal"]["source_revision"] = "f" * 40
            path.write_bytes(rc.canonical(plan))
            _, stats = rc.pack(path, folder / "second", folder / "cache")
            self.assertEqual(stats["cache_replayed"], 0)
            _, _, loaded = rc.read_case(folder / "second")
            self.assertEqual(loaded["induction"]["evidence"]["source"], "f" * 40)

    def test_stage_bounds(self):
        goal = self.inputs["support_enlargement"]["goal"]
        with self.assertRaisesRegex(RuntimeError, "RESOURCE_LIMIT"):
            producers.propose("support_enlargement", dict(goal, stages=[goal["stages"][0]] * 17), {})
        with patch.object(producers, "native", return_value={"checked": True, "work": -1}):
            with self.assertRaisesRegex(RuntimeError, "Invalid native stage work"):
                producers.propose("support_enlargement", goal, {})

    def test_oversized_worker_handoff(self):
        args = oversized()
        self.assertLess(limits.call_bytes("case_propose", args), limits.REQUEST_LIMIT)
        reply = asyncio.run(worker.execute("case_propose", args))
        delivery = reply["delivery"]
        self.assertEqual(delivery["status"], "offline")
        self.assertGreater(delivery["replay_bytes"], limits.REQUEST_LIMIT)
        self.assertNotIn("evidence", reply)
        command = shlex.split(delivery["route"])
        command[0] = sys.executable
        with tempfile.TemporaryDirectory() as folder:
            request, output = Path(folder) / "REQUEST.json", Path(folder) / "EVIDENCE.json"
            command[command.index("REQUEST.json")] = str(request)
            command[command.index("EVIDENCE.json")] = str(output)

            def run(cli):
                cwd = folder if "-m" in cli else registry.ROOT
                return subprocess.run(cli, cwd=cwd, timeout=30, text=True, capture_output=True)

            request.write_bytes(rc.canonical(dict(args, goal=dict(args["goal"], variables=["X"]))))
            self.assertIn("request digest mismatch", run(command).stderr)
            self.assertFalse(output.exists())
            request.write_text(json.dumps(dict(args, seeds=None), indent=2), encoding="utf-8")
            wrong = list(command)
            wrong[wrong.index(reply["evidence_sha256"])] = "0" * 64
            self.assertIn("evidence digest mismatch", run(wrong).stderr)
            self.assertFalse(output.exists())
            result = run(command)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["conclusion"], reply["conclusion"])
            self.assertEqual(report["assumptions"], reply["assumptions"])
            self.assertEqual(report["effort"], reply["effort"])
            self.assertEqual(report["request_sha256"], delivery["request_sha256"])
            data = output.read_bytes()
            self.assertGreater(len(data), limits.DETAIL_LIMIT)
            self.assertEqual(rc.sha256(data), reply["evidence_sha256"])
            self.assertEqual(len(json.loads(data)["quotient_or_null"]["terms"]), 256)
            output.write_bytes(b"keep")
            self.assertNotEqual(run(command).returncode, 0)
            self.assertEqual(output.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
