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
FORMAT = "encabulator/shtuka-composition-v1"


def _schedule_checks(pairs, checker):
    """Compile only pinned code and validated numbers from the reviewed image chart."""
    if not pairs:
        return []
    formal = checker.load("check_composition_formal")
    path = os.environ.get("ENCABULATOR_LEAN")
    if not path:
        raise ToolFailure(Code.UNAVAILABLE, "Schedule replay requires the pinned Lean compiler")
    compiler = formal._compiler(path)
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


def _pairs(op,r):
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
    bundle = dict(format=FORMAT,finite=base["evidence"],links=links,children=proofs,conclusion=conclusion)
    if reviewing:
        checker.same(bundle,evidence)
    _,blocked = replay_budget("shtuka",dict(action="review",operation=op,data=data,evidence=bundle))
    if blocked:
        raise ToolFailure(Code.LIMIT,"Joined replay too large. Reduce the chunk or check each handoff separately.")
    return dict(status="composed",verified=True,evidence=bundle,conclusion=conclusion)

def _metrics(r, formal=False):
    subject = r.get("subject",r)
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
    elif op in ("discover_conditions","compressed_tower","transport_page","schur_pages",
                "family_pages","boardman_pages","filtered_page_ranks"):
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
        if action=="evaluate":
            return _evaluate(op,data,evidence,objectives,checker)
        return _joined(op,data,evidence,action=="review",checker)
    except ToolFailure:
        raise
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,ArithmeticError,AssertionError) as exc:
        code = Code.REJECTED if evidence is not None else Code.INVALID
        raise ToolFailure(code,str(exc)[:240] or "Unbound composition") from exc
