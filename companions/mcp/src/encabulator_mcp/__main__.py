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
    "linked_review": {"format":"encabulator/linked-review-v2", "journey":"J06","status":"stopped",
                      "records.0.id":"reduction","pending":["couples","target","premises","root"]},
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


async def check(full=False, *, profile="full", available_profile=None):
    from .worker import PARALLEL_WORKERS, execute
    if available_profile is not None:
        profile = available_profile
    if profile == "full":
        checks = ("exact_arithmetic", "rule90_intersection", "discover_recurrence", "verify_proof")
    else:
        sample = {"solver": "case_propose", "solver-composition": "case_propose",
                  "linear": "linear_conflict", "analysis": "prove_analysis",
                  "formal": "verify_proof", "laws": "discover_recurrence"}[profile]
        checks = ("engine_status", "case_adapters", "case_replay", sample)
    names = list(catalogue(profile))
    if set(PROBES) != set(catalogue()) or not all(PROBES.values()):
        raise SystemExit("Tool inventory and self-test expectations differ")
    if set(names) - (PROBES.keys() | OPT_IN_PROBES.keys()):
        raise SystemExit("Selected profile includes an unprobed tool")
    report = runtime(profile)
    if (os.environ.get("ENCABULATOR_NATIVE") and not report["backends"]["native"]
            and any(key in {"native", "native solver"} for key in report["unavailable"].values())):
        raise SystemExit("Check ENCABULATOR_NATIVE. Install the matching 0.5.0 native worker and solver catalogue.")
    if full and report["unavailable"]:
        raise SystemExit("Missing backends: " + ", ".join(sorted(set(report["unavailable"].values()))))
    # Exercise the same concurrency limit as the service. Keep the report
    # ordered even when one backend takes longer than its neighbors.
    passed = report["available_tools"] if available_profile is not None else names if full else list(checks)
    slots = asyncio.Semaphore(PARALLEL_WORKERS)

    async def probe(name):
        async with slots:
            try:
                if name in {"case_adapters", "engine_status"}:
                    result = await execute(name, example(name), profile=profile)
                else:
                    result = await execute(name, example(name))
                if name == "engine_status":
                    for key in ("profile", "ready", "available_tools", "unavailable"):
                        if result.get(key) != report[key]:
                            raise ValueError(f"Worker reports different {key}")
                    if not full:
                        return
                if name == "case_adapters" and result.get("profile") != profile:
                    raise ValueError("Worker reports different adapter profile")
                check_result(name, result)
            except (OSError, ValueError) as exc:
                raise ValueError(f"Failed self-test {name}: {exc}") from exc

    try:
        async with asyncio.TaskGroup() as group:
            for name in passed:
                group.create_task(probe(name))
    except* ValueError as errors:
        raise SystemExit("\n".join(map(str, errors.exceptions))) from None
    # The four portable examples may pass with a different executable
    # configured as the bridge. Probe only an advertised, available call.
    if (not full and available_profile is None and "linear_exactness" in names
            and "linear_exactness" in report["available_tools"]):
        try:
            await probe("linear_exactness")
        except ValueError as exc:
            raise SystemExit(f"Check ENCABULATOR_NATIVE. {exc}") from None
        report["backend_probes"] = ["linear_exactness"]
    if "shtuka" in passed and full:
        from .shtuka import describe, producer_available
        if not producer_available():
            raise SystemExit("Install a matching shtuka producer for a full check")
        request = describe("compressed_tower")["operations"]["compressed_tower"]["example"]
        answer = await execute("shtuka", request, profile=profile)
        review = dict(request, action="check", evidence=answer["evidence"])
        if await execute("shtuka", review, profile=profile) != answer:
            raise SystemExit("Failed independent compressed tower review")
    # Tool-level readiness describes construction. Also exercise a real
    # producer-free check when it is the only supported composition action.
    if "composition_solve" in names and (full or available_profile is not None):
        from .service import capabilities
        from .solver_composition import REGISTRY, _digest
        from .workflows import review
        actions, missing = [], {}
        jobs = []
        for kind in sorted(json.loads(REGISTRY.read_bytes())["contracts"]):
            cap = capabilities(profile, ["composition_solve"], subject=kind, action="check")
            if not cap["tools"]["composition_solve"]["actions"]["check"]:
                missing[kind] = ("formal child requires pinned Lean" if kind in ("lag_tail","integral_moment_lift")
                                 else "checker unavailable")
                continue
            fixture = review(kind)
            q = fixture["arguments"]["request"]
            if q["objects"][q["subject"]]["kind"] != kind:
                raise SystemExit("Misdirected independent review " + kind)
            jobs.append((kind, fixture))

        async def verify_example(kind, fixture):
            async with slots:
                result = await execute("composition_solve", fixture["arguments"], profile=profile)
                if _digest(result) != fixture["expected_sha256"]:
                    raise ValueError("Failed independent review " + kind)
                actions.append("composition_solve.check." + kind)

        try:
            async with asyncio.TaskGroup() as group:
                for kind, fixture in jobs:
                    group.create_task(verify_example(kind, fixture))
        except* ValueError as errors:
            raise SystemExit("\n".join(map(str, errors.exceptions))) from None
        report.update(reviewed_actions=sorted(actions), unavailable_reviews=missing)
        required_missing = set(missing) - {"lag_tail", "integral_moment_lift"}
        if full and required_missing:
            raise SystemExit("Missing composition reviews: " + ", ".join(sorted(required_missing)))
    count = len(names) if available_profile is None else report["profile"]["advertised"]
    print(json.dumps({**report, "tools": count, "passed": passed}, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Riemann Encabulator 2 MCP server")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--transport", choices=("stdio", "http"), default="stdio",
                        help="stdio (default) or loopback Streamable HTTP at /mcp")
    parser.add_argument("--queue", action="store_true",
                        help="allow two waiting calls behind the two running workers before returning BUSY")
    parser.add_argument("--port", type=int, default=8765, help="HTTP port (default 8765)")
    parser.add_argument("--profile", choices=tuple(PROFILES), default="full",
                        help="advertise the stable full set (default) or an explicit profile")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="run four portable examples and probe the native linear bridge when available")
    action.add_argument("--example", metavar="TOOL", help="execute a built-in tool example and exit")
    action.add_argument("--check-available", action="store_true",
                        help="run every available example in the selected profile, reporting any missing backends")
    action.add_argument("--check-full", action="store_true",
                        help="require all backends for the selected profile and run every advertised example")
    args = parser.parse_args()
    configure()
    if args.check or args.check_full:
        asyncio.run(check(args.check_full, profile=args.profile))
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
        app = http_app(args.port, secret.encode("ascii") if secret else None, args.profile, queue=args.queue)
        uvicorn.run(app, host="127.0.0.1", port=args.port, proxy_headers=False,
                    log_level="warning", access_log=False, limit_concurrency=24, ws="none")
    else:
        asyncio.run(stdio(args.profile, queue=args.queue))


if __name__ == "__main__":
    main()
