"""Networked installation check. Keep it separate from offline unit-test discovery."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


ROOT = Path(__file__).resolve().parents[3]
INSTALL = ROOT / "companions/mcp/install.py"
# The self-test expectations list every tool exactly once.
TOOLS = len(json.loads((ROOT / "companions/mcp/src/encabulator_mcp/probes.json").read_bytes()))


class Installation(unittest.IsolatedAsyncioTestCase):
    async def test_setup_and_guide(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work) / "MCP client"
            folder.mkdir()
            dest = folder / ".mcp-local"
            install = [sys.executable, "-I", str(INSTALL)]
            subprocess.run(install, cwd=folder, check=True, timeout=300)
            repeat = subprocess.run(install, cwd=folder, capture_output=True, timeout=30)
            self.assertNotEqual(repeat.returncode, 0)
            self.assertIn(b"already exists", repeat.stderr)

            def read(name):
                return json.loads((dest / name).read_bytes())

            report = read("self-test.json")
            self.assertEqual(report["tools"], TOOLS)
            self.assertEqual(len(report["passed"]), 4)
            entry = read("mcp.json")["mcpServers"]["encabulator"]
            codex = tomllib.loads((dest / "codex.toml").read_text(encoding="utf-8"))
            self.assertEqual(codex["mcp_servers"]["encabulator"], entry)
            for name, key in (("vscode.json", "servers"), ("copilot.json", "mcpServers")):
                self.assertEqual(read(name)[key]["encabulator"], {"type": "stdio", **entry})
            # macOS temp paths may use /var or /private/var. Compare the
            # containing directory, preserving the venv's Python symlink.
            command = Path(entry["command"])
            self.assertTrue(command.is_absolute())
            binary = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
            expected = dest / "venv" / binary
            self.assertTrue(command.parent.samefile(expected.parent))
            self.assertEqual(command.name, expected.name)

            # Start elsewhere with only the configuration a user receives.
            launch = StdioServerParameters(**entry, cwd=work)
            async with stdio_client(launch) as streams, ClientSession(*streams, 40.0) as client:
                await client.initialize()
                tools = (await client.list_tools()).tools
                self.assertEqual(len(tools), report["tools"])
                resources = (await client.list_resources()).resources
                self.assertEqual(len(resources), 11)
                self.assertIn("encabulator://kits/shtuka", {str(r.uri) for r in resources})
                kit = await client.read_resource("encabulator://kits/shtuka")
                self.assertIn("Finite absolute shtukas", kit.contents[0].text)
                self.assertIn("encabulator://guide", {str(r.uri) for r in resources})
                self.assertIn("encabulator://capabilities", {str(r.uri) for r in resources})
                doc = await client.read_resource("encabulator://capabilities")
                advertised = json.loads(doc.contents[0].text)["tools"]
                self.assertEqual(set(advertised), {tool.name for tool in tools})
                self.assertIn("linear_affine_support", advertised)
                self.assertEqual(len((await client.list_prompts()).prompts), 6)
                self.assertTrue((await client.get_prompt("review_solver")).messages)
                self.assertTrue((await client.get_prompt("first_calculation")).messages)

                async def call(name, **args):
                    result = await client.call_tool(name, args)
                    self.assertFalse(result.is_error, (name, result.content))
                    self.assertEqual(result.structured_content, json.loads(result.content[0].text))
                    return result.structured_content

                total = await call("exact_arithmetic", operation="add", operands=["1/2", "1/3"])
                self.assertEqual(total, {"value": "5/6"})
                sites = await call("rule90_intersection", times=[15, 23, 27])
                self.assertEqual(sites["sites"], [-11, -9, 9, 11])
                model = dict(matrix=[["1", "1"], ["1", "0"]], output=["1", "0"], initial=["0", "1"])
                law = await call("discover_recurrence", **model)
                self.assertEqual(law["coefficients"], ["1", "1"])
                good = await call("check_recurrence", **model, coefficients=law["coefficients"])
                bad = await call("check_recurrence", **model, coefficients=["1", "2"])
                self.assertEqual((good["status"], bad["status"]), ("verified", "rejected"))
                forecast = await call("forecast_recurrence", coefficients=law["coefficients"],
                                      seed=law["seed"], steps=4)
                self.assertEqual(forecast["terms"], ["1", "2", "3", "5"])
                doc = await client.read_resource("encabulator://examples/verify_proof")
                example = json.loads(doc.contents[0].text)
                self.assertEqual((await call("verify_proof", **example))["status"], "established")
                example["goal"]["matrix"] = [["2"]]
                self.assertEqual((await call("verify_proof", **example))["status"], "rejected")
                await client.send_ping()


if __name__ == "__main__":
    unittest.main()
