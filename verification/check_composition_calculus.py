"""Independent inference rules for finite and conditional compositions.

Starting with the original subject, rederive every public question and replay
its evidence. Never use a returned boolean to discharge an implication.
"""
from fractions import Fraction as Q


def need(test, message="invalid calculus composition"):
    if not test:
        raise ValueError(message)


def exact(obj, keys):
    need(type(obj) is dict and obj.keys() == set(keys.split()), "changed projection or surplus evidence")


def check(req, s, choice, proofs, structural, load, raw, digest, registry, contracts, verify, lean, record=None):
    roles = load("calculus_roles")
    spec = contracts[s["kind"]]
    tag, d = spec["id"], s["data"]
    roles.preflight(tag, d, spec, req["limits"])
    book = roles.Allocation(req, choice, structural)
    solver = load("check_solver")
    claims, child_met = {}, {}

    def replay(question, application):
        exact(application, "question evidence objective_met")
        need(raw(question) == raw(application["question"]), "different child question")
        value, spent = solver.check(question["goal"], application["evidence"], book.bits, max_work=book.left)
        book.pay(spent)
        need(application["objective_met"] is roles.leaf_met(question, value), "wrong child objective")
        return value

    for slot in choice["slots"][:len(proofs)]:
        key = slot["id"]
        row = spec["roles"][key]
        mode = row["classification"]
        value = proofs[key]
        book.begin(s, raw)
        if mode == "calculus":
            goal = roles.application(s, row, key, tag, claims)
            if tag == "B04" and key in ("part","filter","remaining"):
                load("check_calculus_bridges").isolation(tag,key,d,goal["goal"])
            if tag == "B05" and key == "poles":
                for i, part in enumerate(goal):
                    load("check_calculus_bridges").isolation(tag,key,d,part["goal"],i)
            if type(goal) is list:
                exact(value, "applications")
                extra = len(goal)-1
                book.pay(32*extra, attempts=extra, nodes=extra)
                apps = value["applications"]
                need(type(apps) is list and len(apps) == len(goal), "missing or surplus application")
                claims[key] = [replay(q, call) for q, call in zip(goal, apps, strict=True)]
            else:
                claims[key] = replay(goal, value)
        elif mode == "child_composition" and s.get("layout") == "shared_cells_v1":
            target, goals = roles.shared_questions(req, key, row, claims, registry, contracts, book)
            exact(value, "subject applications conclusion objective_met")
            need(raw(target) == raw(value["subject"]), "altered shared receiver")
            supplied = value["applications"]
            need(type(supplied) is dict and supplied.keys() == goals.keys(), "shared applications")
            results = {name: replay(q, supplied[name]) for name, q in goals.items()}
            fact = shared(key, claims, target["data"], results, supplied)
            need(raw(fact) == raw(value["conclusion"]), "shared inference")
            child_met[key] = roles.met(target["target"], fact)
            need(child_met[key] is value["objective_met"], "shared comparison")
            claims[key] = fact
        elif mode in ("child_composition", "inherited_composition"):
            exact(value, "request proof objective_met")
            request = roles.nested(req, tag, key, row, d, claims, registry)
            need(raw(request) == raw(value["request"]), "changed scope or allocation of nested proof")
            book.reserve_child(request)
            outcome = verify(request, value["proof"], lean=lean)
            need(outcome["status"] == "verified" and outcome["formal"] is request["objective"]["formal"]
                 and value["objective_met"] is outcome["objective_met"], "child receipt mismatch")
            claims[key] = outcome["conclusion"]
            child_met[key] = outcome["objective_met"]
        elif mode == "private_translation":
            exact(value, "inputs translation")
            expected = dict(subject_sha256=digest(s), method=slot["method"],
                            parents=[dict(role=name, conclusion_sha256=digest(claims[name]))
                                     for name in slot["parents"]])
            need(raw(value["inputs"]) == raw(expected), "altered input derivation")
            fact = value["translation"]
            units = roles.private_units(tag, d, slot["method"])
            book.pay(units)
            if slot["method"] == "a13_lag_domination":
                lag(d, claims, fact, raw, child_met["inverse"])
            elif slot["method"] == "a13_short_proof":
                short(d, claims["split"], fact, load("check_solver_calculus"), book.bits, units, raw)
            else:
                load("check_calculus_translations").verify(tag, key, d, claims, fact, replay,
                                                           load, raw, digest, book, roles)
            claims[key] = fact
        elif mode == "inference":
            need(key == "root" and len(claims)+1 == len(proofs), "unconsumed role")
            if tag in ("C01", "C02", "C03", "C06", "B11"):
                expected = infer(tag, d, claims, raw, child_met, proofs)
            else:
                expected = load("check_calculus_translations").infer(tag, d, claims, child_met, raw, proofs)
            need(raw(expected) == raw(value), "unsupported inferred comparison")
            claims[key] = expected
        else:
            raise ValueError("unrecognized role classification")
        if record is not None:
            record(key, claims[key], book.report())
    if record is not None and len(proofs) < choice["nodes"]:
        return None
    claim = claims["root"]
    return claim, roles.met(s["target"], claim)


def short(d, split, t, api, bits, price, raw):
    """Check the short part using only the signed split and the domain.

    The short component has no dependence on the supplied full energy. A zero
    placeholder is used exclusively for the unused local summand.
    """
    exact(t, "method M upper fit degree_cap strict_left")
    level = d["level"]
    window = dict(level=level, Y=level**2, X=level**3)
    l = api.Ledger(price, bits, OverflowError)
    l.q, l.log, l.pair, l.helper = api.q, api.log_interval, api.pair, api.helper
    l.dyadic, l.digest = api.dyadic, api.digest
    l.witness = dict(fit=t["fit"])
    _, w = api.helper("green").quotient(window, ["0","0"], d["method"], l)
    need(w["M"] == split["M"] and split["error"] == "0" and split["short"] == "m<=M")
    need(raw(t) == raw(dict(method=d["method"], M=w["M"], upper=w["short"],
                            fit=w.get("fit"), degree_cap=2, strict_left=True)), "short quotient proof")


def lag(d, c, t, raw, invertible):
    """Independent expansion by ancestry, not an iteration of the forward recurrence."""
    op = d["operator"]
    k, a, b = op["divisor"], int(op["slope"]), int(op["offset"])
    sign = int(op["diagonal"])
    need(invertible and c["inverse"]["decision"] == dict(status="certified",
         numerators=[str(sign)], denominator="1") and sign*sign == 1, "wrong inverse")
    N, H, B, W = (d[x] for x in ("start", "stop", "input_base", "weight_base"))
    ratio = Q(B, W)
    u, v = map(Q, c["weight"]["enclosure"])
    need(u <= ratio**H <= v)
    # j(n)=n-floor(n/k) is nondecreasing. n<=2j for k>=2.
    # B(2|a|j+|b|) >= 2|a|(j+1)+|b| holds at 1 and has nonnegative slope.
    slope, offset = 2*abs(a), abs(b)
    need(k >= 2 and (B-1)*(slope+offset) >= slope and (B-1)*slope >= 0)
    ceiling = Q(slope+offset, B)
    gain = Q(B, B-slope-offset)
    need(0 <= ceiling < 1 and 0 < ratio < 1 and gain == 1+ceiling*gain)
    exact(t, "alpha gain ratio signs first_omitted coarse prefix prefix_majorant tail_factor worst_case")
    signs = t["signs"]
    need(type(signs) is list and len(signs) == H and all(type(z) is int and abs(z) == 1 for z in signs))
    prefix = Q(0)
    for n in range(H):
        # Distinct predecessors mean the row norm is the weighted one-norm.
        # Check that ONE simultaneous signal actually realizes every norm.
        i, coefficient = n, sign
        total = norm = inherited = 0
        while True:
            term = coefficient * B**i
            total += term*signs[i]
            norm += abs(term)
            if i != n:
                inherited += term*signs[i]
            if not i:
                break
            coefficient *= sign*(a*i+b)
            i //= k
        need(signs[n] == (-1 if inherited*sign < 0 else 1)
             and abs(total) == norm and norm <= gain*B**n, "unattained lag norm")
        if n >= N:
            prefix += Q(norm, W**n)
    j = H-H//k
    outer = Q(slope*j+offset, B**j)
    need(j >= 1 and outer <= ceiling)
    rem = Q(B**H, W**(H-1)*(W-B))
    low = prefix+rem
    high = prefix+rem*(1+outer*gain)
    coarse = gain*ratio**N/(1-ratio)
    need(low <= high <= prefix+gain*rem <= coarse)
    expected = dict(alpha=str(ceiling), gain=str(gain), ratio=str(ratio), signs=signs, first_omitted=H,
                    coarse=str(coarse), prefix=str(prefix), prefix_majorant=str(prefix+gain*rem),
                    tail_factor=str(outer), worst_case=[str(low), str(high)])
    need(raw(expected) == raw(t), "unproved residual domination")


def split_binding(d, split, local):
    """The short sum and the divisor split must refer to the same prefix."""
    if d["method"] == "finite_bernoulli":
        a,b = (x["evidence"]["result"]["proof"]["witness"] for x in (split,local))
        need(a["construction"]=="squarefree_subsets_v1" and a["through"]==d["level"]**3
             and b["proof"]["method"]=="finite_bernoulli" and b["proof"]["T"]==a["through"]
             and a["prefix_end"]==b["M"] and a["mu"]==b["proof"]["mu"], "unlinked divisor prefix")


def infer(tag, d, c, raw, child_met, proofs):
    if tag == "B11":
        m = c["majorant"]
        need(c["bound"]["verdict"] is True and c["sum"]["upper"] == m["worst_case"][1]
             and Q(c["tail"]["upper"]) == Q(m["worst_case"][1])-Q(m["prefix"]),
             "changed weighted remainder or endpoint")
        return dict(start=d["start"], first_omitted=d["stop"], gain=m["gain"], coarse=m["coarse"],
                    upper=m["worst_case"][1], worst_case=m["worst_case"], prefix=m["prefix"],
                    prefix_majorant=m["prefix_majorant"], all_enveloped_inputs=True)
    level = c["selection"]["hit"] if tag == "C06" else d["level"]
    need((c["scale"]["X"], c["scale"]["Y"]) == (level**3, level**2))
    if tag == "C01":
        v, m = c["raw"], c["moment"]
        need(v["positive"] == m["moment"] and m["measure"] == "dx/x"
             and all(0 <= Q(a) <= Q(b) for a,b in zip(v["positive"], v["full"])))
        strict = Q(v["positive"][1]) < Q(v["full"][0])
        need(strict is c["agreement"]["verdict"], "positive part compared on the wrong side")
        return dict(level=level, full=v["full"], positive=v["positive"], strict=strict,
                    normalized_moment=v["positive"], cells=v["cell_counts"])
    if tag == "C02":
        k = c["scale"]["cutoff"]
        rho, shift = Q(d["rank_one"]), Q(d["shift"])
        need(c["source"]["dimension"] == 2*k+1 and c["action"]["residual"] == "0"
             and c["source"]["d"] == [str(shift+rho)]*(2*k+1))
        need(all(Q(x) == rho+(shift if i == k else 0) for i,x in enumerate(c["action"]["value"])))
        need(c["projection"]["even"]["dimension"] == k and c["projection"]["odd"]["dimension"] == k-2
             and c["projection"]["residual"] == "0")
        for key in ("even", "odd"):
            x = c["lift"][key]
            need(Q(x["form"]) == shift*Q(x["norm_squared"]) + rho*Q(x["sum"])**2)
        pair = c["pair"]
        need(pair["space"] == "physical" and pair["source_kind"] == "synthetic_rank_one"
             and pair["both"] == (Q(pair["common_margin"]) >= 0))
        return dict(level=level, cutoff=k, source=pair["source_kind"], canonical=False, both=pair["both"],
                    margin=pair["common_margin"], positive=c["positive"]["positive"],
                    trial_inertia=c["inertia"]["counts"], physical_dimensions=[k, k-2])
    if tag == "C03":
        split_binding(d,proofs["split"],proofs["local"])
        u = c["limit"]["upper"]
        need(c["kernel"]["value"] == "0" and c["scale"]["green_ok"]
             and c["short"]["upper"] == c["cost"]["upper"] == c["local"]["short"]
             and c["long"]["long_upper"] == c["local"]["complete"] == u
             and Q(u) >= Q(c["local"]["upper"])+Q(c["short"]["upper"])
             and not c["long"]["obligations"], "missing local or short cost")
        return dict(level=level, full=c["full"]["full"], upper=u, M=c["short"]["M"], method=d["method"],
                    local=c["local"]["upper"], short=c["local"]["short"], checks=c["limit"]["checks"],
                    qualified=c["limit"]["checks"]["one_plus_q"])
    need(tag == "C06")
    j, c1, s5, pair = c["joined"], c["c1"], c["green"], c["spectral"]
    energy = c["energy"]
    witness = proofs["joined"]["evidence"]["result"]["proof"]["witness"]
    need(level <= d["selection"]["cap"] and j["hit"] == level and c["selection"]["found"]
         and all(p["level"] == level for p in (energy, pair, s5)), "cross-window substitution")
    need(energy["full"] == s5["full"] == witness["full"] and
         energy["positive"] == pair["positive"] == witness["positive"] and
         s5["upper"] == witness["s5"]["certified_upper"], "changed parent energy or quotient")
    need(pair["source"] == c1["source_kind"] == j["source_kind"] and "canonical_source" in j["open_obligations"]
         and pair["both"] is child_met["spectral"] is (c1["checks"]["even"] and c1["checks"]["odd"])
         and (not pair["both"] or c1["margins"]["common"] == pair["margin"]))
    need(j["checks"]["c1"] is c1["qualified"] and j["checks"]["s5"] is s5["qualified"]
         and j["qualified"] == all(j["checks"].values()), "unverified arithmetic join")
    return dict(level=level, X=level**3, source_kind=pair["source"], canonical=False, checks=j["checks"],
                qualified=j["qualified"], open_obligations=j["open_obligations"], full=s5["full"],
                positive=pair["positive"], margin=pair["margin"], upper=s5["upper"])


def shared(key, c, d, r, applications):
    """Infer the identical three child conclusions from a shared calculation.

    All three local conclusions are checked here, including when a linked
    prefix ends before the combined witness. That witness re-evaluates the
    energy, physical lower bounds and transported quotient separately.
    """
    level, scale = d["level"], c["scale"]
    need(scale["X"] == level**3 and scale["Y"] == level**2)
    if key == "energy":
        v, m = r["raw"], r["moment"]
        need(m["measure"] == "dx/x" and v["positive"] == m["moment"])
        need(all(Q(f) >= Q(p) >= 0 for p, f in zip(m["moment"], v["full"], strict=True)))
        return dict(level=level, normalized_moment=m["moment"], positive=v["positive"], full=v["full"],
                    strict=Q(v["full"][0])-Q(m["moment"][1]) > 0, cells=v["cell_counts"])
    if key == "spectral":
        # D = shift I + rho 11^T. The off-diagonal divided difference of
        # psi_j = rho*j is rho and D e_0 = shift e_0 + rho 1. The lifted odd
        # trial has sum zero, so these two trials are orthogonal for D too.
        k = scale["cutoff"]
        rho, shift = Q(d["rank_one"]), Q(d["shift"])
        project, trial, pair = r["projection"], r["lift"], r["pair"]
        need(rho >= 0 and k >= 3 and project["residual"] == "0")
        need([project[side]["dimension"] for side in ("even","odd")] == [k,k-2])
        entries = [shift+rho, 2*(45**2+9**2+1)*shift]
        need(trial["even"]["sum"] == "1" and trial["odd"]["sum"] == "0"
             and [Q(trial[side]["form"]) for side in ("even","odd")] == entries
             and all(v == "0" for v in trial["costs"].values()))
        need(pair["space"] == "physical" and pair["source_kind"] == "synthetic_rank_one"
             and pair["both"] == (Q(pair["common_margin"]) >= 0))
        signs = [(v > 0)-(v < 0) for v in entries]
        return dict(level=level, cutoff=k, source="synthetic_rank_one", canonical=False, both=pair["both"],
                    margin=pair["common_margin"], positive=c["energy"]["positive"],
                    trial_inertia=[signs.count(i) for i in (1,-1,0)], physical_dimensions=[k,k-2])
    need(key == "green")
    split_binding(d,applications["split"],applications["local"])
    split, z = r["split"], r["local"]
    w = applications["local"]["evidence"]["result"]["proof"]["witness"]
    # The independent project reviewer certifies both summands, including
    # the fit and the missing interval. Use the exact split before addition.
    need(scale["green_ok"] and r["kernel"]["value"] == "0" and split["error"] == "0")
    need(split["short"] == "m<=M" and split["long"] == "m>M" and w["M"] == split["M"]
         and w["degree_cap"] == 2 and w["strict_left"] is True)
    # Direct cells may integrate from floor(A) < Y to cover the missing
    # interval. The local *input* is always the independently checked [Y,X].
    full = applications["local"]["question"]["goal"]["residual"]["full"]
    need(full == c["energy"]["full"] and z["short"] == w["short"])
    need(w["energy_start"] <= scale["Y"] and (w["energy_start"] < scale["Y"] or w["full"] == full))
    u = Q(z["complete"])
    need(Q(z["upper"]) >= 0 and Q(z["short"]) >= 0 and u-Q(z["short"]) >= Q(z["upper"]))
    a,b = Q(d["epsilon"]).as_integer_ratio()
    verdict = [v**b <= level**(3*a) for v in (u,1+u)]
    return dict(level=level, full=full, upper=str(u), M=w["M"], method=d["method"],
                local=z["upper"], short=z["short"], checks=dict(q=verdict[0], one_plus_q=verdict[1]),
                qualified=verdict[1])
