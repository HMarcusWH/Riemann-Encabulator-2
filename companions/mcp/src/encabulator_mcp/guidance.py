"""Short, profile-scoped help shared by resources, initialization and tool-only clients."""
from copy import deepcopy
import json

from .failures import Code, ToolFailure
from .registry import advertised, example

# Always keep the call names separate from the descriptions so a focused
# session can exclude a whole workflow if any of its tools is hidden.
ROUTES = (
    ("One finite goal or a presented family", ("goal_plan", "goal_solve", "case_replay"),
     "Retain the goal and objective before planning. For inline evidence check objectives.complete."),
    ("Several linked premises or integral compression", ("composition_plan", "composition_solve"),
     "Retain request. Solve, then use action check with that request and the entire proof."),
    ("Review supplied evidence", ("case_adapters", "case_replay"),
     "Use the original inputs and expected parents. Distinguish unresolved and conditional nodes."),
    ("A proposed recurrence from samples", ("fit_recurrence",),
     "A sample fit alone gives no law for later terms."),
    ("A recurrence from an exact model", ("discover_recurrence", "check_recurrence"),
     "Keep the original initial state and output map. Report scope and minimality."),
    ("Exact linear constraints", ("linear_conflict",),
     "Report the conflicting rows and the exact minimality claim."),
    ("Analytic estimates", ("prove_analysis", "verify_analysis"),
     "Keep the goal and report the bound with all its hypotheses."),
    ("Finite proof construction", ("plan_proof", "verify_proof"),
     "Check the returned proof against the retained goal. Preserve assumptions."),
    ("Lean theorem receipts", ("lean_receipts", "lean_replay"),
     "Record the named statement, source revision and kernel status."),
    ("Exact arithmetic", ("exact_arithmetic",),
     "Use reduced rational strings such as -3/5. Keep the original operands."),
)
START = {"full": "exact_arithmetic", "solver": "goal_plan", "solver-composition": "composition_plan",
         "analysis": "prove_analysis", "linear": "linear_conflict", "formal": "verify_proof",
         "laws": "discover_recurrence"}


def instructions(profile):
    return (
        f"Active profile {profile}. Call engine_status with guide='start' for workflows, "
        f"or guide='{START[profile]}' for an exact example. Use engine_status without arguments "
        "for live backends and limits. Read encabulator://guide or encabulator://examples/{name}. "
        "Use reduced rational strings such as -3/5. Preserve the original goal, domain and assumptions. "
        "Report verification and objective satisfaction separately. A plan, sample fit, open search "
        "or budget stop proves nothing by itself. On errors inspect recovery and use only applicable "
        "fallbacks that preserve the requested claim."
    )


def start(profile):
    names = set(advertised(profile))
    routes = [{"task": title, "tools": list(calls), "review": review}
              for title, calls, review in ROUTES if names.issuperset(calls)]
    data = {"profile": profile, "instructions": instructions(profile), "workflows": routes,
            "example": {"guide": START[profile]},
            "lookup": "Pass a listed tool name as guide to engine_status. Use the returned arguments as a template.",
            "on_error": [
                "Check available_tools and unavailable. A missing producer can still leave a checker usable.",
                "Read the recovery action, blocked reasons and alternative scope. Check the original goal after any reduction.",
                "For offline delivery retain the original input, regenerate the full evidence and compare the digests.",
                "If no applicable route remains, report the missing premise, backend or budget. Do not weaken the goal.",
            ]}
    if "goal_plan" in names:
        from .solver import BASE
        routes = json.loads((BASE / "data/catalogue.json").read_bytes())["routes"]
        data["solver"] = {
            "lookup": "Use guide='solver:<method>' for a full example. Replace the sample objective before solving a new goal.",
            "methods_by_goal": {g: [r["id"] for r in routes if r["goal"] == g]
                                for g in sorted({r["goal"] for r in routes})}}
    if "composition_plan" in names:
        from .solver_composition import REGISTRY
        data["composition"] = {
            "lookup": "Use guide='composition:<kind>', for example composition:integral_schur.",
            "kinds": sorted(json.loads(REGISTRY.read_bytes())["contracts"]),
            "integral": {"integral_schur": "Independent weighted cochain blocks",
                         "causal_complex": "Interacting periods with finite lag",
                         "presented_map": "Relations, torsion, lifting and splitting",
                         "integral_tower": "Stabilization and derived limits of cyclic towers"},
            "review": "actions.check may work when actions.solve is unavailable. Formal replay is offline."}
    else:
        data["other_profile"] = "For linked proofs and integral compression reconnect with --profile solver-composition."
    return data


def lookup(profile, guide):
    """Only indexed names select data. Never treat a caller's string as a path or URI."""
    from .service import capabilities
    if guide == "start":
        return start(profile)
    names = advertised(profile)
    detail = {}
    if guide.startswith("solver:") and "goal_plan" in names:
        from .solver import BASE, describe
        key = guide.removeprefix("solver:")
        entries = json.loads((BASE / "data/catalogue.json").read_bytes())["routes"]
        row = next((r for r in entries if r["id"] == key), None)
        if row is None:
            raise ToolFailure(Code.INVALID, "Unknown solver method. See methods_by_goal with guide='start'.")
        fixture = describe(row["goal"])
        name = "goal_plan"
        args = dict(goal=fixture["examples"][key], objective=fixture["example_objectives"][key],
                    mode="auto", limits=dict(construct_work=10_000_000, replay_work=100_000,
                                             max_bits=65536, max_attempts=2))
        detail.update(provider=row, adapter=row["adapter"])
    elif guide.startswith("composition:") and "composition_plan" in names:
        from .solver_composition import describe
        key = guide.removeprefix("composition:")
        book = describe()
        if key not in book["examples"]:
            raise ToolFailure(Code.INVALID, "Unknown composition kind. See composition.kinds with guide='start'.")
        name, args = "composition_plan", {"request": book["examples"][key]}
        detail.update(contract=book["contracts"][key],
                      rules=[r["rule"] for r in book["rules"] if r["kind"] == key])
        if key in book["integral_families"]:
            detail.update(subject_guide=book["integral_families"][key],
                          interpretation="The verification concerns the original request. Read conclusion.status. "
                                         "Only certified establishes the positive objective. Preserve the obstruction "
                                         "scope, and leave an unknown result open.")
        if key == "integral_schur":
            detail.update(integral_schur=book[key],
                          interpretation="Read verification.conclusion. Cancellation and original image membership "
                                         "are separate. Transport preserves obstructions without proving vanishing.")
    elif guide in names:
        name, args = guide, deepcopy(example(guide))
    else:
        if guide.startswith("composition:") or guide in {"composition_plan", "composition_solve"}:
            remedy = "Reconnect with --profile solver-composition."
        elif guide.startswith("solver:") or guide in advertised("full"):
            remedy = "Reconnect with --profile full."
        else:
            remedy = "Choose a listed tool or a selector from guide='start'."
        raise ToolFailure(Code.INVALID, "Unknown or unadvertised guide. " + remedy)
    caps = capabilities(profile)["tools"]
    if name in {"goal_plan", "goal_solve"}:
        detail.update(
            adapter=detail.get("adapter", "relation_member"),
            follow_up="Pass identical arguments to goal_plan and goal_solve. An open answer leaves the question unsettled. "
                      "For checked inline evidence call case_replay with one node containing id, adapter, retained goal, "
                      "retained objective, expected_parents=[], and evidence. Check objectives.complete.",
            objective="The example objective belongs to the example inputs. Set your own success criterion in advance.")
    if name in {"composition_plan", "composition_solve"}:
        detail.update(
            actions=caps["composition_solve"]["actions"],
            formal=bool(args["request"]["objective"].get("formal")),
            follow_up="Plan first. For computational replay send request to composition_solve, then send action='check', "
                      "the retained request and full proof. Check verification.status and objective_met independently.",
            offline_solve=caps["composition_solve"]["offline_route"],
            offline_check=caps["composition_solve"]["offline_check"],
            formal_delivery="Only use formal=true for supported subjects. Check the plan for formal_instance "
                                "before appending --lean /installed/lean to both offline commands.")
    return {"profile": profile, "tool": name, "arguments": args, "capability": caps[name], **detail}
