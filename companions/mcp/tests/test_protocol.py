"""Transport, isolation and failure-recovery tests for the installed server."""
import asyncio
import base64
from io import BytesIO
import json
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

import httpx

from encabulator_mcp import worker
from encabulator_mcp.protocol import MODERN, PREFIX, Protocol, RPCError, VERSION, parse
from encabulator_mcp.service import KITS, Service, read_resource
from encabulator_mcp.transports import http_app, read_line, stdio


def message(method, **params):
    return {"jsonrpc": "2.0", "id": 0, "method": method,
            "params": {"_meta": {VERSION: MODERN, PREFIX + "clientCapabilities": {}}, **params}}


class ProtocolTests(IsolatedAsyncioTestCase):
    def test_strict_envelope_and_resynchronization(self):
        for invalid in [b"null", b"[]", b'{"a":NaN}', b'{"method":"ping","method":"ping"}',
                        b'{"jsonrpc":"2.0","method":"ping","id":true}', b'"\xff"']:
            with self.assertRaises(RPCError):
                parse(invalid)
        data = BytesIO(b"\n" + b"x" * (worker.REQUEST_LIMIT + 50) + b"\nvalid\r\n")
        self.assertEqual(read_line(data), b"")
        with self.assertRaises(RPCError):
            parse(read_line(data))
        self.assertEqual(read_line(data), b"valid")
        self.assertIsNone(read_line(data))

    async def test_completion_and_resources(self):
        service = Service()
        for key in KITS:
            resource = read_resource("encabulator://kits/" + key)
            self.assertTrue(resource["text"].startswith("# "))
        for uri in ("file:///etc/hosts", "encabulator://kits/../LICENSE", "encabulator://examples/"):
            with self.assertRaises(RPCError):
                read_resource(uri)
        response = await service.dispatch("completion/complete", {
            "ref": {"type": "ref/resource", "uri": "encabulator://examples/{name}"},
            "argument": {"name": "name", "value": "rule90_"},
        })
        self.assertEqual(response["completion"]["values"], ["rule90_intersection", "rule90_spectrum"])

    async def test_no_cross_request_negotiation(self):
        protocol = Protocol(Service())
        for key, value in ((PREFIX+"clientInfo", []), (PREFIX+"clientCapabilities", False)):
            msg = message("server/discover")
            msg["params"]["_meta"][key] = value
            body, status = await protocol.handle(msg)
            self.assertEqual((status, body["error"]["code"]), (400, -32602))
        msg = message("initialize", protocolVersion="2025-03-26", capabilities={},
                      clientInfo={"name": "unit", "version": "1"})
        del msg["params"]["_meta"]
        body, _ = await protocol.handle(msg)
        self.assertEqual(body["result"]["protocolVersion"], "2025-03-26")
        body, _ = await protocol.handle(message("server/discover"))
        self.assertEqual(body["result"]["resultType"], "complete")
        body, _ = await protocol.handle(message("tools/call", name="not_a_tool"))
        self.assertEqual(body["error"]["code"], -32602)

    async def test_auth_and_routes(self):
        token = b"a"*32
        app = http_app(8001, token)
        uri = "encabulator://examples/exact_arithmetic"
        headers = {"Accept": "application/json, text/event-stream", "Mcp-Method": "resources/read",
                   "MCP-Protocol-Version": MODERN,
                   "Mcp-Name": "=?base64?" + base64.b64encode(uri.encode()).decode() + "?="}
        req = message("resources/read", uri=uri)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://127.0.0.1:8001") as client:
            for auth in ("", "Bearer incorrect"):
                r = await client.post("/mcp", headers={**headers, "Authorization": auth}, json=req)
                self.assertEqual(r.status_code, 401)
            headers["Authorization"] = "Bearer " + token.decode()
            r = await client.post("/mcp", headers=headers, json=req)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(json.loads(r.json()["result"]["contents"][0]["text"])["operation"], "add")
            for changes, status in (({"Mcp-Name": "wrong"}, 400),
                                    ({"Origin": "http://localhost:9000"}, 403),
                                    ({"MCP-Protocol-Version": "2025-11-25"}, 400),
                                    ({"Content-Type": "text/plain"}, 415),
                                    ({"Accept": "text/event-stream"}, 406)):
                r = await client.post("/mcp", headers={**headers, **changes}, json=req)
                self.assertEqual(r.status_code, status)
            self.assertEqual((await client.get("/mcp", headers=headers)).status_code, 405)

    async def test_accept_fields_and_weights(self):
        headers = [("Mcp-Method", "server/discover"), ("Mcp-Protocol-Version", MODERN)]
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=http_app(8001)),
                                     base_url="http://127.0.0.1:8001") as client:
            for fields, expected in (
                (["application/json", "text/event-stream"], 200),
                (["TEXT/EVENT-STREAM; q=0.001", "application/json;Q=1.000"], 200),
                (["application/json;q=0, text/event-stream"], 406),
                (["application/json", "text/event-stream; q=0.000"], 406),
                (["application/json;q=invalid, text/event-stream"], 406),
            ):
                with self.subTest(fields=fields):
                    request_headers = headers + [("Accept", value) for value in fields]
                    response = await client.post("/mcp", headers=request_headers,
                                                 json=message("server/discover"))
                    self.assertEqual(response.status_code, expected)

    async def test_http_metadata_rejection_before_dispatch(self):
        headers = {"Accept": "application/json, text/event-stream", "Mcp-Method": "tools/call",
                   "MCP-Protocol-Version": MODERN, "Mcp-Name": "rule90_spectrum"}
        call = message("tools/call", name="rule90_spectrum")
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=http_app(8001)),
                                     base_url="http://127.0.0.1:8001") as client:
            with patch("encabulator_mcp.service.execute") as run:
                for name in (b"\xe9", b" trailing ", b"bad\x01", b"=?base64?%%%?="):
                    req = message("tools/call", name=name.decode("latin-1"))
                    r = await client.post("/mcp", headers={**headers, "Mcp-Name": name}, json=req)
                    self.assertEqual((r.status_code, r.json()["error"]["code"]), (400, -32020))
                missing = message("tools/call", name="rule90_spectrum")
                del missing["params"]["_meta"][VERSION]
                r = await client.post("/mcp", headers=headers, json=missing)
                self.assertEqual((r.status_code, r.json()["error"]["code"]), (400, -32020))
                duplicate = [*headers.items(), ("mcp-name", "other")]
                r = await client.post("/mcp", headers=duplicate, json=call)
                self.assertEqual((r.status_code, r.json()["error"]["code"]), (400, -32020))
                notice = {key: value for key, value in call.items() if key != "id"}
                r = await client.post("/mcp", headers=duplicate, json=notice)
                self.assertEqual((r.status_code, r.content), (400, b""))
                conflict = [*headers.items(), ("Content-Type", "application/json"),
                            ("Content-Type", "text/plain")]
                r = await client.post("/mcp", headers=conflict, json=call)
                self.assertEqual(r.status_code, 415)
                run.assert_not_called()

    async def test_http_disconnect_cancels_only_its_request(self):
        incoming, outgoing = asyncio.Queue(), asyncio.Queue()
        started, stopped = asyncio.Event(), asyncio.Event()

        async def hold(*_):
            started.set()
            try:
                await asyncio.Future()
            finally:
                stopped.set()

        scope = {"type": "http", "method": "POST", "path": "/mcp", "headers": [
            (b"host", b"localhost:8001"), (b"content-type", b"application/json"),
            (b"accept", b"application/json, text/event-stream")]}
        body = worker.encode({"jsonrpc": "2.0", "id": 0, "method": "tools/call",
                              "params": {"name": "rule90_spectrum"}})
        app = http_app(8001)

        async def post(queue):
            await queue.put({"type": "http.request", "body": body})
            await app(scope.copy(), queue.get, outgoing.put)

        other = asyncio.Queue()
        with patch("encabulator_mcp.service.execute", hold):
            async with asyncio.timeout(5), asyncio.TaskGroup() as jobs:
                first = jobs.create_task(post(incoming))
                await started.wait()
                started.clear()
                second = jobs.create_task(post(other))
                await started.wait()
                await incoming.put({"type": "http.disconnect"})
                await first
                self.assertTrue(stopped.is_set())
                self.assertFalse(second.done())
                stopped.clear()
                await other.put({"type": "http.disconnect"})
                await second
                self.assertTrue(stopped.is_set())

    async def test_duplicate_stdio_cancel_keeps_cleanup_and_other_results(self):
        frames, stdout = asyncio.Queue(), BytesIO()
        started, stopping, cleaned = asyncio.Event(), asyncio.Event(), asyncio.Event()
        eof = asyncio.Event()

        async def read(*_):
            frame = await frames.get()
            if frame is None:
                eof.set()
                return None
            return worker.encode(frame)

        async def execute(name, args):
            if args.get("times") == [1]:
                started.set()
                try:
                    await asyncio.Future()
                finally:
                    stopping.set()
                    await eof.wait()
                    cleaned.set()
            await eof.wait()  # A batch client's stdin closed while this call was live.
            return {"count": 4}

        stream = SimpleNamespace(stdin=SimpleNamespace(buffer=None), stdout=SimpleNamespace(buffer=stdout))
        cancel = {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 0}}
        with patch("encabulator_mcp.transports.sys", stream), patch("asyncio.to_thread", read), \
                patch("encabulator_mcp.service.execute", execute):
            async with asyncio.timeout(5), asyncio.TaskGroup() as jobs:
                jobs.create_task(stdio())
                await frames.put(message("tools/call", name="rule90_intersection", arguments={"times": [1]}))
                await started.wait()
                await frames.put(cancel)
                await stopping.wait()
                await frames.put(cancel)
                await frames.put({**message("tools/call", name="rule90_intersection"), "id": "next"})
                await frames.put(None)
        self.assertTrue(cleaned.is_set())
        result, = map(json.loads, stdout.getvalue().splitlines())
        self.assertEqual(result["id"], "next")
        self.assertEqual(result["result"]["structuredContent"]["count"], 4)

    async def test_worker_deadline_and_recovery(self):
        with patch.object(worker, "TIMEOUT", 0.001):
            with self.assertRaisesRegex(ValueError, "exceeded"):
                await worker.execute("rule90_intersection", {"times": [15, 23, 27]})
        self.assertEqual((await worker.execute("rule90_intersection", {"times": [15, 23, 27]}))["count"], 4)

    async def test_optional_queue_cancellation_order_overflow_and_drain(self):
        service = Service(queue=True)
        started = asyncio.Queue()
        release = [asyncio.Event() for _ in range(7)]

        async def hold(_, args):
            index = args["index"]
            await started.put(index)
            await release[index].wait()
            return {"index": index}

        def call(index):
            params = {"name": "rule90_spectrum", "arguments": {"index": index}}
            return asyncio.create_task(service.dispatch("tools/call", params))

        with patch("encabulator_mcp.service.execute", hold):
            first, second = call(0), call(1)
            self.assertEqual([await started.get(), await started.get()], [0, 1])
            third, fourth = call(2), call(3)
            refused = await call(4)
            self.assertEqual(refused["structuredContent"]["code"], "BUSY")
            self.assertEqual(service.waiting, 2)
            self.assertEqual(await service.dispatch("ping", {}), {})
            third.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await third
            self.assertEqual(service.waiting, 1)
            fifth = call(5)
            first.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await first
            self.assertEqual(await asyncio.wait_for(started.get(), 2), 3)
            release[1].set()
            self.assertEqual(await asyncio.wait_for(started.get(), 2), 5)
            release[3].set()
            release[5].set()
            for item in await asyncio.gather(second, fourth, fifth):
                self.assertFalse(item["isError"])
            self.assertEqual(service.waiting, 0)
            async with service.slots, service.slots:
                self.assertTrue(service.slots.locked())
            self.assertFalse(service.slots.locked())
        with self.assertRaises(ValueError):
            Service(queue=1)

    async def test_parallel_limit_and_cancellation(self):
        service = Service()
        started = asyncio.Event()
        async def hold(*_):
            started.set()
            await asyncio.sleep(30)
        with patch("encabulator_mcp.service.execute", hold):
            pending = [asyncio.create_task(service.dispatch("tools/call", {"name": "rule90_spectrum"}))
                       for _ in range(2)]
            await started.wait()
            self.assertTrue((await service.dispatch("tools/call", {"name": "rule90_spectrum"}))["isError"])
            for job in pending:
                job.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            self.assertFalse(service.slots.locked())
