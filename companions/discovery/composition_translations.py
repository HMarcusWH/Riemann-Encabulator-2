"""Private, bounded proposals for the registered calculus joins."""
from fractions import Fraction as Q
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent


def make(tag, key, d, c, ask, native, roles, module, book):
    if tag == "B07":
        if key == "assignment":
            a, b = d["assignment"]
            z = d["family"]["assembly"] == "product" or a*b == 0
            return dict(assignment=dict(a=a,b=b), family_sha256=c["family"]["family_sha256"],
                        target=c["family"]["target"], status="satisfied" if z else "refuted", obligations=[])
        if key == "joined":
            ok = c["assignment"]["status"] == "satisfied"
            cost = c["energy"]["verdict"]
            return dict(admissible=ok, within=cost, accepted=cost and ok, energy=c["moment"]["moment"],
                        assembly=d["family"]["assembly"], assignment=d["assignment"])
    elif tag == "B08":
        slope, a = abs(Q(d["slope"])), Q(d["diagonal"])
        if key == "modulus":
            return dict(norm=str(slope), interval=d["domain"], derivative_squared=str(slope*slope))
        if key == "coverage":
            grid = list(map(Q, d["grid"]))
            midpoints = [(x+y)/2 for x,y in zip(grid,grid[1:])]
            ends = [grid[0], *midpoints, grid[-1]]
            cells = []
            for t, left, right in zip(grid, ends[:-1], ends[1:], strict=True):
                radius = max(t-left, right-t)
                m = a-slope*abs(t)
                cells.append(dict(center=str(t), cell=[str(left),str(right)], radius=str(radius),
                                  sample=str(m), residual="0", lower=str(m-radius*slope)))
            return dict(cells=cells, sample_lower=str(min(Q(z["sample"]) for z in cells)),
                        lower=str(min(Q(z["lower"]) for z in cells)))
    elif tag == "B09":
        problem = roles.rec_problem(d)
        if key == "orbit":
            engine = module(HERE/"recurrence_route.py")
            report = engine.propose(problem, dict(work=8192), strategy="auto")
            roles.premise(report["checked"] and len(report["attempts"]) == 1, "model_identity")
            return dict(problem=problem, proof=report["evidence"])
        m = problem["model"]
        if key == "law":
            terms = []
            for i, row in enumerate(m["matrix"]):
                factor = Q(m["output"][i])*Q(m["initial"][i])
                terms.append(dict(coefficient=str(factor), eigenvalue=row[i], ratio=str(Q(row[i])*Q(d["weight"]))))
            return dict(modes=terms, taps=c["orbit"]["proof"]["law"]["taps"], all_indices=True)
        if key == "head":
            x = list(map(Q,m["initial"]))
            y = list(map(Q,m["output"]))
            value = Q(0)
            for i in range(d["start"]):
                value += Q(d["weight"])**i*sum(a*b for a,b in zip(x,y))
                x = [sum(Q(v)*u for v,u in zip(row,x)) for row in m["matrix"]]
            return dict(value=str(value), start=0, stop=d["start"])
    elif tag == "B10":
        if key == "observation":
            goal = roles.observations(d)
            return dict(question=goal, evidence=native("shtuka","solve",goal))
        if key == "change":
            def shift(a):
                return [[str(comb(i,j)*a**(i-j)) if j <= i else "0" for j in range(d["through"]+1)]
                        for i in range(d["through"]+1)]
            return dict(forward=shift(-d["center"]), inverse=shift(d["center"]),
                        raw=[v["moment"] for v in c["raw"]], centered=[v["moment"] for v in c["centered"]])
        if key == "flags":
            ranks = c["observation"]["evidence"]["result"]["ranks"]
            return dict(ranks=ranks, full_rank=ranks[-1] == d["through"]+1,
                        raw=c["change"]["raw"], centered=c["change"]["centered"], rank_scope="unweighted_columns")
    elif tag == "B12":
        value = Q(c["mixed"]["moment"])
        if key == "exact":
            return dict(value=str(value), integral=value.denominator == 1, interval="cubic_dx")
        if key == "panels":
            roles.need((2*value).denominator == 1, "nonintegral first target")
            rows = [dict(id="left", order="LR", coefficients=["2"], rhs=str(2*value), modulus="0")]
            if value.denominator == 1:
                rows.append(dict(id="right", order="RL", coefficients=["1"], rhs=str(-value), modulus="0"))
            roles.need(rows == d["presentation"]["panels"], "different moment panels or Koszul sign")
            return dict(rows=rows, signs=[1,-1][:len(rows)])
    elif tag in ("C04", "C05"):
        return analytic(tag, key, d, c, roles)
    else:
        return module(HERE/"composition_bridges.py").make(tag, key, d, c, ask, roles, book)
    raise ValueError("unrecognized transfer method")


def conclusion(tag, d, c):
    if tag == "B07":
        return c["joined"]
    if tag == "B08":
        coverage = c["coverage"]
        return dict(lower=coverage["lower"], sample_lower=coverage["sample_lower"],
                    radius=str(max(Q(z["radius"]) for z in coverage["cells"])), derivative=c["modulus"]["norm"],
                    domain=d["domain"], uniform=True)
    if tag == "B09":
        return dict(total=c["total"]["upper"], head=c["head"]["value"], from_index=d["start"],
                    tail=str(sum(Q(r["upper"]) for r in c["tails"])), taps=c["law"]["taps"], all_indices=True)
    if tag == "B10":
        return c["flags"]
    if tag == "B12":
        return dict(moment=c["exact"]["value"], level=c["witness"]["hit"], ring="Z",
                    integral_solution=c["joint"]["decision"]["status"] == "certified",
                    decision=c["joint"]["decision"])
    if tag in ("C04","C05"):
        return analytic_root(tag,d,c)
    import importlib.util
    spec = importlib.util.spec_from_file_location("_bridge", HERE/"composition_bridges.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.conclusion(tag,d,c)


def analytic(tag, key, d, c, roles):
    if (tag,key) == ("C04","bridge"):
        b, e, k = map(Q,(d["beta"],d["epsilon"],d["rate_constant"]))
        return dict(strip=dict(region="Re(s)>beta_except_1", beta=d["strip_beta"], source="hypothesis"),
                    prime=d["prime"], arithmetic_exponent=str(b+e), constant_cubed=str(k**3*(1+1/(2*b-1))),
                    onset="depends_on(d,beta,epsilon,K)", strip_from_sample=False,
                    assumptions=c["principal"]["obligations"]+c["rate"]["obligations"])
    if (tag,key) == ("C05","window"):
        return dict(rule=dict(theta=d["theta"], c=d["c"], L=d["L"],
                    quantifiers="every_eta>0,every_U0,exists_U>=U0", majorant="integrable_nonnegative_dominates"),
                    shifted_exponent=c["shifted"]["poles"][0], moment=c["moment"]["moment"],
                    finite_sample_only=True, continuation=d["continuation"])
    raise ValueError("unregistered analytic bridge")


def analytic_root(tag,d,c):
    if tag == "C04":
        ob = [o for key in ("centered","principal","rate","shift","strip") for o in c[key]["obligations"]]
        return dict(conditional=True, unconditional=False, normalization=c["centered"]["normalization"],
                    arithmetic=c["bridge"], strip=c["strip"]["envelope"], energy=c["energy"]["upper"],
                    residue=c["shift"]["residues"], total_budget=c["tails"]["upper"], obligations=ob)
    return dict(conditional=True, unconditional=False, implication=c["conflict"]["implication"],
                pole=c["pole"]["witness"], shifted_moment=c["moment"]["moment"],
                obligations=c["conflict"]["obligations"])
