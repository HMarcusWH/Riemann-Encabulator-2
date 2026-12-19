"""Black-box tests against the installed wheel, outside the source checkout."""

import asyncio
from contextlib import asynccontextmanager
from datetime import timedelta
import json
import os
import socket
import sys
import tempfile
import unittest

import httpx
from jsonschema import Draft202012Validator
from mcp import ClientSession, McpError, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
from pydantic import AnyUrl

from encabulator_mcp.backends import KEYS


CLI = [sys.executable, "-IB", "-m", "encabulator_mcp"]
TIMEOUT = timedelta(seconds=40)
VERSION = "2026-07-28"
META = {
    "io.modelcontextprotocol/protocolVersion": VERSION,
    "io.modelcontextprotocol/clientCapabilities": {},
}
ROWS = {"times": [15, 23, 27]}


def request(method, **params):
    return {"jsonrpc": "2.0", "id": 13, "method": method, "params": {"_meta": META, **params}}


@asynccontextmanager
async def http_server(directory):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    process = await asyncio.create_subprocess_exec(
        *CLI, "--transport", "http", "--port", str(port),
        cwd=directory, stdin=asyncio.subprocess.DEVNULL,
        env={k: v for k, v in os.environ.items() if k != "ENCABULATOR_MCP_TOKEN"},
    )
    url = f"http://127.0.0.1:{port}/mcp"
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=40) as client:
            for _ in range(150):
                if process.returncode is not None:
                    raise RuntimeError(f"MCP listener exited with {process.returncode}")
                try:
                    await client.get(url, timeout=1)
                    break
                except httpx.ConnectError:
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
        self.assertFalse(result.isError, (name, result.content))
        self.assertIsInstance(result.structuredContent, dict, name)
        self.assertEqual(json.loads(result.content[0].text), result.structuredContent, name)
        return result.structuredContent

    async def example(self, session, name):
        doc = await session.read_resource(AnyUrl("encabulator://examples/" + name))
        return json.loads(doc.contents[0].text)

    async def check_fallback(self, session):
        # Exercise the same wire contract over both SDK transports, even on
        # a base installation without the optional native executable.
        bad = await session.call_tool("core_inertia", {"matrix": [[True]]})
        self.assertTrue(bad.isError)
        self.assertEqual(bad.structuredContent["code"], "INVALID_INPUT")
        self.assertEqual(bad.structuredContent["alternatives"], [])
        self.assertEqual(bad.structuredContent["recovery"]["action"], "correct_input")
        self.assertIn(bad.structuredContent["recovery"]["check"], bad.content[0].text)
        if not os.environ.get("ENCABULATOR_NATIVE"):
            return
        big = str(10**20)
        matrix = [[1, big], [big, 1]]
        response = await session.call_tool("core_inertia", {"matrix": matrix})
        self.assertTrue(response.isError)
        data = response.structuredContent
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
        self.assertTrue(blocked.isError)
        pivot, = blocked.structuredContent["alternatives"]
        self.assertEqual(pivot["method"], "symmetric_block_pivots")
        counts = await self.checked_call(session, pivot["tool"], {
            "operation": pivot["operation"], "matrix": [[0, 1], [1, str(2**127)]]})
        self.assertEqual(counts, {"positive": 1, "negative": 1, "zero": 0})
        self.assertEqual(blocked.structuredContent["blocked"][0]["reason"], "ZERO_LEADING_MINOR")
        await session.send_ping()

    async def test_stdio_client(self):
        env = {k: os.environ[k] for k in KEYS if k in os.environ}
        launch = StdioServerParameters(command=CLI[0], args=CLI[1:], cwd=self.directory, env=env)
        async with stdio_client(launch) as streams, ClientSession(*streams, TIMEOUT) as session:
            init = await session.initialize()
            self.assertEqual(init.protocolVersion, "2025-11-25")
            for feature in ("tools", "prompts", "resources"):
                self.assertIsNotNone(getattr(init.capabilities, feature))
            await session.send_ping()
            await self.check_fallback(session)
            resources = await session.list_resources()
            self.assertIn("encabulator://catalog", {str(r.uri) for r in resources.resources})
            catalog = await session.read_resource(AnyUrl("encabulator://catalog"))
            self.assertIn("rule90_intersection", catalog.contents[0].text)
            templates = await session.list_resource_templates()
            self.assertIn("encabulator://examples/{name}",
                          {t.uriTemplate for t in templates.resourceTemplates})
            with self.assertRaises(McpError):
                await session.read_resource(AnyUrl("encabulator://examples/missing_tool"))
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
                Draft202012Validator.check_schema(tool.inputSchema)
                Draft202012Validator(tool.inputSchema).validate(example)
                if tool.name not in available:
                    continue
                results[tool.name] = await self.checked_call(session, tool.name, example)
            # Probe inside the sandbox too. A working compiler in the parent
            # can fail to start under a worker's virtual address limit.
            for field in ("ready", "backends", "available_tools", "unavailable"):
                self.assertEqual(results["engine_status"][field], report[field], field)
            if os.environ.get("MCP_REQUIRE_ALL_TOOLS") == "1":
                self.assertEqual(len(names), 121)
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
                self.assertTrue(rejected.isError)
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
            async with streamable_http_client(url, http_client=client) as (read, write, _):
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
