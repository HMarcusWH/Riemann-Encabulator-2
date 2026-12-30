"""Construct versioned calculus tuples, using the registered native providers.

No caller can supply a path, override a projection, or submit their own graph.
The caller of build independently checks the assembled proof before delivery.
"""
from fractions import Fraction as Q
from pathlib import Path

HERE = Path(__file__).resolve().parent


def leaf(question, native, reviewer, book, errors, v):
    if min(book.left, book.build_left) <= 0:
        raise OverflowError("no remaining calculus budget")
    req = dict(question, mode="direct", limits=dict(max_attempts=1, max_bits=book.bits,
               construct_work=book.build_left, replay_work=book.left))
    result = native("solver", "solve", req)
    if result.get("status") == "open":
        raise OverflowError("solver reservation exhausted")
    if result.get("status") != "checked" or "evidence" not in result:
        raise errors("missing calculus evidence")
    evidence = result["evidence"]
    try:
        claim, cost = reviewer.check(question["goal"], evidence, book.bits, max_work=book.left)
        v.need(v.raw(result["conclusion"]) == v.raw(claim)
               and result["objective_met"] is v.load("calculus_roles").leaf_met(question, claim),
               "native objective, scope, or conclusion mismatch")
    except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        raise errors(str(exc)) from exc
    book.pay(cost)
    return dict(question=question, evidence=evidence, objective_met=result["objective_met"]), claim


def build(req, subject, choice, native, lean, work, v, module, solve, invalid, missing):
    roles = v.load("calculus_roles")
    spec = v.CALCULUS[subject["kind"]]
    tag, d = spec["id"], subject["data"]
    book = roles.Allocation(req, choice)
    goals = v.questions(req, subject, choice)
    facts, receipts, pins, nodes = {}, {}, {}, []
    reviewer = v.load("check_solver")
    def ask(question):
        return leaf(question, native, reviewer, book, invalid, v)

    try:
        roles.preflight(tag, d, spec, req["limits"])
        for slot in choice["slots"]:
            key = slot["id"]
            row = spec["roles"][key]
            mode = row["classification"]
            book.begin(subject, v.raw)
            if mode == "calculus":
                question = roles.application(subject, row, key, tag, facts)
                if type(question) is list:
                    extra = len(question)-1
                    book.pay(32*extra, attempts=extra, nodes=extra)
                    calls = [ask(q) for q in question]
                    value, fact = dict(applications=[v for v, _ in calls]), [t for _, t in calls]
                else:
                    value, fact = ask(question)
            elif mode == "child_composition" and subject.get("layout") == "shared_cells_v1":
                value, fact = shared(key, row, req, facts, v, roles, ask, book)
            elif mode in ("child_composition", "inherited_composition"):
                question = roles.nested(req, tag, key, row, d, facts, v.REGISTRY)
                book.reserve_child(question)
                if question["objective"]["formal"] and not lean:
                    raise missing("formal_child")
                result = solve(question, native, lean=lean)
                if result["status"] != "checked":
                    raise missing("unproved_"+key)
                fact = result["verification"]["conclusion"]
                value = dict(request=question, proof=result["proof"], objective_met=result["objective_met"])
            elif mode == "private_translation":
                method = row["method"]
                book.pay(roles.private_units(tag, d, method))
                if key == "majorant":
                    z = d["operator"]
                    fact = bounds(int(z["diagonal"]), z["divisor"], int(z["slope"]), int(z["offset"]),
                                  d["input_base"], d["weight_base"], d["start"], d["stop"])
                elif key == "short":
                    # Local fit coefficients are just a proposal. Review redoes
                    # the short integral from the split and original window.
                    w = receipts["local"]["evidence"]["result"]["proof"]["witness"]
                    fact = dict(method=d["method"], M=facts["split"]["M"], fit=w.get("fit"),
                                upper=w["short"], degree_cap=w["degree_cap"], strict_left=w["strict_left"])
                else:
                    provider = module(HERE / "composition_translations.py")
                    fact = provider.make(tag, key, d, facts, ask, native, roles, module, book)
                value = dict(inputs=inputs(v.digest, subject, row, facts), translation=fact)
            elif mode == "inference":
                fact = conclusion(tag, d, facts, module)
                value = fact
            else:
                raise ValueError("unregistered calculus role")
            node = dict(id=key, method=slot["method"], parents=v.expected_parents(slot, pins),
                        goal_sha256=v.digest(goals[key]), evidence=value)
            nodes.append(node)
            pins[key] = v.digest(node)
            facts[key], receipts[key] = fact, value
            work.update(book.report())
    except roles.Unavailable as exc:
        raise missing(str(exc)) from exc
    return dict(rule=choice["rule"], strategy=choice["strategy"], nodes=nodes)


def inputs(digest, subject, row, claims):
    return dict(subject_sha256=digest(subject), method=row["method"],
                parents=[dict(role=x, conclusion_sha256=digest(claims[x])) for x in row["parents"]])


def conclusion(tag, d, c, module):
    if tag == "C01":
        v = c["raw"]
        return dict(level=d["level"], full=v["full"], positive=v["positive"],
                    strict=c["agreement"]["verdict"], cells=v["cell_counts"],
                    normalized_moment=c["moment"]["moment"])
    if tag == "C02":
        return dict(level=d["level"], cutoff=c["scale"]["cutoff"], source="synthetic_rank_one",
                    margin=c["pair"]["common_margin"], both=c["pair"]["both"],
                    positive=c["positive"]["positive"], physical_dimensions=[
                        c["projection"][key]["dimension"] for key in ("even", "odd")],
                    trial_inertia=c["inertia"]["counts"], canonical=False)
    if tag == "C03":
        return dict(level=d["level"], full=c["full"]["full"], upper=c["long"]["long_upper"],
                    local=c["local"]["upper"], short=c["short"]["upper"], M=c["split"]["M"],
                    method=d["method"], checks=c["limit"]["checks"], qualified=c["limit"]["qualified"])
    if tag == "C06":
        j = c["joined"]
        return dict(level=j["hit"], X=j["X"], source_kind=j["source_kind"], canonical=False,
                    checks=j["checks"], qualified=j["qualified"], open_obligations=j["open_obligations"],
                    full=c["energy"]["full"], positive=c["energy"]["positive"],
                    margin=c["spectral"]["margin"], upper=c["green"]["upper"])
    if tag == "B11":
        m = c["majorant"]
        return dict(upper=c["sum"]["upper"], coarse=m["coarse"], worst_case=m["worst_case"],
                    prefix=m["prefix"], prefix_majorant=m["prefix_majorant"], gain=m["gain"],
                    first_omitted=m["first_omitted"], start=d["start"], all_enveloped_inputs=True)
    return module(HERE / "composition_translations.py").conclusion(tag, d, c)

def bounds(diagonal, divisor, slope, offset, base, weight, start, stop):
    """Solve d x_n - (a n+b) x_floor(n/k) = y_n, starting with d x_0=y_0."""
    d,k,a,b,B,W,N,H = diagonal,divisor,slope,offset,base,weight,start,stop
    if not all(type(v) is int for v in (d,k,a,b,B,W,N,H)):
        raise ValueError("integer stream parameters required")
    if not (abs(d)==1 and 2<=k<=64 and max(abs(a),abs(b))<2**20 and 0<=N<H<=256
            and 2<=B<W<=1024 and 2*abs(a)+abs(b)<B):
        raise ValueError("lag, input envelope or decay is outside the proof domain")
    alpha = Q(2*abs(a)+abs(b),B)
    gain = 1/(1-alpha)
    r = Q(B,W)
    # Choose one driving signal that attains the absolute row norm at all
    # indices at once. The recurrence is triangular, so no sign is revisited.
    xs,signs = [],[]
    head = Q(0)
    for n in range(H):
        z = (a*n+b)*xs[n//k] if n else 0
        sign = -1 if z<0 else 1
        x = d*(sign*B**n+z)
        xs.append(x)
        signs.append(sign)
        if n>=N:
            head += Q(abs(x),W**n)
    coarse = gain*r**N/(1-r)
    rest = r**H/(1-r)
    simple = head+gain*rest
    # j(n)=n-floor(n/k) is nondecreasing. n<=2j and B>=2, so the
    # residual multiplier is bounded by its value at j(H).
    j = H-H//k
    outer = Q(2*abs(a)*j+abs(b),B**j)
    low = head+rest
    high = low+gain*outer*rest
    return dict(alpha=str(alpha),gain=str(gain),ratio=str(r),signs=signs,first_omitted=H,
                coarse=str(coarse),prefix=str(head),prefix_majorant=str(simple),
                tail_factor=str(outer),worst_case=[str(low),str(high)])


def shared(key, row, req, c, v, roles, ask, book):
    """Use one common scale and energy integral for the three receivers."""
    target, goals = roles.shared_questions(req, key, row, c, v.REGISTRY, v.CALCULUS, book)
    applications, results = {}, {}
    for name, question in goals.items():
        applications[name], results[name] = ask(question)
    d = target["data"]
    level = d["level"]
    if key == "energy":
        energy = results["raw"]
        claim = dict(level=level, full=energy["full"], positive=energy["positive"],
                     cells=energy["cell_counts"], normalized_moment=results["moment"]["moment"],
                     strict=Q(energy["positive"][1]) < Q(energy["full"][0]))
    elif key == "spectral":
        proj, pair = results["projection"], results["pair"]
        forms = [Q(results["lift"][side]["form"]) for side in ("even", "odd")]
        counts = [sum(x > 0 for x in forms), sum(x < 0 for x in forms), forms.count(0)]
        claim = dict(level=level, cutoff=c["scale"]["cutoff"], source=pair["source_kind"],
                     canonical=False, both=pair["both"], margin=pair["common_margin"],
                     positive=c["energy"]["positive"], trial_inertia=counts,
                     physical_dimensions=[proj[side]["dimension"] for side in ("even", "odd")])
    else:
        z = results["local"]
        e = Q(d["epsilon"])
        bound = c["scale"]["X"]**e.numerator
        u = Q(z["complete"])
        checks = dict(q=u**e.denominator <= bound, one_plus_q=(1+u)**e.denominator <= bound)
        claim = dict(level=level, full=c["energy"]["full"], upper=z["complete"],
                     M=results["split"]["M"], method=d["method"], local=z["upper"],
                     short=z["short"], checks=checks, qualified=checks["one_plus_q"])
    return dict(subject=target, applications=applications, conclusion=claim,
                objective_met=roles.met(target["target"], claim)), claim
