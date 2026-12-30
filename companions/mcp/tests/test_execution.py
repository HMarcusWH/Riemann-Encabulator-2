"""Isolation, self-test orchestration and catalogue latency regressions."""
import asyncio
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from encabulator_mcp import __main__ as cli
from encabulator_mcp import registry, service, worker
from encabulator_mcp.backends import KEYS
from encabulator_mcp.failures import Code, ToolFailure


class LazyWorkers(unittest.TestCase):
    def test_sibling_failure_during_startup_allows_loop_shutdown(self):
        # An outer process timeout bounds a regression even if the inner loop
        # wedges in asyncio.run's own cancellation and cleanup.
        script = """
import asyncio, sys
sys.path.insert(0, sys.argv[1])
from encabulator_mcp import worker
async def fail():
    raise RuntimeError("sibling failed")
async def main():
    await asyncio.gather(worker.execute("rule90_intersection", {"times": [15, 23]}), fail())
try:
    asyncio.run(main())
except RuntimeError as exc:
    if str(exc) != "sibling failed":
        raise
else:
    raise AssertionError("lost sibling failure")
"""
        subprocess.run([sys.executable, "-IB", "-c", script, str(Path(worker.__file__).resolve().parents[1])],
                       check=True, timeout=15)

    def child(self, group, name):
        # Exercise the isolated bootstrap and report imported tool groups on stderr.
        inspect = ("; import json, encabulator_mcp.registry as r; "
                   "print(json.dumps([g for g in r.GROUPS if 'encabulator_mcp.' + g in sys.modules]), "
                   "file=sys.stderr)")
        proc = subprocess.run(
            [sys.executable, "-IB", "-X", "utf8", "-c", worker._BOOT + inspect,
             str(Path(worker.__file__).resolve().parents[1]), group],
            input=worker.encode([name, registry.example(name)]),
            capture_output=True, timeout=30, check=True)
        return json.loads(proc.stdout), json.loads(proc.stderr.splitlines()[-1])

    def test_exact_does_not_import_unrelated_groups(self):
        output, loaded = self.child("exact", "exact_arithmetic")
        self.assertEqual(output, {"ok": {"value": "5/6"}})
        self.assertEqual(loaded, ["exact"])

    def test_group_allowlist_and_dependency_isolation(self):
        output, loaded = self.child("../proofs", "verify_proof")
        self.assertIn("Unknown tool group", output["error"])
        self.assertEqual(loaded, [])
        # Importing formal also registers discovery functions. That must not
        # allow calls to discovery tools under the wrong group.
        output, loaded = self.child("formal", "discover_recurrence")
        self.assertIn("discovery", loaded)
        self.assertIn("Unknown tool in this group", output["error"])


class Execution(unittest.IsolatedAsyncioTestCase):
    async def test_cancel_while_draining_a_large_reply(self):
        with tempfile.TemporaryDirectory() as folder:
            ready = Path(folder) / "ready"
            script = ("import pathlib, sys, time; sys.stdout.buffer.write(b'x' * 300000); "
                      f"sys.stdout.flush(); pathlib.Path({str(ready)!r}).touch(); time.sleep(20)")
            with patch.object(worker, "_BOOT", script), patch.object(worker, "stop", wraps=worker.stop) as stop:
                async with asyncio.timeout(10):
                    task = asyncio.create_task(worker.execute("rule90_intersection", {"times": [15]}))
                    try:
                        while not ready.exists():
                            await asyncio.sleep(.01)
                    finally:
                        task.cancel()
                    with self.assertRaises(asyncio.CancelledError):
                        await task
                stop.assert_called_once()
                self.assertIsNotNone(stop.call_args.args[0].returncode)

    async def test_cancel_during_spawn_reaps_before_cleanup(self):
        loop = asyncio.get_running_loop()
        started, release = asyncio.Event(), threading.Event()
        spawn = subprocess.Popen
        children = []

        def delayed(*args, **kwargs):
            child = spawn(*args, **kwargs)
            children.append((child, Path(kwargs["cwd"])))
            loop.call_soon_threadsafe(started.set)
            release.wait(5)
            return child

        with patch("subprocess.Popen", delayed), patch.object(worker, "_BOOT", "import time; time.sleep(20)"):
            async with asyncio.timeout(10):
                task = asyncio.create_task(worker.execute("rule90_intersection", {"times": [15]}))
                try:
                    await started.wait()
                    for _ in range(2):
                        task.cancel()
                        await asyncio.sleep(0)
                    self.assertFalse(task.done())
                finally:
                    release.set()
                with self.assertRaises(asyncio.CancelledError):
                    await task
        (child, sandbox), = children
        self.assertIsNotNone(child.returncode)
        self.assertFalse(sandbox.exists())

    async def test_pure_checkers_do_not_inherit_configured_producers(self):
        def inspect(*args, env, **kwargs):
            self.assertFalse(set(KEYS).intersection(env))
            raise OSError("isolated")

        with patch.dict(os.environ, {k: "operator-configured" for k in KEYS}), \
                patch("subprocess.Popen", inspect):
            for args in ({"action":"check"}, {"action":"catalogue"}, {"batch":[{"action":"check"}]}):
                with self.assertRaisesRegex(OSError, "isolated"):
                    await worker.execute("shtuka", args)
            for name in ("verify_proof", "case_replay", "verify_sparse_linear", "composition_solve"):
                with self.subTest(name=name), self.assertRaisesRegex(OSError, "isolated"):
                    await worker.execute(name, {"action": "check"} if name == "composition_solve" else {})

    async def test_worker_malformed_output_is_terminal(self):
        with patch("subprocess.Popen") as spawn:
            proc = spawn.return_value
            proc.returncode = 0
            for raw in (b'{"ok":{},"error":"capacity"}', b'{"ok":null}', b'{"ok":{},"ok":{}}',
                        b'{"ok":{"a":1e9999}}', b'{}', b'not-json'):
                proc.communicate.return_value = (raw, None)
                with self.subTest(raw=raw), self.assertRaises(ToolFailure) as caught:
                    await worker.execute("core_inertia", {"matrix": [[1]]})
                self.assertEqual(caught.exception.code, Code.FAILED)
                self.assertFalse(caught.exception.alternatives)

    async def test_narrow_checks_use_only_advertised_calls(self):
        profile = "solver-composition"
        names = registry.advertised(profile)
        report = {"profile": {"advertised": len(names), "name": profile}, "ready": True, "backends": {"native": True},
                  "available_tools": names, "unavailable": {}}
        calls = []
        reviews = []
        tower = []
        real_execute = worker.execute

        async def execute(name, args, *, profile="full"):
            if name == "shtuka" and args["action"] != "catalogue":
                self.assertEqual(profile, "solver-composition")
                self.assertEqual(args["operation"], "compressed_tower")
                tower.append(args)
                return {"evidence": {"probe": True}}
            if name == "composition_solve" and args.get("action") == "check":
                self.assertEqual(profile, "solver-composition")
                reviews.append(name)
                return await real_execute(name, args, profile=profile)
            calls.append(name)
            if name in {"case_adapters", "engine_status"}:
                self.assertEqual(profile, "solver-composition")
            return report if name == "engine_status" else {"profile": profile}

        with patch.object(cli, "runtime", return_value=report) as runtime, \
                patch("encabulator_mcp.shtuka.producer_available", return_value=True), \
                patch.object(cli, "check_result"), patch.object(worker, "execute", execute):
            for full in (False, True):
                out = StringIO()
                calls.clear()
                with redirect_stdout(out):
                    await cli.check(full, profile=profile)
                runtime.assert_called_with(profile)
                result = json.loads(out.getvalue())
                self.assertEqual(result["tools"], len(names))
                self.assertCountEqual(result["passed"], calls)
                self.assertLessEqual(set(calls), set(names))
                if full:
                    self.assertCountEqual(calls, names)
                    self.assertEqual([x["action"] for x in tower], ["solve", "check"])
                    self.assertEqual(tower[1], dict(tower[0], action="check", evidence={"probe": True}))
                    from encabulator_mcp.solver_composition import REGISTRY
                    contracts = set(json.loads(REGISTRY.read_bytes())["contracts"])
                    omitted = set(result["unavailable_reviews"])
                    self.assertLessEqual(omitted, {"lag_tail","integral_moment_lift"})
                    self.assertEqual(len(reviews), len(contracts - omitted))
                    self.assertEqual(result["reviewed_actions"], sorted(
                        "composition_solve.check." + kind for kind in contracts - omitted))
                else:
                    self.assertFalse(tower)
                    self.assertFalse(reviews)
                    self.assertEqual(len(calls), 4)
                    self.assertTrue(all(registry.backend_for(tool) == "base" for tool in calls))

    def test_runtime_groups_cover_the_catalogue_once(self):
        groups = service.runtime()["groups"]
        self.assertEqual(tuple(groups), registry.GROUPS)
        seen = []
        for key, items in groups.items():
            names = [entry["name"] for entry in items]
            self.assertEqual(names, sorted(names))
            self.assertTrue(all(registry.group_for(name) == key for name in names))
            seen.extend(names)
        self.assertCountEqual(seen, registry.catalogue().keys())

    async def test_invalid_requests_spawn_nothing(self):
        with patch("subprocess.Popen") as spawn:
            with self.assertRaisesRegex(ValueError, "Unknown tool"):
                await worker.execute("exact.exact_arithmetic", {})
            with self.assertRaisesRegex(ValueError, "256 KiB"):
                await worker.execute("exact_arithmetic", {"operands": ["1" * worker.REQUEST_LIMIT]})
            spawn.assert_not_called()

    def test_probe_comparisons_include_nested_types(self):
        with patch.dict(cli.PROBES, {"demo": {"items.0.evidence": {"counts": [1], "valid": True}}}):
            cli.check_result("demo", {"items": [{"evidence": {"valid": True, "counts": [1]}}]})
            for bad in ({"valid": 1, "counts": [1]}, {"valid": True, "counts": [True]}):
                with self.assertRaisesRegex(ValueError, "Unexpected result"):
                    cli.check_result("demo", {"items": [{"evidence": bad}]})
            with self.assertRaisesRegex(ValueError, "Missing result"):
                cli.check_result("demo", {"items": []})

    async def run_probes(self, names, execute, out):
        probes = {name: {"value": name} for name in names}
        with patch.object(cli, "PROBES", probes), patch.object(cli, "catalogue", return_value=probes), \
                patch.object(cli, "example", return_value={}), \
                patch.object(cli, "runtime", return_value={"unavailable": {}, "backends": {"native": True}}), \
                patch.object(worker, "execute", execute), redirect_stdout(out):
            async with asyncio.timeout(5):
                await cli.check(full=True)

    async def test_concurrent_checks_keep_inventory_order(self):
        names = ["first", "second", "third", "last"]
        completed = []
        active = peak = 0
        release = asyncio.Event()

        async def execute(name, _):
            nonlocal active, peak
            active += 1
            peak = max(active, peak)
            if name == names[0]:
                await release.wait()
            else:
                await asyncio.sleep(0)
            if name == names[-1]:
                release.set()
            completed.append(name)
            active -= 1
            return {"value": name}

        out = StringIO()
        await self.run_probes(names, execute, out)
        self.assertEqual(peak, worker.PARALLEL_WORKERS)
        self.assertEqual(completed[-1], "first")
        self.assertEqual(json.loads(out.getvalue())["passed"], names)

    async def test_available_check_runs_only_ready_tools_in_the_profile(self):
        report = {"profile": {"advertised": 3, "name": "formal"}, "ready": False, "backends": {"native": True},
                  "available_tools": ["engine_status", "verify_proof"],
                  "unavailable": {"plan_proof": "Node.js 22+"}}
        calls = []

        async def execute(name, _, *, profile="full"):
            calls.append(name)
            if name == "engine_status":
                self.assertEqual(profile, "formal")
                return report
            return {"status": "verified"}

        out = StringIO()
        probes = {"engine_status": {"ready": True}, "verify_proof": {"status": "verified"},
                  "plan_proof": {"status": "established"}, "unlisted": {"done": True}}
        with patch.object(cli, "PROBES", probes), patch.object(cli, "catalogue", return_value=probes), \
                patch.object(cli, "example", return_value={}), \
                patch.object(cli, "runtime", return_value=report) as runtime, \
                patch.object(worker, "execute", execute), redirect_stdout(out):
            await cli.check(available_profile="formal")
        runtime.assert_called_once_with("formal")
        self.assertCountEqual(calls, report["available_tools"])
        self.assertEqual(json.loads(out.getvalue()), {**report, "tools": 3, "passed": report["available_tools"]})

    async def test_failed_probe_awaits_sibling_cleanup_and_emits_no_report(self):
        started, cleaned = asyncio.Event(), asyncio.Event()

        async def execute(name, _):
            if name == "broken":
                await started.wait()
                return {"value": "wrong"}
            started.set()
            try:
                await asyncio.Future()
            finally:
                await asyncio.sleep(0)
                cleaned.set()

        out = StringIO()
        with self.assertRaisesRegex(SystemExit, "Failed self-test broken"):
            await self.run_probes(["pending", "broken"], execute, out)
        self.assertTrue(cleaned.is_set())
        self.assertEqual(out.getvalue(), "")

    async def test_catalogue_probe_is_shared_without_blocking_ping(self):
        for uri in ("encabulator://catalog", "encabulator://capabilities"):
            with self.subTest(uri=uri):
                await self.shared_probe(uri)

    async def shared_probe(self, uri):
        server = service.Service()
        loop = asyncio.get_running_loop()
        started, release = asyncio.Event(), threading.Event()

        def probe(_, profile="full"):
            self.assertEqual(profile, "full")
            loop.call_soon_threadsafe(started.set)
            if not release.wait(5):
                raise AssertionError("Catalogue blocked the event loop")
            return {"uri": uri, "text": "checked"}

        async def read():
            return await server.dispatch("resources/read", {"uri": uri})

        with patch.object(service, "read_resource", side_effect=probe) as inspect:
            async with asyncio.timeout(10), asyncio.TaskGroup() as jobs:
                first = jobs.create_task(read())
                try:
                    await started.wait()
                    second = jobs.create_task(read())
                    await asyncio.sleep(0)
                    self.assertEqual(await server.dispatch("ping", {}), {})
                    self.assertFalse(second.done())
                    first.cancel()
                    await asyncio.gather(first, return_exceptions=True)
                    third = jobs.create_task(read())
                    await asyncio.sleep(0)
                finally:
                    release.set()
            self.assertTrue(first.cancelled())
            self.assertEqual(second.result()["contents"][0]["text"], "checked")
            self.assertEqual(third.result(), second.result())
            inspect.assert_called_once_with(uri, "full")
            # Share only the in-flight work. The next request must recheck
            # availability if a backend has changed since the last read.
            await read()
            self.assertEqual(inspect.call_count, 2)
