"""Measure the tools/list body per profile, with typed or unconstrained output schemas (issue #52, U7).

    ./.mcp-local/venv/bin/python -IB companions/mcp/tests/listing_benchmark.py guide
    ./.mcp-local/venv/bin/python -IB companions/mcp/tests/listing_benchmark.py typed
    ./.mcp-local/venv/bin/python -IB companions/mcp/tests/listing_benchmark.py unconstrained

`guide` emits the Markdown inventory rows for the MCP guide.
`unconstrained` replaces every output schema with the earlier open object, for a
before-and-after comparison in the same tree. Bytes are the compact JSON body
{"tools": [...]}; build_ms is the first catalogue construction in this process.
"""
import json
import sys
import time


def main(mode):
    from encabulator_mcp import outputs
    if mode == "unconstrained":
        outputs.schema_for = lambda name: outputs.UNCONSTRAINED
    from encabulator_mcp.backends import configure
    from encabulator_mcp.registry import PROFILES, advertised, catalogue
    configure()
    if mode == "guide":
        from encabulator_mcp.service import runtime
        for profile in PROFILES:
            data = runtime(profile)["profile"]
            names = ", ".join(f"`{name}`" for name in data["prompts"])
            print(f'  | `{profile}` | {data["advertised"]} | {data["base"]} | {names} |')
        return
    start = time.perf_counter()
    specs = catalogue() | catalogue("solver-composition")
    out = {"mode": mode, "build_ms": round((time.perf_counter() - start) * 1000, 1)}
    for profile in PROFILES:
        names = advertised(profile)
        start = time.perf_counter()
        body = json.dumps({"tools": [specs[n] for n in names]}, separators=(",", ":")).encode()
        out[profile] = {"tools": len(names), "bytes": len(body),
                        "serialize_ms": round((time.perf_counter() - start) * 1000, 2)}
    print(json.dumps(out))


if __name__ == "__main__":
    if sys.argv[1:] not in (["guide"], ["typed"], ["unconstrained"]):
        raise SystemExit(__doc__)
    main(sys.argv[1])
