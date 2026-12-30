"""Independent checks for the typed private transfer rules."""
from fractions import Fraction as Q
from math import comb


def need(v, message="unproved transfer"):
    if not v:
        raise ValueError(message)


def verify(tag, key, d, c, t, replay, load, raw, digest, book, roles):
    def same(expected):
        need(raw(t) == raw(expected), "wrong transfer receipt for "+key)
    if tag == "B07":
        x, y = d["assignment"]
        if key == "assignment":
            need(c["family"]["equivalence"] and not c["family"]["obligations"])
            expected = load("check_composition_conditions").specialize(
                d["family"], c["family"], dict(a=x,b=y), book.bits, 1024)
            same(expected)
            return
        need(key == "joined" and c["assignment"]["status"] in ("satisfied","refuted"))
        a,b = map(Q,d["window"])
        moment = (b-a)*x*x
        ok, cheap = c["assignment"]["status"] == "satisfied", moment <= Q(d["budget"])
        need(c["moment"]["assessment"] == "exact" and c["moment"]["moment"] == str(moment)
             and c["energy"]["verdict"] is cheap)
        same(dict(assignment=[x,y], assembly=d["family"]["assembly"], admissible=ok,
                  within=cheap, accepted=ok and cheap, energy=str(moment)))
        return
    if tag == "B08":
        a, b = Q(d["diagonal"]), Q(d["slope"])
        if key == "modulus":
            # A' is symmetric with (A')^T A' = b^2 I on the entire domain.
            # Differentiating the inverse at zero recovers -A'/a^2.
            need(c["action"]["value"] == ["0",str(b)]
                 and c["jets"]["jets"][1] == [["0",str(-b/a**2)], [str(-b/a**2),"0"]])
            same(dict(norm=str(abs(b)), interval=d["domain"], derivative_squared=str(b*b)))
            return
        need(key == "coverage" and set(t) == {"cells", "sample_lower", "lower"})
        need(len(t["cells"]) == len(d["grid"]))
        start, stop = map(Q, d["domain"])
        margins, certified = [], []
        for u, info, f in zip(d["grid"], c["samples"], t["cells"], strict=True):
            left, right = map(Q, f["cell"])
            point = Q(u)
            need(left == start and left <= point <= right and left < right, "missing cell")
            start = right
            eigen = [a+b*point, a-b*point]
            need(info["counts"] == [sum(x>0 for x in eigen),sum(x<0 for x in eigen),eigen.count(0)])
            radius = max(right-point, point-left)
            margins.append(min(eigen))
            certified.append(min(eigen)-radius*Q(c["modulus"]["norm"]))
            expected = dict(center=u, cell=[str(left),str(right)], sample=str(margins[-1]),
                            radius=str(radius), residual="0", lower=str(certified[-1]))
            need(raw(f) == raw(expected), "invalid cell, sample or continuity correction")
        need(start == stop and t["sample_lower"] == str(min(margins))
             and t["lower"] == str(min(certified)), "incomplete interval coverage")
        return
    if tag == "B09":
        problem = roles.rec_problem(d)
        if key == "orbit":
            need(set(t) == {"problem","proof"} and raw(t["problem"]) == raw(problem))
            need(load("check_recurrence_route").check(problem, t["proof"])["status"] == "verified")
            return
        n = d["start"]
        weight = Q(d["weight"])
        if key == "law":
            m = d["model"]
            taps = c["orbit"]["proof"]["law"]["taps"]
            x, y = Q(m["matrix"][0][0]), Q(m["matrix"][1][1])
            need(list(map(Q,taps)) == [x*y, -x-y, Q(1)], "not the all-index annihilator")
            modes = []
            for root, initial, output in zip((x,y), m["initial"], m["output"], strict=True):
                need(sum(Q(tap)*root**j for j,tap in enumerate(taps)) == 0 and 0 < weight*root < 1)
                modes.append(dict(coefficient=str(Q(initial)*Q(output)),
                                  eigenvalue=str(root), ratio=str(weight*root)))
            same(dict(taps=taps, modes=modes, all_indices=True))
            return
        need(key == "head")
        low, high = map(Q,c["weight"]["enclosure"])
        need(low <= weight**n <= high)
        head = sum(Q(x["coefficient"])*(1-Q(x["ratio"])**n)/(1-Q(x["ratio"])) for x in c["law"]["modes"])
        same(dict(value=str(head), start=0, stop=n))
        return
    if tag == "B10":
        goal = roles.observations(d)
        if key == "observation":
            need(set(t) == {"question", "evidence"} and raw(goal) == raw(t["question"]))
            load("check_shtuka").check(goal["operation"], goal["data"], t["evidence"])
            return
        observed = c["observation"]["evidence"]["result"]
        size = d["through"]+1
        if key == "change":
            # Lower triangular maps preserve each initial flag. Test both
            # orders on columns, then apply masses separately.
            cols = observed["map"]["columns"]
            xs = d["nodes"]
            forward, inverse = t["forward"], t["inverse"]
            original = [[Q(x**i) for x in xs] for i in range(size)]
            centered = [list(map(Q,col)) for col in cols]
            need(set(t) == {"forward","inverse","raw","centered"} and len(forward) == len(inverse) == size)
            for transform, direction, source, target in (
                (forward,-d["center"],original,centered),(inverse,d["center"],centered,original)):
                for i,row in enumerate(transform):
                    need(len(row) == size and all(v == str(comb(i,j)*direction**(i-j) if i>=j else 0)
                         for j,v in enumerate(row)), "not the triangular translation")
                    need(all(sum(Q(x)*v for x,v in zip(row, column)) == wanted
                             for column,wanted in zip(zip(*source),target[i],strict=True)))
            mass = list(map(Q,d["masses"]))
            for name, rows in (("raw",original), ("centered",centered)):
                moments = [str(sum(x*y for x,y in zip(row,mass,strict=True))) for row in rows]
                need(moments == [a["moment"] for a in c[name]] == t[name], "altered weighted evaluation")
            return
        need(key == "flags")
        ranks = [min(len(set(d["nodes"])), j+1) for j in range(size)]
        need(observed["ranks"] == ranks)
        same(dict(ranks=ranks, full_rank=ranks[-1] == size, rank_scope="unweighted_columns",
                  raw=c["change"]["raw"], centered=c["change"]["centered"]))
        return
    if tag == "B12":
        value = (d["level"]**3-d["level"]**2)*Q(d["left"])*Q(d["right"])
        if key == "exact":
            need(c["mixed"]["assessment"] == "exact" and c["mixed"]["moment"] == str(value),
                 "an enclosure cannot establish integrality")
            same(dict(value=str(value), integral=value.denominator == 1, interval="cubic_dx"))
            return
        need(key == "panels")
        source = d["presentation"]
        signs = [1,-1] if c["exact"]["integral"] else [1]
        for i, (sign,row) in enumerate(zip(signs,source["panels"],strict=True)):
            rhs = sign*(2-i)*value
            need(rhs.denominator == 1 and row == dict(id=["left","right"][i], order=["LR","RL"][i],
                 coefficients=[str(2-i)], modulus="0", rhs=str(rhs)), "signed panel not derived from this moment")
        same(dict(rows=source["panels"], signs=signs))
        return
    if tag in ("C04","C05"):
        return analytic(tag, key, d, c, t, same)
    return load("check_calculus_bridges").verify(tag, key, d, c, t, replay, raw, book, roles)


def infer(tag, d, c, met, raw, proofs):
    if tag == "B07":
        need(met["family"] and c["family"]["status"] == "certified")
        return c["joined"]
    if tag == "B08":
        q = c["coverage"]
        need(c["bound"]["verdict"] is True)
        return dict(lower=q["lower"], sample_lower=q["sample_lower"], derivative=str(abs(Q(d["slope"]))),
                    radius=str(max(Q(v["radius"]) for v in q["cells"])), domain=d["domain"], uniform=True)
    if tag == "B09":
        value = tail = Q(0)
        for mode, cost in zip(c["law"]["modes"], c["tails"], strict=True):
            r, mass = Q(mode["ratio"]), Q(mode["coefficient"])
            part = mass*r**d["start"]/(1-r)
            # Equality follows from the model and exact geometric identity,
            # not from a one-sided remainder estimate.
            need(cost["upper"] == str(part))
            value += mass/(1-r)
            tail += part
        need(c["total"]["upper"] == str(value) and c["head"]["value"] == str(value-tail))
        return dict(total=str(value), head=str(value-tail), tail=str(tail), from_index=d["start"],
                    taps=c["law"]["taps"], all_indices=True)
    if tag == "B10":
        return c["flags"]
    if tag == "B12":
        ok, m = met["joint"], c["exact"]
        result = c["joint"]["decision"]
        need(c["witness"]["found"] and c["witness"]["hit"] == d["level"] and ok is m["integral"])
        if ok:
            need(result == dict(status="certified", numerators=[m["value"]], denominator="1"))
        else:
            need(result["status"] == "obstructed")
        return dict(moment=m["value"], level=d["level"], ring="Z", integral_solution=ok, decision=result)
    if tag in ("C04","C05"):
        return analytic_root(tag,d,c,proofs)
    return bridge_infer(tag,d,c,raw,proofs)


def analytic(tag, key, d, c, t, same):
    if (tag,key) == ("C04","bridge"):
        principal, rate = c["principal"], c["rate"]
        # For a late Y use the energy integral through Y^(3/2).
        # This gives a separate bound with its own onset. It supplies
        # neither nonvanishing nor a height-uniform strip constant.
        b = 1+Q(principal["inequality"]["exponent"])
        p = 2*b-1
        e = Q(rate["inequality"]["exponent"])
        need(b == Q(d["beta"]) and p>0 and rate["obligations"][0]["d"] == d["prime"])
        same(dict(strip=dict(region="Re(s)>beta_except_1",beta=d["strip_beta"],source="hypothesis"),
                  prime=d["prime"], arithmetic_exponent=str(e/3+p/2),
                  constant_cubed=str(Q(rate["inequality"]["coefficient"])*(p+1)/p),
                  onset="depends_on(d,beta,epsilon,K)", strip_from_sample=False,
                  assumptions=principal["obligations"]+rate["obligations"]))
        return
    need((tag,key) == ("C05","window"))
    p = Q(d["rate"])-Q(d["shift"])
    t = Q(d["theta"])-Q(d["shift"])
    factor = (p-Q(1,2))*(p+Q(1,2))*Q(d["weight"])
    need(factor > 0 and p > t > 0 and c["shifted"]["poles"] == [str(p)])
    # Integral of the shifted, filtered function squared, including the
    # square-root normalization. This finite identity gives no cofinal rule.
    k = (2*p-1).denominator
    expected = factor**2*(Q(2)**((2*p-1)*k).numerator-1)/(2*p-1)
    need(c["moment"]["assessment"] == "exact" and c["moment"]["moment"] == str(expected))
    same(dict(shifted_exponent=str(p), finite_sample_only=True, continuation="complete_exp_sum",
              moment=str(expected), rule=dict(theta=d["theta"], c=d["c"], L=d["L"],
              quantifiers="every_eta>0,every_U0,exists_U>=U0",majorant="integrable_nonnegative_dominates")))


def analytic_root(tag, d, c, proofs):
    if tag == "C04":
        for key in ("centered","principal","rate","shift","strip","energy"):
            need(proofs[key]["objective_met"] is True and c[key]["assessment"] == "conditional"
                 and c[key]["obligations"], "lost analytic obligation")
        need(c["sum"]["prime"] == d["prime"] == c["centered"]["value"]["symbol"]["prime"]
             and c["centered"]["numeric"] is False and c["bridge"]["strip_from_sample"] is False)
        need(c["line"]["residue"] == c["shift"]["residues"] and c["line"]["double"] == d["x"]
             and Q(c["tails"]["upper"]) == Q(c["shift"]["total"])+Q(c["line"]["tail"]))
        strip = c["strip"]["envelope"]
        need(strip["direction"] == "<=" and strip["constant"] == "exists_C(beta,sigma)"
             and strip["lhs"] == "abs(G(x))" and strip["exponent"] == d["sigma"]
             and c["energy"]["obligations"][0]["sigma"] == strip["exponent"])
        # Discharge only the envelope required by the integral. The strip
        # hypotheses and actual four-sided contour costs remain visible.
        obligations = (c["centered"]["obligations"]+c["bridge"]["assumptions"]+
                       c["shift"]["obligations"]+c["strip"]["obligations"])
        return dict(conditional=True, unconditional=False, normalization="xR_d(x)", arithmetic=c["bridge"],
                    energy=c["energy"]["upper"], strip=strip, total_budget=c["tails"]["upper"],
                    residue=c["line"]["residue"], obligations=obligations)
    p = Q(d["rate"])-Q(d["shift"])
    h = Q(d["weight"])
    need(c["transform"]["value"] == str(h/(3-Q(d["rate"]))) and
         c["shifted"]["value"] == str(h/(3-p)))
    residue = (p**2-Q(1,4))*h
    point = [str(p),"0"]
    pole = dict(pole=point, residue=[str(residue),"0"], order=1)
    conflict = c["conflict"]
    need(residue > 0 and c["pole"]["witness"] == pole and c["filtered"]["surviving"] == [1]
         and conflict["conflicting_poles"] == [point] and conflict["assessment"] == "conditional"
         and proofs["conflict"]["objective_met"] is True and conflict["obligations"][0]["name"] == "WindowHypU"
         and c["window"]["rule"] == conflict["obligations"][0]["rule"])
    return dict(conditional=True, unconditional=False, pole=pole, implication="incompatible_with_window",
                shifted_moment=c["window"]["moment"], obligations=conflict["obligations"])


def bridge_infer(tag, d, c, raw, proofs):
    if tag == "B01":
        m, r = c["masks"], c["range"]
        sign = "lower_bound" if r["compatible"] else "negative_direction"
        need(c["decision"]["sign"] == sign and Q(m["alias"])+Q(m["rank_one"]) == Q(m["energy"])
             and Q(m["margin"]) > 0)
        return dict(compatible=not Q(r["pairing"]), pairing=r["pairing"],determinant=c["block"]["determinant"],
                    energy=m["energy"], rank_one=m["rank_one"], alias=m["alias"], margin=m["margin"],
                    perturbed_energy=r["energy"], decision=sign)
    if tag == "B02":
        second, third = c["series"]["derivatives"][2:4]
        need(c["inertia"]["counts"] == [2,0,1] and Q(third) > 0)
        cubic = not Q(second)
        if cubic:
            need(c["bracket"]["existence"] and not c["bracket"]["conditions"])
        return dict(contact_order="3" if cubic else "2", second=second, third=third,
                    crossing=cubic, transverse=False)
    if tag == "B03":
        a,b = c["bound"], c["recovered"]
        need(b["prediction"] == c["unknown"]["moment"] and c["unknown"]["assessment"] == "exact")
        seen = c["moments"][2]["moment"]
        need(c["check"]["verdict"] is (Q(a["prediction"]) < Q(seen)))
        return dict(minimum=a["optimum"],prediction=a["prediction"],observed=seen,
                    extremizer_recovers=Q(c["check"]["margin"])==0, recovered=b["solution"],
                    next=c["unknown"]["moment"],held_out=c["unknown"]["moment"])
    if tag == "B04":
        need(c["part"]["surviving"] == [2] and c["filter"]["surviving"] == [1]
             and c["remaining"]["residue"] == ["-1","0"])
        return dict(value=c["mellin"]["value"], determinant=c["gram"]["determinant"],
                    residue=["-1","0"],surviving_order="1", scope="local_germ")
    if tag == "B05":
        p = c["pair"]
        need(c["bound"]["sign"] == "lower_bound" and c["bound"]["margin"] == "1"
             and p["both"] and p["space"] == "image" and Q(p["common_margin"]) > Q(1,2))
        return dict(ranks=c["pick"]["ranks"], physical_dimensions=[2,1], canonical=False,
                    margin=p["common_margin"], scope="synthetic_image")
    need(tag == "B06" and c["law"]["all_indices"] and c["tensor"]["rank"]=="3")
    return dict(rank="3", taps=c["law"]["taps"], predictions=c["law"]["predictions"],
                joint=c["joint"]["common"], changed_joint=False, all_indices=True)
