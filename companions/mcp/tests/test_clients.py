"""Black-box tests against the installed wheel, outside the source checkout."""

import asyncio
from contextlib import asynccontextmanager
import json
import os
import socket
import sys
import tempfile
import unittest

import httpx2
from jsonschema import Draft202012Validator
from mcp import ClientSession, MCPError, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

from encabulator_mcp import registry
from encabulator_mcp.backends import KEYS


CLI = [sys.executable, "-IB", "-m", "encabulator_mcp"]
TIMEOUT = 40.0
VERSION = "2026-07-28"
META = {
    "io.modelcontextprotocol/protocolVersion": VERSION,
    "io.modelcontextprotocol/clientCapabilities": {},
}
ROWS = {"times": [15, 23, 27]}


def request(method, **params):
    return {"jsonrpc": "2.0", "id": 13, "method": method, "params": {"_meta": META, **params}}


@asynccontextmanager
async def http_server(directory, profile="full", *, reviewer=False):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    process = await asyncio.create_subprocess_exec(
        *CLI, "--transport", "http", "--port", str(port), "--profile", profile,
        cwd=directory, stdin=asyncio.subprocess.DEVNULL,
        env={k: v for k, v in os.environ.items() if k != "ENCABULATOR_MCP_TOKEN"
             and not (reviewer and k.startswith("ENCABULATOR_"))},
    )
    url = f"http://127.0.0.1:{port}/mcp"
    try:
        async with httpx2.AsyncClient(trust_env=False, timeout=40) as client:
            # A Windows loopback connect may time out while the child imports
            # the wheel. Retry only connection setup, within a single deadline.
            deadline = asyncio.get_running_loop().time() + TIMEOUT
            while asyncio.get_running_loop().time() < deadline:
                if process.returncode is not None:
                    raise RuntimeError(f"MCP listener exited with {process.returncode}")
                try:
                    await client.get(url, timeout=1)
                    break
                except (httpx2.ConnectError, httpx2.ConnectTimeout):
                    await asyncio.sleep(.1)
            else:
                raise TimeoutError("MCP listener failed to start")
            yield client, url
    finally:
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), 10)
            except TimeoutError:
                process.kill()
                await process.wait()


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = directory.name

    async def checked_call(self, session, name, arguments):
        result = await session.call_tool(name, arguments)
        self.assertFalse(result.is_error, (name, result.content))
        self.assertIsInstance(result.structured_content, dict, name)
        self.assertEqual(json.loads(result.content[0].text), result.structured_content, name)
        return result.structured_content

    async def example(self, session, name):
        doc = await session.read_resource("encabulator://examples/" + name)
        return json.loads(doc.contents[0].text)

    async def check_fallback(self, session):
        # Exercise the same wire contract over both SDK transports, even on
        # a base installation without the optional native executable.
        bad = await session.call_tool("core_inertia", {"matrix": [[True]]})
        self.assertTrue(bad.is_error)
        self.assertEqual(bad.structured_content["code"], "INVALID_INPUT")
        self.assertEqual(bad.structured_content["alternatives"], [])
        self.assertEqual(bad.structured_content["recovery"]["action"], "correct_input")
        self.assertIn(bad.structured_content["recovery"]["check"], bad.content[0].text)
        if not os.environ.get("ENCABULATOR_NATIVE"):
            return
        big = str(10**20)
        matrix = [[1, big], [big, 1]]
        response = await session.call_tool("core_inertia", {"matrix": matrix})
        self.assertTrue(response.is_error)
        data = response.structured_content
        self.assertEqual(data["code"], "ARITHMETIC_CAPACITY_EXCEEDED")
        self.assertEqual(data["mathematical_status"], "undetermined")
        route, = data["alternatives"]
        self.assertIn(route["guidance"], response.content[0].text)
        self.assertIn("exact_matrix", response.content[0].text)
        self.assertEqual(route["method"], "leading_principal_minors")
        self.assertFalse(route["preserves_native_certificate"])
        values = []
        for k in route["orders"]:
            result = await self.checked_call(session, route["tool"], {
                "operation": route["operation"], "matrix": [row[:k] for row in matrix[:k]],
            })
            values.append(result["value"])
        self.assertEqual(values, ["1", str(1 - 10**40)])
        blocked = await session.call_tool("core_inertia", {"matrix": [[0, 1], [1, str(2**127)]]})
        self.assertTrue(blocked.is_error)
        pivot, = blocked.structured_content["alternatives"]
        self.assertEqual(pivot["method"], "symmetric_block_pivots")
        counts = await self.checked_call(session, pivot["tool"], {
            "operation": pivot["operation"], "matrix": [[0, 1], [1, str(2**127)]]})
        self.assertEqual(counts, {"positive": 1, "negative": 1, "zero": 0})
        self.assertEqual(blocked.structured_content["blocked"][0]["reason"], "ZERO_LEADING_MINOR")
        await session.send_ping()

    async def test_stdio_client(self):
        env = {k: os.environ[k] for k in KEYS if k in os.environ}
        launch = StdioServerParameters(command=CLI[0], args=CLI[1:], cwd=self.directory, env=env)
        async with stdio_client(launch) as streams, ClientSession(*streams, TIMEOUT) as session:
            init = await session.initialize()
            self.assertEqual(init.protocol_version, "2025-11-25")
            for feature in ("tools", "prompts", "resources"):
                self.assertIsNotNone(getattr(init.capabilities, feature))
            await session.send_ping()
            await self.check_fallback(session)
            resources = await session.list_resources()
            self.assertIn("encabulator://catalog", {str(r.uri) for r in resources.resources})
            catalog = await session.read_resource("encabulator://catalog")
            self.assertIn("rule90_intersection", catalog.contents[0].text)
            templates = await session.list_resource_templates()
            self.assertIn("encabulator://examples/{name}",
                          {t.uri_template for t in templates.resource_templates})
            with self.assertRaises(MCPError):
                await session.read_resource("encabulator://examples/missing_tool")
            prompts = (await session.list_prompts()).prompts
            self.assertTrue(prompts)
            prompt = min(prompts, key=lambda p: len(p.arguments or []))
            args = {a.name: "rule90_intersection" for a in prompt.arguments or [] if a.required}
            self.assertTrue((await session.get_prompt(prompt.name, args)).messages)

            # Use only data returned over MCP. This catches missing wheel data,
            # unresolvable JSON Schema references and unusable examples.
            tools = (await session.list_tools()).tools
            names = {t.name for t in tools}
            self.assertEqual(len(tools), len(names))
            self.assertTrue({"exact_arithmetic", "hidden_rank", "verify_proof",
                             "rule90_intersection", "discover_recurrence", "solve_strategy"} <= names)
            report = json.loads(catalog.contents[0].text)
            available = set(report["available_tools"])
            results = {}
            for tool in tools:
                example = await self.example(session, tool.name)
                Draft202012Validator.check_schema(tool.input_schema)
                Draft202012Validator(tool.input_schema).validate(example)
                if tool.name not in available:
                    continue
                results[tool.name] = await self.checked_call(session, tool.name, example)
            # Probe inside the sandbox too. A working compiler in the parent
            # can fail to start under a worker's virtual address limit.
            for field in ("ready", "backends", "available_tools", "unavailable"):
                self.assertEqual(results["engine_status"][field], report[field], field)
            if os.environ.get("MCP_REQUIRE_ALL_TOOLS") == "1":
                self.assertEqual(names, set(registry.catalogue()))
                self.assertEqual(set(results), names)
            self.assertEqual(results["exact_arithmetic"]["value"], "5/6")
            self.assertEqual(results["rule90_intersection"]["sites"], [-11, -9, 9, 11])
            self.assertEqual(results["discover_recurrence"]["coefficients"], ["1", "1"])
            self.assertEqual(results["verify_proof"]["status"], "established")
            for name in ("plan_proof", "admit_proof", "verify_native"):
                if name in results:
                    self.assertEqual(results[name]["status"], "established")
            altered = await self.example(session, "verify_proof")
            altered["goal"]["matrix"] = [["-1"]]
            self.assertEqual((await self.checked_call(session, "verify_proof", altered))["status"],
                             "rejected")

            # The next call must still work after an invalid tool invocation.
            for bad in ({"times": [True]}, {**ROWS, "extra": 1}, {"times": [-1]}):
                rejected = await session.call_tool("rule90_intersection", bad)
                self.assertTrue(rejected.is_error)
            await session.send_ping()

    async def test_modern_stdio_recovery(self):
        process = await asyncio.create_subprocess_exec(
            *CLI, cwd=self.directory, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        )

        async def send(frame):
            process.stdin.write(frame + b"\n")
            await process.stdin.drain()
            return json.loads(await asyncio.wait_for(process.stdout.readline(), 15))

        try:
            discovery = request("server/discover")
            response = await send(json.dumps(discovery).encode())
            self.assertEqual(response["id"], 13)
            self.assertIn(VERSION, response["result"]["supportedVersions"])
            malformed = await send(b"{")
            self.assertEqual(malformed["error"]["code"], -32700)
            self.assertNotIn("id", malformed)
            bad_envelope = await send(b'{"jsonrpc":"2.0","id":0,"method":false}')
            self.assertEqual((bad_envelope["id"], bad_envelope["error"]["code"]), (0, -32600))
            oversized = await send(b" " * (256 * 1024 + 1))
            self.assertEqual(oversized["error"]["code"], -32600)
            bad = request("ping")
            bad["params"]["_meta"] = {**META, "io.modelcontextprotocol/protocolVersion": "2099-12-01"}
            error = (await send(json.dumps(bad).encode()))["error"]
            self.assertEqual(error["code"], -32022)
            self.assertIn(VERSION, error["data"]["supported"])

            # An unknown notification must produce no response. The very next
            # stdout line belongs to the tool request that follows it.
            notice = request("notifications/unknown")
            del notice["id"]
            process.stdin.write(json.dumps(notice).encode() + b"\n")
            call = request("tools/call", name="rule90_intersection", arguments=ROWS)
            call["id"] = "after-notice"
            response = await send(json.dumps(call).encode())
            self.assertEqual(response["id"], call["id"])
            self.assertEqual(response["result"]["structuredContent"]["count"], 4)
        finally:
            process.stdin.close()
            try:
                await asyncio.wait_for(process.wait(), 10)
            except TimeoutError:
                process.kill()
                await process.wait()
        self.assertEqual(process.returncode, 0)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires matching installed producer")
    async def test_stdio_schur_proof_to_native_free_http_reviewer(self):
        profile = "solver-composition"
        tool = "composition_solve"
        env = {"ENCABULATOR_NATIVE": os.environ["ENCABULATOR_NATIVE"]}
        launch = StdioServerParameters(command=CLI[0], args=[*CLI[1:], "--profile", profile],
                                       cwd=self.directory, env=env)
        async with stdio_client(launch) as streams, ClientSession(*streams, TIMEOUT) as producer:
            await producer.initialize()
            doc = await producer.read_resource("encabulator://composition/v1")
            original = json.loads(doc.contents[0].text)["examples"]["integral_schur"]
            answer = await self.checked_call(producer, tool, {"request": original})
            self.assertEqual(answer["delivery"]["status"], "inline")
        # A new server with no native binaries must check the same evidence.
        async with http_server(self.directory, profile, reviewer=True) as (client, url):
            async with streamable_http_client(url, http_client=client) as (read, write):
                async with ClientSession(read, write, TIMEOUT) as reviewer:
                    await reviewer.initialize()
                    status = await self.checked_call(reviewer, "engine_status", {})
                    self.assertEqual(status["profile"]["name"], profile)
                    self.assertIn(tool, status["unavailable"])
                    item, = [entry for group in status["groups"].values()
                             for entry in group if entry["name"] == tool]
                    self.assertEqual(item["actions"], {"solve": False, "check": True})
                    missing = await reviewer.call_tool(tool, {"request": original})
                    self.assertTrue(missing.is_error)
                    self.assertEqual(missing.structured_content["code"], "RUNTIME_UNAVAILABLE")
                    self.assertIn("--solver", missing.structured_content["recovery"]["offline_route"])
                    replay = {"request": original, "action": "check", "proof": answer["proof"]}
                    self.assertEqual(await self.checked_call(reviewer, tool, replay), answer["verification"])
                    replay["proof"]["checker_sha256"] = "0"*64
                    changed = await reviewer.call_tool(tool, replay)
                    self.assertTrue(changed.is_error)
                    self.assertEqual(changed.structured_content["code"], "CERTIFICATE_REJECTED")
                    self.assertFalse(changed.structured_content["alternatives"])
                    self.assertEqual(changed.structured_content["recovery"]["action"], "stop_rejected")

    async def test_http_client(self):
        async with http_server(self.directory) as (client, url):
            # The 2026 client does not send an initialize handshake.
            headers = {"Accept": "application/json, text/event-stream",
                       "MCP-Protocol-Version": VERSION, "Mcp-Method": "server/discover"}
            body = request("server/discover")
            response = await client.post(url, headers=headers, json=body)
            self.assertEqual(response.status_code, 200, response.text)
            discovered = response.json()["result"]
            self.assertEqual(discovered["resultType"], "complete")
            self.assertIn(VERSION, discovered["supportedVersions"])
            self.assertIn("tools", discovered["capabilities"])
            self.assertIn("io.modelcontextprotocol/serverInfo", discovered["_meta"])

            # Header mirrors must agree with the request before any tool runs.
            call = request("tools/call", name="rule90_intersection", arguments=ROWS)
            routed = {**headers, "Mcp-Method": "tools/call", "Mcp-Name": "rule90_intersection"}
            for invalid in ({"Mcp-Method": "ping"}, {"Mcp-Name": "other"}):
                result = await client.post(url, headers={**routed, **invalid}, json=call)
                self.assertEqual(result.status_code, 400)
                self.assertEqual(result.json()["error"]["code"], -32020)
            for invalid in ({"Origin": "https://example.invalid"}, {"Host": "example.invalid"}):
                result = await client.post(url, headers={**headers, **invalid}, json=body)
                self.assertEqual(result.status_code, 403)
            oversized = request("ping", padding="x" * (256 * 1024 + 1))
            result = await client.post(url, headers={**headers, "Mcp-Method": "ping"}, json=oversized)
            self.assertEqual(result.status_code, 413)
            result = await client.post(url, headers=routed, json=call)
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(result.json()["result"]["structuredContent"]["count"], 4)

            # A conventional SDK can talk to the same endpoint after those calls.
            async with streamable_http_client(url, http_client=client) as (read, write):
                async with ClientSession(read, write, TIMEOUT) as session:
                    await session.initialize()
                    await session.send_ping()
                    await self.check_fallback(session)
                    rank = await self.checked_call(session, "hidden_rank", {
                        "n": 10**9, "p": 100, "a": "100", "T": "100", "F": "1/100",
                    })
                    self.assertEqual(rank["results"][0]["minimum_rank"], 999900)
                    if os.environ.get("MCP_REQUIRE_ALL_TOOLS") == "1":
                        names = {t.name for t in (await session.list_tools()).tools}
                        for name in sorted(names):
                            await self.checked_call(session, name, await self.example(session, name))


if __name__ == "__main__":
    unittest.main()
