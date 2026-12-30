"""Join independently replayed children and bind objectives to retained inputs."""
from hashlib import sha256
import os
from pathlib import Path
import tempfile

from .batches import proposal_cache
from .failures import Code, ToolFailure
from .limits import encode, decode, replay_budget
from .registry import ROOT
from .shtuka import _checker, identities, shtuka

PIN = "5af18f89c08a85b6b2a9205eaf7be56d4141b6abcbdd2c85b4b4478abfbece3e"
ADVANCED_PIN = "40d7a90e224eb3c5766f4919706f1c6c3c7f62ba19dfb3e357a853d4a0aedf0d"
FORMAT = "encabulator/shtuka-composition-v1"


PAGE_SOURCES = frozenset({
    "block_window", "select_candidates", "discover_conditions", "compressed_tower",
    "transport_page", "schur_pages", "integral_pages", "translated_couple",
    "family_pages", "boardman_pages", "filtered_page_ranks",
})
COMPOSITION_SOURCES = PAGE_SOURCES | {
    "causal_pages", "indexed_family_pages", "sparse_family_pages", "pivot_plan", "symbolic_conditions",
}


def action_scope(operation, data=None):
    """Offer page operations only for selections that can yield page witnesses."""
    if operation == "select_candidates" and data is not None:
        operation = data.get("operation")
        pages = operation in PAGE_SOURCES and operation != "select_candidates"
        return pages, pages
    return (operation is None or operation in PAGE_SOURCES,
            operation is None or operation in COMPOSITION_SOURCES)


def formal_ready():
    """Use the bundled modules and compiler, independent of the study checkout."""
    from .solver_composition import lean_runtime
    if lean_runtime() is None:
        return False
    try:
        for name, pin in (("Integrated", PIN), ("Advanced", ADVANCED_PIN)):
            body = (ROOT / "research/kits/shtuka" / (name + ".lean")).read_bytes()
            if sha256(body.replace(b"\r\n", b"\n")).hexdigest() != pin:
                return False
        return True
    except OSError:
        return False


def _compiler(formal):
    import subprocess
    path = os.environ.get("ENCABULATOR_LEAN", "")
    if Path(path).is_absolute():
        try:
            return formal._compiler(path)
        except (ValueError, OSError, subprocess.SubprocessError):
            pass
    raise ToolFailure(Code.UNAVAILABLE, "Configure the pinned Lean 4.37.1 compiler for formal replay")


def _schedule_checks(pairs, checker):
    """Compile only pinned code and validated numbers from the reviewed image chart."""
    if not pairs:
        return []
    formal = checker.load("check_composition_formal")
    compiler = _compiler(formal)
    body = (ROOT / "research/kits/shtuka/Integrated.lean").read_bytes().replace(b"\r\n", b"\n")
    checker.need(sha256(body).hexdigest() == PIN, "schedule source mismatch")
    lines = [line for line in body.decode().splitlines() if not line.startswith("#print ")]
    lines.append("namespace RE2.Integrated")
    checked = []
    for i, pair in enumerate(pairs):
        answer = pair["evidence"]["result"]
        proof, claim = answer["proof"], answer["conclusion"]
        gaps = [checker.integer(b-a,0,32) for image in proof["images"] for a,b in image["joint"]]
        n = checker.integer(len(proof["degrees"]),0,12)
        first = checker.integer(claim["stable_from"],0,33)
        final = checker.integer(claim["stable_dimension"],0,12)
        rows = [", ".join(str(checker.integer(x,0,33)) for x in row) for row in claim["pages"]]
        table = "["+", ".join("⟨"+row+"⟩" for row in rows)+"]"
        lines.extend([f"def input{i} : Chart := ⟨{n},{gaps}⟩",
                      f"def result{i} : List Row := {table}",
                      f"theorem accepted{i} : check input{i} result{i} {first} {final} = true := by decide",
                      f"example := checker_sound input{i} result{i} {first} {final} accepted{i}"])
        checked.append(dict(goal_sha256=checker.digest(pair["goal"]),gaps=gaps,
                            stable_from=first,survivors=final))
    lines.append("end RE2.Integrated")
    with tempfile.TemporaryDirectory() as work:
        formal._compile(compiler,Path(work),"Schedule","\n".join(lines)+"\n")
    return checked


def _family_checks(op, data, result, checker):
    """Instantiate only affine laws and event coordinates from independent replay."""
    if op not in ("indexed_family_pages", "translated_couple", "sparse_family_pages"):
        return None
    formal = checker.load("check_composition_formal")
    compiler = _compiler(formal)
    body = (ROOT / "research/kits/shtuka/Advanced.lean").read_bytes().replace(b"\r\n", b"\n")
    checker.need(sha256(body).hexdigest() == ADVANCED_PIN, "translation source mismatch")
    lines = [line for line in body.decode().splitlines() if not line.startswith("#print ")]
    lines.append("namespace RE2.Advanced")
    def integer(v):
        return f"({checker.integer(v,-1_000_000,1_000_000)})"
    def event(i, p, q):
        r = checker.integer(q-p,0,20_000)
        lines.append(f"theorem event{i} : active {integer(p)} {integer(q)} {r} := "
                     f"(active_iff {r}).mpr (by decide)")
    if op == "indexed_family_pages":
        source = data["source"]
        for i, block in enumerate(source["head"]):
            event(i,block["x"],block["y"])
        for i,name in enumerate(("positive","negative")):
            ray = source[name]
            x,b = map(integer,ray["x"])
            y,c = map(integer,ray["y"])
            a,d = map(integer,ray["degree"])
            lines.append(f"theorem delay{i} (k : Nat) : {x}+{b}*(k : Int) < {y}+{c}*(k : Int) := "
                         f"tailBound {x} {y} {b} {c} (by decide) (by decide) k")
            lines.append(f"theorem finite{i} (k l : Int) (h : {a}+{d}*k = {a}+{d}*l) : k=l := "
                         f"injectiveDegree {a} {d} k l (by decide) h")
        scope = "head_events_and_degreewise_finite_delayed_rays"
    elif op == "translated_couple":
        levels = result["local"]["pages"]["evidence"]["result"]["proof"]["filtration"]
        for i,(u,v) in enumerate(result["pairs"]):
            p,q = levels[u],levels[v]
            event(i,p,q)
            lines.append(f"theorem translate{i} (s : Int) (r : Nat) : "
                         f"active ({integer(p)}+s) ({integer(q)}+s) r ↔ "
                         f"active {integer(p)} {integer(q)} r := shiftedEvent s r")
        scope = "paired_events_and_translation"
    else:
        n = integer(data["block"])
        r = checker.integer(result["stable_from"],2,1_000_002)
        lines.append(f"theorem cutoff : stable {n} {r} ∧ ¬stable {n} {r-1} := by "
                     f"simp only [firstStable]; decide")
        scope = "least_stable_page"
    lines.append("end RE2.Advanced")
    with tempfile.TemporaryDirectory() as work:
        formal._compile(compiler,Path(work),"Translation","\n".join(lines)+"\n")
    return dict(scope=scope,source_sha256=ADVANCED_PIN,question_sha256=checker.digest(data))

def _pairs(op,r):
    if op == "translated_couple":
        return [r["local"]["pages"]]
    if op == "select_candidates":
        return [w[k] for candidate in r["witnesses"] for w in [candidate.get("subject",candidate)]
                for k in ("pages","reduced_pages") if isinstance(w,dict) and k in w]
    if op == "causal_pages":
        return [r["prefix"]["subject"]["pages"]]
    if op == "block_window":
        return [v[k] for v in r["witnesses"] for k in ("pages","reduced_pages")]
    if op == "integral_pages":
        r = r["schur_pages"]
    if op in ("discover_conditions","compressed_tower"):
        r = r["subject"]
    if op in ("filtered_page_ranks","schur_pages","transport_page","family_pages",
              "boardman_pages","compressed_tower","discover_conditions","integral_pages"):
        return [r[k] for k in ("pages","reduced_pages") if k in r]
    return []


def _obligations(op,r):
    rows = r["witnesses"] if op == "block_window" else [r]
    missing = []
    for i,row in enumerate(rows):
        for side in ("original","reduced"):
            if isinstance(row.get(side),dict):
                tower = row[side].get("translation",{}).get("summary",{})
                missing.extend(dict(witness=i,side=side,obligation=k) for k in tower.get("obligations",[]))
        summary = row.get("subject",row).get("summary",{})
        missing.extend(dict(witness=i,side="subject",obligation=k) for k in summary.get("obligations",[]))
    if op == "block_window" and not r["complete"]:
        missing.append(dict(obligation="remaining_blocks"))
    if op == "select_candidates":
        if not r.get("complete",True):
            missing.append(dict(obligation="remaining_candidates"))
        for index,w in enumerate(r["witnesses"]):
            missing.extend(dict(o,candidate_witness=index) for o in _obligations("candidate",w))
    return missing

def _joined(op, data, evidence, reviewing, checker):
    from .solver_composition import composition_solve, _load, CHECKER
    if reviewing:
        checker.fields(evidence,"format finite children links conclusion")
        checker.same(evidence["format"],FORMAT)
        base = shtuka("check",op,data,evidence["finite"])
    else:
        base = shtuka("solve",op,data)
    result = base["evidence"]["result"]
    pairs = _pairs(op,result)
    handoffs = base["handoffs"]
    if not handoffs and not pairs:
        raise ToolFailure(Code.INVALID, "No composition rule for this operation. Use solve or check.")
    # Regenerate every request and policy. Bind proof reuse to the entire question,
    # checker and compiler identity. Never cache a decision across worker calls.
    links, proofs, facts, receipts = {}, {}, {}, {}
    cache = proposal_cache()
    api = _load(CHECKER)
    for name,args in handoffs.items():
        req = args["request"]
        kind = req["objects"][req["subject"]]["kind"]
        key = checker.digest(req)
        links[name] = key
        if key not in proofs:
            if reviewing:
                proof = evidence["children"][key]
                claim = composition_solve(**args,action="check",proof=proof)
            else:
                token = ("composition",key,api.checker_identity(kind),PIN,
                         os.environ.get("ENCABULATOR_LEAN",""))
                if cache is not None and token in cache:
                    proof = decode(cache[token])
                    claim = composition_solve(**args,action="check",proof=proof)
                else:
                    response = composition_solve(**args)
                    if not response.get("proof"):
                        raise ToolFailure(Code.LIMIT, "Child proof incomplete or requires offline delivery")
                    proof,claim = response["proof"], response["verification"]
                    if cache is not None:
                        cache[token] = encode(proof)
            checker.need(claim["formal"] == req["objective"]["formal"],"wrong proof level")
            proofs[key] = proof
            receipts[key] = claim
        receipt = receipts[key]
        conclusion = receipt["conclusion"]
        if name in ("original_conditions","reduced_conditions"):
            fact = result.get("support",result)[name.removesuffix("_conditions")]["root"]
            checker.same([conclusion["family_sha256"],conclusion["certificate"]],
                         [fact["family_sha256"],fact["conditions"]["certificate"]])
        if name == "integral_schur":
            outer = result.get("subject",result.get("schur_pages",result))
            if "schur" in outer:
                checker.same(conclusion,outer["schur"]["root"])
        if name == "indexed_couple":
            checker.same(conclusion,result["boardman"]["evidence"]["result"]["conclusion"])
        if name == "finite_convergence":
            checker.same([conclusion["image_member"],conclusion["torsion"],conclusion["strong_convergence"]],
                         [result["summary"]["integral_member"],result["summary"]["h1"]["torsion"],True])
        if name == "filtered_family":
            checker.need(conclusion["obstruction_route"] == data.get("route",data.get("data",{}).get("route"))
                         and conclusion["boardman_applied"] and conclusion["strong_convergence"],
                         "unbound family transfer")
        facts[name] = {k:receipt[k] for k in ("formal","scope","objective_met","proof_sha256","rule")}
    schedule = _schedule_checks(pairs,checker)
    conclusion = dict(scope="joint_checked_premises",operation=op,input_sha256=base["evidence"]["input_sha256"],
                      schedule_pin=PIN, schedules=schedule, premises=facts,
                      premises_met=all(x["objective_met"] for x in facts.values()),
                      outstanding=_obligations(op,result))
    translation = _family_checks(op,data,result,checker)
    if translation:
        conclusion["translation_check"] = translation
    bundle = dict(format=FORMAT,finite=base["evidence"],links=links,children=proofs,conclusion=conclusion)
    if reviewing:
        checker.same(bundle,evidence)
    _,blocked = replay_budget("shtuka",dict(action="review",operation=op,data=data,evidence=bundle))
    if blocked:
        raise ToolFailure(Code.LIMIT,"Joined replay too large. Reduce the chunk or check each handoff separately.")
    return dict(status="composed",verified=True,evidence=bundle,conclusion=conclusion)

def _metrics(r, formal=False):
    subject = r.get("subject",r.get("schur_pages",r.get("local",r)))
    if "pages" not in subject:
        raise ToolFailure(Code.INVALID, "A page source is required")
    claim = subject["pages"]["evidence"]["result"]["conclusion"]
    facts = dict(stable_by=claim["stable_from"],survivors_at_least=claim["stable_dimension"])
    if "schur" in subject:
        facts["integral_member"] = subject["schur"]["root"]["image_member"]
        facts["smith_diagonal"] = subject["schur"]["root"]["smith_diagonal"]
    if "original" in r and "chain_bound" in r["original"]:
        facts["chain_at_most"] = r["original"]["chain_bound"]
    if formal:
        facts["formal_schedule"] = True
    return facts


def _evaluate(op,d,evidence,objectives,c):
    if not objectives or len(objectives)>64:
        raise ToolFailure(Code.INVALID,"Specify 1 to 64 objectives")
    composed = evidence.get("format") == FORMAT
    if composed:
        joined = _joined(op,d,evidence,True,c)
        result = evidence["finite"]["result"]
    else:
        result = shtuka("check",op,d,evidence)["evidence"]["result"]
    formal = composed and bool(joined["conclusion"]["schedules"])
    metrics = {}
    if op == "block_window":
        for row in result["rows"]:
            if "witness" in row:
                w = result["witnesses"][row["witness"]]
                metrics[row["index"]] = _metrics(dict(w,schur=result["schur"],
                                                    original=result["support"]["original"]),formal)
            else:
                metrics[row["index"]] = {}
    elif op == "select_candidates":
        for i,row in enumerate(result["decisions"]):
            metrics[row.get("index",i)] = (_metrics(result["witnesses"][row["witness"]],formal)
                                          if "witness" in row else {})
    elif op in PAGE_SOURCES:
        metrics[0] = _metrics(result,formal)
    else:
        raise ToolFailure(Code.INVALID,"Evaluate supports checked page sources only")
    limits={"stable_by":33, "chain_at_most":12, "survivors_at_least":12}
    signs={"stable_by":1,"chain_at_most":1,"survivors_at_least":-1}
    answers=[]
    for q in objectives:
        if not q or not set(q)<=set(limits)|{"integral_member","formal_schedule"}:
            raise ToolFailure(Code.INVALID,"Unknown or missing criterion")
        for k,x in q.items():
            if k in limits:
                c.integer(x,0,limits[k])
            else:
                c.need(type(x) is bool and (k!="formal_schedule" or x),"expected boolean criterion")
        decisions, scores = [], {}
        for i,row in metrics.items():
            missing = sorted(set(q)-set(row))
            failed=[k for k,x in q.items() if k in row and (
                (row[k]-x)*signs[k]>0 if k in signs else x!=row[k])]
            status = "fail" if failed else ("unresolved" if missing else "pass")
            if status == "pass":
                scores[i] = tuple(signs[k]*row[k] for k in signs if k in q)
            decisions.append(dict(index=i,status=status,facts=row,failed=sorted(failed),missing=missing))
        # Equal score vectors all survive. Coverage is confined to the submitted list.
        front=[i for i,v in scores.items() if not any(w!=v and all(x<=y for x,y in zip(w,v))
                                                        for w in scores.values())]
        answers.append(dict(objective_sha256=c.digest(q),decisions=decisions,pareto=front,
                            complete=result.get("complete",True) and
                            all(x["status"]!="unresolved" for x in decisions)))
    return dict(status="evaluated",verified=True,
                assessment=dict(evidence_sha256=c.digest(evidence),scope="listed_candidates",
                                chain_scope="presented_support_graph",answers=answers))


def _plan(op,d,c):
    args=c.validate(op,d)
    n=len(c.raw(args))
    plan=dict(operation=op,input_sha256=c.digest(args),headroom_bytes=65536-n,
              evidence_limit=163840,work_limit=10_000_000,identity=identities(),
              route="direct",scope="advisory",assumptions=["No mathematical conclusion"])
    if op=="block_window":
        first=d["start"]
        width=4 if d["step"] else 8
        plan.update(route="shared_source",recommended_limit=min(width,d["limit"]),
                    next_start=min(len(d["blocks"]),first+min(width,d["limit"])))
    if op=="select_candidates":
        if d.get("partial") is True:
            first=c.integer(d["start"],0,len(d["candidates"])-1)
            width=c.integer(d["limit"],1,16)
            plan.update(recommended_limit=min(width,4),next_start=min(len(d["candidates"]),first+min(width,4)))
        distinct=len({c.digest(x) for x in d["candidates"]})
        plan.update(route="shared_witnesses" if distinct<len(d["candidates"]) else "ordered_selection",
                    distinct=distinct)
    return dict(status="planned",plan=plan)


def pipeline(action,op,data,evidence,objectives):
    checker = _checker()
    try:
        checker.validate(op,data)
        if (action in ("review","evaluate")) != (evidence is not None):
            raise ToolFailure(Code.INVALID,"Review and evaluate require evidence. Plan and compose take none.")
        if action=="plan":
            return _plan(op,data,checker)
        evaluate, join = action_scope(op, data)
        if action == "evaluate":
            if not evaluate:
                raise ToolFailure(Code.INVALID, "Evaluate supports checked page sources only")
            return _evaluate(op,data,evidence,objectives,checker)
        if not join:
            raise ToolFailure(Code.INVALID, "No composition rule for this operation. Use solve or check.")
        return _joined(op,data,evidence,action=="review",checker)
    except ToolFailure:
        raise
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,AssertionError) as exc:
        code = Code.REJECTED if evidence is not None else Code.INVALID
        raise ToolFailure(code,str(exc)[:240] or "Unbound composition") from exc
