"""Line-delimited stdio and loopback-only, stateless Streamable HTTP."""
import asyncio
import hmac
import re
import sys

from .protocol import Protocol, failure, parse
from .service import RPCError, Service
from .limits import MESSAGE_LIMIT, encode


def read_line(stream):
    # Discard excess bytes through the delimiter, never interpret a suffix as a new call.
    line = stream.readline(MESSAGE_LIMIT + 2)
    if not line:
        return None
    if line.endswith(b"\n"):
        return line[:-1].removesuffix(b"\r")
    if len(line) > MESSAGE_LIMIT:
        chunk = line
        while chunk and not chunk.endswith(b"\n"):
            chunk = stream.readline(65536)
    return line


async def stdio(profile="full", *, queue=False):
    protocol = Protocol(Service(profile, queue=queue))
    pending = {}

    def send(message):
        sys.stdout.buffer.write(encode(message) + b"\n")
        sys.stdout.buffer.flush()

    async def respond(msg):
        response, _ = await protocol.handle(msg)
        if response is not None:
            send(response)

    def done(task, key):
        if pending.get(key) is task:
            del pending[key]

    try:
        while True:
            raw = await asyncio.to_thread(read_line, sys.stdin.buffer)
            if raw is None:
                break
            if len(raw) <= MESSAGE_LIMIT and not raw.strip():
                continue
            try:
                msg = parse(raw)
            except RPCError as exc:
                send(failure(exc))
                continue
            if "id" not in msg:
                if msg["method"] == "notifications/cancelled":
                    params = msg.get("params")
                    key = params.get("requestId") if isinstance(params, dict) else None
                    # A second cancellation must not interrupt worker cleanup.
                    if type(key) in (str, int) and key in pending and not pending[key].cancelling():
                        pending[key].cancel()
                continue
            key = msg["id"]
            if key in pending and not pending[key].done():
                send(failure(RPCError(-32600, "Duplicate in-flight ID"), key))
            elif msg["method"] in ("tools/call", "resources/read"):
                if len(pending) >= 8:
                    send(failure(RPCError(-32603, "Too many pending calls"), key))
                    continue
                task = pending[key] = asyncio.create_task(respond(msg))
                task.add_done_callback(lambda t, k=key: done(t, k))
            else:
                await respond(msg)
        # A batch client can close stdin after its last request and still
        # read results. Only explicit cancellation abandons a stdio request.
        if pending:
            await asyncio.gather(*pending.values(), return_exceptions=True)
    finally:
        for task in pending.values():
            task.cancel()


def accepts_mcp(headers):
    """Both MCP response types must be acceptable across all Accept fields."""
    from urllib.request import parse_http_list

    required = {"application/json", "text/event-stream"}
    for field in headers.getlist("accept"):
        for item in parse_http_list(field):
            media, *params = item.lower().split(";")
            for param in params:
                key, _, value = param.partition("=")
                if key.strip() == "q":
                    weight = value.strip()
                    if (not re.fullmatch(r"0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?", weight)
                            or float(weight) == 0):
                        break
            else:
                required.discard(media.strip())
    return not required


def http_app(port, token=None, profile="full", *, queue=False):
    """Bind the host/port allowlist to the configured endpoint, never to forwarded headers."""
    from starlette.applications import Starlette
    from starlette.requests import ClientDisconnect
    from starlette.responses import JSONResponse, Response
    from starlette.routing import Route

    service = Service(profile, queue=queue)
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    if port == 80:
        hosts.update({"127.0.0.1", "localhost"})
    origins = {"http://" + host for host in hosts}

    async def endpoint(request):
        headers = request.headers
        if (len(headers.getlist("host")) != 1 or headers["host"].lower() not in hosts
                or len(headers.getlist("origin")) > 1
                or ("origin" in headers and headers["origin"] not in origins)):
            return Response(status_code=403)
        if token is not None and (len(headers.getlist("authorization")) != 1
                                  or not hmac.compare_digest(headers["authorization"].encode(),
                                                             b"Bearer " + token)):
            return Response(status_code=401, headers={"WWW-Authenticate": "Bearer"})
        if request.method != "POST":
            return Response(status_code=405, headers={"Allow": "POST"})
        if (len(headers.getlist("content-type")) != 1
                or headers["content-type"].split(";")[0].strip().lower() != "application/json"):
            return Response(status_code=415)
        if not accepts_mcp(headers):
            return Response(status_code=406)
        raw = bytearray()
        try:
            async with asyncio.timeout(10):
                async for chunk in request.stream():
                    if len(raw) + len(chunk) > MESSAGE_LIMIT:
                        return Response(status_code=413)
                    raw.extend(chunk)
            msg = parse(bytes(raw))
            for key in ("mcp-protocol-version", "mcp-name", "mcp-method"):
                if len(headers.getlist(key)) > 1:
                    if "id" not in msg:
                        return Response(status_code=400)
                    err = RPCError(-32020, "Duplicate MCP header")
                    return JSONResponse(failure(err, msg["id"]), status_code=400)
        except ClientDisconnect:
            return Response(status_code=400)
        except TimeoutError:
            return Response(status_code=408)
        except RPCError as exc:
            return JSONResponse(failure(exc), status_code=exc.status)

        async def watch_disconnect():
            while (await request.receive())["type"] != "http.disconnect":
                pass

        # No session cookie or cross-request state. A closed POST cancels its own worker.
        work = asyncio.create_task(Protocol(service).handle(msg, headers))
        disconnect = asyncio.create_task(watch_disconnect())
        try:
            await asyncio.wait({work, disconnect}, return_when=asyncio.FIRST_COMPLETED)
            if not work.done():
                return Response(status_code=204)
            body, status = work.result()
            if body is None:
                return Response(status_code=status)
            return JSONResponse(body, status_code=status, headers={"Cache-Control": "no-store"})
        finally:
            work.cancel()
            disconnect.cancel()
            await asyncio.gather(work, disconnect, return_exceptions=True)

    app = Starlette(routes=[Route("/mcp", endpoint, methods=["POST", "GET", "DELETE", "OPTIONS"])])
    app.router.redirect_slashes = False
    return app
