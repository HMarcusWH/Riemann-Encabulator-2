"""Run W51–W63 through real MCP workers with a full install, including Lean.

Use --source with all native providers configured to test a checkout instead.
"""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import sys

if "--source" in sys.argv:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "companions/mcp/src"))

from encabulator_mcp import guidance, registry, service  # noqa: E402
from encabulator_mcp.backends import configure  # noqa: E402
from encabulator_mcp.failures import Code  # noqa: E402
from encabulator_mcp.solver_composition import REGISTRY, _digest  # noqa: E402


GOALS = {
    51: ("filtered_lifts", dict(d_rank=1, dimension=2, next_dimension=0, page=2)),
    52: ("tower_lim1", dict(direction="inverse", lim1_zero=False, status="disproved")),
    53: ("bounded_filtration", dict(stable_by=3, strong=True, target_dimension=1)),
    55: ("convergence_explain", dict(status="inconclusive", boardman_applied=False,
                                   strong_convergence=None, missing=["W_certificate"], target="colimit")),
    58: ("fixture_cover", dict(complete=True, minimum_certified=True, missing=[], size=3)),
}
COMPOSITIONS = {
    54: ("indexed_couple", "crossing"),
    56: ("integral_schur", "smith"),
    57: ("causal_complex", "prefix_inverse"),
    59: ("rational_panels", "joint"),
}


def need(test, message):
    if not test:
        raise AssertionError(message)


async def call(server, tool, args, *, refuse=None):
    registry.model(tool).model_validate(args, strict=True)
    response = await server.dispatch("tools/call", {"name":tool, "arguments":args})
    record = response["structuredContent"]
    need(response["isError"] is (refuse is not None), (tool, str(record)[:400]))
    if refuse is not None:
        need(record["tool"] == tool and record["code"] == refuse
             and record["mathematical_status"] == "undetermined", (tool, record))
    return record


async def enter(server, number, selector, tool):
    row = guidance.lookup(server.profile, f"workflow:W{number}")
    need(row["entry"] == selector and row["availability"] in ("partial", "ready"),
         (number, row["entry"], row["availability"]))
    example = guidance.lookup(server.profile, selector)
    need(tool == example["tool"] and tool in row["tools"] and tool in server.names
         and row["calls"][tool]["available"] is True, (number, selector, tool))
    read = guidance.lookup(server.profile, "read:"+tool)
    need(read["tool"] == tool and read["read"] and read["next_action"], (number, tool))
    args = example["arguments"]
    return args, await call(server, tool, args)


async def comparison(server):
    args = guidance.lookup(server.profile, "solver:convergence_compare")["arguments"]
    result = await call(server, "goal_solve", args)
    claim = result["conclusion"]
    need(claim["filtered_isomorphism"] is True and claim["target"] == "colimit", claim)
    # The same survivor comparison does not imply the theorem in the other direction.
    args["goal"]["data"]["target"] = "limit"
    changed = await call(server, "goal_solve", args)
    claim = changed["conclusion"]
    need(changed["status"] == "checked" and changed["objective_met"] is False
         and claim["filtered_isomorphism"] is None and claim["boardman_applied"] is False
         and claim["target"] == "limit" and claim["status"] == "inconclusive"
         and set(claim["missing"]) == {"source.A_minus_infty_zero", "destination.A_minus_infty_zero"}, claim)


async def solver(server, number):
    method, expected = GOALS[number]
    if number == 58:
        status = await call(server, "engine_status", {})
        need({"goal_plan", "goal_solve", "case_replay"} <= set(status["available_tools"]),
             "unreachable solver route")
    args, plan = await enter(server, number, "solver:"+method, "goal_plan")
    need(plan["status"] == "planned" and "conclusion" not in plan, plan)
    result = await call(server, "goal_solve", args)
    claim = result["conclusion"]
    need(result["status"] == "checked" and result["objective_met"] is True
         and all(result[k] == plan[k] for k in ("goal_sha256", "objective_sha256", "scope"))
         and all(type(claim[k]) is type(v) and claim[k] == v for k, v in expected.items()),
         (number, claim))
    goal = deepcopy(args["goal"])
    node = dict(id="root", adapter=goal["kind"].replace(".", "_"), goal=goal, evidence=result["evidence"],
                objective=args["objective"], expected_goal_sha256=result["goal_sha256"], expected_parents=[])
    replay = await call(server, "case_replay", {"nodes":[node]})
    need(replay["replayed"] is True and replay["objectives"]["met"] == ["root"]
         and replay["nodes"][0]["conclusion"] == claim, (number, str(replay)[:400]))
    if number == 51:
        # Equal dimensions and rank on this page do not identify its maps.
        opposite = deepcopy(args)
        opposite["goal"]["complex"]["d"][0][1] = "-1"
        other = await call(server, "goal_solve", opposite)
        need(other["conclusion"] == claim, "expected matching page dimensions and rank")
        other["evidence"]["goal_sha256"] = result["goal_sha256"]
        forged = dict(node, evidence=other["evidence"])
        rejected = await call(server, "case_replay", {"nodes":[forged]})
        need(rejected["replayed"] is False, "exchanged differential of equal rank")
        goal["page"] = 1
        earlier = await call(server, "goal_solve", dict(args, goal=goal))
        first = earlier["conclusion"]
        need(earlier["objective_met"] is False and first["d_rank"] == 0
             and first["dimension"] == first["next_dimension"] == claim["dimension"], first)
    elif number == 52:
        tower = guidance.lookup(server.profile, "solver:tower_limit")["arguments"]
        need(tower["goal"]["data"] == goal["data"], "different tower")
        limit = await call(server, "goal_solve", tower)
        need(limit["conclusion"]["limit_zero"] is True and limit["status"] == "checked", "limit")
        goal["data"]["family"]["cycle"] = [1]
    elif number == 53:
        wrong_map = deepcopy(node)
        wrong_map["evidence"]["result"]["proof"]["comparison"] = [["-1"]]
        rejected = await call(server, "case_replay", {"nodes":[wrong_map]})
        need(rejected["replayed"] is False, "comparison must realize the designated map")
        goal["filtration"] = [0, 0, 0]
    elif number == 55:
        await comparison(server)
        goal["data"]["target"] = "limit"
    elif number == 58:
        del goal["fixtures"][2]
    stale = await call(server, "case_replay", {"nodes":[node]})
    need(stale["replayed"] is False, (number, "reused evidence after changing goal"))


async def compose(server, request, *, met=True):
    answer = await call(server, "composition_solve", {"request":request})
    need(answer["status"] == "checked" and answer["objective_met"] is met, str(answer)[:360])
    replay = await call(server, "composition_solve", dict(request=request, action="check", proof=answer["proof"]))
    need(replay == answer["verification"] and replay["status"] == "verified" and replay["formal"] is False
         and replay["objective_met"] is met and replay["scope"] == request["objective"]["scope"]
         and replay["assumptions"] == [], replay)
    return answer["proof"], replay


async def formal_boundary(server, request, *, supported):
    formal = deepcopy(request)
    formal["objective"]["formal"] = True
    args = {"request":formal}
    plan = await call(server, "composition_plan", args)
    need(("formal_instance" not in plan["missing"]) is supported, plan["missing"])
    if supported:
        result = await call(server, "composition_solve", args)
        need(result["status"]=="checked" and result["verification"]["formal"],result)
        replay=await call(server,"composition_solve",dict(request=formal,action="check",proof=result["proof"]))
        need(result["verification"]==replay, "formal receipt changed on review")
        return
    result = await call(server, "composition_solve", args, refuse=Code.UNAVAILABLE)
    need("No per-request Lean translator" in result["message"], result["message"])


async def composition(server, number):
    kind, strategy = COMPOSITIONS[number]
    args, plan = await enter(server, number, "composition:"+kind, "composition_plan")
    q = args["request"]
    subject = q["objects"][q["subject"]]
    need(plan["status"] == "planned" and plan["alternatives"][0]["strategy"] == strategy
         and subject["kind"] == kind, (kind, plan))
    proof, receipt = await compose(server, q)
    need(receipt["request_sha256"] == plan["request_sha256"], "plan mismatch")
    claim = receipt["conclusion"]
    if number == 54:
        need(claim["strong_convergence"] is True and claim["target"] == "colimit"
             and claim["theorem"] == "8.2" and claim["obstruction_route"] == strategy, claim)
        await formal_boundary(server, q, supported=False)
        subject["target"] = "limit"
    elif number == 56:
        need(claim["type"] == "filtered_integral_equivalence" and claim["cancelled"] == 1
             and claim["image_member"] is False and claim["smith_diagonal"] == ["1", "2"]
             and claim["reduced"]["differentials"] == [[["2"]]], claim)
        await formal_boundary(server, q, supported=True)
        subject["rhs"] = ["1", "0"]
    elif number == 57:
        need(subject["assembly"] == "completion" and claim["compression"] is True
             and claim["convergence"]["strong"] is True and claim["convergence"]["torsion"] == ["2"], claim)
        subject["assembly"] = "product"
        _, product = await compose(server, q)
        need(product["conclusion"] == claim, product)
        subject["assembly"] = "direct_sum"
        _, direct = await compose(server, q, met=False)
        obstruction = direct["conclusion"]
        need(obstruction["status"] == "obstructed" and obstruction["compression"] is False
             and obstruction["obstruction"] == "incomplete_target" and obstruction["convergence"] is None
             and obstruction["pivot_obstruction"] == "infinite_inverse", obstruction)
    elif number == 59:
        need(receipt["rule"] == "same_coefficients_v1" and claim["member"] is True, receipt)
        tight = deepcopy(q)
        tight["policy"]["version"] = 2
        tight["limits"]["max_attempts"] = 2
        _, short = await compose(server, tight)
        need(short["rule"] == "q_sparse" and short["conclusion"] == claim, short)
        tight["objective"]["required_rule"] = receipt["rule"]
        blocked = await call(server, "composition_solve", {"request":tight})
        need(blocked["status"] == "open" and blocked["missing"] == ["max_attempts"], blocked)
        # Another locally valid solution of u+v=1 fails the second row v=1.
        # Refresh the receipt link so the test reaches the shared-witness check.
        nodes = proof["candidate"]["nodes"]
        nodes[0]["evidence"]["leaf"]["certificate"]["solution"] = [[0, "1"]]
        nodes[-1]["parents"][0]["receipt_sha256"] = _digest(nodes[0])
    check = dict(request=q, action="check", proof=proof)
    refused = await call(server, "composition_solve", check, refuse=Code.REJECTED)
    if number == 59:
        need("incompatible local coefficients" in refused["message"], refused)


async def reviews(server):
    contracts = json.loads(REGISTRY.read_bytes())["contracts"]
    for kind in contracts:
        row = guidance.lookup(server.profile, "review:"+kind)
        args = row["arguments"]
        q = args["request"]
        need(row["tool"] == "composition_solve" and args["action"] == "check"
             and q["objects"][q["subject"]]["kind"] == kind, kind)
        receipt = await call(server, row["tool"], args)
        need(receipt["status"] == "verified" and receipt["formal"] is False
             and _digest(receipt) == row["expected_sha256"], (kind, receipt))
        q["objective"]["scope"] = "altered"
        await call(server, row["tool"], args, refuse=Code.REJECTED)
    print("PASS check-only replay and changed scope for", len(contracts), "subject kinds", flush=True)


async def research_case(server):
    _, catalogue = await enter(server, 60, "case_adapters", "case_adapters")
    proposal = registry.example("case_propose")
    need(catalogue["kind"] == "adapter_catalogue" and catalogue["count"] == len(catalogue["adapters"])
         and proposal["adapter"] in {a["adapter"] for a in catalogue["adapters"]}, "missing adapter")
    inventory = await call(server, "case_summary", registry.example("case_summary"))
    need(inventory["kind"] == "inventory" and inventory["replayed"] is False, inventory)
    piece = await call(server, "case_propose", proposal)
    need(piece["checked"] is True and piece["assumptions"] == [], "case proposal")
    node = dict(proposal, id="proposed", evidence=piece["evidence"], expected_parents=[])
    replay = await call(server, "case_replay", {"nodes":[node]})
    item = replay["nodes"][0]
    need(replay["replayed"] is True and replay["objectives"]["unspecified"] == ["proposed"]
         and item["conclusion"] == piece["conclusion"] and item["conclusion"]["scope"] == "given_initial_state",
         item)
    node["expected_goal_sha256"] = item["goal_sha256"]
    node["goal"]["model"]["initial"] = ["0", "1"]
    changed = await call(server, "case_replay", {"nodes":[node]})
    need(changed["replayed"] is False and changed["nodes"][0]["status"] == "rejected", "stale initial state")


async def policy(server):
    _, goal = await enter(server, 61, "build_goal", "build_goal")
    show = await call(server, "show_goal", {"goal":goal["goal"]})
    need(goal["status"] == "constructed" and show["goalSha256"] == goal["goalSha256"], show)
    plan = await call(server, "plan_proof", dict(registry.example("plan_proof"), goal=goal["goal"]))
    need(plan["status"] == "established" and plan["goalSha256"] == goal["goalSha256"], plan)
    check = dict(goal=goal["goal"], proof=plan["proof"])
    for tool in ("admit_proof", "verify_proof", "verify_native"):
        result = await call(server, tool, check)
        receipt = result["receipt"] if tool == "verify_native" else result
        need(result["status"] == "established" and receipt["goalSha256"] == goal["goalSha256"]
             and receipt["proofSha256"] == plan["proofSha256"]
             and receipt["usedAssumptions" if tool == "verify_native" else "assumptionsUsed"] == [], tool)
        if tool != "admit_proof":
            linear = await call(server, tool, dict(check, policy="linear"))
            need(linear["status"] == "rejected", linear)


async def lean(server):
    args, checked = await enter(server, 62, "verify_proof", "verify_proof")
    exported = await call(server, "lean_export", args)
    manifest = exported["manifest"]
    need(checked["status"] == "established" and exported["status"] == "generated"
         and exported["kernel_checked"] is False and manifest["goalSha256"] == checked["goalSha256"]
         and manifest["proofSha256"] == checked["proofSha256"], "Lean export")
    archive = await call(server, "lean_receipts", {})
    need(archive["status"] == "archive_only" and archive["kernel_checked"] is False, "archive")
    args["goal"]["matrix"] = [["2"]]
    need((await call(server, "verify_proof", args))["status"] == "rejected", "substituted goal")

    # The fresh Lean checks below concern different statements from the exported proof.
    local = await call(server, "lean_replay", registry.example("lean_replay"))
    recurrence = registry.example("lean_recurrence")
    fresh = await call(server, "lean_recurrence", recurrence)
    for result in (local, fresh):
        need(result["status"] == "verified" and result["kernel_checked"] is True
             and result["trust"] == 0 and result["compiler"] and result["source_sha256"]
             and result["axioms"], "kernel replay")
    need(local["group"] == "local" and fresh["scope"] == "all_integer_trajectories"
         and fresh["coefficients"] == recurrence["coefficients"], "different theorem")
    bad = await call(server, "lean_recurrence", dict(recurrence, coefficients=["2", "1"]))
    need(bad["status"] == "rejected" and bad["kernel_checked"] is False, "false recurrence")


async def core(server):
    _, recipe = await enter(server, 63, "core_cookbook", "core_cookbook")
    need(recipe["verified"] is True and recipe["stdout"] == recipe["expected"] == "5/6\n", recipe)
    index = await call(server, "core_contracts", registry.example("core_contracts"))
    key = index["contracts"][0]["id"]
    need(key == "ctr:PLANNED-SCHUR", key)
    result = await call(server, "core_replay", {"contract_id":key})
    need(result["status"] == "passed" and result["contract_id"] == key and result["contracts"] == 1
         and result["tests_passed"] == len(result["tests"]) > 0, result)
    await call(server, "core_replay", {"contract_id":"ctr:FAKE_CONTRACT"}, refuse=Code.INVALID)


async def main():
    if "--source" not in sys.argv:
        configure()
    full = service.Service("full")
    linked = service.Service("solver-composition")
    final = {60:research_case, 61:policy, 62:lean, 63:core}
    for number in range(51, 64):
        if number in GOALS:
            await solver(full, number)
        elif number in COMPOSITIONS:
            await composition(linked, number)
        else:
            await final[number](full)
        print(f"PASS W{number}", flush=True)
    await reviews(linked)


if __name__ == "__main__":
    asyncio.run(main())
