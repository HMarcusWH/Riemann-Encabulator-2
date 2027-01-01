#!/usr/bin/env python3
"""Audit the candidate against the retained inventory. Uses in-process MCP discovery, no proof production."""
import argparse, asyncio, hashlib, json, os, subprocess, sys, zipfile
from collections import Counter
from pathlib import Path

QA = Path(__file__).resolve().parents[3] / "qa/calculus"
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("--checkout", type=Path, default=QA.parents[1], help="matching source checkout")
cli.add_argument("--wheel", type=Path, help="verify the frozen package payload against the checkout")
cli.add_argument("--installed", action="store_true", help="use interpreter's matching installed MCP package, require --wheel")
cli.add_argument("--native", type=Path, help="optional matched native binary for read-only availability probes")
cli.add_argument("--sdist", type=Path, help="confirm that the wheel inputs also occur in the sdist")
cli.add_argument("--view", choices=["audit","map","enum"], default="audit")
a = cli.parse_args()
sys.dont_write_bytecode = True
root = a.checkout.resolve()
src = root / "companions/mcp/src"

def require(ok, label):
    if not ok:
        raise RuntimeError(label)

def git(*args):
    return subprocess.check_output(["git","--no-optional-locks","-C",root,*args],text=True).strip()

def read(path):
    return json.loads(path.read_bytes())

def encode(doc):
    return json.dumps(doc,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def emit(doc):
    print(json.dumps(doc,ensure_ascii=False,indent=2))

PIN = git("rev-parse","HEAD")
for key in list(os.environ):
    if key.startswith("ENCABULATOR_"):
        del os.environ[key]
if a.native:
    os.environ["ENCABULATOR_NATIVE"]=str(a.native.resolve(strict=True))
if not a.installed:
    sys.path.insert(0,str(src))
else:
    require(a.wheel and a.sdist, "provide matching wheel and sdist")
import pydantic
from encabulator_mcp import (__version__, registry as r, workflows as wf, service, guidance, research_math as rm,
    fallbacks, batches, limits, worker, protocol, domains, readings, shtuka, solver, solver_composition as sc)
from encabulator_mcp.failures import Code, ToolFailure
package=Path(r.__file__).resolve().parent
require((package==(src/"encabulator_mcp")) != a.installed,"wrong import location")
if a.installed:
    from importlib.metadata import version
    require(version("riemann-encabulator-mcp")==__version__,"installed metadata version differs")
out=dict(revision=PIN,tree=git("rev-parse","HEAD^{tree}"),python=sys.version.split()[0],pydantic=pydantic.__version__,
         package=__version__,imports="installed" if a.installed else "checkout",
         native_probe_requested=bool(a.native))
if a.wheel:
    hashes={}
    with zipfile.ZipFile(a.wheel) as z:
        for path in z.namelist():
            if not path.startswith("encabulator_mcp/") or path.endswith("/"):
                continue
            require(path not in hashes and ".." not in Path(path).parts,path)
            raw=z.read(path)
            target=root/path.split("_engine/",1)[1] if path.startswith("encabulator_mcp/_engine/") else src/path
            require(target.read_bytes()==raw, "wheel differs from checkout "+path)
            if a.installed:
                require((package.parent/path).read_bytes()==raw, "installed file drift "+path)
            hashes[path]=sha(raw)
    require(sorted(hashes) == read(QA/"wheel_paths.json"), "wheel payload changed")
    if a.sdist:
        import tarfile
        with tarfile.open(a.sdist, "r:gz") as archive:
            needed = set()
            for path in hashes:
                anchored = "encabulator_mcp/_engine/"
                needed.add(path.removeprefix(anchored) if path.startswith(anchored)
                           else "companions/mcp/src/"+path)
            needed.update(["pyproject.toml","LICENSE","NOTICE","companions/mcp/README.md"])
            seen = set()
            for item in archive.getmembers():
                if item.isdir():
                    continue
                require(item.isfile() and item.name not in seen and ".." not in Path(item.name).parts
                        and not item.name.startswith("/"), item.name)
                seen.add(item.name)
                key = item.name.split("/",1)[1]
                if key in needed:
                    require(archive.extractfile(item).read() == (root/key).read_bytes(), "sdist drift "+key)
                    needed.remove(key)
            require(not needed, "missing sdist inputs "+str(sorted(needed)[:3]))
        out["sdist_sha256"] = sha(a.sdist.read_bytes())
    out["wheel"]=dict(package_files=len(hashes),wheel_sha256=sha(a.wheel.read_bytes()),
                      payload_sha256=sha(encode(hashes)),checkout_byte_match=True)
r.modules()
names={p:list(r.advertised(p)) for p in r.PROFILES}
db=wf.catalogue()
work=db["workflows"]
journeys=db["journeys"]
aliases=db["sequences"]
require(set(work)=={f"W{i:02}" for i in range(1,89)}|{f"F{i:02}" for i in range(1,9)},"workflow IDs")
require(set(journeys)=={f"J{i:02}" for i in range(1,12)} and len(aliases)==11, "journeys")
require(all(aliases["S"+j[1:]]==v for j,v in journeys.items()),"sequence aliases")
def compact(row):
    return {k:v for k,v in row.items() if k in ("tools","status","profiles","stages","links","selector","guides","edges","branches","example")}
if a.view=="map":
    emit(dict(profiles=names,order=wf.ORDER,format=db["format"],
              workflows={i:compact(v) for i,v in work.items()},
              protocols={i:dict(calls=v["calls"]) for i,v in db["protocols"].items()},
              journeys={i:compact(v) for i,v in journeys.items()},
              sequences={i:compact(v) for i,v in aliases.items()}))
    sys.exit(0)

def enums(obj,path=""):
    if isinstance(obj,dict):
        for val in obj.get("enum",[]):
            yield path,val
        for key,v in obj.items():
            yield from enums(v,path+"/"+key)
    if isinstance(obj,list):
        for i,v in enumerate(obj):
            yield from enums(v,path+"/"+str(i))

def direct(loc):
    return loc.startswith("/properties/") and (loc.count("/")==2 or loc.count("/")==4 and "/anyOf/" in loc)

schemas={t:r.specification(t) for t in sorted(r.TOOLS)}
# Retain the actual tool schemas, executable and catalogue identities for this host.
sys.path.insert(0,str(root/"verification"))
from alpha13_compatibility import compatibility
out["components"]=compatibility(root)
require(out["components"]["current"]["mcp"]==__version__,"installed version drift")
out["schema_sha256"]={side:sha(encode({key:spec[side] for key,spec in schemas.items()}))
                      for side in ("inputSchema","outputSchema")}
if a.native:
    from encabulator_mcp.backends import native_identity
    observed=native_identity()
    require(observed["solver"]==out["components"]["expected"] and
            observed["native"]==out["components"]["current"]["native"],"native identity")
    out["native_sha256"]=sha(a.native.read_bytes())
sites=[dict(tool=t,path=loc,value=value,role="direct_or_optional" if direct(loc) else "nested_or_repeated")
       for t,s in schemas.items() for loc,value in enums(s["inputSchema"])]
if a.view=="enum":
    emit(sites)
    sys.exit(0)
bad="__unexpected_input__"
for t in schemas:
    r.model(t).model_validate(r.example(t),strict=True)
    try:
        r.model(t).model_validate(dict(r.example(t),**{bad:1}),strict=True)
    except pydantic.ValidationError:
        pass
    else:
        raise RuntimeError("Unexpected property accepted "+t)
typed=sorted(t for t,s in schemas.items() if "anyOf" in s["outputSchema"])
generic=sorted(t for t,s in schemas.items() if "additionalProperties" in s["outputSchema"])
require(len(typed)+len(generic)==len(schemas),"unexpected schema shape")
out["tools"]=dict(distinct=len(schemas),memberships=sum(map(len,names.values())),
    common=sorted(set.intersection(*(set(n) for n in names.values()))),
    top_level_extra_field_rejections=len(schemas),explicit_output_unions=typed,generic_output_count=len(generic),
    batch=[t for t in schemas if getattr(r.TOOLS[t],"accepts_batch",False)],
    backend_counts=Counter(r.backend_for(t) for t in schemas),
    enum_occurrences=Counter(x["role"] for x in sites),
    enum_sites=len({(x["tool"],x["path"]) for x in sites}),fallbacks=len(fallbacks.catalogue()),
    failure_codes=sorted(c.value for c in Code),offline_readers=sorted(readings.FIELDS))
require(__version__ == "0.12.0", "version")
require(len(schemas) == len(typed) == 160 and out["tools"]["memberships"] == 280, "tool inventory")
require(len(fallbacks.catalogue()) == 56 and len(Code) == 8, "failure contract")
require(sites == read(QA/"selectors.json"), "selector sites or choices changed")
require({t for t in names["solver-composition"] if t not in names["full"]} ==
        {"composition_plan","composition_solve","linked_review"}, "composition membership")
require({k:sorted(v) for k,v in names.items()} == read(QA/"profile_memberships.json"), "profile movement")
out["protocols"]=protocol.VERSIONS
out["limits"]={k:getattr(limits,k) for k in ("MESSAGE_LIMIT","REQUEST_LIMIT","RESULT_LIMIT","DETAIL_LIMIT","CLIENT_RESERVE")}
out["limits"].update(parallel_workers=worker.PARALLEL_WORKERS,batch_max=batches.MAX_BATCH,
                     deadlines={t:worker.deadline(t) for t in ["engine_status","goal_plan","goal_solve","case_replay","composition_plan","composition_solve","linked_review","shtuka","replay_study"]},
                     inline_caps=guidance.start("solver")["solver"]["inline_maxima"])
for t in ["goal_plan","composition_plan"]:
    out["limits"][t]={k:v.get("maximum") for k,v in schemas[t]["inputSchema"]["$defs"]["Limits"]["properties"].items()}
engine=rm._engine()
catalogue=read(r.ROOT/"companions/solver/data/catalogue.json")
objectives=read(r.ROOT/"companions/solver/data/expected.json")
routes={k["id"]:k for k in catalogue["routes"]}
kinds=sorted({row["goal"] for row in routes.values()})
rules=read(r.ROOT/"companions/discovery/analysis/checker_dependencies.json")["rules"]
types=read(sc.REGISTRY)
indexes={
    "adapters":set(engine.ADAPTERS),
    "methods":set(routes),
    "compositions":set(types["contracts"]),
    "analysis_inferences":{k[5:] for k in rules if k.startswith("edge:")},
    "analysis_leaves":{k[5:] for k in rules if k.startswith("leaf:")},
    "domains":set(domains.domain_catalog()["domains"]),
    "core":{m["id"].removeprefix("mod:") for m in read(r.ROOT/"verification/module_contracts.json")["modules"]},
    "case_inferences":set(engine.load_module("_audit_case_contract",r.ROOT/"verification/check_case_contract.py").RULES),
    "kits":set(service.KITS)}
coverage={}
for key,ids in indexes.items():
    refs={v for row in work.values() for v in row["links"].get(key,[])}
    require(refs==ids,"workflow links "+key)
    coverage[key]=dict(total=len(ids),referenced=len(refs),missing=sorted(ids-refs))
out["workflows"]=dict(links=coverage,states=Counter(w["status"] for w in work.values()),
    stage_protocols={k:v["calls"] for k,v in db["protocols"].items()},
    staged_routes=sum(bool(w["stages"]) for w in work.values()),
    branches={k:[a["id"] for a in v["branches"]] for k,v in work.items() if v.get("branches")},
    journeys=len(journeys),sequence_aliases=len(aliases),
    navigation_roles=Counter(e["role"] for v in journeys.values() for e in v["edges"]),
    preservation=wf.PRESERVE,composition_rules=len(types["rules"]))

async def inspect_profile(profile):
    host=service.Service(profile)
    visible=set(names[profile])
    desc=Counter()
    async def dispatch(method,**kw):
        ans=await host.dispatch(method,kw)
        desc[method]+=1
        return ans
    async def resource(uri):
        data=(await dispatch("resources/read",uri=uri))["contents"]
        require(len(data)==1 and data[0]["uri"]==uri and data[0]["text"],uri)
        return json.loads(data[0]["text"]) if data[0]["mimeType"]=="application/json" else data[0]["text"]
    counts=Counter()
    def example(selector, tool=None):
        target=guidance.lookup(profile,selector)
        t=target["tool"]
        require(t in visible and (tool is None or t==tool),profile+" "+selector)
        r.model(t).model_validate(target["arguments"],strict=True)
        counts[selector.split(":",1)[0] if ":" in selector else "tool"]+=1
        return target
    async def rejected(method,**kw):
        try:
            await host.dispatch(method,kw)
        except service.RPCError as err:
            require(err.error["code"]==-32602,"wrong refusal")
            desc["expected_rpc_refusal"]+=1
            return
        raise RuntimeError("expected refusal "+method)
    tools=(await dispatch("tools/list"))["tools"]
    require(len(tools)==len(visible) and {t["name"] for t in tools}==visible,"listed tools")
    prompts=(await dispatch("prompts/list"))["prompts"]
    for row in prompts:
        name=row["name"]
        data=await dispatch("prompts/get",name=name,arguments={})
        require(not row["arguments"] and data["messages"] and all(m["content"]["text"] for m in data["messages"]),name)
        await rejected("prompts/get",name=name,arguments={"unknown":"x"})
    listing=(await dispatch("resources/list"))["resources"]
    docs={row["uri"]:await resource(row["uri"]) for row in listing}
    require(len(docs)==len(listing),"resource collision")
    status=docs["encabulator://catalog"]
    require(set(status["available_tools"])|set(status["unavailable"])==visible,"catalogue")
    require(set(docs["encabulator://capabilities"]["tools"])==visible,"capabilities")
    require(set(docs["encabulator://catalog"]["profile"]["prompts"])=={p["name"] for p in prompts},"prompt set")
    start=docs["encabulator://guide"]
    index=docs["encabulator://workflows"]
    require(set(index["workflows"])=={w for w,row in work.items() if profile in row["profiles"]},"local routes")
    require(set(index["workflows"]) | set(index["other_profiles"]) == set(work),"profile routing")
    statuses=Counter()
    stages=Counter()
    for k,row in work.items():
        rec=await resource("encabulator://workflows/"+k)
        local=profile in row["profiles"]
        target=profile if local else row["profiles"][0]
        require(rec["id"]==k and rec["handoff"]["profile"]==target,k)
        require(rec["handoff"]["preserve"]==wf.PRESERVE,k)
        require(set(row["tools"])<=set(names[target]),"unreachable handoff "+k)
        require(set(rec["tools"])==(set(row["tools"]) if local else set()),"visibility "+k)
        if not local:
            require(rec["availability"]=="other_profile",k)
        else:
            require(set(rec["protocols"])==set(row["stages"]),"stages "+k)
            for s,record in rec["protocols"].items():
                dest=record.get("handoff",profile)
                require(set(db["protocols"][s]["calls"])<=set(names[dest]),"protocol "+s)
                if dest!=profile:
                    require(record["preserve"]==wf.PRESERVE and "calls" not in record,"protocol handoff")
                stages["same_profile" if dest==profile else "handoff"]+=1
            if rec["availability"]=="ready":
                example(rec["entry"])
        for branch in rec.get("branches",[]):
            dest=branch.get("profile",profile)
            original=next(b for b in row["branches"] if b["id"]==branch["id"])
            require(set(original["tools"])<=set(names[dest]),"branch "+k)
            sel=guidance.lookup(dest,branch["selector"])
            require(sel["tool"] in names[dest],"branch selector "+k)
            r.model(sel["tool"]).model_validate(sel["arguments"],strict=True)
            stages["branches"]+=1
        statuses[rec["availability"]]+=1
        exact=guidance.lookup(profile,"find:"+k)
        require(exact["candidates"][0]["id"]==k,"search "+k)
    for k,row in journeys.items():
        q=await resource("encabulator://workflows/"+k)
        same=guidance.lookup(profile,"sequence:S"+k[1:])
        require(q==same and q["id"]==k,"sequence alias "+k)
        require(q["guides"]==row["guides"] and set(q["handoffs"])==set(row["guides"]),"journey "+k)
        require(guidance.lookup(profile,"find:"+k)["candidates"][0]["id"]==k,"journey search")
        for child,v in q["handoffs"].items():
            require(v["profile"] in work[child]["profiles"] and v["preserve"]==wf.PRESERVE,"journey handoff")
    await rejected("resources/read",uri="encabulator://workflows/S01")
    await rejected("resources/read",uri="encabulator://workflows/W999")
    await rejected("tools/list",cursor="unissued")
    for prefix in ("w","f","j","ZZ"):
        reply = await dispatch("completion/complete",ref={"type":"ref/resource","uri":"encabulator://workflows/{id}"},
                               argument={"name":"id","value":prefix})
        expected_ids = sorted(s for s in set(work)|set(journeys) if s.startswith(prefix.upper()))
        require(sorted(reply["completion"]["values"]) == expected_ids and
                reply["completion"]["total"] == len(expected_ids), "workflow lower-case completion")
    for t in sorted(visible):
        require((await resource("encabulator://examples/"+t))==json.loads(encode(r.example(t))),t)
        example(t,t)
        guide=guidance.lookup(profile,"read:"+t)
        require(guide["offline_reader"]==(t in readings.FIELDS),"reader "+t)
        counts["read"]+=1
    for t in sorted(set(schemas)-visible):
        await rejected("resources/read",uri="encabulator://examples/"+t)
        await rejected("tools/call",name=t,arguments={})
    possible={"workflows/{id}":sorted(set(work)|set(journeys)), "examples/{name}":sorted(visible)}
    if "goal_plan" in visible:
        possible["solver/v1/{kind}"]=kinds
        for g in kinds:
            obj=await resource("encabulator://solver/v1/"+g)
            ids={k for k,row in routes.items() if row["goal"]==g}
            require(obj["kind"]==g and ids==set(obj["examples"])==set(obj["example_objectives"]),g)
            if routes[next(iter(ids))]["family"] == "calculus":
                contract = read(root/"companions/solver/data/calculus.json")["operations"][g]
                require(obj["schema"] == contract["schema"] and obj["variants"] == contract["variants"], g)
            for key in ids:
                provider=routes[key]
                fixture=read(solver.BASE/"examples"/provider["family"]/(key+".json"))
                expected=dict(scope=provider["scope"],conclusion=objectives[key],allowed_assumptions=[])
                answer=example("solver:"+key,"goal_plan")["arguments"]
                require(answer["goal"]==fixture==obj["examples"][key] and
                        answer["objective"]==expected==obj["example_objectives"][key],key)
        example("solver:auto_chain_exact","goal_plan")
    else:
        await rejected("resources/read",uri="encabulator://solver/v1/"+kinds[0])
    if "composition_plan" in visible:
        require(set(docs["encabulator://composition/v1"]["contracts"])==indexes["compositions"],"composition index")
        for kind in sorted(indexes["compositions"]):
            example("composition:"+kind,"composition_plan")
            review=example("review:"+kind,"composition_solve")
            require(review["arguments"]["action"]=="check" and review["arguments"]["proof"],kind)
        for key in wf.CONDITIONS:
            example("condition:"+key,"composition_plan")
    else:
        await rejected("resources/read",uri="encabulator://composition/v1")
    if "shtuka" in visible:
        for op in sorted(shtuka.describe()["operations"]):
            example("shtuka:"+op,"shtuka")
    if "domain_call" in visible:
        for key in sorted(indexes["domains"]):
            example("domain:"+key,"domain_call")
    if "prove_analysis" in visible:
        for key in sorted(indexes["analysis_leaves"]):
            example("analysis:"+key,"prove_analysis")
        for key in sorted(indexes["analysis_inferences"]):
            example("graph:"+key,"compose_analysis")
    for key in sorted(indexes["adapters"]):
        example("adapter:"+key,"case_adapters")
    templates=(await dispatch("resources/templates/list"))["resourceTemplates"]
    require({t["uriTemplate"] for t in templates}=={"encabulator://"+k for k in possible},"templates")
    for k,vals in possible.items():
        arg=k.split("{")[-1][:-1]
        for prefix in [""]+sorted({v[0] for v in vals}):
            ans=await dispatch("completion/complete",ref={"type":"ref/resource","uri":"encabulator://"+k},
                               argument={"name":arg,"value":prefix})
            exp={v for v in vals if v.startswith(prefix)}
            c=ans["completion"]
            require(c["total"]==len(exp) and c["hasMore"]==(len(exp)>100)
                and len(set(c["values"]))==min(len(exp),100) and set(c["values"])<=exp,"completions "+k)
    return dict(tool_count=len(visible),prompts=[p["name"] for p in prompts],
                static_resources=sorted(docs),template_entries={k:len(v) for k,v in possible.items()},
                guide_resolutions=counts,workflows=statuses,stages=stages,service_dispatch=desc)

out["profiles"]={p:asyncio.run(inspect_profile(p)) for p in names}
out["totals"]=dict()
for key in ("service_dispatch","workflows","guide_resolutions","stages"):
    out["totals"][key]=sum((row[key] for row in out["profiles"].values()),Counter())

emit(out)
