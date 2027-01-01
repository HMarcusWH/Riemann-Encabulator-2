"""Short, profile-scoped help shared by resources, initialization and tool-only clients."""
from copy import deepcopy
import json

from .failures import Code, ToolFailure
from .limits import REQUEST_LIMIT, RESULT_LIMIT
from .registry import advertised, example, group_for

# Always keep the call names separate from the descriptions so a focused
# session can exclude a whole workflow if any of its tools is hidden.
ROUTES = (
    ("One finite goal or a presented family", ("goal_plan", "goal_solve", "case_replay"),
     "Retain the goal and objective before planning. For inline evidence check objectives.complete."),
    ("Finite shtuka geometry and condition discovery", ("shtuka",),
     "Use action=catalogue for examples. Keep the operation and data for independent replay with action=check."),
    ("Several linked premises or integral compression", ("composition_plan", "composition_solve"),
     "Inspect missing obligations. Check the full proof against the retained request. Formal replay requires pinned Lean."),
    ("Generate evidence for a research case", ("case_adapters", "case_propose", "case_replay"),
     "Check generator_access. Reuse the original goal and review assumptions before replay."),
    ("Review supplied evidence", ("case_adapters", "case_replay"),
     "Use the original inputs and expected parents. Distinguish unresolved and conditional nodes."),
    ("A proposed recurrence from samples", ("fit_recurrence",),
     "A sample fit alone gives no law for later terms."),
    ("A recurrence from an exact model", ("discover_recurrence", "check_recurrence"),
     "Keep the original initial state and output map. Report scope and minimality."),
    ("Observable quotient", ("discover_quotient", "check_quotient"),
     "Check the proposed quotient against the original operators and observations."),
    ("Weighted strategy", ("search_strategy", "replay_strategy"),
     "Retain the problem and any weight_runs. An open search is inconclusive."),
    ("Finite strategy", ("solve_strategy", "check_strategy"),
     "Replay the evidence against the original problem."),
    ("Exact linear solution", ("linear_solve", "linear_check"),
     "Set detail=true for an inline certificate. Check it against the original matrix and right-hand side."),
    ("Exact linear constraints", ("linear_conflict",),
     "Report the conflicting rows and the exact minimality claim."),
    ("Analytic estimates", ("prove_analysis", "verify_analysis"),
     "Keep the goal and report the bound with all its hypotheses."),
    ("Analytic dependency graph", ("compose_analysis", "check_analysis_graph"),
     "Retain the graph. Refinement creates a new graph. Report assumptions and unresolved premises."),
    ("Finite proof construction", ("plan_proof", "verify_proof"),
     "Check the returned proof against the retained goal. Preserve assumptions."),
    ("Lean theorem receipts", ("lean_receipts", "lean_replay"),
     "Record the named statement, source revision and kernel status."),
    ("Portable Lean consumer", ("verify_proof", "lean_export"),
     "Export a closed proof with its original goal. Generating source alone gives no kernel verdict."),
    ("Core regression tests", ("core_contracts", "core_replay"),
     "Replay a listed contract. Report the scope of the tested fixtures."),
    ("Domain operations", ("domain_catalog", "domain_call"),
     "Use the listed operation signature and check its domain assumptions."),
    ("Exact arithmetic", ("exact_arithmetic",),
     "Use reduced rational strings such as -3/5. Keep the original operands."),
)
START = {"full": "exact_arithmetic", "solver": "goal_plan", "solver-composition": "composition_plan",
         "analysis": "prove_analysis", "linear": "linear_conflict", "formal": "verify_proof",
         "laws": "discover_recurrence"}


def instructions(profile):
    return (
        f"Active profile {profile}. Call engine_status with guide='start' for starters, guide='workflows' for the task index, "
        f"or guide='{START[profile]}' for an exact example. Use engine_status without arguments "
        "for live backends and limits. Read encabulator://guide or encabulator://examples/{name}. "
        "Use reduced rational strings such as -3/5. Preserve the original goal, domain and assumptions. "
        "Report verification and objective satisfaction separately. A plan, sample fit, open search "
        "or budget stop proves nothing by itself. On errors inspect recovery and use only applicable "
        "fallbacks that preserve the requested claim."
    )


PROJECTIVE = ("projective:81:w1", "projective:81:w2", "projective:81:z",
              "projective:81:projection", "projective:64:z", "projective:64:crossing")


def _projective(guide):
    """Build the actual signed dictionary. Do not copy a claimed optimum into the goal."""
    from .registry import ROOT
    from .solver_composition import _load

    if guide not in PROJECTIVE:
        raise ToolFailure(Code.INVALID, "Unknown projective example. See guide='start'.")
    _, field, key = guide.split(":")
    data = _load(ROOT / "verification/check_projective.py")
    c = data.Complex(int(field))
    matrix = c.matrix()
    if key == "crossing":
        w = {2:3, 17:-3, 27:3, 38:1}
    elif key in ("w1", "w2"):
        w = data.WITNESSES[int(key[1])-1][0]
    else:
        w = data.Z if field == "81" else data.Z64
    scope = "Minimum over the supplied finite-field boundary columns, with rational coefficients."
    if key == "projection":
        # Including one unit vector per base orbit relaxes the possible projected
        # contributions of all foreign columns, even over an infinite extension.
        n = matrix["columns"]
        matrix["entries"].extend([i, n+i, "1"] for i in range(matrix["rows"]))
        matrix["entries"].sort()
        matrix["columns"] += matrix["rows"]
        scope = ("Augmented dictionary [d6 | I]. Its minimum is a lower bound over extensions "
                 "by the one-base-face lemma. A filling in d6 alone gives the upper bound.")
    args = dict(matrix=matrix, rhs=[str(w.get(i, 0)) for i in range(matrix["rows"])],
                detail=True, through_cost=5)
    return args, dict(scope=scope, field_size=c.q, orbit_counts=list(c.dims),
                      review="Check continuation.replay for matched bounds. Send matrix, rhs, the original "
                             "certificate and continuation.evidence as continuation to linear_check.")


def start(profile):
    names = set(advertised(profile))
    routes = [{"task": title, "tools": list(calls), "review": review}
              for title, calls, review in ROUTES if names.issuperset(calls)]
    groups = {}
    for name in sorted(names):
        groups.setdefault(group_for(name), []).append(name)
    data = {"profile": profile, "tools_by_group": groups,
            "limits": {"request_bytes": REQUEST_LIMIT, "worker_result_bytes": RESULT_LIMIT},
            "instructions": instructions(profile), "workflows": routes,
            "example": {"guide": START[profile]},
            "catalogue": {"guide": "workflows", "lookup": "workflow:W01 or journey:J01",
                          "condition_example": "condition:parametric (solver-composition)"},
            "lookup": "Pass a listed tool name as guide to engine_status. Use the returned arguments as a template.",
            "on_error": [
                "Check available_tools and unavailable. A missing producer can still leave a checker usable.",
                "Read the recovery action, blocked reasons and alternative scope. Check the original goal after any reduction.",
                "For offline delivery retain the original input, regenerate the full evidence and compare the digests.",
                "If no applicable route remains, report the missing premise, backend or budget. Do not weaken the goal.",
            ]}
    data["discover"] = {"intent": "find:one coefficient vector for every block",
                        "long_task": {"guide":"find", "query":"Describe the object and claim."},
                        "interpret": "read:<advertised tool>", "journey": "journey:J01"}
    if profile == "laws":
        data["quotient"] = "Reconnect with --profile analysis or full for observable quotients. Keep the operators and original observation."
    if "linear_affine_support" in names:
        data["projective"] = {"guides": list(PROJECTIVE), "tool": "linear_affine_support",
                              "review": "The finite support cost is specific to the supplied dictionary."}
    if "shtuka" in names:
        from .shtuka import describe
        book = describe()
        data["shtuka"] = {
            "lookup": "Use guide='shtuka:<operation>' to get a runnable solve request.",
            "example": {"guide": "shtuka:discover_conditions"},
            "operations": sorted(book["operations"]),
            "review": "The catalogue and check actions work without the native solver. Save operation, data and evidence."}
    if "goal_plan" in names:
        from .research_math import ENERGY_LIMITS, RANK_ROW_LIMIT
        from .solver import BASE
        routes = json.loads((BASE / "data/catalogue.json").read_bytes())["routes"]
        data["solver"] = {
            "lookup": "Use guide='solver:<method>' for a full example. Replace the sample objective before solving a new goal.",
            "automatic": {"guide": "solver:auto_chain_exact",
                          "review": "Omit method for matrix chain.exact in auto mode to try minor_pair then gap_witness."},
            "inline_maxima": {**{kind: {field: limit} for kind, field, limit in ENERGY_LIMITS},
                              "relation.member": {"rank.rows count": RANK_ROW_LIMIT}},
            "methods_by_goal": {g: [r["id"] for r in routes if r["goal"] == g]
                                for g in sorted({r["goal"] for r in routes})}}
    if "composition_plan" in names:
        from .solver_composition import REGISTRY
        data["composition"] = {
            "lookup": "Use guide='composition:<kind>', for example composition:integral_schur.",
            "checker_only": "Use review:<kind> for a separate computational check with a complete original request and proof.",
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
    if guide.startswith("find:"):
        from .workflow_search import search
        return search(profile, guide.removeprefix("find:"))
    if guide.startswith("read:"):
        from .readings import guide as field_map
        return field_map(profile, guide.removeprefix("read:"))
    if guide == "workflows" or guide.startswith(("workflow:", "journey:", "sequence:")):
        from .workflows import lookup as route
        return route(profile, guide)
    if guide == "start":
        return start(profile)
    names = advertised(profile)
    detail = {}
    if guide.startswith("review:") and "composition_solve" in names:
        from .workflows import review
        key = guide.removeprefix("review:")
        fixture = review(key)
        caps = capabilities(profile, ["composition_solve"], subject=key, action="check")["tools"]
        return dict(profile=profile, tool="composition_solve", arguments=fixture["arguments"],
                    capability=caps["composition_solve"], expected_sha256=fixture["expected_sha256"],
                    scope="Computational review example only. Keep the original question and proof together. "
                          "A check result has top-level conclusion and objective_met. Never use this example "
                          "to discharge a formal request.")
    if guide.startswith("shtuka:") and "shtuka" in names:
        from .shtuka import describe
        key = guide.removeprefix("shtuka:")
        entry = describe(key)["operations"][key]
        name, args = "shtuka", deepcopy(entry["example"])
        detail.update(group=entry["group"], operation=key, description=entry["description"])
    elif guide.startswith("projective:") and "linear_affine_support" in names:
        name = "linear_affine_support"
        args, detail = _projective(guide)
    elif guide.startswith("solver:") and "goal_plan" in names:
        from .solver import BASE, describe
        key = guide.removeprefix("solver:")
        automatic = key == "auto_chain_exact"
        if automatic:
            key = "gap_witness"
        entries = json.loads((BASE / "data/catalogue.json").read_bytes())["routes"]
        row = next((r for r in entries if r["id"] == key), None)
        if row is None:
            raise ToolFailure(Code.INVALID, "Unknown solver method. See methods_by_goal with guide='start'.")
        fixture = describe(row["goal"])
        name = "goal_plan"
        args = dict(goal=fixture["examples"][key], objective=fixture["example_objectives"][key],
                    mode="auto", limits=dict(construct_work=10_000_000, replay_work=100_000,
                                             max_bits=65536, max_attempts=2))
        detail["adapter"] = row["adapter"]
        if automatic:
            del args["goal"]["method"]
            args["objective"]["conclusion"] = {"exact": False}
            detail.update(providers=[r for r in entries if r["id"] in ("minor_pair", "gap_witness")],
                          fallback="The two attempts share a budget. In this example one attempt leaves exactness "
                                   "open. The second certifies a gap in the original complex.")
        else:
            detail["provider"] = row
    elif guide.startswith(("analysis:", "graph:")):
        from .analysis_guides import select
        name, args, detail = select(guide, names)
    elif guide.startswith("adapter:") and "case_adapters" in names:
        from .research_math import _engine
        adapter = guide.removeprefix("adapter:")
        if adapter not in _engine().ADAPTERS:
            raise ToolFailure(Code.INVALID, "Unknown adapter. See case_adapters.")
        name, args = "case_adapters", {"adapter":adapter}
        detail.update(review="Inspect generator access and missing dependencies. Preserve the original "
                             "objective, labels and expected parents before independent case replay.")
    elif guide.startswith("domain:") and "domain_call" in names:
        from .domains import domain_catalog
        domain = guide.removeprefix("domain:")
        name, args = "domain_call", domain_catalog(domain)["example"]
        detail.update(operands=domain_catalog(domain)["domains"][domain][args["operation"]])
    elif guide.startswith("condition:") and "composition_plan" in names:
        from .workflows import condition
        key = guide.removeprefix("condition:")
        name, args = "composition_plan", {"request": condition(key)}
        request = args["request"]
        kind = request["objects"][request["subject"]]["kind"]
        detail.update(subject_kind=kind, condition=key,
                      review="Record the formula, equivalence, witnesses and obligations. Apply the checked implication "
                             "separately. Empty means no assignment works, and open is not a disproof."
                             if kind == "parametric" else "Check the actual limit structure. No W vanishing follows.")
    elif guide.startswith("composition:") and "composition_plan" in names:
        from .solver_composition import describe
        key = guide.removeprefix("composition:")
        book = describe()
        if key not in book["examples"]:
            raise ToolFailure(Code.INVALID, "Unknown composition kind. See composition.kinds with guide='start'.")
        name, args = "composition_plan", {"request": book["examples"][key]}
        matches = [r for r in book["rules"] if r["kind"] == key]
        detail.update(contract=book["contracts"][key],
                      rules=list(dict.fromkeys(r["rule"] for r in matches)),
                      strategies=[{k: r[k] for k in ("rule", "strategy", "requires")} for r in matches])
        if key == "variable_lag":
            detail.update(
                alternate_subject={"kind":"variable_lag", "ring":"Z", "model":"growing_cyclic_v1",
                                   "rank":"n+1", "relation":"2", "assembly":"product", "diagonal":"1"},
                alternate_instructions="Replace the whole subject before planning a new request. "
                    "Each level is a product of n+1 cyclic groups of order two. "
                    "The lag extends the previous vector by a zero coordinate. "
                    "Diagonal 1 gives a filtered inverse and a three-term elimination. "
                    "Diagonal 0 fails at the initial quotient. Retain the original request for check.")
        if key == "contracted_convergence":
            detail.update(search="Zero prescribed pivot rank allows a new minor when the first "
                "residual is outside the delayed model. A positive prescribed rank fixes the pivot. "
                "Inspect trace for backtrack, remaining budgets and the actual pivot. If a stop "
                "contains a checkpoint, use action=resume with only the limits changed. An atomic "
                "operation may stop before spending an attempt. Retry it with a sufficient budget.")
        if key in book["integral_families"]:
            detail.update(subject_guide=book["integral_families"][key],
                          interpretation="The verification concerns the original request. Read conclusion.status. "
                                         "Only certified establishes the positive objective. Preserve the obstruction "
                                         "scope, and leave an unknown result open.")
        if key == "parametric":
            from .workflows import CONDITIONS
            detail.update(examples=["condition:"+k for k in CONDITIONS if k != "whole_limit"],
                          interpretation="Read equivalence before using the converse. Check each assignment separately "
                                         "with composition.py specialize. Shift, shear and the source differential have Lean translators.")
        if key == "integral_schur":
            detail.update(integral_schur=book[key],
                          interpretation="Read verification.conclusion. Cancellation and original image membership "
                                         "are separate. Transport preserves obstructions without proving vanishing.")
    elif guide in {"linked:J09", "linked:J10", "linked:J11"} and "linked_review" in names:
        from .solver_composition import REGISTRY
        from .workflows import review
        journey = guide.split(":")[1]
        key = {"J09":"common_window", "J10":"strip_transfer", "J11":"pole_obstruction"}[journey]
        fixture = review(key)["arguments"]
        rule, = [r for r in json.loads(REGISTRY.read_bytes())["rules"] if r["kind"] == key]
        req = fixture["request"]
        if (rule["rule"] != key+"_v1" or req["objects"][req["subject"]]["kind"] != key
                or req["objective"]["required_rule"] != rule["rule"]):
            raise ToolFailure(Code.REJECTED, "Misdirected linked proof.")
        q = dict(format="encabulator/linked-question-v3", journey=journey,
                 requested_link=rule["rule"], request=req, roles=[slot[0] for slot in rule["slots"]],
                 arithmetic="encabulator/calculus-v1/outward-rational",
                 max_evidence_bytes=req["limits"]["max_result_bytes"])
        args = dict(question=q, proof=fixture["proof"])
        name = "linked_review"
        detail.update(scope="Keep the original question separate. A stopped receipt has no root verdict. "
                            "Inspect verification.objective_met and obligations after full review.")
    elif guide == "linked:J07" and "linked_review" in names:
        from .solver_composition import ROOT
        path = ROOT / "companions/solver/examples/linked/J07.json"
        if not path.is_file():
            raise ToolFailure(Code.UNAVAILABLE, "Missing installed J07 support example.")
        args = json.loads(path.read_bytes())
        q = args["question"]
        if (q.get("format"), q.get("journey"), q.get("requested_link")) != (
                "encabulator/linked-question-v2", "J07", "lp_to_support"):
            raise ToolFailure(Code.REJECTED, "Misdirected J07 support example.")
        name = "linked_review"
        detail.update(scope="Feasible signed support. Minimality needs separate exclusion evidence.")
    elif guide in names:
        name, args = guide, deepcopy(example(guide))
    else:
        if guide.startswith(("composition:", "review:", "condition:", "linked:")) or guide in {"composition_plan", "composition_solve"}:
            remedy = "Reconnect with --profile solver-composition."
        elif guide.startswith(("solver:", "shtuka:")) or guide in advertised("full"):
            remedy = "Reconnect with --profile full."
        else:
            remedy = "Choose a listed tool or a selector from guide='start'."
        raise ToolFailure(Code.INVALID, "Unknown or unadvertised guide. " + remedy)
    selected = {name}
    subject_kind = args.get("operation") if name == "shtuka" else None
    if name in ("goal_plan", "goal_solve"):
        selected.update(("goal_plan", "goal_solve", "case_replay"))
    if name in ("composition_plan", "composition_solve"):
        selected.update(("composition_plan", "composition_solve"))
        q = args["request"]
        subject_kind = q["objects"][q["subject"]]["kind"]
        detail["stored_example"] = dict(
            guide="review:" + subject_kind, action="check",
            scope="Separate computational example with its own request and proof. "
                  "Never substitute it for another question or a formal obligation.")
    caps = capabilities(profile, selected, subject=subject_kind,
                        shtuka_data=args.get("data") if name == "shtuka" else None)["tools"]
    if name == "shtuka":
        detail.update(actions=caps[name]["actions"],
                      follow_up="Save the operation and data from the solve request. Pass both with action=check "
                                "and the returned evidence. Read evidence.result for the decision, obstructions "
                                "and open obligations. A verified result can be negative.")
    if name == "linear_solve":
        detail.update(follow_up="Set detail=true to request the certificate. If inline, pass it to linear_check "
                                "with the original matrix and rhs. If certificate_omitted is present, use encabulator-linear with --out.")
    if name == "case_propose":
        detail.update(follow_up="Replay inline evidence with the original goal and authorized assumptions. "
                                "For checked offline delivery use delivery.route with both returned digests. "
                                "Without a checked receipt the recovery command cannot generate a new result.")
    if name in {"goal_plan", "goal_solve"}:
        detail.update(
            adapter=detail.get("adapter", "relation_member"),
            offline_plan=caps["goal_plan"]["offline_route"],
            offline_solve=caps["goal_solve"]["offline_route"],
            offline_check=caps["case_replay"]["offline_route"],
            follow_up="Pass identical arguments to goal_plan and goal_solve. An open answer leaves the question unsettled. "
                      "For checked inline evidence call case_replay with one node containing id, adapter, retained goal, "
                      "retained objective, expected_parents=[], and evidence. Check objectives.complete. "
                      "For offline delivery regenerate the full answer and compare digests before replay.",
            objective="The example objective belongs to the example inputs. Set your own success criterion in advance.")
    if name in {"composition_plan", "composition_solve"}:
        from .solver_composition import supports_formal, lean_runtime
        request = args["request"]
        formal = bool(request["objective"].get("formal"))
        translated = supports_formal(request)
        runtime = caps["composition_solve"]
        child = subject_kind in ("lag_tail", "integral_moment_lift")
        lean = " --lean /installed/lean" if child or (formal and translated) else ""
        follow_up = (
            "Plan first and inspect missing obligations. For inline delivery call composition_solve, then send "
            "action='check', the retained request and full proof. Check verification.status and objective_met "
            "independently. For offline delivery regenerate the full proof before checking."
        )
        ready = bool((translated or child) and lean_runtime())
        if child:
            detail["formal_child"] = True
            follow_up += " Both solve and check require pinned Lean for the mandatory inherited premise."
        if formal and not ready:
            follow_up = "Keep formal=true. Check formal_instance and install the matching compiler and modules before solve or review."
        detail.update(
            actions=runtime["actions"],
            request_actions={op: enabled and (not (formal or child) or ready) for op, enabled in runtime["actions"].items()},
            formal=formal, formal_translator=translated, follow_up=follow_up,
            offline_plan=caps["composition_plan"]["offline_route"],
            offline_solve=runtime["offline_route"] + lean,
            offline_check=runtime["offline_check"] + lean,
            formal_delivery="Check the plan for missing formal_instance. An offline retry cannot supply a missing "
                            "translator. A computational replay cannot satisfy a formal objective.")
    return {"profile": profile, "tool": name, "arguments": args, "capability": caps[name], **detail}
