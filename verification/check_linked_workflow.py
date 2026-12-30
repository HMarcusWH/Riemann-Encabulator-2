"""Offline linked research traces. No solver path, search, or user-supplied code.

The original question fixes the journey, goals and limits. Evidence is an
ordered prefix of that journey. Only the installed component checkers can
establish an implication. A schedule or a hint is never an inference.
"""
import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MAX_BYTES = 64 << 20


def module(path):
    spec = spec_from_file_location("_linked_"+path.stem, path)
    result = module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


v = module(HERE/"check_composition.py")
case = module(ROOT/"companions/discovery/research_case.py")
PATHS = {
    "J01": ("original", "repair"),
    "J02": ("orbit",),
    "J03": ("weil",),
    "J04": ("moment",),
    "J05": ("projection", "lift", "coverage", "flags"),
    "J06": ("tower", "compression", "causal", "couple"),
    "J07": ("lp", "export", "support"),
    "J08": ("family", "instance"),
}
COMPOSITIONS = dict(original="rational_panels", repair="rational_panels",
                    orbit="model_orbit", weil="weil_export", tower="integral_tower",
                    compression="integral_schur", causal="causal_complex", couple="indexed_couple",
                    family="parametric")
ADAPTERS = dict(projection="generator_enlargement", lift="signed_full_lift",
                coverage="relative_image_coverage", lp="linear_program",
                export="linear_program_portable")
FILES = dict(projection="candidates.json projected/matrix.json projected/solve.json projected/target.json",
             lift="chain.json matrix.json solve.json target.json", coverage="A.json A_out.json W.json")
# Administrative links do not convey mathematical conclusions. Inference
# edges require a checked parent and the domain-specific predicate below.
LINKS = dict(repair=("original", "hint", None), lift=("projection", "inference", "signed_lift"),
             coverage=("lift", "schedule", None), flags=("coverage", "schedule", None),
             export=("lp", "inference", "lp_export"), support=("export", "schedule", None),
             instance=("family", "inference", "specialize_condition"))
UNSUPPORTED = {"J06":"contraction_to_couple", "J07":"lp_to_support"}


def tensor_question(question):
    """The generator in the named tensor coordinate scales a named split
    triple. The caller retains both original questions and the basis order.
    """
    v.need(question.get("requested_link")=="tensor_to_split","unknown signed comparison")
    v.fields(question["goals"],"tensor relation")
    q,r=(question["goals"][k] for k in ("tensor","relation"))
    a,b=v.validate(q),v.validate(r)
    v.need(a["kind"]=="joint_tensor_lift" and b["kind"]=="k0_comparison" and
           a["ring"]==b["ring"]=="Z" and b["comparison"]=="presentation" and
           b["category"]=="split_Q" and b["degree"]==0 and
           all(p["objective"].get("formal") is True for p in (q,r)),"wrong coefficient, question or scope")
    v.need(len(a["left"])==len(a["right"])==len(b["triples"])==1 and
           a["left"][0]["order"]==a["right"][0]["order"]=="0" and
           {p["order"] for p in a["panels"]}=={"LR","RL"},"expected one free signed coordinate")
    limit=question["max_evidence_bytes"]
    v.need(type(limit) is int and 0<limit<=MAX_BYTES and len(v.raw(question))<=MAX_BYTES,"journey limits")
    return ("tensor","relation")


def review_tensor(question,evidence,lean,prefix):
    v.need(type(evidence) is dict and set(evidence) in ({"tensor"},{"tensor","relation"})
           and len(v.raw(evidence))<=question["max_evidence_bytes"],"wrong signed comparison prefix")
    q,r=(question["goals"][k] for k in ("tensor","relation"))
    check=v.check(q,evidence["tensor"],lean=lean)
    v.need(check["objective_met"] and check["formal"],"missing formal signed lift")
    d=check["conclusion"]["decision"]
    v.need(d["denominator"]=="1" and len(d["numerators"])==1,"missing integral coefficient")
    t=int(d["numerators"][0])
    b=r["objects"][r["subject"]]
    x,y,z=b["triples"][0]
    ids=[u["id"] for u in b["objects"]]
    v.need(b["left"]==[str(t*((i==x)+(i==z))) for i in ids] and
           b["right"]==[str(t*(i==y)) for i in ids],"split comparison does not use this signed coefficient")
    receipt=dict(format="encabulator/linked-review-v2",journey="J05",request_sha256=v.digest(question),
                 status="stopped",pending=["relation"],coefficient=str(t),
                 records=[dict(id="tensor",receipt_sha256=v.digest(check),proof_sha256=v.digest(evidence["tensor"]))],
                 obligations=["quotient_comparison","overlap","global_vanishing"])
    if prefix is not None:
        v.need(v.raw(prefix)==v.raw(receipt),"invalid tensor prefix")
    if "relation" in evidence:
        check=v.check(r,evidence["relation"],lean=lean)
        v.need(check["objective_met"] and check["formal"],"missing class equality")
        receipt["records"].append(dict(id="relation",receipt_sha256=v.digest(check),
            proof_sha256=v.digest(evidence["relation"]),parents=[dict(role="inference",id="tensor",
            receipt_sha256=receipt["records"][0]["receipt_sha256"])]))
        receipt.update(pending=[],finite_comparison=True)
    return receipt


V3 = {
    "J09": ("common_window", "common_window_v1", "W76"),
    "J10": ("strip_transfer", "strip_transfer_v1", "W74"),
    "J11": ("pole_obstruction", "pole_obstruction_v1", "W75"),
}
ARITHMETIC = "encabulator/calculus-v1/outward-rational"


def manifest_v3(question):
    v.fields(question, "format journey requested_link request roles arithmetic max_evidence_bytes")
    name = question["journey"]
    v.need(type(name) is str and name in V3, "unsupported v3 journey")
    kind, link, _ = V3[name]
    req = question["request"]
    subject = v.validate(req)
    v.need(subject["kind"] == kind and question["requested_link"] == link
           and req["objective"]["required_rule"] == link and not req["objective"].get("formal")
           and question["arithmetic"] == ARITHMETIC, "crossed journey, link or arithmetic")
    choice = v.selected(req, subject, link, "tuple")
    ids = [slot["id"] for slot in choice["slots"]]
    v.need(ids == question["roles"], "changed role order")
    limit = question["max_evidence_bytes"]
    v.need(type(limit) is int and 0 < limit <= req["limits"]["max_result_bytes"]
           and len(v.raw(question)) <= req["limits"]["max_request_bytes"], "linked limits")
    return ids


def review_v3(q, evidence, ids, prefix):
    """Check a contiguous initial segment or replay all roles and infer the root.

    The saved receipt is compared after rederiving its last covered conclusion
    and before consuming any later fact. It never substitutes for a proof node.
    """
    v.need(type(evidence) is dict and len(v.raw(evidence)) <= q["max_evidence_bytes"], "linked evidence size")
    req = q["request"]
    kind, rule, workflow = V3[q["journey"]]
    nodes = evidence.get("candidate", {}).get("nodes")
    v.need(type(nodes) is list and 0 < len(nodes) <= len(ids), "invalid linked prefix")
    stop = 0
    if prefix is not None:
        v.strict(prefix)
        v.need(type(prefix) is dict and type(prefix.get("records")) is list
               and 0 < len(prefix["records"]) < len(nodes), "resume must extend a stopped receipt")
        stop = len(prefix["records"])
    checker = v.digest(dict(composition=v.checker_identity(kind),
                            linked=sha256(Path(__file__).read_bytes()).hexdigest()))
    base = dict(format="encabulator/linked-review-v3", journey=q["journey"], workflow=workflow,
                rule=rule, request_sha256=v.digest(q), source_request_sha256=v.digest(req),
                arithmetic=ARITHMETIC, checker_sha256=checker)
    records = []

    def receipt(count):
        portion = dict(evidence, candidate=dict(evidence["candidate"], nodes=nodes[:count]))
        return dict(base, status="stopped", records=list(records), pending=ids[count:],
                    evidence_sha256=v.digest(portion))

    def record(key, conclusion, work):
        n = len(records)
        slot = nodes[n]
        v.need(ids[n] == key == slot["id"], "changed linked order")
        records.append(dict(id=key, method=slot["method"], parents=slot["parents"],
                            receipt_sha256=v.digest(slot), conclusion_sha256=v.digest(conclusion),
                            work=work))
        if len(records) == stop:
            v.need(v.raw(receipt(stop)) == v.raw(prefix), "changed prefix receipt")

    check = v.review_calculus_trace(req, evidence, record)
    v.need(len(records) == len(nodes), "missing verification step")
    out = receipt(len(nodes))
    if len(nodes) == len(ids):
        v.need(check and check["status"] == "verified" and check["rule"] == rule,
               "missing linked inference")
        conclusion = check["conclusion"]
        obligations = conclusion.get("open_obligations", conclusion.get("obligations"))
        v.need(type(obligations) is list, "linked scope missing")
        out.update(status="replayed", verification=check, obligations=obligations)
    else:
        v.need(check is None, "premature linked conclusion")
    if len(v.raw(out)) > req["limits"]["max_result_bytes"]:
        raise OverflowError("linked receipt byte limit")
    return out


def manifest(question):
    v.strict(question)
    if type(question) is dict and question.get("format") == "encabulator/linked-question-v3":
        return manifest_v3(question)
    v.fields(question, "format journey goals max_evidence_bytes", ["requested_link"])
    journey = question["journey"]
    if question["format"]=="encabulator/linked-question-v2":
        if journey=="J05":
            return tensor_question(question)
        if journey=="J07":
            v.need(question.get("requested_link")=="lp_to_support","unsupported LP link")
            v.fields(question["goals"],"support")
            limit=question["max_evidence_bytes"]
            v.need(type(limit) is int and 0<limit<=MAX_BYTES and len(v.raw(question))<=MAX_BYTES,"journey limits")
            support_program(question["goals"]["support"])
            return PATHS["J07"]
        v.need(journey=="J06" and question.get("requested_link")=="contraction_to_couple",
               "unregistered source inference")
        v.fields(question["goals"],"source")
        q=question["goals"]["source"]
        s=v.validate(q)
        v.need(s["kind"]=="contracted_convergence" and q["objective"]["required_rule"]=="contraction_to_couple_v1"
               and q["objective"].get("formal") is True,"expected the formal contraction rule")
        limit=question["max_evidence_bytes"]
        v.need(type(limit) is int and 0<limit<=MAX_BYTES and len(v.raw(question))<=MAX_BYTES,"journey limits")
        return tuple(slot[0] for row in v.REGISTRY["rules"] if row["rule"]=="contraction_to_couple_v1" for slot in row["slots"])
    v.need(question["format"] == "encabulator/linked-question-v1" and
           type(journey) is str and journey in PATHS, "unsupported journey")
    if "requested_link" in question:
        v.need(journey in UNSUPPORTED and question["requested_link"] == UNSUPPORTED[journey],
               "unknown requested link")
    limit = question["max_evidence_bytes"]
    v.need(type(limit) is int and 0 < limit <= MAX_BYTES and len(v.raw(question)) <= MAX_BYTES,
           "invalid journey limits")
    goals = question["goals"]
    slots = PATHS[journey]
    v.need(type(goals) is dict and goals and set(goals) <= set(slots), "foreign goal")
    # These are independent diagnoses. No cross-object transport is installed.
    if journey == "J06":
        slots = tuple(s for s in slots if s in goals)
    v.need(set(slots) == goals.keys(), "missing journey goal")
    subjects = {}
    for slot in slots:
        if slot in COMPOSITIONS:
            subject = v.validate(goals[slot])
            v.need(subject["kind"] == COMPOSITIONS[slot], "wrong composition subject")
            subjects[slot] = subject
    if journey == "J01":
        a, b = [subjects[k] for k in slots]
        v.need(a["variables"] == b["variables"] and
               [r["id"] for r in a["rows"]] == [r["id"] for r in b["rows"]]
               and a["rows"] != b["rows"], "a repair must preserve the labelled basis")
        v.need(goals["repair"]["objective"]["required_rule"] == "same_coefficients_v1",
               "request the joint repair explicitly")
    return slots


def composition(slot, q, proof, lean):
    receipt = v.check(q, proof, lean=lean)
    claim, rule = receipt["conclusion"], receipt["rule"]
    if slot == "original":
        v.need(rule == "q_sparse" and claim["member"] is False, "no original contradiction")
    elif slot == "repair":
        v.need(rule == "same_coefficients_v1" and claim["member"] is True, "repair needs a shared witness")
    elif slot == "orbit":
        v.need(rule == "orbit_tail_v1" and claim["scope"] == "given_initial_state"
               and claim["type"] == "zero_tail", "no specialized orbit tail")
    elif slot == "weil":
        v.need(claim["type"] == "finite_positivity" and claim["bridge"] == "weil_export",
               "unbound finite matrix")
    return dict(rule=rule, strategy=proof["candidate"]["strategy"], claim=claim,
                scope=receipt["scope"], assumptions=receipt["assumptions"],
                formal=receipt["formal"], checker_sha256=proof["checker_sha256"],
                verification_sha256=v.digest(receipt))


def checked_adapter(slot, goal, proof, checked):
    name = ADAPTERS[slot]
    adapter = case.ADAPTERS[name]
    if slot in FILES:
        v.fields(proof, "files")
        v.fields(proof["files"], FILES[slot])
        proof = dict(files={k:v.raw(doc) for k, doc in proof["files"].items()})
    if slot == "coverage":
        v.need(type(goal["n"]) is int and 1 <= goal["n"] <= 6, "unsupported coverage window")
    if slot == "lp":
        linear_extent(goal["constraints"])
    parents = {}
    if slot in ("lift", "export"):
        key, _, rule = LINKS[slot]
        parents[key] = checked[key]
    result, assumptions, _ = adapter.check(goal, proof, parents, {}, {})
    if parents:
        edges = [dict(id=key, role="inference", rule=rule)]
        v.load("check_case_contract").bridges(dict(adapter=name, parents=edges),
            dict(parents=edges), parents, goal, result, proof)
    checked[slot] = dict(goal=goal, evidence=proof, conclusion=result)
    return dict(rule=name, claim=result, assumptions=assumptions,
                checker_sha256=case.fingerprint(adapter.checkers))


def linear_extent(matrix):
    for field in ("rows", "columns"):
        v.need(type(matrix[field]) is int and 0 < matrix[field] <= 4096, "matrix dimension")
    v.need(matrix["rows"]*matrix["columns"] <= 1_000_000, "matrix extent")


def support(goal, proof):
    linear = v.load("check_linear")
    v.fields(goal, "matrix target labels max_visits")
    v.fields(proof, "witness exclusion")
    linear_extent(goal["matrix"])
    matrix = linear.Matrix(goal["matrix"])
    labels, visits = goal["labels"], goal["max_visits"]
    v.need(type(labels) is list and all(type(x) is str and x for x in labels)
           and len(labels) == len(set(labels)) == matrix.columns, "changed support labels")
    v.need(type(visits) is int and 0 < visits <= linear.EXCLUSION_VISITS, "support allocation")
    witness = linear.sparse(proof["witness"], matrix.columns)
    z = linear.vector(goal["target"], matrix.columns)
    v.need(not any(matrix.apply(witness)) and linear.dot(witness, z) != 0, "infeasible witness")
    chosen = [k for k, x in zip(labels, witness, strict=True) if x]
    exc = proof["exclusion"]
    v.need(type(exc["through_size"]) is int and 0 <= exc["through_size"] < len(chosen),
           "invalid exclusion range")
    try:
        lower = linear.check_exclusion(matrix, z, exc, max_visits=visits)
    except linear.Refused:
        # A checked feasible point survives independent exhaustion of the
        # smaller-support allocation. No exclusion level has been checked.
        lower = None
    minimum = lower is not None and len(chosen) == lower["excluded_through"] + 1
    return dict(rule="support_exclusion", claim=dict(feasible=True, labels=chosen,
                minimum_proved=minimum, exclusion=lower), assumptions=[],
                checker_sha256=case.fingerprint(["verification/check_linear.py"]))


def replay(slot, goal, proof, checked, lean):
    if slot in COMPOSITIONS:
        return composition(slot, goal, proof, lean)
    if slot in ADAPTERS:
        return checked_adapter(slot, goal, proof, checked)
    if slot == "moment":
        graph = case._analysis()
        v.need(Path(graph.__file__).resolve() == ROOT/"companions/discovery/analysis/proof_graph.py",
               "wrong graph checker")
        v.need([node.get("rule", node.get("goal", {}).get("kind")) for node in goal["nodes"]] ==
               ["literal-ramp-energy", "literal-ramp-energy", "join-literal-energy",
                "energy-to-literal-moment"] and goal["target"] == goal["nodes"][-1]["id"]
               and goal["nodes"][2]["parents"] == [node["id"] for node in goal["nodes"][:2]]
               and goal["nodes"][3]["parents"] == [goal["nodes"][2]["id"]], "wrong moment graph")
        report = graph.audit_scope(goal, proof)
        return dict(rule=report["result"]["rule"], claim=report["result"], graph=report["nodes"],
                    assumptions=report["result"]["unresolved"], checker_sha256=v.digest(report["rules"]))
    if slot == "flags":
        claim = v.load("check_flag_descent").check(goal, proof)
        return dict(rule="flag_descent", claim=claim, assumptions=claim["conditional_on"],
                    checker_sha256=case.fingerprint(["verification/check_flag_descent.py",
                                                     "verification/check_linear.py"]))
    if slot == "support":
        return support(goal, proof)
    v.need(slot == "instance", "unknown transition")
    family = checked["family"]
    source = v.validate(family["goal"])
    limits = family["goal"]["limits"]
    claim = v.load("check_composition_conditions").specialize(source, family["conclusion"], goal,
                                                            limits["max_bits"], limits["replay_work"])
    v.need(v.raw(proof) == v.raw(claim), "changed assignment or application")
    return dict(rule="specialize_condition", claim=claim, assumptions=claim["obligations"],
                checker_sha256=case.fingerprint(["verification/check_composition_conditions.py"]))



def support_program(goal):
    """Build the unique signed-variable feasibility LP from the retained support question."""
    linear=v.load("check_linear")
    v.fields(goal,"matrix target labels max_visits")
    v.fields(goal["matrix"],"rows columns entries",["format"])
    linear_extent(goal["matrix"])
    a=linear.Matrix(goal["matrix"])
    n=a.columns
    z=linear.vector(goal["target"],n)
    labels=goal["labels"]
    v.need(type(labels) is list and all(type(x) is str and x for x in labels)
           and len(labels)==len(set(labels))==n,"invalid support basis")
    v.need(type(goal["max_visits"]) is int and 0<goal["max_visits"]<=linear.EXCLUSION_VISITS,"visit limit")
    linear_extent(dict(rows=a.rows+1,columns=2*n))
    rows=a.by_row+[[(i,x) for i,x in enumerate(z) if x]]
    entries=[[i,j+offset,linear.text(sign*x)] for i,row in enumerate(rows)
             for offset,sign in ((0,1),(n,-1)) for j,x in row]
    return dict(constraints=dict(rows=a.rows+1,columns=2*n,entries=entries),
                rhs=["0"]*a.rows+["1"],objective=["0"]*(2*n))


def review_support(question,evidence,prefix):
    linear=v.load("check_linear")
    v.need(type(evidence) is dict and len(v.raw(evidence))<=question["max_evidence_bytes"],"support evidence size")
    v.fields(evidence,"lp export labels",["exclusion"])
    goal=question["goals"]["support"]
    program=support_program(goal)
    v.need(goal["labels"]==evidence["labels"],"signed basis substitution")
    checked={}
    first=replay("lp",program,evidence["lp"],checked,None)
    v.need(first["claim"]["status"]=="optimal","a verified primal is required")
    target=case.ADAPTERS["linear_program_portable"].derive(checked,{})
    portable=replay("export",target,evidence["export"],checked,None)
    n=len(goal["labels"])
    p=linear.sparse(first["claim"]["primal"],2*n)
    x=[l-r for l,r in zip(p[:n],p[n:],strict=True)]
    v.need(not any(linear.Matrix(goal["matrix"]).apply(x)) and linear.dot(linear.vector(goal["target"],n),x)==1,
           "normalization or kernel changed")
    witness=linear.sparse_text(x)
    chosen=[goal["labels"][i] for i,t in enumerate(x) if t]
    claim=dict(feasible=True,labels=chosen,minimum_proved=len(chosen)==1,exclusion=None)
    if "exclusion" in evidence:
        if prefix is not None:
            base=dict(evidence)
            del base["exclusion"]
            v.need(v.raw(review_support(question,base,None))==v.raw(prefix),"stale feasible point")
        claim=support(goal,dict(witness=witness,exclusion=evidence["exclusion"]))["claim"]
    else:
        v.need(prefix is None,"no additional support evidence")
    claim.update(witness=witness,pairing="1")
    return dict(format="encabulator/linked-review-v2",journey="J07",status="replayed",
                rule="lp_to_support",request_sha256=v.digest(question),evidence_sha256=v.digest(evidence),
                program_sha256=v.digest(program),portable_sha256=v.digest(evidence["export"]),
                checker_sha256=v.digest([first["checker_sha256"],portable["checker_sha256"],
                    sha256(Path(__file__).read_bytes()).hexdigest()]),conclusion=claim,
                pending=[] if claim["minimum_proved"] else ["remaining_support_exclusions"])



def review_source(question,evidence,slots,lean,prefix):
    """Review the same proof as composition_solve. A reduction alone has no verdict."""
    q=question["goals"]["source"]
    v.need(len(v.raw(evidence))<=question["max_evidence_bytes"],"oversize linked proof")
    result=dict(format="encabulator/linked-review-v2",journey="J06",request_sha256=v.digest(question),
                evidence_sha256=v.digest(evidence),source_request_sha256=v.digest(q),
                checker_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    if evidence.get("format")=="encabulator/composition-proof-v1":
        receipt=v.check(q,evidence,lean=lean)
        nodes=evidence["candidate"]["nodes"]
        if prefix is not None:
            v.need(v.raw(review_source(question,{"reduction":nodes[0]},slots,None,None))==v.raw(prefix),
                   "changed reduction prefix")
        result.update(status="replayed",pending=[],verification=receipt)
    else:
        v.fields(evidence,"reduction")
        v.need(prefix is None,"expected full proof on restart")
        s=v.validate(q)
        plan=v.selected(q,s,"contraction_to_couple_v1","derived_source")
        node=evidence["reduction"]
        v.fields(node,"id method parents goal_sha256 evidence")
        v.need(node["id"]=="reduction" and node["method"]=="source_reduction_v1" and node["parents"]==[]
               and node["goal_sha256"]==v.digest(v.questions(q,s,plan)["reduction"]),"changed first goal")
        cert=node["evidence"]
        src=s["source"]
        if src["kind"]=="integral_schur":
            v.fields(cert,"response contraction root")
            v.load("check_integral_schur").check(src,cert,q["limits"]["max_bits"],q["limits"]["replay_work"])
        else:
            v.need(q["limits"]["max_bits"]>=4096 and q["limits"]["replay_work"]>=32768,"causal budget")
            claim=v.load("check_ic").check(src,cert)
            v.need(claim["compression"] is True,"no contraction")
        nodes=[node]
        result.update(status="stopped",pending=list(slots[1:]))
    result["records"]=[dict(id=n["id"],method=n["method"],parents=n["parents"],
                             receipt_sha256=v.digest(n)) for n in nodes]
    return result


def review(question, evidence, *, lean=None, prefix=None):
    """Replay all supplied steps. Omitted suffixes stay named obligations."""
    slots = manifest(question)
    v.strict(evidence)
    if question["format"] == "encabulator/linked-question-v3":
        return review_v3(question, evidence, slots, prefix)
    if question["format"]=="encabulator/linked-question-v2":
        if question["journey"]=="J05":
            return review_tensor(question,evidence,lean,prefix)
        if question["journey"]=="J07":
            return review_support(question,evidence,prefix)
        return review_source(question,evidence,slots,lean,prefix)
    v.need(type(evidence) is dict and set(evidence) == set(slots[:len(evidence)])
           and len(v.raw(evidence)) <= question["max_evidence_bytes"], "not a bounded prefix")
    checked, records, obligations = {}, [], []

    def receipt():
        pending = list(slots[len(records):])
        payload = {k:evidence[k] for k in slots[:len(records)]}
        outstanding = list(obligations)
        if "requested_link" in question:
            outstanding.append(question["requested_link"])
        return dict(format="encabulator/linked-review-v1", journey=question["journey"],
            request_sha256=v.digest(question), evidence_sha256=v.digest(payload),
            checker_sha256=case.fingerprint(["verification/check_linked_workflow.py",
                "verification/check_composition.py", "verification/check_case_contract.py",
                "companions/discovery/research_case.py"]),
            status="stopped" if pending or outstanding else "conditional" if any(r["assumptions"] for r in records)
                   else "replayed", records=records, pending=pending, obligations=outstanding)

    if prefix is not None:
        v.need(type(prefix) is dict and type(prefix.get("records")) is list
               and len(prefix["records"]) <= len(evidence), "invalid resume length")
    for slot in slots:
        if prefix is not None and len(prefix["records"]) == len(records):
            v.need(v.raw(receipt()) == v.raw(prefix), "stale or changed prefix")
            prefix = None
        if slot not in evidence:
            break
        goal, proof = question["goals"][slot], evidence[slot]
        row = replay(slot, goal, proof, checked, lean)
        claim = row["claim"]
        checked.setdefault(slot, dict(goal=goal, conclusion=claim))
        row.update(id=slot, goal_sha256=v.digest(goal), proof_sha256=v.digest(proof), parents=[])
        row.setdefault("formal", False)
        if slot in LINKS:
            parent, role, rule = LINKS[slot]
            row["parents"].append(dict(id=parent, role=role, rule=rule,
                receipt_sha256=v.digest(next(r for r in records if r["id"] == parent))))
        records.append(row)
        if slot == "support" and not claim["minimum_proved"]:
            obligations.append("remaining_support_exclusions")
            if claim["exclusion"] is None:
                obligations.append("support_visit_budget")
        if slot == "flags":
            obligations.extend(["quotient_comparison", "overlap", "global_vanishing"])
        if slot == "coverage" and claim["missing"]:
            obligations.append("relative_coverage")
        if slot == "instance" and claim["status"] == "open":
            obligations.append("instance_implication")
        if claim.get("status") == "unknown":
            obligations.append(slot+"_unresolved")
        for item in claim.get("obligations", []):
            if item not in obligations:
                obligations.append(item)
    result = receipt()
    if prefix is not None:
        v.need(v.raw(result) == v.raw(prefix), "stale or changed receipt")
    return result


def resume(question, evidence, receipt, *, lean=None):
    """Re-establish a previous prefix before allowing an append-only continuation."""
    v.need(type(receipt) is dict, "missing prefix receipt")
    return review(question, evidence, lean=lean, prefix=receipt)


def read(path):
    with path.open("rb") as f:
        data = f.read(MAX_BYTES+1)
    v.need(len(data) <= MAX_BYTES, "oversize document")
    return case.strict_json(data, str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--resume", type=Path, help="independently retained prefix receipt")
    parser.add_argument("--lean", help="trusted offline Lean executable")
    args = parser.parse_args()
    q, e = read(args.question), read(args.evidence)
    if args.resume:
        return resume(q, e, read(args.resume), lean=args.lean)
    return review(q, e, lean=args.lean)


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(v.raw(main()))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError,
            ArithmeticError, RuntimeError, OSError) as exc:
        sys.exit(str(exc))
