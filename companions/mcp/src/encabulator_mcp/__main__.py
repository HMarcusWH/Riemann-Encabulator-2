"""Command-line entry point. Standard output is reserved for MCP on stdio."""
import argparse
import asyncio
import json
import os

from . import __version__
from .backends import configure
from .registry import catalogue, example
from .service import runtime
from .transports import http_app, stdio


async def check(full=False):
    from .worker import execute
    checks = {
        "exact_arithmetic": ("value", "5/6"),
        "rule90_intersection": ("count", 4),
        "discover_recurrence": ("coefficients", ["1", "1"]),
        "verify_proof": ("status", "established"),
    }
    report = runtime()
    if full and report["unavailable"]:
        raise SystemExit("Missing backends: " + ", ".join(sorted(set(report["unavailable"].values()))))
    passed = []
    for name in (catalogue() if full else checks):
        try:
            result = await execute(name, example(name))
        except ValueError as exc:
            raise SystemExit(f"Failed self-test {name}: {exc}") from exc
        if name in checks and result.get(checks[name][0]) != checks[name][1]:
            raise SystemExit(f"Failed self-test: {name}")
        passed.append(name)
    print(json.dumps({**report, "tools": len(catalogue()), "passed": passed}, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Riemann Encabulator 2 MCP server")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--transport", choices=("stdio", "http"), default="stdio",
                        help="stdio (default) or loopback Streamable HTTP at /mcp")
    parser.add_argument("--port", type=int, default=8765, help="HTTP port (default 8765)")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="run a local self-test and exit")
    action.add_argument("--example", metavar="TOOL", help="execute a built-in tool example and exit")
    action.add_argument("--check-full", action="store_true", help="require every backend and run every example")
    args = parser.parse_args()
    configure()
    if args.check or args.check_full:
        asyncio.run(check(args.check_full))
    elif args.example:
        from .worker import execute
        if args.example not in catalogue():
            parser.error("choose a tool from --check")
        inputs = example(args.example)
        try:
            result = asyncio.run(execute(args.example, inputs))
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps({"name": args.example, "arguments": inputs, "result": result}, indent=2))
    elif args.transport == "http":
        import uvicorn
        if not 1 <= args.port <= 65535:
            parser.error("port must be 1 through 65535")
        secret = os.environ.get("ENCABULATOR_MCP_TOKEN")
        if secret is not None and (len(secret) < 32 or not secret.isascii() or
                                   not secret.isprintable() or " " in secret):
            parser.error("ENCABULATOR_MCP_TOKEN must have at least 32 visible non-space ASCII characters")
        app = http_app(args.port, secret.encode("ascii") if secret else None)
        uvicorn.run(app, host="127.0.0.1", port=args.port, proxy_headers=False,
                    log_level="warning", access_log=False, limit_concurrency=24, ws="none")
    else:
        asyncio.run(stdio())


if __name__ == "__main__":
    main()
