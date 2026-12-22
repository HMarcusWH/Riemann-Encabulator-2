"""Discover and verify two laws over stdio using a trusted full installation."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib


def check(ok, label):
    if not ok:
        raise SystemExit("Check failed: " + label)
    print("PASS  " + label)


def rpc(entry, calls):
    lines = []
    for index, (method, params) in enumerate(calls):
        params = dict(params, _meta={"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                                     "io.modelcontextprotocol/clientCapabilities": {}})
        lines.append(json.dumps(dict(jsonrpc="2.0", id=index, method=method, params=params)))
    # Batch the writes as newline-delimited frames, preserving one response per ID.
    with tempfile.TemporaryDirectory() as work:
        # Only the private installation should supply backend locations.
        env = {k: v for k, v in os.environ.items() if not k.startswith("ENCABULATOR_")}
        result = subprocess.run([entry["command"], *entry["args"]], cwd=work, timeout=210, env=env,
                                input=("\n".join(lines)+"\n").encode(), stdout=subprocess.PIPE,
                                check=True)
    replies = [json.loads(line) for line in result.stdout.splitlines()]
    for reply in replies:
        if "error" in reply:
            raise SystemExit(f"MCP failure: {reply['error']}")
    answers = {item["id"]: item["result"] for item in replies}
    if set(answers) != set(range(len(calls))) or len(replies) != len(calls):
        raise SystemExit("Unexpected response IDs")
    return [answers[i] for i in range(len(calls))]


def tools(entry, pairs):
    results = rpc(entry, [("tools/call", {"name": name, "arguments": args}) for name, args in pairs])
    for result in results:
        if result.get("isError") or result["structuredContent"] != json.loads(result["content"][0]["text"]):
            raise SystemExit(f"Unexpected tool response: {result.get('content')}")
    return [result["structuredContent"] for result in results]


def config(folder):
    report = json.loads((folder / "self-test.json").read_bytes())
    tools = len(json.loads((Path(__file__).resolve().parents[1] / "src/encabulator_mcp/probes.json").read_bytes()))
    check(report["ready"] and len(set(report["passed"])) == report["tools"] == tools,
          f"{tools} self-tests in the full installation")
    binary = "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
    command = folder / "venv" / binary
    entry = json.loads((folder / "mcp.json").read_bytes())["mcpServers"]["encabulator"]
    configured = Path(entry["command"])
    check(configured.is_absolute() and configured.name == command.name
          and configured.parent.samefile(command.parent)
          and entry["args"] == ["-IB", "-m", "encabulator_mcp"], "Local server command")
    codex = tomllib.loads((folder / "codex.toml").read_text(encoding="utf-8"))
    copilot = json.loads((folder / "copilot.json").read_bytes())["mcpServers"]["encabulator"]
    vscode = json.loads((folder / "vscode.json").read_bytes())["servers"]["encabulator"]
    server = codex["mcp_servers"]["encabulator"]
    check(server.pop("tool_timeout_sec", None) == 480, "Full Codex timeout")
    check(server == entry and
          vscode == copilot == {"type": "stdio", **entry}, "Four equivalent configurations")
    return entry


def challenge(entry):
    def call(name, **args):
        return tools(entry, [(name, args)])[0]

    if not call("engine_status")["ready"]:
        raise SystemExit("This experiment requires the full installation.")
    # Follow the capacity advice from the installed binary and Python pair.
    big = str(10**20)
    form = [[1, big], [big, 1]]
    error, = rpc(entry, [("tools/call", {"name": "core_inertia", "arguments": {"matrix": form}})])
    data = error["structuredContent"]
    check(error["isError"] and data["code"] == "ARITHMETIC_CAPACITY_EXCEEDED"
          and data["mathematical_status"] == "undetermined", "Typed native overflow")
    route, = data["alternatives"]
    check(route["tool"] == "exact_matrix" and route["operation"] == "determinant"
          and route["can_establish"] == "inertia_counts" and not route["preserves_native_certificate"]
          and route["orders"] == [1, 2], "Counts-only leading-minor route")
    minors = tools(entry, [(route["tool"], {"operation": route["operation"],
                                          "matrix": [row[:k] for row in form[:k]]})
                           for k in route["orders"]])
    check(minors == [{"value": "1"}, {"value": str(1 - 10**40)}],
          "Exact leading minors give one sign change")
    matrix = [[2, 1, 0, 0], [0, 2, 1, 0], [1, 0, -1, 0], [3, -2, 4, 7]]
    state = [1, 3, -2, 4]
    report = {"matrix": matrix, "initial": state, "observations": []}
    characteristic = call("core_characteristic", form=matrix, points=[-2, -1, 0, 1, 2])
    report["characteristic"] = characteristic
    check(characteristic["verified"] and characteristic["coefficients"] ==
          ["-21", "3", "21", "-10", "1"], "Fourth-degree characteristic polynomial")
    for flag in (0, 1):
        output = [1, -1, 2, flag]
        model = dict(matrix=[list(map(str, row)) for row in matrix], output=list(map(str, output)))
        law = call("discover_recurrence", **model)
        coeff = law["coefficients"]
        check(law["status"] == "verified" and law["minimal"] and len(coeff) == 3 + flag,
              f"Observation {output} has shortest order {len(coeff)}")
        print("      Oldest-first coefficients", coeff)
        native = call("native_observable", **model, initial=list(map(str, state)),
                      count=16, include_basis=True)
        check(native["taps"] == [str(-int(x)) for x in coeff] + ["1"],
              "Independent native law agrees")
        series, x = [], state
        for _ in range(16):
            series.append(str(sum(a * b for a, b in zip(output, x))))
            x = [sum(a * b for a, b in zip(row, x)) for row in matrix]
        check(native["terms"] == series, "16 terms agree with direct matrix iteration")
        proof = call("lean_recurrence", **model, coefficients=coeff)
        check(proof.get("kernel_checked") and proof["status"] == "verified",
              "Lean verified validity for every integer starting state")
        report["observations"].append(dict(output=output, discovery=law, native=native, proof=proof))
    old = report["observations"][0]["discovery"]["coefficients"]
    for checker in ("check_recurrence", "lean_recurrence"):
        rejected = call(checker, **model, coefficients=old)
        check(rejected["status"] == "rejected" and not rejected.get("kernel_checked"),
              f"{checker} rejected the shorter law after the observation changed")
        report[checker] = rejected
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=Path(".mcp-local"))
    parser.add_argument("--save", type=Path, help="new file for the generated proofs and rejections")
    args = parser.parse_args()
    evidence = challenge(config(args.dest.expanduser().absolute()))
    if args.save:
        with args.save.open("x", encoding="utf-8") as file:
            json.dump(evidence, file, indent=2)
            file.write("\n")
