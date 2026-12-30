"""Fresh kernel replay of every admitted orbit index and adjacent refusals."""
import argparse
import asyncio
import json
from pathlib import Path
from time import perf_counter

from encabulator_mcp.backends import configure
from encabulator_mcp.service import Service


async def run():
    configure()
    service = Service("formal")
    outcomes = []
    for group, index in [("local", 1), ("orbit", 24), ("orbit", -1), ("orbit", True),
                         *(("orbit", n) for n in range(24))]:
        arguments = dict(group=group, index=index)
        start = perf_counter()
        reply = await service.dispatch("tools/call", dict(name="lean_replay", arguments=arguments))
        duration = perf_counter()-start
        result = reply["structuredContent"]
        if group == "orbit" and type(index) is int and 0 <= index < 24:
            if (reply["isError"] or result.get("status") != "verified" or result.get("index") != index
                    or result.get("group") != group or result.get("kernel_checked") is not True
                    or result.get("trust") != 0 or len(result.get("axioms", {})) != 1):
                raise AssertionError((arguments, result))
        elif (not reply["isError"] or result.get("code") != "INVALID_INPUT" or
              {"axioms", "source_sha256", "kernel_checked", "certificate"} & result.keys()):
            raise AssertionError((arguments, result))
        outcomes.append(dict(arguments=arguments, result=result, seconds=duration))
        print(group, index, result.get("code", result.get("status")), flush=True)
    if len({json.dumps(x["result"]["source_sha256"]) for x in outcomes[4:]}) != 24:
        raise AssertionError("an orbit was compiled twice")
    return outcomes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    path = parser.parse_args().out
    path.write_text(json.dumps(asyncio.run(run()), indent=2)+"\n", encoding="utf-8", newline="\n")
