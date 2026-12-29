"""Exercise W01–W28 using the actual full-profile MCP tool workers.

Run with the full installation's interpreter. Add --source to exercise the
checkout under an environment containing the configured native providers.
"""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
if "--source" in sys.argv:
    sys.path.insert(0, str(ROOT/"companions/mcp/src"))

from encabulator_mcp import guidance, registry, service  # noqa: E402
from encabulator_mcp.backends import configure  # noqa: E402
from encabulator_mcp.failures import Code  # noqa: E402


# Assert the mathematical output of the advertised fixture. An unrelated
# calculation that happens to pass schema validation is not sufficient.
CASES = (
    ("exact_arithmetic", "value", "5/6"),
    ("exact_interval", "interval", ["-3", "6"]),
    ("validated_system", "coordinates", [["3/2", "2"]]),
    ("exact_matrix", "solution", ["3", "1"]),
    ("complex_arithmetic", "value", ["0", "1"]),
    ("exact_polynomial", "quotient", ["1", "1"]),
    ("core_hermite", "coefficients", ["1", "2", "3"]),
    ("multivariate_polynomial", "value", "29"),
    ("threshold_determinant", "value", 1),
    ("core_dirichlet", "inverse", ["1", "-1", "-1", "0"]),
    ("linear_solve", "replay.verdict", "inconsistent"),
    ("linear_conflict", "replay.conflict", ["x", "y", "sum"]),
    ("linear_affine_support", "replay.lower_bound", 1),
    ("linear_gap", "replay", {"gap":2, "inherited":1, "new":1}),
    ("linear_smith", "invariant_counts", {"2":1, "6":1, "12":1}),
    ("linear_program", "replay", {"status":"optimal", "value":"1"}),
    ("solver:q_sparse", "shape.rows", 2),
    ("prefix_continuations", "target_possible", False),
    ("discover_recurrence", "coefficients", ["1", "1"]),
    ("native_orbit", "scope", "given_initial_state"),
    ("native_plan_recurrence", "selection", "full_direct_scan"),
    ("native_law_bank", "laws.mixed", ["6", "-5", "1"]),
    ("discover_quotient", "evidence.certificate.value", "12"),
    ("solve_strategy", "result.value", "1"),
    ("adapter:gain_exclusion", "count", 1),
    ("rule90_intersection", "sites", [-11, -9, 9, 11]),
    ("domain:maximum-flow", "result.flows", ["3/2"]),
    ("study_records", "status", "lookup_only"),
)
TOOLS = {"solver:q_sparse":"goal_plan", "adapter:gain_exclusion":"case_adapters",
         "domain:maximum-flow":"domain_call"}
INVALID = {
    1: {"operands":[0.5, "1/3"]},
    2: {"left":[2, -1]},
    3: {"trial":["7/4", 0]},
    4: {"rhs":[7]},
    5: {"right":[0, 0]},
    6: {"other":[0]},
    7: {"nodes":[0, 0]},
    8: {"point":[4]},
    9: {"y":[1]},
    10: {"left":[0, 1, 1]},
    12: {"protected":["absent"]},
    26: {"times":[15, -1]},
}


def need(test, message):
    if not test:
        raise AssertionError(message)


async def call(server, tool, args, *, refuse=False):
    if not refuse:
        registry.model(tool).model_validate(args, strict=True)
    response = await server.dispatch("tools/call", {"name":tool, "arguments":args})
    record = response["structuredContent"]
    need(response["isError"] is refuse, (tool, str(record)[:360]))
    if refuse:
        need(record["mathematical_status"] == "undetermined" and record["tool"] == tool
             and record["code"] in (Code.INVALID, Code.REJECTED, Code.FAILED)
             and not record["message"].startswith("Computation failed."), (tool, record))
    return record


async def linear(server, number, tool, args, result):
    if "certificate" not in result:
        result = await call(server, tool, dict(args, detail=True))
    inputs = {k:deepcopy(a) for k, a in args.items() if k != "detail"}
    if number == 16:
        inputs["matrix"] = inputs.pop("constraints")
    check = dict(inputs, certificate=result["certificate"])
    verified = await call(server, "linear_check", check)
    need(verified["verified"] and verified["replay"] == result["replay"], tool)
    if number == 15:
        inputs["matrix"]["entries"][0][-1] = "1/2"
        await call(server, tool, inputs, refuse=True)
    else:
        if number in (11, 13):
            check["rhs"][0] += 1
        elif number == 14:
            check["S"]["entries"][1][-1] = 1
        else:
            check["objective"].reverse()
        await call(server, "linear_check", check, refuse=True)


async def joint(server, args, plan):
    need("conclusion" not in plan and len(args["goal"]["blocks"]) == 2, "no union")
    result = await call(server, "goal_solve", args)
    need(result["objective_met"] and result["conclusion"]["member"] is False, "lost contradiction")
    node = dict(id="root", adapter="relation_member", goal=deepcopy(args["goal"]),
                objective=args["objective"], evidence=result["evidence"], expected_parents=[],
                expected_goal_sha256=result["goal_sha256"])
    receipt = await call(server, "case_replay", {"nodes":[node]})
    need(receipt["objectives"]["met"] == ["root"], "unverified union")
    node["goal"]["blocks"].pop()
    altered = await call(server, "case_replay", {"nodes":[node]})
    need(not altered["replayed"], "deleting a row retained the original decision")


async def gain(server, result):
    adapter, = result["adapters"]
    need(adapter["adapter"] == "gain_exclusion" and adapter["generator"] == "case_propose", "gain selector")
    goal = json.loads((ROOT/"companions/discovery/examples/gain-exclusion.json").read_bytes())
    proof = await call(server, "case_propose", dict(adapter="gain_exclusion", goal=goal))
    cap = "excess-implies-cap-for-model-d4d6100452fc0ada349e0ede1beac257735db887c675379abf053f52ce78df78"
    need(proof["assumptions"] == [cap] and proof["conclusion"]["gain_at_least"] == "6", "gain premise")
    node = dict(id="gain", adapter="gain_exclusion", goal=goal, evidence=proof["evidence"],
                allowed_assumptions=[cap])
    need((await call(server, "case_replay", {"nodes":[node]}))["replayed"], "conditional gain")
    node["allowed_assumptions"] = []
    need(not (await call(server, "case_replay", {"nodes":[node]}))["replayed"], "withheld cap")


async def exercise(server, number):
    selector, field, expected = CASES[number-1]
    key = f"W{number:02}"
    row = guidance.lookup(server.profile, "workflow:"+key)
    need(row["availability"] in ("ready", "partial") and row["entry"] == selector, (key, row["entry"]))
    entry = guidance.lookup(server.profile, row["entry"])
    tool, args = entry["tool"], entry["arguments"]
    need(tool == TOOLS.get(selector, selector) and tool in row["tools"] and tool in server.names
         and row["calls"][tool]["available"] is True,
         (key, selector, tool))
    read = guidance.lookup(server.profile, "read:"+tool)
    need(read["tool"] == tool and read["read"] and read["next_action"], (key, tool))
    out = await call(server, tool, args)
    value = out
    for part in field.split("."):
        value = value[part]
    need(type(value) is type(expected) and value == expected, (key, field, value))
    if number in INVALID:
        await call(server, tool, dict(args, **INVALID[number]), refuse=True)
    elif number in (11, 13, 14, 15, 16):
        await linear(server, number, tool, args, out)
    elif number == 17:
        await joint(server, args, out)
    elif number == 18:
        other = await call(server, tool, dict(args, target=1860))
        need(other["target_possible"] is True, "only a prefix constraint")
    elif number == 19:
        check = dict(args, coefficients=out["coefficients"])
        need((await call(server, "check_recurrence", check))["status"] == "verified", key)
        check["coefficients"] = ["0", "1"]
        need((await call(server, "check_recurrence", check))["status"] == "rejected", key)
    elif number == 20:
        need(out["status"] == "verified", key)
        bad = await call(server, tool, dict(args, taps=["5", "-5", "1"]))
        need(bad["status"] == "rejected", key)
    elif number == 21:
        transferred = await call(server, tool, dict(args, routing="transfer_first"))
        need(transferred["selection"] == "compatible_filter" and transferred["checked"]
             and transferred["taps"] == out["taps"] and transferred["goal"] == out["goal"],
             "direct and transfer paths must verify the same minimal law")
        bad = await call(server, tool, dict(args, degree_cap=0))
        need(out["checked"] and not bad["checked"], "an insufficient degree is not a proof")
    elif number == 22:
        bad = await call(server, tool, dict(args, laws={"mixed":["5", "-5", "1"]}))
        need(bad["status"] == "rejected", key)
    elif number in (23, 24):
        verifier = "check_quotient" if number == 23 else "check_strategy"
        check = dict(problem=deepcopy(args["problem"]), evidence=out["evidence"])
        if number == 23:
            check["route_evidence"] = out["route_evidence"]
        need((await call(server, verifier, check))["status"] == "accepted", key)
        if number == 23:
            check["problem"]["word"] = [0]
        else:
            check["problem"]["signs"] = ["1", "1"]
        need((await call(server, verifier, check))["status"] == "rejected", key)
    elif number == 25:
        await gain(server, out)
    elif number == 27:
        need(out["domain"] == "maximum-flow" and out["result"]["cut"] == [True, False], key)
        bad = deepcopy(args)
        bad["args"][0]["edges"][0]["capacity"] = "-1"
        await call(server, tool, bad, refuse=True)
    elif number == 28:
        other = await call(server, tool, dict(args, query="no-such-record-999999"))
        need(out["matched"] and other["matched"] == 0 and not other["rows"], key)
    else:
        raise AssertionError("missing control "+key)
    print("PASS", key, selector, flush=True)


async def main():
    if "--source" not in sys.argv:
        configure()
    server = service.Service("full")
    for number in range(1, len(CASES)+1):
        await exercise(server, number)
    # Having a convention converter in a small profile does not make the
    # quotient producer or its verifier available there.
    handoff = guidance.lookup("laws", "workflow:W23")
    need(handoff["availability"] == "other_profile" and not handoff["tools"], "hidden producer")
    target = handoff["handoff"]["profile"]
    need({"discover_quotient","check_quotient"} <= set(registry.advertised(target)), "incomplete handoff")
    await exercise(service.Service(target), 23)


if __name__ == "__main__":
    asyncio.run(main())
