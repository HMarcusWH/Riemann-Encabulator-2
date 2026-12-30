"""Check routing against the locked workflow inventory. Never execute arbitrary returned examples."""
import argparse
import asyncio
import json
from pathlib import Path
import subprocess
import sys
from mcp.shared.exceptions import McpError
from wire import BASE, HERE, call, connect, require

PROFILES = ("full","solver-composition","solver","linear","analysis","formal","laws")
DEST = PROFILES[1]
ROUTES = json.loads((HERE/"catalogue/routes.json").read_bytes())


def inspect_guide(profile,key,row):
    if row["profile"]!=profile or row["id"]!=key or row["handoff"]["profile"]!=DEST:
        return "wrong destination"
    if profile!=DEST:
        if row.get("tools") or row.get("next_guide")!="workflow:"+key:
            return "bad handoff"
        return "handoff"
    wanted = "linked:J07" if key=="W68" else "composition:"+ROUTES[key]["contract"]
    return "local" if row.get("entry")==wanted else "wrong selector"


def inspect_example(key,example):
    tool,args = example["tool"],example["arguments"]
    if key=="W68":
        q = args["question"]
        if (tool,q["journey"],q["requested_link"])!=("linked_review","J07","lp_to_support"):
            return "wrong journey"
    else:
        q = args["request"]
        expected = ROUTES[key]
        if (tool not in ("composition_plan","composition_solve") or
                q["objects"][q["subject"]]["kind"]!=expected["contract"] or
                any(q["objective"].get(k)!=v for k,v in expected["subject"].items()) or
                expected["rule"] not in q["policy"]["allowed_operations"]):
            return "wrong mathematical question"
    return "local"


async def probe(profile, opts):
    env = {}
    if opts.baseline:
        env.update(PYTHONPATH=str(opts.baseline.resolve()/"companions/mcp/src"),
                   ENCABULATOR_SOURCE=str(opts.baseline.resolve()),
                   ENCABULATOR_NATIVE=str(opts.native.resolve()))
        cmd = ["-m","encabulator_mcp"]
    else:
        cmd = ["-IB","-m","encabulator_mcp"]
    out = {}
    async with connect(cmd+["--profile",profile],env) as (s,h,tools):
        version = h.serverInfo.version
        require(version==("0.10.0" if opts.baseline else "0.11.0"),"unexpected server version")
        for key in ["W68",*ROUTES]:
            try:
                payload = await s.read_resource("encabulator://workflows/"+key)
            except McpError as exc:
                if exc.error.code!=-32602 or exc.error.message!="Unknown workflow":
                    raise
                out[key]="absent"
                continue
            row = json.loads(payload.contents[0].text)
            guide,_ = await call(s,"engine_status",{"guide":"workflow:"+key})
            decision = inspect_guide(profile,key,row)
            if guide!=row:
                decision = "tool/resource mismatch"
            if decision=="local":
                example,_ = await call(s,"engine_status",{"guide":row["entry"]})
                decision = inspect_example(key,example)
            out[key] = decision
    return dict(server=version,tool_count=len(tools),workflows=out)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--baseline",type=Path)
    parser.add_argument("--native",type=Path)
    opts = parser.parse_args()
    require(bool(opts.baseline)==bool(opts.native),"pass both baseline options or neither")
    require(not opts.out.exists(),"output exists")
    if opts.baseline:
        sha = subprocess.check_output(["git","-C",opts.baseline,"rev-parse","HEAD"],text=True)
        require(sha.strip()==BASE, "wrong base")
    profiles = {p:await probe(p,opts) for p in PROFILES}
    with opts.out.open("x",encoding="utf-8") as f:
        json.dump(profiles,f,indent=2,sort_keys=True)
        f.write("\n")
    for p,r in profiles.items():
        for key,status in r["workflows"].items():
            expected = "local" if p==DEST else "handoff"
            if opts.baseline:
                expected = "absent" if key!="W68" else ("wrong selector" if p==DEST else "handoff")
            require(status==expected,f"{p} {key} {status} expected {expected}")


if __name__=="__main__":
    asyncio.run(asyncio.wait_for(main(),timeout=300))
