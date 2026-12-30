"""Loopback HTTP and stdio client for the installed release audit.

No client-side argument validation. Invalid controls reach the service. Run the
driver with the wheel interpreter in isolated mode, including on Windows.
"""
from contextlib import contextmanager
import hashlib
import http.client
import json
import os
from pathlib import Path
import queue
import socket
import subprocess
import sys
import tempfile
import threading
import time

from jsonschema import Draft202012Validator

import encabulator_mcp

LEGACY = "2025-11-25"
MODERN = "2026-07-28"
META = {"io.modelcontextprotocol/protocolVersion": MODERN, "io.modelcontextprotocol/clientCapabilities": {}}
ROOT = Path(__file__).resolve().parents[3]
PACKAGE = Path(encabulator_mcp.__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise AssertionError(str(message)[:480])


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def installed():
    require(sys.flags.isolated and PACKAGE.is_relative_to(Path(sys.prefix).resolve()), "Run with the installed wheel and -IB")
    require(not PACKAGE.is_relative_to(ROOT / "companions/mcp/src"), "Unexpected checkout import")
    return PACKAGE


def pipe_reader(pipe, mailbox):
    while True:
        line = pipe.readline()
        mailbox.put(line)
        if not line:
            break


class Client:
    def __init__(self, process, port, profile, protocol):
        self.process, self.port, self.profile = process, port, profile
        self.protocol, self.seq, self.events = protocol, 0, []
        self.mailbox = queue.Queue()
        self.validators = {}
        if port is None:
            self.reader = threading.Thread(target=pipe_reader, args=(process.stdout, self.mailbox), daemon=True)
            self.reader.start()
        else:
            for _ in range(500):
                with socket.socket() as test:
                    if test.connect_ex(("127.0.0.1", port)) == 0:
                        break
                require(process.poll() is None, "HTTP startup failure")
                time.sleep(.04)
            else:
                raise TimeoutError("HTTP startup")

    def exchange(self, method, params, *, notify=False, error=None):
        self.seq += 1
        modern = self.protocol == MODERN
        request = dict(jsonrpc="2.0", method=method, params=dict(params))
        if modern:
            request["params"]["_meta"] = META
        if not notify:
            request["id"] = self.seq
        raw = encode(request)
        require(len(raw) <= 262144, (method, len(raw)))
        start = time.perf_counter()
        if self.port is None:
            self.process.stdin.write(raw + b"\n")
            self.process.stdin.flush()
            if notify:
                return
            try:
                reply = self.mailbox.get(timeout=240)
            except queue.Empty:
                raise TimeoutError(method) from None
            require(reply, f"stdio server exited, code {self.process.poll()}")
            status = None
        else:
            headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
            if modern:
                headers.update({"Mcp-Protocol-Version": MODERN, "Mcp-Method": method})
                if method in ("tools/call", "prompts/get"):
                    headers["Mcp-Name"] = params["name"]
                elif method == "resources/read":
                    headers["Mcp-Name"] = params["uri"]
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=240)
            try:
                conn.request("POST", "/mcp", raw, headers=headers)
                response = conn.getresponse()
                reply, status = response.read(), response.status
            finally:
                conn.close()
            if notify:
                require(status == 202, (status, reply[:240]))
                return
            require(error is not None or status == 200, (status, reply[:240]))
        data = json.loads(reply)
        require(data.get("jsonrpc") == "2.0" and data.get("id") == self.seq, ("unbound response", reply[:240]))
        event = dict(id=self.seq, method=method, request_bytes=len(raw), response_bytes=len(reply),
                     request_sha256=digest(params), elapsed_ms=round((time.perf_counter()-start)*1000, 3),
                     http=status, rpc=data.get("error", {}).get("code"))
        self.events.append(event)
        if error is not None:
            require(event["rpc"] == error and "result" not in data, ("RPC error expected", error, reply[:240]))
            return data["error"]
        require(event["rpc"] is None and "result" in data, ("RPC success expected", reply[:260]))
        result = data["result"]
        if modern:
            require(result.get("resultType") == "complete", ("resultType", method))
        return result

    def initialize(self):
        if self.protocol == MODERN:
            versions = self.exchange("server/discover", {})["supportedVersions"]
            require(self.protocol in versions, versions)
        else:
            info = self.exchange("initialize", dict(protocolVersion=self.protocol, capabilities={},
                                                   clientInfo=dict(name="release-review", version="1")))
            require(info["protocolVersion"] == self.protocol, info)
            self.exchange("notifications/initialized", {}, notify=True)
        listing = self.exchange("tools/list", {})
        self.tools = {spec["name"]: spec for spec in listing["tools"]}
        require(len(self.tools) == len(listing["tools"]), "duplicate tools")
        self.validators = {k: Draft202012Validator(v["outputSchema"]) for k, v in self.tools.items()}

    def resource(self, uri):
        item, = self.exchange("resources/read", dict(uri=uri))["contents"]
        require(item["uri"] == uri and item["mimeType"] == "application/json", item.keys())
        return json.loads(item["text"])

    def call(self, name, arguments, *, failure=None):
        result = self.exchange("tools/call", dict(name=name, arguments=arguments))
        event = self.events[-1]
        value, content = result["structuredContent"], result["content"]
        event.update(tool=name, isError=result["isError"], result_sha256=digest(value))
        if result["isError"]:
            event.update(code=value.get("code"), mathematical_status=value.get("mathematical_status"))
        else:
            for key in ("status", "checked", "verified", "kernel_checked", "objective_met"):
                if key in value and isinstance(value[key], (str, bool)):
                    event[key] = value[key]
            if isinstance(value.get("delivery"), dict):
                event["delivery"] = value["delivery"].get("status")
            if "objectives" in value:
                event["complete"] = value["objectives"].get("complete")
        error = next(self.validators[name].iter_errors(value), None)
        if error:
            details = [(e.json_path, e.message[:160]) for e in error.context[:3]]
            raise AssertionError(f"{name} output contract {details or error.message[:200]}")
        require(len(content) == 1 and content[0]["type"] == "text", name)
        if failure is not None:
            expected = (failure,) if isinstance(failure, str) else failure
            require(result["isError"] is True and value.get("code") in expected, (name, failure, str(value)[:350]))
            require(value["message"] in content[0]["text"] and value["tool"] == name, "failure binding")
        else:
            require(result["isError"] is False, (name, value.get("code"), value.get("message")))
            require(encode(json.loads(content[0]["text"])) == encode(value), (name, "text/structured disagreement"))
        return value


@contextmanager
def working_directory():
    directory = tempfile.TemporaryDirectory()
    try:
        yield directory.name
    finally:
        # Windows can hold a worker's current directory briefly after the
        # HTTP parent has exited. Never turn persistent cleanup failure into a pass.
        for retry in range(31):
            try:
                directory.cleanup()
                break
            except PermissionError:
                if os.name != "nt" or retry == 30:
                    raise
                time.sleep(0.1)


@contextmanager
def server(profile, wire, protocol, *, reviewer=False):
    installed()
    require(wire in ("stdio", "http"), wire)
    port = None
    cmd = [sys.executable, "-IB", "-m", "encabulator_mcp", "--profile", profile]
    if wire == "http":
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        cmd.extend(["--transport", "http", "--port", str(port)])
    env = os.environ.copy()
    if reviewer:
        for key in ("NATIVE", "LINEAR", "SOLVER", "SPARSE", "REFERENCE", "ACCUMULATE"):
            env.pop("ENCABULATOR_" + key, None)
        # Also remove the native installation directory from PATH.
        folders = {Path(os.environ["ENCABULATOR_" + key]).resolve().parent
                   for key in ("NATIVE", "SOLVER") if os.environ.get("ENCABULATOR_" + key)}
        env["PATH"] = os.pathsep.join(d for d in env["PATH"].split(os.pathsep)
                                      if d and Path(d).resolve() not in folders)
    with working_directory() as work, tempfile.TemporaryFile() as logs:
        proc = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.PIPE, stderr=logs,
                                stdout=subprocess.DEVNULL if port else subprocess.PIPE)
        try:
            client = Client(proc, port, profile, protocol)
            client.initialize()
            yield client
        finally:
            proc.stdin.close()
            if proc.poll() is None and port:
                proc.terminate()
            try:
                proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            if proc.stdout is not None:
                proc.stdout.close()
            if proc.returncode and not port:
                logs.seek(0)
                print("Server diagnostics", logs.read()[-700:], file=sys.stderr)
