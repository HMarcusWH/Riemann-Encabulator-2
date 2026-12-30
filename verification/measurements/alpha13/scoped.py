"""Measure the isolated scoped graph reader against a locally generated control."""
from argparse import ArgumentParser
import asyncio
from copy import deepcopy
from importlib.metadata import version
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns
from unittest.mock import patch

from encabulator_mcp import readings, registry, worker

TOOL = "check_analysis_graph"
VIEWS = ("concise", "full", "reference")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def cli(directory, view):
    return subprocess.run([sys.executable,"-IB","-m","encabulator_mcp.readings","--arguments","args.json",
                           "--result","result.json","--tool",TOOL,"--view",view],cwd=directory,
                          capture_output=True,timeout=120)


async def exercise(directory, previous):
    """Call the synchronous reader with a running event loop and measure both paths."""
    registry.modules()
    request = dict(registry.example(TOOL), scope=True)
    (directory/"args.json").write_bytes(readings.raw(request))
    result_file = directory/"result.json"
    subject = registry.TOOLS[TOOL](**request)
    foreign = await worker.execute(TOOL, request)
    need(subject["scope"]["environment_sha256"] != foreign["scope"]["environment_sha256"],
         "probe needs different search paths")
    need(subject["claim_sha256"] == foreign["claim_sha256"],"different claims")
    record = dict(package=version("riemann-encabulator-mcp"),platform=platform.system(),
                  python=platform.python_version(),claim_sha256=subject["claim_sha256"],
                  local_environment=subject["scope"]["environment_sha256"],
                  isolated_environment=foreign["scope"]["environment_sha256"],readers={},rejected=[])
    need(record["package"] == ("0.10.0" if previous else "0.11.0"),"wrong package")
    for mode, response in (("local",subject),("isolated",foreign)):
        result_file.write_bytes(readings.raw(response))
        for view in VIEWS:
            try:
                doc = readings.present(TOOL,request,response,view=view)
            except ValueError:
                doc = None
            if mode=="local":
                need(doc is not None, "local reader")
                continue
            command = cli(directory,view)
            if previous:
                need(doc is None and command.returncode!=0,"old regression absent")
                record["readers"][view] = "baseline rejected in both readers"
            else:
                need(command.returncode==0 and doc and doc["evidence"]=="independently_replayed" and
                     json.loads(command.stdout)==doc, "CLI and active event loop disagree")
                record["readers"][view] = "matched"
    if previous:
        return record
    rule = next(iter(foreign["scope"]["rules"]))
    for keys in (("scope","environment_sha256"),("scope","rules",rule,"checker_sha256"),
                 ("scope","evidence_sha256"),("claim_sha256",)):
        altered = deepcopy(foreign)
        target = altered
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = "0"*64
        result_file.write_bytes(readings.raw(altered))
        try:
            readings.present(TOOL,request,altered)
        except ValueError:
            pass
        else:
            raise ValueError("reader accepted a change")
        command = cli(directory,"concise")
        need(command.returncode!=0 and not command.stdout and b"Traceback" not in command.stderr,
             "CLI failed to refuse cleanly")
        record["rejected"].append(keys[-1])
    measures = {"local":[], "isolated":[]}
    original = worker.execute
    calls = []

    async def counted(tool, args, *rest, **kwargs):
        calls.append(tool)
        return await original(tool,args,*rest,**kwargs)

    with patch.object(worker,"execute",counted):
        for i in range(6):
            order = [("local",subject),("isolated",foreign)]
            for name,response in (order if i%2==0 else reversed(order)):
                before = len(calls)
                start = perf_counter_ns()
                doc = readings.present(TOOL,request,response)
                elapsed = perf_counter_ns()-start
                need(doc["references"]["result_sha256"] == readings.digest(response), "unbound response")
                need(calls[before:] == ([TOOL] if name=="isolated" else []), "wrong checker count")
                measures[name].append(elapsed)
    record.update(cold_pair_ns={k:v[0] for k,v in measures.items()},
                  samples_ns={k:v[1:] for k,v in measures.items()},
                  median_ns={k:median(v[1:]) for k,v in measures.items()})
    return record


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--alpha12",action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        result = asyncio.run(exercise(Path(folder),args.alpha12))
    with args.out.open("x", encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write("\n")
    print(result["package"],result["readers"],result.get("median_ns"))


if __name__=="__main__":
    main()
