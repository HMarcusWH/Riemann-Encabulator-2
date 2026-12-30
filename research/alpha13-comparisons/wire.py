"""MCP stdio round trips with a separate review process for the competing stack."""
import argparse
import asyncio
from contextlib import asynccontextmanager
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.shared.exceptions import McpError
from panel import canonical, panel, expect, challenge_rows

BASE = "312cd70ce7b1c7e50c802fd6eb198ad41b45606b"
HERE = Path(__file__).resolve().parent


def require(cond, why):
    if not cond:
        raise ValueError(why)


@asynccontextmanager
async def connect(args,env):
    params = StdioServerParameters(command=sys.executable,args=["-B",*args],env=env)
    async with stdio_client(params) as (read,write), ClientSession(read,write) as session:
        hello = await session.initialize()
        tools = await session.list_tools()
        require(not tools.nextCursor, "unexpected pagination")
        yield session, hello, [t.name for t in tools.tools]


async def call(session,name,args):
    start = time.perf_counter_ns()
    res = await session.call_tool(name,args)
    elapsed = time.perf_counter_ns()-start
    require(not res.isError and type(res.structuredContent) is dict, str(res.content)[:180])
    return res.structuredContent, elapsed


async def peer_run():
    env = {k:os.environ[k] for k in ("PYTHONPATH","Z3_LIBRARY") if k in os.environ}
    args = [str(HERE/"peer_server.py")]
    cases = {}
    async with connect(args,env) as (server,hello,tools):
        require(set(tools)=={"peer_solve","peer_check"}, "construct profile")
        for key,peer,q in panel():
            query = dict(workflow=key[:3],question=q)
            out,ns = await call(server,"peer_solve",query)
            cases[key] = dict(proof=out["proof"],solve_ns=ns)
    async with connect(args+["--review-only"],env) as (server,hello,tools):
        require(tools==["peer_check"],"review profile")
        for key,peer,q in panel():
            r = cases[key]
            proof = r.pop("proof")
            query = dict(workflow=key[:3],question=q,proof=proof)
            response,ns = await call(server,"peer_check",query)
            require(response["accepted"] is True, key)
            expect(key,q,response["review"])
            require(canonical(response["review"])==canonical(peer.review(q,proof)),key)
            r.update(check_ns=ns,review=response["review"],
                     proof_sha256=hashlib.sha256(canonical(proof)).hexdigest())
            if key in challenge_rows():
                controls = []
                for i,other,wrong in peer.controls(q,proof):
                    changed = dict(query,question=other,proof=wrong)
                    check,_ = await call(server,"peer_check",changed)
                    require(check==dict(accepted=False,cause="rejected_evidence"),i)
                    controls.append(i)
                r["rejected"] = controls
    return dict(protocol=hello.protocolVersion,sdk=version("mcp"),sessions=2,cases=cases)


async def baseline(root,native):
    sha = subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()
    require(sha==BASE,"use a separate clean Alpha 12 checkout")
    changed = subprocess.check_output(["git","-C",root,"status","--porcelain","--",
                                      "companions/mcp/src","companions/solver/examples"])
    require(not changed, "use clean baseline sources")
    env = dict(PYTHONPATH=str(root/"companions/mcp/src"),ENCABULATOR_SOURCE=str(root),
               ENCABULATOR_NATIVE=str(native))
    rows = {}
    routes = {}
    async with connect(["-m","encabulator_mcp","--profile","solver-composition"],env) as (s,h,tools):
        require(h.serverInfo.version=="0.10.0" and "composition_solve" in tools,"baseline build")
        for route in ["W76","W83","W87"]:
            try:
                await s.read_resource("encabulator://workflows/"+route)
            except McpError as e:
                require(e.error.code==-32602 and e.error.message=="Unknown workflow",route)
                routes[route]=dict(code=e.error.code,message=e.error.message)
            else:
                raise ValueError("unexpected baseline workflow "+route)
        wf,_ = await call(s,"engine_status",{"guide":"workflow:W68"})
        chosen,_ = await call(s,"engine_status",{"guide":wf["entry"]})
        job = chosen["arguments"]["question"]
        w68 = dict(expected="J07",entry=wf["entry"],observed=job["journey"],
                   requested_link=job["requested_link"])
        for name in ("sum","product","lag"):
            islag = name=="lag"
            kind = "variable_lag" if islag else "parametric"
            file = root/"companions/solver/examples/composition"/(kind+".json")
            q = json.loads(file.read_bytes())
            # Explicitly separate computational requests from any formal example.
            q["objective"]["formal"] = False
            if not islag:
                q["objects"]["family"]["assembly"]=name
            result,_ = await call(s,"composition_solve",dict(request=q))
            review,_ = await call(s,"composition_solve",dict(request=q,action="check",proof=result["proof"]))
            require(review==result["verification"] and review["status"]=="verified" and
                    review["objective_met"] is True and review["formal"] is False,name)
            c = review["conclusion"]
            if islag:
                require(c["predicate"]=="two_sided_inverse" and c["decision"]["status"]=="certified",name)
            else:
                zero = [{"terms":[[1,["a","b"]]],"test":"zero"}]
                require(c["equivalence"] and c["formula"]==(zero if name=="sum" else []),name)
            rows[name] = review
        return dict(checkout=sha,binary=hashlib.sha256(native.read_bytes()).hexdigest(),
                    version=h.serverInfo.version,protocol=h.protocolVersion,tools=tools,
                    routing=routes,W68=w68,subclaims=rows)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--baseline",type=Path)
    parser.add_argument("--native",type=Path)
    opts = parser.parse_args()
    require(bool(opts.baseline)==bool(opts.native),"pass both baseline options or neither")
    require(not opts.out.exists(),"output exists")
    data = {"competitor":await peer_run()}
    if opts.baseline:
        data["alpha12"] = await baseline(opts.baseline.resolve(),opts.native.resolve())
    with opts.out.open("x", encoding="utf-8") as f:
        json.dump(data,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    asyncio.run(asyncio.wait_for(main(),timeout=300))
