"""Client and worker boundaries across initialized and per-request MCP."""
import asyncio
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import httpx
import jsonschema

from encabulator_mcp import limits, protocol, registry, solver, solver_composition as cp
from encabulator_mcp.transports import http_app, read_line

CAP = limits.MESSAGE_LIMIT
NAME = "composition_solve"
TOOL = "engine_status"
ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "companions/solver/fixtures/examples"
CALL = {"guide": "goal_plan"}


def headers(message, modern):
    out = {"accept": "application/json, text/event-stream", "content-type": "application/json"}
    if modern:
        out["mcp-protocol-version"] = protocol.MODERN
        out["mcp-method"] = message["method"]
        if message["method"] in ("tools/call", "prompts/get", "resources/read"):
            p = message["params"]
            out["mcp-name"] = p.get("name", p.get("uri"))
    return out


def message(method, ident, params, modern):
    body = dict(params)
    if modern:
        body["_meta"] = {protocol.VERSION: protocol.MODERN, limits.CAPABILITIES_KEY: {}}
    return dict(jsonrpc="2.0", id=ident, method=method, params=body)


def init(modern):
    if modern:
        return message("server/discover", "start", {}, modern)
    return message("initialize", "start", dict(
        protocolVersion=protocol.LEGACY[0], capabilities={}, clientInfo=dict(name="test", version="1")), modern)


async def stdio(messages):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ENCABULATOR_")}
    script = ("import sys,asyncio; sys.path.insert(0,sys.argv[1]); "
              "from encabulator_mcp.transports import stdio; asyncio.run(stdio('solver'))")
    source = str(Path(limits.__file__).resolve().parents[1])
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-IB", "-c", script, source, env=env, limit=2 << 20,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE)
    responses = []
    try:
        # One outstanding request keeps transport tests independent of the
        # server's two-worker admission limit.
        for data in messages:
            proc.stdin.write(data + b"\n")
            await proc.stdin.drain()
            responses.append(limits.decode(await asyncio.wait_for(proc.stdout.readline(), 60)))
        proc.stdin.close()
        if await asyncio.wait_for(proc.wait(), 10):
            raise AssertionError("stdio host failed")
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
    return responses


class Framing(unittest.TestCase):
    def setUp(self):
        registry.modules()

    def test_metadata_invalid_or_too_large(self):
        for fields in ({"modern": False, "metadata": {protocol.VERSION: protocol.MODERN}},
                       {"request_id": True}, {"metadata": {limits.CAPABILITIES_KEY: False}},
                       {"metadata": {protocol.PREFIX + "clientInfo": []}}):
            with self.assertRaises(ValueError):
                limits.client_call(TOOL, CALL, **fields)
        oversized = protocol.failure(protocol.unsupported("π"*100_000), 3)
        self.assertEqual(oversized["error"]["data"]["requested_bytes"], 200_000)
        self.assertLess(len(limits.encode(oversized)), 512)

    def test_legacy_rejects_all_modern_selectors(self):
        for key, value in ((limits.VERSION, limits.MODERN), (limits.CAPABILITIES_KEY, {}),
                           (limits.PREFIX + "clientInfo", {"name": "test", "version": "1"})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                limits.client_call(TOOL, CALL, modern=False, metadata={key: value})

    def test_exact_metadata_and_both_transport_boundaries(self):
        ident = "☃" * 800 + '"\\'
        for modern in (False, True):
            meta = {"app.example/trace": "é"}
            raw = limits.client_call(TOOL, CALL, modern=modern, request_id=ident, metadata=meta)
            for delta in (-1, 0, 1):
                padded = dict(meta)
                padded["app.example/trace"] += "x" * (CAP - len(raw) + delta)
                frame = limits.decode(raw)
                frame["params"]["_meta"].update(padded)
                data = limits.encode(frame)
                self.assertEqual(len(data), CAP + delta)
                body = read_line(BytesIO(data + b"\r\n"))
                if delta <= 0:
                    self.assertEqual(data, limits.client_call(
                        TOOL, CALL, modern=modern, request_id=ident, metadata=padded))
                    self.assertEqual(protocol.parse(body), frame)
                else:
                    with self.assertRaises(ValueError):
                        limits.client_call(TOOL, CALL, modern=modern, request_id=ident, metadata=padded)
                    with self.assertRaises(protocol.RPCError):
                        protocol.parse(body)

    def test_worker_limit_is_separate_and_templates_match_actual_calls(self):
        for delta in (-1, 0, 1):
            args = {"text": "ζ"}
            args["text"] += "x" * (limits.REQUEST_LIMIT - limits.call_bytes(NAME, args) + delta)
            sizes, constraint = limits.replay_budget(NAME, args)
            self.assertEqual(sizes["worker_bytes"], limits.REQUEST_LIMIT + delta)
            self.assertEqual(constraint[0], "request_limit" if delta > 0 else "client_limit")
            for modern in (False, True):
                actual = message("tools/call", 0, dict(name=NAME, arguments=args), modern)
                self.assertEqual(len(limits.encode(actual)), sizes["modern_bytes" if modern else "legacy_bytes"])
        self.assertEqual(sizes["max_extra_bytes"], 0)

    def test_composition_never_splits_a_proof(self):
        request = deepcopy(registry.example(NAME)["request"])
        proof = {"text": "λ"}
        replay = {"request": request, "proof": proof, "action": "check"}
        sizes, _ = limits.replay_budget(NAME, replay)
        # Keep each individual string small enough to pass allocation preflight.
        needed = CAP - limits.CLIENT_RESERVE - sizes["modern_bytes"]
        proof["text"] = ["λ"] + ["a" * 3800] * (needed // 3810)
        sizes, _ = limits.replay_budget(NAME, replay)
        remaining = CAP - limits.CLIENT_RESERVE - sizes["modern_bytes"]
        for delta in (-1, 0, 1):
            proof["text"][0] = "λ" + "x" * (remaining + delta)
            original = deepcopy(replay)
            result = dict(status="checked", objective_met=True, request_sha256=cp._digest(request),
                          proof=proof, verification={"proof_sha256": cp._digest(proof)})
            output = cp._deliver(request, result, include_transport=True)
            sizes = output["delivery"]["transport"]
            self.assertEqual(sizes["modern_bytes"], CAP - limits.CLIENT_RESERVE + delta)
            self.assertEqual(sizes["max_extra_bytes"], limits.CLIENT_RESERVE - delta)
            self.assertEqual(sizes["replay_sha256"], cp._digest(replay))
            self.assertEqual(replay, original)
            if delta <= 0:
                self.assertEqual(output["proof"], proof)
            else:
                self.assertNotIn("proof", output)
                self.assertEqual(output["delivery"]["reason"], "client_limit")
                self.assertEqual(output["delivery"]["route"], cp.OFFLINE_SOLVE)
                self.assertEqual(output["proof_sha256"], cp._digest(proof))
                jsonschema.validate(output, registry.specification(NAME)["outputSchema"])

    def test_compact_delivery_keeps_both_digests_when_headroom_details_will_not_fit(self):
        request = deepcopy(registry.example(NAME)["request"])
        request["limits"].update(max_request_bytes=250, max_result_bytes=810)
        proof = {"labels": ["α"] * 15}
        result = dict(status="checked", objective_met=True, request_sha256=cp._digest(request),
                      proof=proof, verification={"proof_sha256": cp._digest(proof)})
        output = cp._deliver(request, result, include_transport=True)
        self.assertLessEqual(limits.result_bytes(output), request["limits"]["max_result_bytes"])
        self.assertEqual(output["delivery"]["status"], "offline")
        self.assertNotIn("transport", output["delivery"])
        self.assertEqual(output["proof_sha256"], cp._digest(proof))
        self.assertEqual(output["result_sha256"], cp._digest(result))

    def test_goal_replay_offline_preserves_the_original_answer(self):
        fixture = json.loads(next(EXAMPLES.glob("02-*.json")).read_bytes())
        args = fixture["solve_call"]["params"]["arguments"]
        reply = fixture["expected_solve"]
        with patch.object(solver, "native", return_value=deepcopy(reply)):
            self.assertEqual(solver.goal_solve(**args), reply)
            inline = solver.goal_solve(**args, include_transport=True)
            self.assertEqual(inline["evidence"], reply["evidence"])
            sizes = inline["delivery"]["transport"]
            self.assertEqual(sizes["tool"], "case_replay")
            with patch.object(limits, "MESSAGE_LIMIT", sizes["modern_bytes"] + limits.CLIENT_RESERVE - 1):
                receipt = solver.goal_solve(**args)
            self.assertNotIn("evidence", receipt)
            self.assertEqual(receipt["delivery"]["reason"], "client_limit")
            self.assertEqual(receipt["answer_sha256"], cp._digest(reply))
            self.assertEqual(receipt["request_sha256"], cp._digest(args))
            for answer in (inline, receipt):
                jsonschema.validate(answer, registry.specification("goal_solve")["outputSchema"])


class HostParity(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_and_http(self):
        common = None
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=http_app(8001, profile="solver")),
                                     base_url="http://127.0.0.1:8001") as client:
            for modern in (False, True):
                messages = [
                    init(modern), message("tools/list", "tools", {}, modern),
                    message("tools/call", "guide", {"name": TOOL, "arguments": CALL}, modern),
                    message("tools/call", "find", {"name": TOOL, "arguments": {
                        "guide": "find:one coefficient vector for every block"}}, modern),
                    message("tools/call", "workflow", {"name": TOOL, "arguments": {
                        "guide": "workflow:W17"}}, modern),
                    message("resources/read", "workflow_doc", {"uri": "encabulator://workflows/W17"}, modern),
                    message("resources/read", "resource", {"uri": "encabulator://examples/goal_plan"}, modern),
                    message("prompts/get", "prompt", {"name": "first_calculation"}, modern),
                ]
                entries = [limits.encode(m) for m in messages]
                # Include a long multibyte string ID and fill the remaining
                # bytes with caller-owned metadata, outside the tool arguments.
                for delta in (-1, 0, 1):
                    msg = message("tools/call", "越" * 400 + str(delta), dict(name=TOOL, arguments=CALL), modern)
                    meta = msg["params"].setdefault("_meta", {})
                    meta["app.example/trace"] = "ε"
                    meta["app.example/trace"] += "p" * (CAP - len(limits.encode(msg)) + delta)
                    entries.append(limits.encode(msg))
                stream = {x.get("id"): x for x in await stdio(entries)}
                self.assertEqual(stream[None]["error"]["code"], -32600)
                guided = {}
                for data in entries:
                    msg = limits.decode(data)
                    response = await client.post("/mcp", headers=headers(msg, modern), content=data)
                    if len(data) > CAP:
                        self.assertEqual(response.status_code, 413)
                        continue
                    self.assertEqual(response.status_code, 200)
                    key = msg["id"]
                    for transport, answer in (("http", response.json()), ("stdio", stream[key])):
                        self.assertEqual(answer["id"], key)
                        result = answer["result"]
                        if modern:
                            self.assertEqual(result["resultType"], "complete")
                        if key == "tools":
                            tools = limits.encode(result["tools"])
                            if common is None:
                                common = tools
                            self.assertEqual(common, tools)
                            self.assertEqual([x["name"] for x in result["tools"]], registry.advertised("solver"))
                        elif key == "find":
                            matched = result["structuredContent"]["candidates"]
                            self.assertIn("W17", [x["id"] for x in matched])
                        elif key == "workflow":
                            guided[transport] = result["structuredContent"]
                            self.assertEqual(guided[transport]["id"], "W17")
                        elif key == "workflow_doc":
                            self.assertEqual(json.loads(result["contents"][0]["text"]), guided[transport])
                        elif key == "resource":
                            self.assertEqual(json.loads(result["contents"][0]["text"]), registry.example("goal_plan"))
                        elif key == "prompt":
                            self.assertTrue(result["messages"])
                        elif key != "start":
                            self.assertFalse(result["isError"], str(result)[:320])
                            self.assertEqual(result["structuredContent"]["arguments"], registry.example("goal_plan"))


if __name__ == "__main__":
    unittest.main()
