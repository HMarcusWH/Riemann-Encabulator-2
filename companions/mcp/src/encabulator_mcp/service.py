"""Static MCP catalogue, portable examples, guided workflows and call dispatch."""
import asyncio
import inspect
import json
import sys

from . import __version__, fallbacks, guidance, recovery, studies
from .backends import available
from .limits import CLIENT_RESERVE, MESSAGE_LIMIT
from .failures import Code, ToolFailure
from .registry import ROOT, TOOLS, advertised, backend_for, example, group_for, modules, specification
from .worker import PARALLEL_WORKERS, REQUEST_LIMIT, RESULT_LIMIT, TIMEOUT, deadline, execute

INFO = {"name": "riemann-encabulator", "title": "Riemann Encabulator 2", "version": __version__}
CAPABILITIES = {"tools": {}, "resources": {}, "prompts": {}, "completions": {}}
KITS = {
    "shtuka": "Finite absolute shtukas and independent review",
    "archive": "Recurrence ambiguity and prior experiments",
    "finite": "Finite stability and the cache correction",
    "graphs": "Signed counts on stacks of cycles",
    "overlap": "Rule 90 intersections and spectra",
    "spectral": "Minimum rank with positive leakage",
    "stability": "Sharp stability and unrestricted lengths",
}
PROMPTS = {
    "resume_investigation": (
        {"engine_status"},
        "Resume a retained case at its next unchecked obligation.",
        "Call engine_status with guide='workflow:W60'. Ask for the original question, independent "
        "expectation, proof location, remaining work and open obligations. Check identities and ordered "
        "parents before continuing. Preserve the formal requirement and the original budget. "
        "When only a summary survives, stop and request the full evidence."),
    "review_solver": (
        {"engine_status", "goal_plan", "goal_solve", "case_replay"},
        "Check whether one set of coefficients satisfies two blocks.",
        "Get the goal_plan example from engine_status with guide='goal_plan'. Retain the arguments. "
        "Check availability before using goal_plan and goal_solve with the same arguments. "
        "For inline evidence use the adapter from the guide and the original goal and objective in "
        "case_replay. Report the membership answer separately from whether the decision was verified. "
        "If construction is unavailable, demonstrate only the separate case_replay example."),
    "first_calculation": (
        {"exact_arithmetic", "rule90_intersection"},
        "Run an exact sum and check a known intersection.",
        "Use exact_arithmetic to add 1/2 and 1/3. Then use rule90_intersection at times "
        "15, 23 and 27. Report the exact sum and shared sites with the seed assumptions."),
    "audit_proof": (
        {"plan_proof", "verify_proof"},
        "Construct and independently check a finite proof.",
        "Read encabulator://examples/plan_proof. Retain the goal before making the call. "
        "For an established result, send the proof and retained goal to verify_proof. "
        "Change only the goal entry from 1 to 2, rerun verification and explain why rejection "
        "of this proof leaves the changed mathematical question open. If Node is unavailable "
        "start with the proof and independent goal from encabulator://examples/verify_proof."),
    "discover_law": (
        {"fit_recurrence", "discover_recurrence", "check_recurrence", "forecast_recurrence"},
        "Compare a proposed sequence law with a checked model recurrence.",
        "Use the examples for fit_recurrence and discover_recurrence, then check_recurrence "
        "against the original model and forecast_recurrence with the resulting seed. "
        "Say exactly what comes from samples and what is established for the model."),
    "challenge_pairwise": (
        {"rule90_intersection", "graph_stack"},
        "Contrast joint Rule 90 intersections with a graph obstruction.",
        "Check each pair and the triple 15,23,27 with rule90_intersection. With graph_stack "
        "test all pairs and then the triple of masks 5,199,341 at width 11. "
        "Report the witness, then read the overlap and graphs resources for proof scope."),
}


STARTERS = {
    "solver-composition": ("composition_plan", "Save the request. Call composition_solve and use its check action on the full proof."),
    "solver": ("goal_plan", "Keep the question fixed. Call goal_solve then case_replay and compare objectives."),
    "linear": ("linear_conflict", "Identify the conflicting rows and explain the minimality claim."),
    "analysis": ("prove_analysis", "Explain the resulting bound and any assumptions still required."),
    "laws": ("discover_recurrence", "Describe the law, its initial state scope and minimality."),
    "formal": ("verify_proof", "State the independent goal and the result of the replay."),
}


def prompts(profile, names):
    """Offer only workflows whose calls are advertised in this session."""
    names = set(names)
    active = {name: (title, text) for name, (calls, title, text) in PROMPTS.items() if calls <= names}
    if profile in STARTERS:
        tool, task = STARTERS[profile]
        if tool in names:
            active["first_calculation"] = (
                f"Run a checked example with {tool}.",
                f"Call {tool} with the arguments from encabulator://examples/{tool}. {task}")
    if "composition_plan" in names and "composition_solve" in names:
        active["compare_assemblies"] = (
            "Test one interacting complex on a completion and on a direct sum.",
            "Call engine_status with the start guide, then request the causal complex guide under composition. "
            "Save the supplied strong convergence question. Use composition_plan then composition_solve "
            "and replay with its check action. Compare with a separately retained direct sum request. "
            "Attribute projected Smith data only to the quotient. Compare with objective='compression' on the "
            "direct sum. Distinguish the failed pivot from the proof of incompleteness. "
            "If no applicable proof exists leave that objective open.")
        active["compress_integral"] = (
            "Cancel integral pairs and check for torsion.",
            "Read the integral Schur example in encabulator://composition/v1. Wrap it in the request field. "
            "Save that original request. Check engine_status, call composition_plan and composition_solve, "
            "then repeat composition_solve with action check, the saved request and complete proof. "
            "Report the residual matrix, the number of cancelled pairs and image membership separately. "
            "Explain what is preserved and which convergence hypotheses remain.")
    return active


class RPCError(Exception):
    def __init__(self, code, message, data=None, status=400):
        super().__init__(message)
        self.error = {"code": code, "message": message}
        if data is not None:
            self.error["data"] = data
        self.status = status


def _availability(profile):
    status = available()
    if profile == "solver-composition":
        from .solver_composition import readiness
        status.update(readiness(status))
    return status


def _shtuka_capability(status, action=None, operation=None, *, data=None, identity=False):
    """Report scoped readiness. No producer launches for a replay-only request."""
    from . import shtuka
    from .shtuka_pipeline import action_scope, formal_ready
    ids = shtuka.identities() if identity else None
    producer = None
    if action in (None, "solve", "compose") and status.get("native"):
        producer = shtuka.producer_identity(ids)
        if identity:
            ids["producer"] = producer
    solve = bool(producer and producer["compatible"])
    evaluate, join = action_scope(operation, data)
    review = compose = False
    if join and action in (None, "compose", "review", "evaluate") and formal_ready():
        from .solver_composition import readiness
        build = solve and action in (None, "compose")
        checks = status if "composition checker" in status else readiness(status, action=None if build else "check")
        review = checks["composition checker"]
        compose = build and checks["composition producer"]
    result = {"actions": dict(catalogue=True, solve=solve, check=True, plan=True,
                              evaluate=evaluate, compose=compose, review=review),
              "evaluate_composed": evaluate and review,
              "scope_note": "Evaluate uses finite page evidence. Composed evidence requires review. "
                            "Composition also depends on the checked handoffs and schedules for these inputs."}
    if identity:
        result["identity"] = ids
    return result


def runtime(profile="full"):
    status = _availability(profile)
    implementations = modules()
    names = advertised(profile)
    active = {group_for(name) for name in names}
    groups = {key: [] for key in implementations if key in active}
    missing = {}
    base = 0
    for name in names:
        group = group_for(name)
        backend = backend_for(name)
        ready = status[backend]
        if backend == "base":
            base += 1
        groups[group].append({"name": name, "requires": backend, "available": ready,
                              "seconds": deadline(name), "recovery_check": recovery.CHECKS[name]})
        if name == "composition_solve":
            groups[group][-1]["actions"] = {"solve": ready, "check": status["composition checker"]}
        if name == "shtuka":
            groups[group][-1].update(_shtuka_capability(status))
        if not ready:
            missing[name] = backend
    return {
        "server": INFO, "python": sys.version.split()[0],
        "node_on_path": status["Node.js 22+"],
        "native_configured": status["native"],
        "verifier_configured": status["ENCABULATOR_VERIFIER"],
        "stability_dependencies": status["NumPy and SciPy"],
        "backends": status, "groups": groups, "unavailable": missing,
        "study_collections": studies.readable_collections(),
        "available_tools": sorted(set(names) - set(missing)), "ready": not missing,
        "profile": {"name": profile, "advertised": len(names), "implemented": len(TOOLS),
                    "base": base, "available": len(names) - len(missing),
                    "prompts": sorted(prompts(profile, names)),
                    "note": "a tool outside the profile is implemented but not advertised or accepted"},
        "limits": {"request_bytes": REQUEST_LIMIT, "worker_result_bytes": RESULT_LIMIT,
                   "message_bytes": MESSAGE_LIMIT, "client_envelope_reserve": CLIENT_RESERVE,
                   "worker_seconds": TIMEOUT, "parallel_workers": PARALLEL_WORKERS},
        "instructions": guidance.instructions(profile),
        # Narrow profiles include the portable target of every advertised fallback.
        "fallback_routes": fallbacks.catalogue() if profile == "full" else
        [dict(route, advertised=route["tool"] in names) for route in fallbacks.catalogue() if route["source"] in names],
        "recovery_actions": {code: {"action": action, "instruction": instruction}
                             for code, (action, instruction) in recovery.ACTIONS.items()},
    }


def capabilities(profile="full", names=None, *, subject=None, action=None, shtuka_data=None):
    """A compact summary per advertised tool: backend, scope, limits, its check and offline route."""
    from . import outputs
    offline = recovery.offline_routes()
    if names is None:
        names = advertised(profile)
        status = _availability(profile)
    else:
        names = sorted(set(names).intersection(advertised(profile)))
        selected = {backend_for(n) for n in names}
        if "shtuka" in names and action in (None, "solve", "compose"):
            selected.add("native")
            if action != "solve":
                selected.add("native solver")
        composition = selected.intersection({"composition planner", "composition producer"})
        if composition and action != "check":
            selected.add("native")
            if "composition producer" in composition and action != "plan":
                selected.add("native solver")
        status = available(selected)
        if composition:
            from .solver_composition import readiness
            status.update(readiness(status, subject, action))
    if profile == "solver-composition":
        from .solver_composition import OFFLINE_PLAN, OFFLINE_SOLVE
        offline.update(composition_plan=OFFLINE_PLAN, composition_solve=OFFLINE_SOLVE)
    tools = {}
    for name in names:
        backend = backend_for(name)
        doc = " ".join((inspect.getdoc(TOOLS[name]) or name).split("\n\n")[0].split())
        # Preserve wrapped descriptions while keeping the capability list compact.
        doc = doc.split(". ",1)[0].rstrip(".")+"."
        tools[name] = {"group": group_for(name), "requires": backend, "available": status[backend],
                       "scope": doc, "seconds": deadline(name), "check": recovery.CHECKS[name],
                       "typed_output": name in outputs.SCHEMAS,
                       "offline_route": offline.get(name)}
        if name == "composition_solve":
            from .solver_composition import OFFLINE_CHECK
            tools[name]["actions"] = {"solve": status[backend], "check": status["composition checker"]}
            tools[name]["offline_check"] = OFFLINE_CHECK
        if name == "shtuka":
            tools[name].update(_shtuka_capability(status, action, subject, data=shtuka_data, identity=True))
    return {"profile": profile, "limits": {"request_bytes": REQUEST_LIMIT, "worker_result_bytes": RESULT_LIMIT,
                   "message_bytes": MESSAGE_LIMIT, "client_envelope_reserve": CLIENT_RESERVE,
                                           "parallel_workers": PARALLEL_WORKERS}, "tools": tools}


def resources():
    return [{"uri": "encabulator://workflows", "name": "Workflow and journey index",
             "mimeType": "application/json"},
            {"uri": "encabulator://guide", "name": "Choose a workflow and check its result",
             "mimeType": "application/json"},
            {"uri": "encabulator://catalog", "name": "Capabilities, requirements and limits",
             "mimeType": "application/json"},
            {"uri": "encabulator://capabilities", "name": "Compact capability summary of the advertised tools",
             "mimeType": "application/json"}] + [
        {"uri": "encabulator://kits/" + key, "name": title, "mimeType": "text/markdown"}
        for key, title in KITS.items()
    ]


def not_advertised(name, profile):
    return RPCError(-32602, f"{name} is implemented but not advertised in the {profile} profile",
                    {"profile": profile, "implemented": True, "advertised": False,
                     "remedy": "restart the server with --profile " + ("full" if name in advertised() else "solver-composition")})


def read_resource(uri, profile="full"):
    if uri == "encabulator://guide":
        data = guidance.start(profile)
    elif uri == "encabulator://workflows":
        data = guidance.lookup(profile, "workflows")
    elif uri.startswith("encabulator://workflows/"):
        from .failures import ToolFailure
        key = uri.removeprefix("encabulator://workflows/")
        try:
            data = guidance.lookup(profile, ("journey:" if key.startswith("J") else "workflow:") + key)
        except ToolFailure as exc:
            raise RPCError(-32602, "Unknown workflow") from exc
    elif uri == "encabulator://catalog":
        data = runtime(profile)
    elif uri == "encabulator://capabilities":
        data = capabilities(profile)
    elif uri == "encabulator://composition/v1":
        if "composition_plan" not in advertised(profile):
            raise not_advertised("composition_plan", profile)
        from .solver_composition import describe
        data = describe()
    elif uri.startswith("encabulator://solver/v1/"):
        if "goal_plan" not in advertised(profile):
            raise not_advertised("goal_plan", profile)
        from .solver import describe
        data = describe(uri.removeprefix("encabulator://solver/v1/"))
        if not data:
            raise RPCError(-32602, "Unknown solver goal")
    elif uri.startswith("encabulator://examples/"):
        name = uri.removeprefix("encabulator://examples/")
        modules()
        if name not in TOOLS:
            raise RPCError(-32602, "Unknown example")
        if name not in advertised(profile):
            raise not_advertised(name, profile)
        data = example(name)
    elif uri.startswith("encabulator://kits/") and (key := uri.removeprefix("encabulator://kits/")) in KITS:
        return {"uri": uri, "mimeType": "text/markdown",
                "text": (ROOT / "research/kits" / key / "README.md").read_text(encoding="utf-8")}
    else:
        raise RPCError(-32602, "Unknown resource")
    return {"uri": uri, "mimeType": "application/json", "text": json.dumps(data, indent=2)}


def _completion(names):
    return {"completion": {"values": names[:100], "total": len(names), "hasMore": len(names) > 100}}


class Service:
    def __init__(self, profile="full", *, queue=False):
        if type(queue) is not bool:
            raise ValueError("queue must be a boolean")
        self.queue_capacity = 2 if queue else 0
        self.waiting = 0
        self.slots = asyncio.Semaphore(PARALLEL_WORKERS)
        self.resource_probes = {}
        self.profile = profile
        self.names = advertised(profile)
        self.prompts = prompts(profile, self.names)
        self.listed = [specification(name) for name in self.names]

    async def dispatch(self, method, params):
        if method == "ping":
            return {}
        if method in {"tools/list", "prompts/list", "resources/list", "resources/templates/list"}:
            if "cursor" in params:
                raise RPCError(-32602, "No cursor was issued")
        if method == "tools/list":
            return {"tools": self.listed}
        if method == "resources/list":
            listed = resources()
            if "composition_plan" in self.names:
                listed.append({"uri": "encabulator://composition/v1", "mimeType": "application/json",
                               "name": "Composition contracts, rule prerequisites, leaf adapters and examples"})
            return {"resources": listed}
        if method == "resources/templates/list":
            templates = [
                {"uriTemplate": "encabulator://workflows/{id}", "name": "Mathematical workflow",
                 "description": "Use a W, F or J ID from the workflow index.", "mimeType": "application/json"},
                {"uriTemplate": "encabulator://examples/{name}", "name": "Example tool arguments",
                 "description": "Use a name from tools/list.", "mimeType": "application/json"}]
            if "goal_plan" in self.names:
                templates.append({"uriTemplate": "encabulator://solver/v1/{kind}", "mimeType": "application/json",
                                  "name": "Solver prerequisites and examples",
                                  "description": "Use a goal kind from case_adapters, such as relation.member."})
            return {"resourceTemplates": templates}
        if method == "completion/complete":
            if "cursor" in params:
                raise RPCError(-32602, "Completion uses narrower prefixes and has no cursor.")
            ref, arg = params.get("ref"), params.get("argument")
            if (isinstance(ref,dict) and ref.get("type") == "ref/resource"
                    and ref.get("uri") == "encabulator://workflows/{id}" and isinstance(arg,dict)
                    and arg.get("name") == "id" and isinstance(arg.get("value"),str)):
                index = guidance.lookup(self.profile, "workflows")
                names = sorted(k for category in ("workflows","journeys","other_profiles")
                               for k in index[category] if k.startswith(arg["value"].upper()))
                return _completion(names)
            if ("goal_plan" in self.names and isinstance(ref, dict) and ref.get("type") == "ref/resource"
                    and ref.get("uri") == "encabulator://solver/v1/{kind}" and isinstance(arg, dict)
                    and arg.get("name") == "kind" and isinstance(arg.get("value"), str)):
                from .solver import BASE
                names = sorted({row["goal"] for row in json.loads((BASE / "data/catalogue.json").read_bytes())["routes"]
                                if row["goal"].startswith(arg["value"])})
                return _completion(names)
            if (not isinstance(ref, dict) or ref.get("type") != "ref/resource"
                    or ref.get("uri") != "encabulator://examples/{name}"
                    or not isinstance(arg, dict) or arg.get("name") != "name"
                    or not isinstance(arg.get("value"), str)):
                raise RPCError(-32602, "Expected the example resource and name argument")
            names = [name for name in self.names if name.startswith(arg["value"])]
            return _completion(names)
        if method == "resources/read":
            if not isinstance(params.get("uri"), str):
                raise RPCError(-32602, "Expected resource URI")
            uri = params["uri"]
            # These resources probe external runtimes. Coalesce only active reads
            # of the same view. A cancelled client must not cancel other readers.
            if uri in {"encabulator://catalog", "encabulator://capabilities"} or uri.startswith("encabulator://workflows/"):
                probe = self.resource_probes.get(uri)
                if probe is None or probe.done():
                    probe = asyncio.create_task(asyncio.to_thread(read_resource, uri, self.profile))
                    self.resource_probes[uri] = probe

                    def discard(done):
                        # A later read can replace a finished probe before its callback runs.
                        if self.resource_probes.get(uri) is done:
                            del self.resource_probes[uri]
                        if not done.cancelled():
                            # The last waiting client may already have disconnected.
                            done.exception()

                    probe.add_done_callback(discard)
                return {"contents": [await asyncio.shield(probe)]}
            return {"contents": [read_resource(uri, self.profile)]}
        if method == "prompts/list":
            return {"prompts": [{"name": name, "description": desc, "arguments": []}
                                for name, (desc, _) in self.prompts.items()]}
        name = params.get("name")
        if method == "prompts/get":
            if not isinstance(name, str) or name not in self.prompts or params.get("arguments", {}) != {}:
                raise RPCError(-32602, "Expected a listed prompt with no arguments")
            desc, message = self.prompts[name]
            return {"description": desc, "messages": [
                {"role": "user", "content": {"type": "text", "text": message}}]}
        if method == "tools/call":
            if not isinstance(name, str) or name not in TOOLS:
                raise RPCError(-32602, "Unknown tool")
            if name not in self.names:
                raise not_advertised(name, self.profile)
            if "task" in params:
                raise RPCError(-32602, "Asynchronous tasks are unavailable")
            args = params.get("arguments", {})
            if not isinstance(args, dict):
                return ToolFailure(Code.INVALID, "Expected an object for arguments").result(name)
            # Admission and the counter update share the event loop. There
            # is no suspension between noticing a full queue and taking a
            # place. Cancellation releases exactly the resource we own.
            waiting = self.slots.locked()
            if waiting:
                if self.waiting >= self.queue_capacity:
                    return ToolFailure(Code.BUSY, "Both workers are busy. Retry when a call completes.").result(name, args)
                self.waiting += 1
            try:
                await self.slots.acquire()
            finally:
                if waiting:
                    self.waiting -= 1
            try:
                if name in {"engine_status", "case_adapters"}:
                    result = await execute(name, args, profile=self.profile)
                else:
                    result = await execute(name, args)
            except ToolFailure as exc:
                return exc.result(name, args)
            except ValueError as exc:
                return ToolFailure(Code.FAILED, str(exc)).result(name, args)
            except OSError:
                return ToolFailure(Code.UNAVAILABLE, "Cannot launch the isolated computation").result(name, args)
            finally:
                self.slots.release()
            return {"isError": False, "structuredContent": result,
                    "content": [{"type": "text", "text": json.dumps(result, separators=(",", ":"))}]}
        raise RPCError(-32601, "Method not found", status=404)
