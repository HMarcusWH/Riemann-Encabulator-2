"""Command-line entry point. Standard output is reserved for MCP on stdio."""
import argparse
import asyncio
import json
import os
from pathlib import Path

from . import __version__
from .backends import configure
from .registry import PROFILES, advertised, catalogue, example
from .service import runtime
from .transports import http_app, stdio


PROBES = json.loads(Path(__file__).with_name("probes.json").read_bytes())


OPT_IN_PROBES = {
    "composition_plan": {"format": "encabulator/composition-plan-v1", "status": "planned",
                         "alternatives.0.strategy": "joint", "alternatives.0.nodes": 3,
                         "alternatives.0.slots.2.parents": ["row_0", "row_1"]},
    "composition_solve": {"status": "checked", "objective_met": True, "verification.status": "verified",
                          "verification.rule": "same_coefficients_v1", "verification.conclusion.member": True,
                          "verification.scope": "finite_dictionary", "verification.assumptions": [],
                          "verification.formal": False, "delivery.status": "inline"},
}


def check_result(name, result):
    """Match stable mathematical fields, excluding timings and platform-specific output."""
    expectations = OPT_IN_PROBES if name in OPT_IN_PROBES else PROBES
    for field, expected in expectations[name].items():
        value = result
        try:
            for part in field.split("."):
                value = value[int(part)] if isinstance(value, list) else value[part]
        except (IndexError, KeyError, TypeError, ValueError):
            raise ValueError(f"Missing result field {field}") from None
        # JSON comparison also distinguishes true from 1 inside arrays and objects.
        if json.dumps(value, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError(f"Unexpected result for {field}")


async def check(full=False, *, available_profile=None):
    from .worker import PARALLEL_WORKERS, execute
    checks = ("exact_arithmetic", "rule90_intersection", "discover_recurrence", "verify_proof")
    if set(PROBES) != set(catalogue()) or not all(PROBES.values()):
        raise SystemExit("Tool inventory and self-test expectations differ")
    if available_profile == "solver-composition" and set(advertised(available_profile)) - (PROBES.keys() | OPT_IN_PROBES.keys()):
        raise SystemExit("Selected profile includes an unprobed tool")
    report = runtime() if available_profile is None else runtime(available_profile)
    if full and report["unavailable"]:
        raise SystemExit("Missing backends: " + ", ".join(sorted(set(report["unavailable"].values()))))
    # Exercise the same concurrency limit as the service. Keep the report
    # ordered even when one backend takes longer than its neighbors.
    passed = (report["available_tools"] if available_profile is not None
              else list(catalogue() if full else checks))
    slots = asyncio.Semaphore(PARALLEL_WORKERS)

    async def probe(name):
        async with slots:
            try:
                if name == "engine_status" and available_profile is not None:
                    result = await execute(name, example(name), profile=available_profile)
                    for key in ("profile", "ready", "available_tools", "unavailable"):
                        if result.get(key) != report[key]:
                            raise ValueError(f"Worker reports different {key}")
                    return
                result = await execute(name, example(name))
                if name == "engine_status" and result.get("unavailable"):
                    missing = ", ".join(sorted(set(result["unavailable"].values())))
                    raise ValueError(f"Missing backends in worker: {missing}")
                check_result(name, result)
            except (OSError, ValueError) as exc:
                raise ValueError(f"Failed self-test {name}: {exc}") from exc

    try:
        async with asyncio.TaskGroup() as group:
            for name in passed:
                group.create_task(probe(name))
    except* ValueError as errors:
        raise SystemExit("\n".join(map(str, errors.exceptions))) from None
    count = len(catalogue()) if available_profile is None else report["profile"]["advertised"]
    print(json.dumps({**report, "tools": count, "passed": passed}, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Riemann Encabulator 2 MCP server")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--transport", choices=("stdio", "http"), default="stdio",
                        help="stdio (default) or loopback Streamable HTTP at /mcp")
    parser.add_argument("--port", type=int, default=8765, help="HTTP port (default 8765)")
    parser.add_argument("--profile", choices=tuple(PROFILES), default="full",
                        help="advertise the stable full set (default) or an explicit profile")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="run a local self-test and exit")
    action.add_argument("--example", metavar="TOOL", help="execute a built-in tool example and exit")
    action.add_argument("--check-available", action="store_true",
                        help="run every available example in the selected profile, reporting any missing backends")
    action.add_argument("--check-full", action="store_true", help="require every backend and run every example")
    args = parser.parse_args()
    configure()
    if args.check or args.check_full:
        asyncio.run(check(args.check_full))
    elif args.check_available:
        asyncio.run(check(available_profile=args.profile))
    elif args.example:
        from .worker import execute
        if args.example not in advertised(args.profile):
            parser.error(f"choose a tool advertised by the {args.profile} profile")
        inputs = example(args.example)
        try:
            result = asyncio.run(execute(args.example, inputs, profile=args.profile))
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
        app = http_app(args.port, secret.encode("ascii") if secret else None, args.profile)
        uvicorn.run(app, host="127.0.0.1", port=args.port, proxy_headers=False,
                    log_level="warning", access_log=False, limit_concurrency=24, ws="none")
    else:
        asyncio.run(stdio(args.profile))


if __name__ == "__main__":
    main()
