"""Item isolation, identity, strict replay and typed exactness fallback."""
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import jsonschema
from pydantic import ValidationError

from encabulator_mcp import registry, research_math, solver, worker
from encabulator_mcp.failures import Code
from encabulator_mcp.guidance import lookup

FIXTURES = Path(__file__).resolve().parents[2] / "solver/fixtures/examples"


def example(num, name):
    fixture = json.loads(next(FIXTURES.glob(f"{num:02}-*.json")).read_bytes())
    return fixture[name + "_call"]["params"]["arguments"]


class Batches(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        registry.modules()

    def test_schemas_and_bounds(self):
        for name in ("goal_solve", "case_replay"):
            model = registry.model(name)
            schema = registry.specification(name)["inputSchema"]
            original = registry.example(name)
            for args in (original, dict(batch=[original] * 8)):
                model.model_validate(args, strict=True)
                jsonschema.validate(args, schema)
            for bad in (dict(batch=[]), dict(batch=[original] * 9), dict(original, batch=[original])):
                with self.assertRaises(ValidationError):
                    model.model_validate(bad, strict=True)
                with self.assertRaises(jsonschema.ValidationError):
                    jsonschema.validate(bad, schema)
        self.assertNotIn("goal_solve", registry.advertised("analysis"))
        self.assertIn("case_replay", registry.advertised("analysis"))

    async def test_replay_is_producer_free_and_per_item(self):
        a, b = example(2, "replay"), example(3, "replay")
        corrupt = deepcopy(a)
        corrupt["nodes"][0]["evidence"]["leaf"]["certificate"]["witness"] = []
        denied = deepcopy(a)
        denied["nodes"][0]["expected_parents"] = [
            {"id": "missing", "conclusion": "unknown", "transformation": "unlicensed"}
        ]
        batch = [a, corrupt, b, {"nodes": []}, denied, a, dict(a, max_work=1)]
        with patch.dict(os.environ, {"ENCABULATOR_NATIVE": ""}):
            output = await worker.execute("case_replay", dict(batch=batch), profile="analysis")
            self.assertEqual(output, research_math.case_replay(batch=batch))
            rows = output["items"]
            self.assertEqual([x["index"] for x in rows], list(range(len(batch))))
            self.assertEqual(rows[0]["result"], research_math.case_replay(**a))
            self.assertEqual(rows[2]["result"], research_math.case_replay(**b))
            self.assertEqual(rows[0]["request_sha256"], rows[5]["request_sha256"])
            self.assertNotEqual(rows[0]["request_sha256"], rows[1]["request_sha256"])
            for i in (1, 4):
                self.assertEqual(rows[i]["result"], research_math.case_replay(**batch[i]))
                self.assertFalse(rows[i]["result"]["objectives"]["complete"])
                self.assertEqual(rows[i]["result"]["unresolved"], ["root"])
            self.assertEqual(rows[6]["result"], research_math.case_replay(**batch[6]))
            self.assertFalse(rows[6]["result"]["objectives"]["complete"])
            self.assertEqual(rows[3]["failure"]["mathematical_status"], "undetermined")
            self.assertNotIn("result", rows[3])
            jsonschema.validate(output, registry.specification("case_replay")["outputSchema"])

    def test_disabled_provider(self):
        with patch.dict(os.environ, {"ENCABULATOR_NATIVE": ""}):
            rows = solver.goal_solve(batch=[example(1, "solve"), example(2, "solve")])["items"]
        for item in rows:
            self.assertEqual(item["failure"]["code"], Code.UNAVAILABLE)
            self.assertNotIn("result", item)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires native solver")
    async def test_exactness_routes_and_corrupt_evidence(self):
        auto = lookup("solver", "solver:auto_chain_exact")["arguments"]
        one = dict(auto, limits=dict(auto["limits"], max_attempts=1))
        forced = dict(auto, goal=dict(auto["goal"], method="minor_pair"))
        denied = dict(auto, objective=dict(auto["objective"], allowed_assumptions=["exact"]))
        low = dict(auto, limits=dict(auto["limits"], replay_work=1))
        batch = [auto, one, forced, denied, auto, low]
        output = await worker.execute("goal_solve", dict(batch=batch), profile="solver")
        jsonschema.validate(output, registry.specification("goal_solve")["outputSchema"])
        with (patch.object(solver, "native", wraps=solver.native) as native,
              patch.object(solver, "_verify", wraps=solver._verify) as verify):
            got = solver.goal_solve(batch=batch)
            self.assertEqual(got, output)
            self.assertEqual(native.call_count, 4)
            self.assertEqual(verify.call_count, 5)
        rows = got["items"]
        self.assertEqual(rows[0]["result"]["route"], "gap_witness")
        self.assertEqual(rows[0]["result"]["conclusion"]["gap"], 1)
        for i in (1, 2):
            self.assertEqual(rows[i]["result"]["status"], "open")
            self.assertEqual(rows[i]["result"]["trace"][0]["reason"], "inconclusive")
        self.assertEqual(rows[3]["failure"]["code"], Code.INVALID)
        self.assertEqual(rows[5]["result"]["reason"], "budget")
        self.assertEqual(rows[4]["result"], rows[0]["result"])
        rows[0]["result"]["evidence"]["result"]["proof"]["dual"] = []
        self.assertNotEqual(rows[4]["result"], rows[0]["result"])
        with patch.object(solver, "native", side_effect=[rows[0]["result"], rows[4]["result"]]) as native:
            checked = solver.goal_solve(batch=[auto, auto])["items"]
            self.assertEqual(native.call_count, 2)
            self.assertEqual(checked[0]["failure"]["code"], Code.REJECTED)
            self.assertEqual(checked[1]["result"], rows[4]["result"])


if __name__ == "__main__":
    unittest.main()
