"""Independent request-to-proof checker. No native solver or search is used.

The caller supplies the original question separately. Only the installed
versioned contracts can generate expected questions, parents and scopes.
"""
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "companions/solver/data"
REGISTRY = json.loads((DATA / "composition.json").read_bytes())
CALCULUS = json.loads((DATA / "calculus_roles.json").read_bytes())
ALPHA12_REGISTRY = "865ce5e2fa6b83e1f53baeefab0f233f3494113f3f3f8f958d088c25d2bac9f8"
CAPS = dict(max_nodes=256, max_depth=64, max_attempts=256, construct_work=10**9,
            replay_work=10**9, max_bits=131072, max_request_bytes=64<<20, max_result_bytes=64<<20)
LABEL = re.compile("[a-z][a-z0-9_-]{0,63}")
IC = {"k_calculation":"check_ic_coordinates","graded_adapter":"check_ic_external","causal_complex":"check_ic", "integral_tower":"check_ic", "presented_map":"check_ic_presented"}
LINEAR = {"joint_tensor_lift","tower_section","k0_comparison","product_difference","variable_lag","countable_sweep","finite_field_prediction","strict_augmentation"}
NATIVE = set(IC) | LINEAR | {"contracted_convergence", "parametric", "integral_schur", "rational_panels", "indexed_couple", "filtered_family"}


@lru_cache(maxsize=20)
def load(name):
    spec = importlib.util.spec_from_file_location("_composition_"+name, HERE/(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def need(test, message):
    if not test:
        raise ValueError(message)


def raw(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                       allow_nan=False)+"\n").encode()


def digest(obj):
    return sha256(raw(obj)).hexdigest()


def fields(obj, keys, optional=()):
    required = set(keys.split())
    need(type(obj) is dict and required <= obj.keys() <= required.union(optional), "expected "+keys)


def strict(obj, depth=0):
    need(depth <= 64, "composition too deep")
    if type(obj) is dict:
        for key, value in obj.items():
            need(type(key) is str and key != "$serde_json::private::Number", "invalid object key")
            strict(value, depth+1)
    elif type(obj) is list:
        for v in obj:
            strict(v, depth+1)
    else:
        need(obj is None or type(obj) in (str, bool) or
             type(obj) is int and -(1<<63) <= obj < 1<<64, "invalid typed value")


def names(x):
    need(type(x) is list and all(type(k) is str and LABEL.fullmatch(k) for k in x)
         and len(set(x)) == len(x), "expected unique identifiers")
    return set(x)


def panels(s):
    fields(s, "kind ring variables rows")
    need(s["ring"] == "Q" and 1 <= len(names(s["variables"])) <= 512 and
         type(s["rows"]) is list and 1 <= len(s["rows"]) <= 64, "invalid system")
    blocks = []
    def col(x):
        return [] if x == "0" else [["entry",x]]
    for r in s["rows"]:
        fields(r, "id coefficients rhs")
        need(type(r["coefficients"]) is list and len(r["coefficients"]) == len(s["variables"]),
             "changed column basis")
        cols = list(map(col, r["coefficients"]))
        rhs = col(r["rhs"])
        if not any(cols) and not rhs:
            rhs = [["entry","1"], ["entry","-1"]]
        blocks.append(dict(id=r["id"],columns=cols,target=rhs))
    names([b["id"] for b in blocks])
    return dict(format="encabulator/solver-goal-v1", kind="relation.member", ring="Q",
                method="q_sparse", variables=s["variables"], blocks=blocks)


def validate(req, *, _derive=None):
    strict(req)
    fields(req, "format objects subject objective policy limits")
    need(req["format"] == "encabulator/composition-request-v1", "unknown composition request")
    limits = req["limits"]
    fields(limits, " ".join(CAPS))
    for k, cap in CAPS.items():
        need(type(limits[k]) is int and 0 < limits[k] <= cap, "invalid "+k)
    need(len(raw(req)) <= limits["max_request_bytes"], "request budget")
    names([req["subject"]])
    need(type(req["objects"]) is dict and list(req["objects"]) == [req["subject"]], "unbound subjects")
    s = req["objects"][req["subject"]]
    need(type(s) is dict and type(s.get("kind")) is str, "untyped subject")
    kind = s["kind"]
    contract = REGISTRY["contracts"].get(kind)
    o = req["objective"]
    fields(o,"predicate quantifiers scope required_rule allowed_assumptions",["formal"])
    need(contract and all(o[k] == v for k,v in contract.items()) and
         o["allowed_assumptions"] == [] and type(o.get("formal",False)) is bool, "unsupported objective")
    rules = [r for r in REGISTRY["rules"] if r["kind"] == kind]
    need(o["required_rule"] is None or o["required_rule"] in [r["rule"] for r in rules], "unknown required rule")
    p = req["policy"]
    fields(p, "version allowed_operations allow_experimental", ["preferred_strategies"])
    need(type(p["version"]) is int and p["version"] in (1, 2) and p["allow_experimental"] is False,
         "unapproved rule policy")
    need(names(p["allowed_operations"]) <= {k for r in rules for k in r["requires"]} and
         names(p.get("preferred_strategies",[])) <= {r["strategy"] for r in rules}, "unknown operation or hint")
    if kind in CALCULUS:
        need(p["version"] == 2, "calculus requires policy 2")
        load("calculus_roles").validate(s, CALCULUS[kind], rules[0], o, load("check_solver_calculus"))
    elif kind in LINEAR:
        load("check_composition_lift").compile_system(s)
    elif kind=="contracted_convergence":
        fields(s,"kind source target grading")
        src=s["source"]
        need(p["version"]==2 and (s["target"]=="colimit" or (s["target"]=="limit" and type(src)==dict and src.get("assembly")!="direct_sum")) and s["grading"]=="cohomological"
             and type(src)==dict,"source target or grading")
        if src.get("kind")=="integral_schur":
            load("check_integral_schur").validate(src)
            need(src["index"] is None,"indexed target needs comparison")
        else:
            need(src.get("kind")=="causal_complex" and src.get("objective")=="strong","expected strong causal objective")
            load("check_ic").read_causal(src)
    elif kind in IC:
        api = load(IC[kind])
        if kind == "causal_complex":
            api.read_causal(s)
        elif kind == "integral_tower":
            api.read_tower(s)
        else:
            api.validate(s)
    elif kind == "parametric":
        load("check_composition_conditions").validate(s)
    elif kind == "integral_schur":
        load("check_integral_schur").validate(s)
    elif kind == "rational_panels":
        load("check_solver").compile_rows(panels(s), limits["max_bits"])
    elif kind == "indexed_couple":
        fields(s,"kind couple target")
        need(type(s["couple"]) is dict and len(raw(s["couple"])) <= 131073 and
             s["target"] in ("limit","colimit"), "indexed subject")
        # Parse the full indexed grammar, including the typed probes.
        (_derive or load("check_boardman_couples").certify)(s["couple"])
    elif kind == "filtered_family":
        fields(s,"kind source target")
        need(raw(s["source"]) == raw(REGISTRY["source"]) and s["target"] == "colimit", "unidentified filtered source")
    else:
        load("check_composition_pilots").validate(s)
    return s


def completion_tier(req, subject, choice):
    """Reconstruct policy 2's fresh-request reservation independently.

    The producer can reuse checked leaves on resume. This portable ordering
    uses no mutable cache, and never changes the set of authorized rules.
    """
    if choice["missing"] or choice["engine"] != "rust":
        return 3
    limits = req["limits"]
    goals = questions(req, subject, choice)
    pin = "0"*64
    nodes, pins, seen = [], {}, set()
    construct = review = 0
    for slot in choice["slots"]:
        key = slot["id"]
        goal = goals[key]
        id_hash = digest(goal)
        ev = None
        if subject["kind"] == "rational_panels":
            # compile_rows reports the input work and the checked matrix.
            _, mat, _, build = load("check_solver").compile_rows(goal, limits["max_bits"])
            if id_hash not in seen:
                construct += build
            review += build + mat["rows"] + len(mat["entries"])
            ev = dict(format="encabulator/relation-member-v1", goal_sha256=pin, row_keys_sha256=pin,
                      leaf=dict(format="encabulator/linear-certificate-v1", kind="solve",
                                matrix_sha256=pin, rhs_sha256=pin,
                                certificate=dict(solution=[], witness=None)))
        seen.add(id_hash)
        nodes.append(dict(id=key, method=slot["method"], parents=expected_parents(slot, pins),
                          goal_sha256=id_hash, evidence=ev))
        pins[key] = pin
    proof = dict(format="encabulator/composition-proof-v1", request_sha256=pin,
                 registry_sha256=pin, subject_sha256=pin, checker_sha256=pin, plan_sha256=pin,
                 candidate=dict(rule=choice["rule"], strategy=choice["strategy"], nodes=nodes),
                 formal_receipt=None)
    proof_bytes = len(raw(proof))
    structural = len(nodes) + proof_bytes//64
    construct += len(seen)
    if (len(seen) > limits["max_attempts"] or construct > limits["construct_work"]
            or proof_bytes > limits["max_result_bytes"]
            or structural + max(review, choice["estimate"]["min_replay_work"]) > limits["replay_work"]):
        return 2
    rechecks = len(nodes)-1 if choice["strategy"] == "joint" else 0
    return int(len(seen)+rechecks > limits["max_attempts"] or
               construct+rechecks > limits["construct_work"])


def options(req,s):
    """Expand installed templates only. Never copy caller-proposed edges."""
    p,o,l = req["policy"],req["objective"],req["limits"]
    result = []
    for r in REGISTRY["rules"]:
        if r["kind"] != s["kind"]:
            continue
        derived=s["kind"]=="contracted_convergence"
        roles = CALCULUS.get(s["kind"])
        binding = "calculus_roles_v1" if roles else "derived_from_source" if derived else "identical_subject"
        need(r["predicate"] == o["predicate"] and r["binding"] == binding
             and set(r["projections"]) == {item[0] for item in r["slots"][:-1]}, "invalid rule signature")
        missing = []
        if derived and r["strategy"]=="projected_refutation" and s["source"].get("assembly")!="direct_sum":
            missing.append("direct_sum")
        if s["kind"]=="finite_field_prediction" and s["comparison"]=="unconditional":
            missing.append("finite_field_K_group_comparison")
        if r["strategy"] == "whole_limit" and s["target"] != "limit":
            missing.append("limit_target")
        if o["required_rule"] not in (None,r["rule"]):
            missing.append("required_rule")
        missing.extend(x for x in r["requires"] if x not in p["allowed_operations"])
        causal = (s["kind"] == "causal_complex" and s["assembly"] != "direct_sum"
                  and s["objective"] == "compression" and any(c[0] for c in s["cells"]))
        translated = s["kind"] == "parametric" and s["law"]["type"] in ("shift", "shear", "differential")
        if o.get("formal") and not (s["kind"] in LINEAR or derived or causal or translated or s["kind"] in ("k_calculation","graded_adapter","filtered_family","integral_schur")):
            missing.append("formal_instance")
        slots, depths = [], {}
        for name,method,parents in r["slots"]:
            if s["kind"] == "rational_panels" and name == "panels":
                ids = ["row_"+str(i) for i in range(len(s["rows"]))]
                if len(ids) < 2:
                    missing.append("distinct_panels")
            else:
                ids = [name]
            # A caller may edit a returned plan. Never expose the registry's
            # edge lists, which independent replay uses to authorize that plan.
            parents = list(depths) if s["kind"] == "rational_panels" and parents == ["panels"] else list(parents)
            need(len(parents) == len(set(parents)) and set(parents) <= depths.keys(), "illegal edge")
            for slot in ids:
                need(slot not in depths, "repeated slot")
                depths[slot] = 1+max((depths[x] for x in parents),default=0)
                slots.append(dict(id=slot,method=method,parents=parents))
        total = len(slots)
        if roles:
            if s.get("layout") == "shared_cells_v1":
                roles = roles["shared_cells_v1"]
            total += roles["nested_nodes"]
            if s["kind"] == "centered_observations":
                total += 2*min(s["data"]["through"], 11)
            if s["kind"] == "uniform_inertia":
                total += max(0, len(s["data"]["grid"])-1)
            depths["root"] = max(depths["root"], roles["depth"])
        if depths["root"] > l["max_depth"]:
            missing.append("max_depth")
        if total > l["max_nodes"]:
            missing.append("max_nodes")
        choice = dict(rule=r["rule"],strategy=r["strategy"],engine=r["engine"],missing=missing,
                      slots=slots,nodes=len(slots),depth=depths["root"])
        if r["engine"] == "python":
            size, reserve = len(raw(s)), 4096*len(slots)
        else:
            goals = questions(req,s,choice)
            size = sum(len(raw(g)) for g in goals.values())
            reserve = sum(4096+4*(len(raw(g["data"]))-1) if "data" in g else 1 for g in goals.values())
        if s["kind"] in IC:
            reserve = load("check_ic").reserve(s)
        if derived and s["source"]["kind"]=="causal_complex":
            reserve += load("check_ic").reserve(s["source"])
        if s["kind"] == "common_window" and s["data"]["selection"] is not None:
            reserve = load("calculus_roles").window_floor(
                s, size, len(slots), l, missing, load("check_solver_calculus"))
        elif roles:
            reserve = load("calculus_roles").estimate(s, size, total)
        choice["estimate"] = dict(min_attempts=total+int(s["kind"]=="parameter_energy"),goal_bytes=size,min_replay_work=reserve)
        result.append(choice)
    hints = p.get("preferred_strategies",[])
    def rank(r):
        strategy, estimate = r["strategy"], r["estimate"]
        return (len(r["missing"]), hints.index(strategy) if strategy in hints else len(hints),
                strategy == "direct", estimate["min_replay_work"], r["nodes"], estimate["goal_bytes"], r["rule"])
    result.sort(key=rank)
    if p["version"] == 2 and len(result) > 1:
        result.sort(key=lambda c: completion_tier(req, s, c))
    return result


def checker_identity(kind):
    """Pin checker sources and the data they interpret, excluding producers."""
    paths = [HERE/"check_composition.py", DATA/"composition.json", DATA/"catalogue.json",
             HERE/"check_case_contract.py", HERE/"check_solver.py", HERE/"check_linear.py"]
    if kind in CALCULUS:
        paths.extend([DATA/"calculus.json", DATA/"calculus_roles.json", HERE/"calculus_roles.py",
                      HERE/"check_composition_calculus.py"])
        paths.extend(HERE.glob("check_solver_calculus*.py"))
        paths.extend(HERE.glob("check_calculus_*.py"))
        if kind == "orbit_tail_sum":
            paths.extend([HERE/"check_recurrence_route.py",HERE/"check_law_support.py"])
        if kind == "centered_observations":
            paths.extend(HERE.glob("check_shtuka*.py"))
            paths.extend((DATA/"shtuka").glob("*.json"))
        # Bind every inherited reviewer's complete dependency closure.
        inherited = {"parameter_energy":["parametric"], "lag_tail":["variable_lag"],
                     "integral_moment_lift":["joint_tensor_lift"],
                     "common_window":["window_energy","paired_source","green_budget"]}
        extra = {child:checker_identity(child) for child in inherited.get(kind, ())}
        return digest(dict(children=extra, files={
            p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths}))
    elif kind in LINEAR:
        paths.extend(HERE/name for name in ("check_composition_lift.py","check_integral_schur.py",
                     "check_composition_schur.py","check_composition_formal.py"))
    elif kind=="contracted_convergence":
        paths.extend(HERE/name for name in ("check_contracted_convergence.py","check_composition_contracted.py",
            "check_ic.py","check_integral_schur.py","check_composition_schur.py","check_composition_formal.py",
            "check_composition_causal.py"))
        paths.extend(ROOT/"companions/boardman/lean"/(n+".lean") for n in load("check_composition_contracted").PINS)
    elif kind in IC:
        paths.extend([HERE / (IC[kind]+".py"), HERE/"check_ic.py"])
        if kind=="k_calculation":
            paths.extend([HERE/"check_solver_homological.py", HERE/"check_composition_schur.py",
                          HERE/"check_composition_formal.py", ROOT/"companions/solver/lean/KCoordinates.lean"])
        if kind=="graded_adapter":
            paths.extend([HERE/"check_composition_schur.py",HERE/"check_composition_formal.py"])
            paths.extend(ROOT/"companions/boardman/lean"/(n+".lean") for n in load(IC[kind]).PINS)
        if kind == "causal_complex":
            paths.extend(HERE/name for name in ("check_composition_causal.py", "check_composition_schur.py",
                                                 "check_composition_formal.py"))
            paths.extend((ROOT/"companions/boardman/lean"/(n+".lean")) for n in load("check_composition_causal").MODULES)
    elif kind == "parametric":
        paths.extend(HERE/("check_composition_"+name+".py") for name in
                     ("conditions", "weighted", "shear", "formal", "schur"))
        for key in ("weighted", "shear"):
            paths.extend(ROOT/"companions/boardman/lean"/(n+".lean")
                         for n in load("check_composition_"+key).MODULES)
    elif kind == "integral_schur":
        paths.extend([HERE / name for name in ("check_integral_schur.py","check_composition_schur.py",
                                               "check_composition_formal.py")])
        paths.extend((ROOT/"companions/boardman/lean"/(n+".lean")) for n in load("check_composition_schur").MODULES)
    elif kind in ("indexed_couple","filtered_family"):
        bm = ROOT/"companions/boardman"
        paths.extend([HERE/("check_"+n+".py") for n in ("boardman_towers","boardman_couples","solver_boardman")])
        paths += [bm/"data/boardman-claims.json",bm/"lean/Boardman.lean"]
        if kind == "filtered_family":
            paths.append(HERE/"check_composition_formal.py")
            paths.extend((bm/"lean").glob("Composition*.lean"))
    elif kind not in NATIVE:
        paths.append(HERE/"check_composition_pilots.py")
        paths.append(DATA/("pilots/"+kind+".json"))
        if kind in ("filtered_pages","dual_sequence","dual_action"):
            paths.append(HERE/"check_solver_homological.py")
            paths.extend((ROOT/"companions/solver/lean").glob("*.lean"))
        elif kind == "model_orbit":
            paths.extend([HERE/"check_recurrence_route.py",HERE/"check_law_support.py"])
        elif kind == "weil_export":
            paths += [DATA/"pilots/weil/statement.json",HERE/"check_proof_v1.py"]
            analysis = ROOT/"companions/discovery/analysis"
            paths.append(analysis/"checker_dependencies.json")
            paths.extend(p for p in analysis.glob("*.py") if not p.name.startswith("test_"))
    if HERE / "check_composition_formal.py" in paths:
        paths.append(HERE / "check_composition_compiler.py")
    return digest({p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths})


def selected(req,s,rule,strategy):
    matches = [r for r in options(req,s) if r["rule"]==rule and r["strategy"]==strategy and not r["missing"]]
    need(len(matches)==1, "not an admitted derivation for this objective")
    return matches[0]


def questions(req,s,choice):
    # Project onto detached objects so exported goals cannot edit either
    # the caller's question or the installed filtered-family presentation.
    s = deepcopy(s)
    if s["kind"] in CALCULUS:
        rows = CALCULUS[s["kind"]]["roles"]
        return {key:dict(role=key, rule=choice["rule"], subject_sha256=digest(s),
                         request_sha256=digest(req), **deepcopy(rows[key]))
                for key in (slot["id"] for slot in choice["slots"])}
    if s["kind"]=="contracted_convergence":
        return {slot["id"]:dict(method=slot["method"],source=s,rule=choice["rule"],
                request_sha256=digest(req),source_sha256=digest(s["source"])) for slot in choice["slots"]}
    if s["kind"] in LINEAR or s["kind"] in IC or s["kind"] in ("integral_schur", "parametric"):
        return {slot["id"]:dict(method=slot["method"],source=s,rule=choice["rule"]) for slot in choice["slots"]}
    if choice["engine"] == "python":
        q = load("check_composition_pilots").goals(s)
        return {**q,"root":dict(subject=s,objective=deepcopy(req["objective"]),rule=choice["rule"])}
    if s["kind"] == "rational_panels":
        root = panels(s)
        goals = {}
        if choice["strategy"] == "joint":
            goals = {"row_"+str(i):dict(root,blocks=[b]) for i,b in enumerate(root["blocks"])}
        return {**goals,"root":root}
    couple = s["couple"] if s["kind"]=="indexed_couple" else deepcopy(REGISTRY["couple"])
    direction = s["target"]
    mode = choice["strategy"]
    theorem = {"entering":"7.1","exiting":"6.1","whole_limit":"whole_limit"}.get(mode,"8.2")
    if s["kind"]=="filtered_family":
        load("check_composition_formal").validate(s["source"],couple,direction,theorem,mode)
    items = {}
    catalogue = load("check_solver").ROUTES
    for slot in choice["slots"]:
        name,method = slot["id"],slot["method"]
        data = couple
        if name == "target":
            data = dict(couple=couple,target=direction)
        elif name == "root":
            data = dict(couple=couple,target=direction,theorem=theorem,obstruction=mode if theorem=="8.2" else "auto")
        kind = next(row["goal"] for row in catalogue if row["id"]==method)
        items[name] = dict(format="encabulator/solver-goal-v1",method=method,kind=kind,data=data)
    return items


def expected_parents(slot,pins):
    return [dict(id=p,role="inference",receipt_sha256=pins[p]) for p in slot["parents"]]


def native_check(req,s,choice,goals,proofs,structural):
    solver = load("check_solver")
    case = load("check_case_contract")
    parents = {}
    spent = structural
    for key,g in goals.items():
        ev = proofs[key]
        claim,work = solver.check(g,ev,req["limits"]["max_bits"])
        spent += work
        if spent > req["limits"]["replay_work"]:
            raise OverflowError("replay work exceeded")
        if key != "root":
            parents[key] = dict(goal=g,evidence=ev,conclusion=claim)
    if choice["rule"] in ("same_coefficients_v1","boardman_8_2_v1"):
        edges = []
        for key,row in parents.items():
            rational = choice["rule"]=="same_coefficients_v1"
            suffix = ("crossing" if choice["strategy"]=="crossing" else "W") if key=="w" else key
            edges.append(dict(id=key,role="inference",conclusion=row["conclusion"]["type"],
                              transformation="stack" if rational else "apply",
                              rule=choice["rule"] if rational else "boardman_"+suffix+"_v1"))
        case.bridges(dict(adapter=g["kind"].replace(".","_"),parents=edges),dict(parents=edges),parents,g,claim,ev)
    if s["kind"] == "rational_panels":
        return claim, claim["member"] is True
    need(claim["strong_convergence"] is True and claim["boardman_applied"] is True and
         claim["theorem"]==g["data"]["theorem"] and claim["target"]==s["target"], "wrong theorem or target")
    if choice["strategy"] in ("entering","exiting"):
        need(parents["exact"]["conclusion"][choice["strategy"]] is True and
             parents["target"]["conclusion"]["conditional"] is True and
             ("cycles" not in parents or parents["cycles"]["conclusion"]["RE_zero"] is True), "half-plane obligations")
    if choice["strategy"] == "whole_limit":
        need(s["target"] == "limit" and claim["obstruction_route"] == "not_required"
             and "RA_infty_zero" not in claim and parents["exact"]["conclusion"]["exact"] is True
             and parents["target"]["conclusion"]["conditional"] is True
             and parents["cycles"]["conclusion"]["RE_zero"] is True, "wholeLimit obligations")
    return claim,True


def bound_evidence(req, s, choice, candidate, *, prefix=False):
    """Check every slot and incoming edge before using any proposed evidence."""
    strict(candidate)
    fields(candidate, "nodes rule strategy")
    need(candidate["rule"] == choice["rule"] and candidate["strategy"] == choice["strategy"], "wrong plan")
    nodes = candidate["nodes"]
    need(type(nodes) is list and (0 < len(nodes) <= choice["nodes"] if prefix
                                 else len(nodes) == choice["nodes"]), "missing or surplus nodes")
    goals = questions(req,s,choice)
    pins,proofs = {},{}
    for slot,n in zip(choice["slots"][:len(nodes)], nodes, strict=True):
        fields(n,"id method goal_sha256 parents evidence")
        key = slot["id"]
        need(n["id"]==key and n["method"]==slot["method"] and n["goal_sha256"]==digest(goals[key])
             and raw(n["parents"])==raw(expected_parents(slot,pins)), "node or witness binding")
        proofs[key] = n["evidence"]
        pins[key] = digest(n)
    return goals, proofs


def verify(req,proof,lean):
    # Rebuild from untrusted input even when called immediately after construction.
    if isinstance(req, dict) and isinstance(req.get("objects"), dict) and type(req.get("subject")) is str:
        subject = req["objects"].get(req["subject"])
        if type(subject) is dict and subject.get("kind") in ("indexed_couple", "filtered_family"):
            with load("check_solver").load("check_solver_boardman").phase() as derive:
                return _verify(req, proof, lean, derive)
    return _verify(req, proof, lean, None)


def review_calculus_trace(req, proof, record):
    """Use only the three v3 contracts. A partial result can never be verified."""
    need(callable(record), "missing linked recorder")
    return _verify(req, proof, None, None, record=record)


def _verify(req, proof, lean, derive, *, record=None):
    s = validate(req, _derive=derive)
    strict(proof)
    fields(proof,"format request_sha256 subject_sha256 registry_sha256 checker_sha256 plan_sha256 candidate formal_receipt")
    candidate = proof["candidate"]
    fields(candidate,"nodes rule strategy")
    choice = selected(req,s,candidate["rule"],candidate["strategy"])
    same_registry = proof["registry_sha256"] == digest(REGISTRY)
    current = same_registry and proof["checker_sha256"] == checker_identity(s["kind"])
    archived = False
    if not current:
        # Only the complete, frozen proof can use its historical checker pin.
        # All paths still check the request, plan, parents, algebra and Lean proof.
        pins = load("check_composition_archived")
        identity = digest(proof)
        archived = ((s["kind"] in IC and identity in pins.PR65)
                    or (identity in pins.ALPHA11 and proof["registry_sha256"] == ALPHA12_REGISTRY
                        and digest(json.loads((DATA / "composition-alpha12.json").read_bytes())) == ALPHA12_REGISTRY))
    need(proof["format"]=="encabulator/composition-proof-v1" and proof["request_sha256"]==digest(req)
         and proof["subject_sha256"]==digest(s) and (current or archived)
         and proof["plan_sha256"]==digest(choice),
         "changed request, scope, checker or selected plan")
    l = req["limits"]
    if len(raw(proof)) > l["max_result_bytes"]:
        raise OverflowError("proof byte limit")
    if record is not None:
        need(s["kind"] in ("common_window","strip_transfer","pole_obstruction")
             and not req["objective"].get("formal") and proof["formal_receipt"] is None and current,
             "unsupported linked calculation")
    goals, proofs = bound_evidence(req, s, choice, candidate, prefix=record is not None)
    structural = choice["nodes"]+len(raw(proof))//64
    if structural + choice["estimate"]["min_replay_work"] > l["replay_work"]:
        raise OverflowError("insufficient structural or provider work")
    if s["kind"] in CALCULUS:
        result = load("check_composition_calculus").check(
            req, s, choice, proofs, structural, load, raw, digest, REGISTRY, CALCULUS, check, lean, record)
        if record is not None and len(proofs) < choice["nodes"]:
            need(result is None, "incomplete calculation has no inference")
            return None
        claim,met = result
    elif s["kind"] in LINEAR:
        claim,met=load("check_composition_lift").check(req,s,proofs,load,digest,raw,structural)
    elif s["kind"]=="contracted_convergence":
        claim,met,ctx=load("check_contracted_convergence").check(req,s,choice,proofs,load,digest,raw,structural)
    elif s["kind"] in IC:
        kind = s["kind"]
        if l["max_bits"] < (65536 if kind == "presented_map" else 4096):
            raise OverflowError("integral arithmetic allocation")
        local, reduced = proofs["local"], proofs["residual"]
        allowed = {"k_calculation":{"scope","route"},"graded_adapter":{"radius","source_pin"},"causal_complex":{"selected","det","adj"},
                   "integral_tower":{"product","image_divisors"},
                   "presented_map":{"source","target","augmented","descent","response"}}[kind]
        need(type(local) is dict and type(reduced) is dict and set(local) <= allowed
             and not allowed.intersection(reduced), "integral evidence at wrong stage")
        claim = load(IC[kind]).check(s, dict(witness={**local, **reduced}, conclusion=proofs["root"]))
        met = claim["status"] == "certified"
    elif s["kind"] == "parametric":
        claim, met = load("check_composition_conditions").check(
            s, proofs["root"], l["max_bits"], l["replay_work"]-structural)
    elif s["kind"]=="integral_schur":
        claim,met = load("check_integral_schur").check(s,proofs,l["max_bits"],l["replay_work"]-structural)
    elif choice["engine"]=="python":
        if l["max_bits"] < 4096:
            raise OverflowError("pilot bit budget")
        details = load("check_composition_pilots").check(s,{k:v for k,v in proofs.items() if k!="root"})
        need(raw(proofs["root"])==raw(details),"changed derived result")
        claim,met = details,True
    else:
        claim,met = native_check(req,s,choice,goals,proofs,structural)
    formal = req["objective"].get("formal",False)
    if formal and s["kind"] in LINEAR:
        need(lean is not None,"formal checker unavailable")
        receipt=load("check_composition_lift").certify(s,proofs,lean,load,digest,proof["formal_receipt"])
        need(raw(receipt)==raw(proof["formal_receipt"]),"changed simultaneous receipt")
    elif formal and s["kind"]=="contracted_convergence":
        need(lean is not None,"formal checker unavailable")
        receipt=load("check_composition_contracted").certify(req,candidate,ctx,lean,proof["formal_receipt"])
        need(raw(receipt)==raw(proof["formal_receipt"]),"changed source theorem")
    elif formal and s["kind"] == "parametric":
        need(lean is not None, "formal checker unavailable")
        receipt = load("check_composition_conditions").certify(s, proofs["root"]["conditions"], lean, load)
        need(raw(receipt) == raw(proof["formal_receipt"]), "changed family formal receipt")
    elif formal and s["kind"]=="integral_schur":
        need(lean is not None, "formal checker unavailable")
        receipt = load("check_composition_schur").certify(s,candidate,lean)
        need(raw(receipt) == raw(proof["formal_receipt"]), "changed integral formal receipt")
    elif formal and s["kind"] in ("graded_adapter","k_calculation"):
        need(lean is not None and met, "formal adapter unavailable")
        receipt=load(IC[s["kind"]]).certify(s,candidate,lean,load,digest)
        need(raw(receipt)==raw(proof["formal_receipt"]),"changed adapter receipt")
    elif formal and s["kind"] == "causal_complex":
        need(lean is not None and met, "formal contraction unavailable")
        receipt = load("check_composition_causal").certify(s, candidate, lean)
        need(raw(receipt) == raw(proof["formal_receipt"]), "changed causal formal receipt")
    elif formal:
        need(s["kind"]=="filtered_family" and lean is not None, "formal checker unavailable")
        load("check_composition_formal").check(s["source"],REGISTRY["couple"],s["target"],"8.2",
                                               choice["strategy"],proof["formal_receipt"],lean=lean)
    else:
        need(proof["formal_receipt"] is None, "unexpected formal receipt")
    return dict(format="encabulator/composition-check-v1",status="verified",request_sha256=digest(req),
                proof_sha256=digest(proof),objective_met=met,conclusion=claim,scope=req["objective"]["scope"],
                rule=choice["rule"],assumptions=[],formal=formal)


def check(request, proof, *, lean=None):
    """Validate an independently bound request and the entire reachable proof."""
    try:
        return verify(request,proof,lean)
    except OverflowError:
        # A separate independent-review allocation may run out even when
        # native construction succeeded. Preserve MCP's resource-limit path.
        raise
    except (TypeError,KeyError,IndexError,StopIteration,AssertionError,ArithmeticError,AttributeError) as e:
        raise ValueError("invalid composition evidence") from e
