"""Execute the 96 installed workflow selectors, their stage handoffs and W17 branches."""
import argparse
import asyncio
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback
from unittest.mock import patch

from encabulator_mcp import backends, guidance, registry, service, workflows

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "companions/solver/tests")]
import calculus_session as added
import test_case_proposals as proposals
import test_research_math as cases
import test_workflow_routes_01_28 as basic
import test_workflow_routes_51_63 as middle
from interface_compositions import questions
from interface_observations import Observations, digest, raw


def need(test, message):
    if not test:
        raise AssertionError(str(message)[:420])


def load(path):
    return json.loads(path.read_bytes())


def unplug():
    return patch.dict(os.environ, ENCABULATOR_NATIVE="", ENCABULATOR_SOLVER="", ENCABULATOR_LINEAR="")


@lru_cache(maxsize=1)
def examples():
    return proposals.fixtures()


async def selected_case(server, number, item):
    """Use a generator where the adapter offers one, otherwise transfer a separate witness."""
    names = {11:"linear_certificate", 12:"lp_conflict", 16:"linear_program", 23:"circle_quotient",
             50:"graph_periods", 62:"recurrence_route"}
    adapter = names.get(number, item["links"]["adapters"][0])
    rows = await middle.call(server, "case_adapters", {"adapter":adapter})
    capability, = rows["adapters"]
    need(capability["adapter"] == adapter and capability["checkers"], adapter)
    if number == 11:
        args = guidance.lookup(server.profile, "linear_solve")["arguments"]
        solution = await middle.call(server, "linear_solve", dict(args, detail=True))
        goal = dict(kind="solve", inputs=[args["matrix"], args["rhs"]])
        node = dict(goal=goal, evidence=solution["certificate"])
    elif number == 12:
        matrix = dict(rows=3, columns=1, entries=[[0,0,1],[1,0,-1],[2,0,1]])
        node = dict(goal=dict(matrix=matrix, rhs=[1,-2,7], labels=["a","b","c"]),
                    evidence=dict(multiplier=[1,1,0], support=["a","b"], deletions=[[2],[1]]))
    elif number == 16:
        node, = cases.fixture("base", "lp")
        need(node["adapter"] == adapter, node["adapter"])
        node = {k:node[k] for k in ("goal","evidence","allowed_assumptions")}
    elif number == 40:
        goal = dict(kind="canonical-weil-source",aperture="49/4")
        graph = dict(format="encabulator/analysis-graph/1",target="source",nodes=[dict(id="source",goal=goal)])
        produced = await middle.call(server,"compose_analysis",dict(graph=deepcopy(graph)))
        node = dict(goal=goal, evidence=produced["evidence"], expected_conclusion=dict(status="established"))
    elif number == 23:
        node = dict(goal=dict(P6=[[-1]], P5=[[-1,0,0],[0,-1,0],[0,0,-1]], P4=[[-1,0],[0,-1]],
                              d6=[[0],[1],[0]], d5=[[1,0,1],[0,0,0]], m=[[0,1]], Z=[[1,0,0]],
                              input=[0,0,1], image=[[0,0,1]], generators=[[1]]),
                    evidence=dict(scope="finite_circle_quotient", literal_cycle=False, moment_zero=True,
                                  middle_gap=1, ker_m_equals_dZ=True, image_zero=False, generated=True,
                                  open=["field_transfer_comparison"]))
    else:
        need(capability["generator"] == "case_propose", capability)
        args = deepcopy(examples()[adapter])
        generated = await middle.call(server, "case_propose", args)
        need(generated["checked"] and generated["delivery"]["status"] == "inline", adapter)
        node = dict(goal=args["goal"], evidence=generated["evidence"], allowed_assumptions=generated["assumptions"],
                    expected_conclusion=proposals.EXPECTED[adapter])
    node.update(adapter=adapter, id="retained", expected_parents=[])
    if number == 23:
        unresolved = await middle.call(server, "case_replay", {"nodes":[node]})
        need(unresolved["unresolved"] == ["retained"], "comparison accepted without authorization")
        node["allowed_assumptions"] = ["field_transfer_comparison"]
    replay = await middle.call(server, "case_replay", {"nodes":[node]})
    need(replay["replayed"] and replay["nodes"][0]["id"] == "retained", replay["nodes"][0])
    if number == 12:
        need(replay["nodes"][0]["conclusion"]["status"] == "inclusion_minimal", adapter)
    if number == 23:
        need(replay["conditional"] == ["retained"] and
             replay["nodes"][0]["conclusion"]["open"] == ["field_transfer_comparison"], adapter)
    return adapter


async def goal(server, selector):
    template = guidance.lookup(server.profile, selector)
    args = deepcopy(template["arguments"])
    need(template["tool"] == "goal_plan", template["tool"])
    original = deepcopy(args)
    plan = await middle.call(server, "goal_plan", args)
    answer = await middle.call(server, "goal_solve", args)
    need(args == original and plan["status"] == "planned" and answer["status"] == "checked", selector)
    need(plan["goal_sha256"] == answer["goal_sha256"] and plan["objective_sha256"] == answer["objective_sha256"]
         and plan["scope"] == answer["scope"] == original["objective"]["scope"], selector)
    if selector != "solver:auto_chain_exact":
        need(answer["route"] == selector.split(":")[1], (selector, answer["route"]))
    need(answer["objective_met"] is True, (selector, answer["conclusion"]))
    node = dict(id="original", adapter=template["adapter"], goal=original["goal"], objective=original["objective"],
                expected_goal_sha256=plan["goal_sha256"], evidence=answer["evidence"], expected_parents=[])
    inventory = await middle.call(server, "case_adapters", {"adapter":template["adapter"]})
    need(inventory["adapters"][0]["checkers"], selector)
    with unplug():
        checked = await middle.call(service.Service(server.profile), "case_replay", {"nodes":[node]})
    need(checked["replayed"] and checked["objectives"]["complete"] and
         checked["nodes"][0]["conclusion"] == answer["conclusion"], (selector, checked["nodes"][0]))
    return dict(selector=selector, adapter=node["adapter"], scope=answer["scope"], goal_sha256=plan["goal_sha256"])


async def composition(server, selector):
    example = guidance.lookup(server.profile, selector)
    q = deepcopy(example["arguments"]["request"])
    kind = q["objects"][q["subject"]]["kind"]
    if selector.startswith("composition:"):
        need("composition:"+kind == selector and digest(q) == digest(questions()[kind]), (selector, kind))
    expected = digest(q)
    plan = await middle.call(server, "composition_plan", dict(request=q))
    need(plan["status"] == "planned" and not plan["missing"] and plan["request_sha256"] == expected, selector)
    result = await middle.call(server, "composition_solve", dict(request=q))
    need(result["status"] == "checked" and result["request_sha256"] == expected and digest(q) == expected
         and result["delivery"]["status"] == "inline", (selector, result.get("delivery")))
    if selector.startswith("composition:"):
        need(result["objective_met"] is True, (selector, result.get("missing")))
    with unplug():
        args = dict(request=q, action="check", proof=result["proof"])
        receipt = await middle.call(service.Service(server.profile), "composition_solve", args)
    need(receipt["status"] == "verified" and receipt == result["verification"]
         and receipt["proof_sha256"] == digest(args["proof"]), selector)
    return dict(selector=selector, kind=kind, objective_met=result["objective_met"], request_sha256=expected)


async def analytical(server, stage, names):
    for name in names:
        entry = guidance.lookup(server.profile, stage+":"+name)
        args = deepcopy(entry["arguments"])
        original = deepcopy(args)
        result = await middle.call(server, entry["tool"], args)
        need(args == original, name)
        if stage == "analysis":
            subject = original["goal"]
            need(subject["kind"] == name and result.pop("goal") == subject, name)
            check = dict(goal=subject, evidence=result.pop("evidence"))
            verified = await middle.call(server, "verify_analysis", check)
            need(verified == result, name)
        else:
            subject = original["graph"]
            need(subject["nodes"][-1]["rule"] == name, name)
            check = dict(graph=subject, evidence=result["evidence"], scope=True)
            verified = (await middle.call(server, "check_analysis_graph", check))["scope"]["result"]
            need(verified["rule"] == name, name)
        conditional = name in ("positive-weil-direction","weil-direction")
        need(verified["status"] == ("conditional" if conditional else "established"), (name,verified))
        if stage == "graph":
            need(bool(verified["unresolved"]) is conditional, name)
    need(names, stage)


async def support(server, entry, folder):
    need(entry == "linked:J07", entry)
    sample = guidance.lookup(server.profile, entry)
    checked = load(folder / "J07.json")
    args = sample["arguments"]
    need(sample["tool"] == "linked_review" and args["question"] == checked["question"]
         and args["question"]["requested_link"] == "lp_to_support", "foreign support question")
    first = await middle.call(server,"linked_review",args)
    need(first == checked["early"] and first["conclusion"]["feasible"] and
         first["conclusion"]["minimum_proved"] is False, first)
    resume = dict(question=args["question"], proof=checked["proof"], prefix=first)
    full = await middle.call(server,"linked_review",resume)
    need(full == checked["full"] and full["conclusion"]["minimum_proved"] is True, full)
    resume["question"]["goals"]["support"]["labels"].reverse()
    await middle.call(server,"linked_review",resume, refuse=middle.Code.REJECTED)


async def exercise(key, profile, folder):
    item = workflows.catalogue()["workflows"][key]
    server = service.Service(profile)
    info = await middle.call(server,"engine_status",{"guide":"workflow:"+key})
    entry = info["entry"]
    need(info["profile"] == profile and info["id"] == key and info["stages"] == item["stages"], key)
    number = int(key[1:]) if key.startswith("W") else 0
    trace = dict(entry=entry, availability=info["availability"], stages={}, branches=[])
    if key in ("F07","F08"):
        need(info["availability"] == "offline" and entry == "companions/boardman/lean/GradedAdapter.lean", info)
        trace["source_sha256"] = hashlib.sha256((ROOT/entry).read_bytes()).hexdigest()
        return trace, "offline_route"
    need(info["availability"] in ("ready","partial"), info["availability"])
    if number >= 71:
        result = await added.exercise(number)
        trace["stages"]["composition"] = dict(profile=profile, result=result)
        return trace, "typed_review:"+result["kind"]
    if number == 68:
        await support(server, entry, folder)
        return trace, entry
    if 1 <= number <= 28:
        await basic.exercise(server, number)
    elif 51 <= number <= 63:
        final = {60:middle.research_case, 61:middle.policy, 62:middle.lean, 63:middle.core}
        if number in middle.GOALS:
            await middle.solver(server, number)
        elif number in middle.COMPOSITIONS:
            await middle.composition(server, number)
        else:
            await final[number](server)
    elif 29 <= number <= 50 and not entry.startswith(("solver:","analysis:","adapter:")):
        selected = guidance.lookup(profile, entry)
        need(selected["tool"] in item["tools"], entry)
        result = await middle.call(server, selected["tool"], selected["arguments"])
        need(result and result.get("status") not in ("rejected","open","unavailable"), (key,result))
    executed = set()
    links = item["links"]
    for stage in item["stages"]:
        contract = info["protocols"][stage]
        target = contract.get("handoff", profile)
        if target != profile:
            need(contract.get("preserve") and "calls" not in contract, contract)
        host = service.Service(target)
        need(set(workflows.catalogue()["protocols"][stage]["calls"]) <= set(host.names), (key,stage,target))
        evidence = trace["stages"][stage] = dict(profile=target)
        if stage == "goal":
            selectors = ["solver:"+name for name in links["methods"]]
            if entry.startswith("solver:") and entry not in selectors:
                selectors.insert(0,entry)
            evidence["results"] = [await goal(host, name) for name in selectors]
            executed.update(selectors)
        elif stage == "case":
            if "goal" in trace["stages"]:
                evidence["replayed"] = [row["adapter"] for row in trace["stages"]["goal"]["results"]]
                need(evidence["replayed"], key)
            else:
                evidence["replayed"] = [await selected_case(host, number, item)]
        elif stage == "composition":
            selectors = ["composition:"+kind for kind in links["compositions"]]
            if entry.startswith("condition:"):
                selectors.insert(0,entry)
            evidence["results"] = [await composition(host, s) for s in selectors]
            executed.update(selectors)
        else:
            names = links["analysis_leaves" if stage == "analysis" else "analysis_inferences"]
            await analytical(host, stage, names)
            evidence["selectors"] = names
    for branch in info.get("branches", []):
        original, = [b for b in item["branches"] if b["id"] == branch["id"]]
        target = branch.get("profile", profile)
        selector = original["selector"]
        need(selector == branch["selector"] and selector in executed, selector)
        need(set(original["tools"]) <= set(registry.advertised(target)), original)
        stage = "composition" if selector.startswith("composition:") else "goal"
        need(trace["stages"][stage]["profile"] == target, branch)
        trace["branches"].append(dict(id=branch["id"], target=target, selector=selector))
    need(set(trace["stages"]) == set(item["stages"]) and len(trace["branches"]) == len(item.get("branches",[])), key)
    return trace, "all_stages_and_branches"


async def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--only", nargs="+")
    args = parser.parse_args()
    backends.configure()
    plan = Observations("journey_step",96)
    original = service.Service.dispatch
    failures = []
    calls = []

    async def logged(server, method, params, *rest, **kwargs):
        pin = digest(params)
        reply = await original(server, method, params, *rest, **kwargs)
        if method == "tools/call":
            calls.append(dict(profile=server.profile, tool=params["name"], arguments_sha256=pin,
                              result_sha256=digest(reply["structuredContent"]), error=reply["isError"]))
        return reply

    with args.out.open("xb") as file, patch.object(service.Service, "dispatch", logged):
        for (key, operation), row in plan.plan.items():
            if args.only and key not in args.only:
                continue
            calls.clear()
            start = time.perf_counter()
            try:
                trace, outcome = await exercise(key,row["profile"],args.inputs)
                plan.record(key, operation, outcome, [c["arguments_sha256"] for c in calls], calls,
                            trace=trace, calls=deepcopy(calls), elapsed_s=round(time.perf_counter()-start,3))
                print("OK", key, len(calls), flush=True)
                file.write(raw(plan.records[row["planned_id"]]))
                file.flush()
            except Exception:
                failures.append(key)
                traceback.print_exc(limit=5)
                print("FAILED",key,len(calls),flush=True)
    need(not failures, failures)
    if not args.only:
        plan.finish(None)


if __name__ == "__main__":
    asyncio.run(run())
