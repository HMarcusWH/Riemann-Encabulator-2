"""Version 1 role domains and deterministic projection of checked mathematical inputs.

This module contains no proof acceptance path. It describes what must be asked,
and never takes a method, a new input, or a dependency edge from a proof.
"""
from fractions import Fraction as Q
from copy import deepcopy
import json
from math import comb, ceil, isqrt
from functools import lru_cache

GOAL = "encabulator/solver-goal-v1"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def validate(s, spec, rule, objective, solver):
    fields = {"kind", "version", "data", "target"}
    if "layout" in s:
        need(spec["id"] == "C06" and s["layout"] == "shared_cells_v1", "unknown proof layout")
        fields.add("layout")
    need(set(s) == fields and type(s["version"]) is int
         and s["version"] == 1 and objective["required_rule"] == rule["rule"],
         "versioned composition with an explicit rule required")
    d = s["data"]
    need(type(d) is dict and d.keys() == spec["fields"].keys(), "missing or surplus domain data")
    for key, ty in spec["fields"].items():
        value = d[key]
        if value is None and key == spec["boundary"]:
            continue
        need({"signed": lambda x: type(x) is int and -16 <= x <= 16,
              "integer": lambda x: type(x) is int and 0 <= x <= 2_000_000,
              "string": lambda x: type(x) is str and 0 < len(x.encode()) <= 256,
              "array": lambda x: type(x) is list and len(x) <= 256,
              "object": lambda x: type(x) is dict}[ty](value), "wrong type for "+key)
    t = s["target"]
    need(type(t) is dict and set(t) == {"field", "relation", "value"} and
         type(t["field"]) is str and t["field"] in spec["targets"], "bad requested comparison")
    if spec["targets"][t["field"]] == "boolean":
        need(t["relation"] == "eq" and type(t["value"]) is bool, "expected decision")
    else:
        need(t["relation"] in ("gt", "ge", "lt", "le", "eq"), "expected rational comparison")
        solver.q(t["value"])
    seen = set()
    for name, method, parents in rule["slots"]:
        row = spec["roles"][name]
        need(row["method"] == method and row["parents"] == parents and
             set(parents) <= seen and name not in seen, "inconsistent role signature")
        if row["classification"] == "calculus":
            op = solver.KINDS[row["kind"]]
            need(op["variants"][row["op"]]["id"] == row["variant"]
                 and op["scope"] == row["scope"] and op["route"] == method, "variant binding")
        seen.add(name)
    need(seen == spec["roles"].keys() and rule["engine"] == "python"
         and rule["checker"] == "check_composition_calculus", "unregistered calculus role")


def estimate(s, size, total):
    d = s["data"]
    scan = min(d.get("level", 0), 400)**3
    return total*32 + (size+15)//16 + {
        "window_energy": 2*scan,
        "paired_source": scan,
        "green_budget": (97 if d.get("method") == "projected_cells" else 1)*scan,
        "lag_tail": min(d.get("stop", 0), 256)*8,
        "pick_parity": (2*min(d.get("cutoff", 0), 31)+1)**3,
    }.get(s["kind"], 0)


class Unavailable(ValueError):
    """The question is typed, but one of its required premises is absent."""


def premise(test, reason):
    if not test:
        raise Unavailable(reason)


def number(s, bits=256):
    need(type(s) is str and 0 < len(s) <= 512 and all(c in "-/0123456789" for c in s),
         "expected a reduced rational")
    x = Q(s)
    need(str(x) == s and max(x.numerator.bit_length(), x.denominator.bit_length()) <= bits,
         "non-reduced rational or capacity exceeded")
    return x


def integer(i, a, b):
    need(type(i) is int and a <= i <= b, "integer outside the finite domain")
    return i


GREEN_LEVELS = {"direct_cells":(4,16), "projected_cells":(5,28), "finite_bernoulli":(289,400)}


def preflight(tag, d, spec, limits):
    premise(d[spec["boundary"]] is not None, spec["boundary"])
    if limits["max_bits"] < 4096:
        raise OverflowError("allocator requires at least 4096 bits")
    if tag in ("C01", "C02", "C03", "B12"):
        integer(d["level"], 2, 400)
    if tag in ("C01", "C02", "C06"):
        integer(d["n"], 1, 1_000_000)
    if tag in ("C02", "C06"):
        a = number(d["delta"])
        need(a > 0 and max(a.numerator, a.denominator) < 256 and number(d["rank_one"]) >= 0,
             "spectral source domain")
        number(d["shift"])
    if tag in ("C03", "C06"):
        e = number(d["epsilon"])
        need(e > 0 and max(e.numerator, e.denominator) < 256 and d["energy"] == "full"
             and d["method"] in GREEN_LEVELS,
             "full energy on order-one cells required")
    if tag == "C01":
        need((d["formula"], d["measure"], d["sign"]) ==
             ("literalG-v1", "dx/x^2", "refined"), "literal energy convention")
    if tag == "C02":
        need(d["metric"] == "euclidean", "unsupported pairing")
        premise(d["complement"] == "complete", "complete_physical_slices")
    if tag == "C03":
        need(d["order"] == 1 and d["background"] == "local-short", "background identity")
        # Reject unsupported cells before a potentially large integration.
        # The solver still establishes all analytic inequalities independently.
        lo,hi = GREEN_LEVELS[d["method"]]
        need(lo<=d["level"]<=hi, "level outside the selected Green method")
    if tag == "C06":
        selection_domain(d)
        premise(d["source"] == "synthetic", "canonical_source")
    if tag in ("B07", "B08", "B09", "B10", "B12"):
        transfer_domain(tag, d)
    if tag in ("B01", "B02", "B03", "B04", "B05", "B06"):
        bridge_domain(tag, d)
    if tag in ("C04", "C05"):
        analytic_domain(tag, d)
    if tag == "B11":
        op = d["operator"]
        need(set(op) == {"kind","ring","diagonal","divisor","slope","offset"}
             and (op["kind"], op["ring"]) == ("variable_lag", "Z"), "integer lag inverse")
        k = integer(op["divisor"], 2, 64)
        sign, a, b = [number(op[key], 20) for key in ("diagonal", "slope", "offset")]
        need(abs(sign) == 1 and a.denominator == b.denominator == 1, "lag coefficients")
        base = integer(d["input_base"], 2, 1024)
        weight = integer(d["weight_base"], 2, 1024)
        integer(d["stop"], integer(d["start"], 0, 255)+1, 256)
        premise(base < weight and 2*abs(a)+abs(b) < base, "contractive_majorant")
        if (d["stop"]+1)*(base.bit_length()+weight.bit_length()) > limits["max_bits"]:
            raise OverflowError("scaled tail bit allocation")


def tolerance(energy, y, delta):
    """Largest lower and least upper multiples of 2^-96 for E+ / Y^delta."""
    a, b = number(delta).as_integer_ratio()
    t = 2**96
    def endpoint(s, up):
        e = Q(s)*t
        z = e**b / y**a
        low, high = 0, int(e)+1
        while high-low > 1:
            k = (high+low)//2
            if k**b <= z:
                low = k
            else:
                high = k
        return str(Q(low+int(up and low**b != z), t))
    return [endpoint(energy[0], False), endpoint(energy[1], True)]


def combine(bounds, ends=None, exact=False):
    """Transport costs on disjoint pieces. Final tail is the last piece."""
    ends = list(map(str, range(len(bounds)+1) if ends is None else ends))
    need(len(ends) == len(bounds)+1, "cost partition")
    parts = [dict(upper=x, quantity=x if exact else None, domain=ends[i:i+2])
             for i, x in enumerate(bounds)]
    return dict(parts=parts, domain=[ends[0], ends[-1]],
                coefficients=["1"]*len(bounds), multiplicities=[1]*len(bounds))


def compare(a, b, rel="le"):
    return dict(bounds=[str(a), str(b)], relation=rel, exponents=["0", "0"], quantifiers="finite")


def progression(d):
    p = d["selection"]
    # Certify the log-aperture onset without floats. For n >= 10 the
    # lower bound exp(6) > 400 already excludes every admitted level.
    u = Q(min(d["n"]+2,12),2)
    total = term = Q(1)
    for k in range(1,81):
        term *= u/k
        total += term
    need(int(total) == int(total+term*u/(81-u)), "ambiguous aperture onset")
    return dict(origin=p["origin"], stride=p["stride"],
                thresholds=[dict(variable="X", relation=">", threshold=p["after_X"]),
                            dict(variable="r", relation=">=", threshold=max(1+int(total), GREEN_LEVELS[d["method"]][0]))],
                suppliers=[dict(origin=p["origin"], stride=p["stride"])])


def selection_domain(d):
    p = d["selection"]
    need(type(p) is dict and set(p) == {"origin", "stride", "after_X", "cap"}, "bad progression")
    integer(p["origin"], 5, 400)
    integer(p["cap"], 2, 400)
    integer(p["stride"], 1, 2_000_000)
    integer(p["after_X"], 0, 400**3)
    integer(d["n"], 1, 1_000_000)
    need(d["method"] in GREEN_LEVELS, "unsupported common window method")


def selected_level(d):
    """First admissible point of the requested progression, if the bounded intersection is nonempty."""
    selection_domain(d)
    p = d["selection"]
    by_x, by_r = progression(d)["thresholds"]
    start, stride = p["origin"], p["stride"]
    # Find the first r with r^3 strictly greater than the input floor.
    a,b = 0,401
    while b-a>1:
        m = (a+b)//2
        if m**3 <= by_x["threshold"]:
            a = m
        else:
            b = m
    first = max(start, b, by_r["threshold"])
    hit = start + (first-start+stride-1)//stride*stride
    if hit <= min(p["cap"], GREEN_LEVELS[d["method"]][1]):
        return hit
    return None


@lru_cache(maxsize=400)
def primes_through(x):
    """Sieve the distinct floor quotients without allocating x entries."""
    root = isqrt(x)
    keys = [x//i for i in range(1,root+1)] + list(range(x//root-1,0,-1))
    remaining = {k:k-1 for k in keys}
    for p in range(2,root+1):
        previous = remaining[p-1]
        if remaining[p] == previous:
            continue
        for k in keys:
            if k < p*p:
                break
            remaining[k] -= remaining[k//p] - previous
    return remaining[x]


def child_reservations(method, level, width):
    """Charge each expanded child its full allocation, even on a cache hit."""
    cells = level**3
    if method == "finite_bernoulli":
        energy = 1_000_000 + 5*cells//2
        return dict(energy=2*energy, spectral=energy+128*width, green=4*energy+128*level**2)
    return dict(energy=8192+12*cells, spectral=20000+8*cells+128*width,
                green=131072+(512 if method == "projected_cells" else 2048)*cells)


def window_floor(s, size, slots, limits, missing, solver):
    """Mirror mandatory work before admitting a layout. Replay still bills every call."""
    d = s["data"]
    r = selected_level(d)
    overhead = slots*(32+(size+15)//16)
    if r is None:
        missing.append("no_common_hit")
        return overhead
    x = r**3
    # Primes are a subset of the prime-power events. Deliberately omit
    # higher powers, the closing sentinel, subdivisions and framing here.
    scan = x+2048+20*primes_through(x)
    shared = s.get("layout")=="shared_cells_v1"
    if shared:
        reserve = overhead + 3*scan
    else:
        lo,hi = solver.log_interval(Q(r),96)
        cutoff = ceil((2*lo)**4)
        need(cutoff==ceil((2*hi)**4), "ambiguous common cutoff")
        children = child_reservations(d["method"],r,2*cutoff+1)
        reserve = overhead + sum(children.values()) + 2*scan
    if not shared and reserve>1_000_000_000:
        missing.append("expanded_budget_try_shared_cells_v1")
    elif d["method"]=="finite_bernoulli":
        missing.extend(k for k in ("replay_work","construct_work") if limits[k] < reserve)
    return reserve


def one_window(level):
    return dict(level=level, Y=level**2, X=level**3)


def parents(w):
    return dict(window=w, formula="literalG-v1", measure="dx/x^2", mode="reconstruct")


def physical(k):
    even, odd = ["0"]*(2*k+1), ["0"]*(2*k+1)
    even[k] = "1"
    for j, a in enumerate((45, -9, 1), 1):
        odd[k-j], odd[k+j] = str(-a), str(a)
    return dict(even=even, odd=odd)


def source(r, k, d):
    return dict(kind="synthetic_rank_one", level=r, cutoff=k, shift=d["shift"], rho=d["rank_one"])


def spectral(tag, role, d, c, w):
    r, k = w["level"], c["scale"]["cutoff"]
    need(3 <= k <= 21000, "physical dimension")
    s = source(r, k, d)
    scale = dict(level=r, cutoff=k)
    if role == "source":
        z = number(d["rank_one"])
        psi = [str(i*z) for i in range(-k, k+1)]
        return dict(source=dict(kind="explicit", d=[str(z)]*len(psi), psi=psi),
                    basis=list(map(str, range(-k, k+1))), shift=d["shift"], precision_bits=64)
    if role == "action":
        return dict(operator={key:c["source"][key] for key in ("d", "psi")},
                    vector=physical(k)["even"], precision_bits=64)
    if role == "projection":
        return dict(source=s, basis="centered", reflection="reversal", metric="identity", slices="physical")
    if role == "lift":
        return dict(source=s, scale=scale, maps=dict(even="physical_even",odd="physical_odd"),
                    trials=physical(k), error=dict(padding="0", complement="0", truncation="0"))
    if role == "inertia":
        return inertia([[c["lift"]["even"]["form"], "0"], ["0", c["lift"]["odd"]["form"]]])
    if role == "pair":
        return dict(source=s, scale=scale, even="physical_even", odd="physical_odd",
                    tolerance=tolerance(c["positive"]["positive"], w["Y"], d["delta"]))
    raise ValueError("unregistered spectral role")


def inertia(matrix):
    return dict(parameter="0", subspace="full", path=[matrix], metric="identity")


def cut(low, high):
    def floor34(u):
        a,b = 0, int(u)+1
        while b-a > 1:
            m = (a+b)//2
            if m**4 <= u**3:
                a = m
            else:
                b = m
        return a
    v = floor34(Q(low))
    need(v == floor34(Q(high)), "unresolved short cutoff")
    return v


def window_input(tag, key, d, c):
    if key == "selection":
        return progression(d)
    if tag == "C06":
        level = c["selection"]["hit"]
        expected = selected_level(d)
        premise(expected is not None, "no_common_hit")
        need(type(level) is int and level==expected, "different common level")
    else:
        level = d["level"]
    w = one_window(level)
    if key == "scale":
        return dict(level=level, n=d.get("n", 1), precision_bits=96)
    if key in ("raw", "positive", "full"):
        return dict(window=w, formula="literalG-v1", precision_bits=96)
    if tag == "C01":
        if key == "moment":
            return dict(function=dict(kind=d["formula"]), window=w, measure="dx/x", p="2", weight="1")
        if key == "agreement":
            return compare(c["moment"]["moment"][1], c["raw"]["full"][0], "lt")
    if tag == "C02":
        return spectral(tag, key, d, c, w)
    if tag == "C03":
        if key == "kernel":
            return dict(order=d["order"], argument="0", precision_bits=96)
        common = dict(source=dict(kind="literalG-v1", window=w), order=1, horizon=w)
        if key == "split":
            identity = "squarefree_subsets_v1" if d["method"]=="finite_bernoulli" else "all"
            return dict(common, cutoff=cut(*c["scale"]["A"]), divisors=identity)
        spec = dict(method=d["method"], energy=d["energy"], full=c["full"]["full"])
        if key == "local":
            return dict(common, residual=spec, background="local_centered")
        if key == "cost":
            return combine([c["short"]["upper"]], [0, 1])
        if key == "long":
            return dict(common, split=spec, costs=dict(local=c["local"]["upper"], short=c["cost"]["upper"]),
                        background=d["background"])
        if key == "limit":
            return dict(scale=w, quotient=dict(method=d["method"], order=1, energy="full",
                        upper=c["long"]["long_upper"]), epsilon=d["epsilon"], predicates=["q","1+q"],
                        parents=parents(w))
    if tag == "C06":
        c1 = dict(scale=w, pair=dict(source(level, c["scale"]["cutoff"], d),
                  even="moment_4", odd="moments_3_5", metric="euclidean"),
                  energy="positive_part", delta=d["delta"], n=d["n"])
        if key == "c1":
            return dict(c1, parents=parents(w))
        if key == "joined":
            s5 = dict(scale=w, quotient=dict(method=d["method"], order=1, energy="full",
                      upper=c["green"]["upper"]), epsilon=d["epsilon"], predicates=["q", "1+q"])
            return dict(scale=w, selection=progression(d), c1=c1, s5=s5, parents=parents(w))
    raise ValueError("unregistered window projection")


def lag_input(key, d, c):
    if key == "weight":
        return dict(base=str(Q(d["input_base"], d["weight_base"])),
                    exponent=str(d["stop"]), precision_bits=96)
    m = c["majorant"]
    if key == "bound":
        return compare(m["alpha"], 1, "lt")
    if key == "tail":
        r = Q(m["ratio"])
        first = (1+Q(m["gain"])*Q(m["tail_factor"]))*r**d["stop"]
        return dict(first=str(first), ratio=str(r), threshold=d["stop"])
    if key == "sum":
        return combine([m["prefix"], c["tail"]["upper"]], [d["start"], d["stop"], d["stop"]+1])
    raise ValueError("unregistered lag projection")


def calculation(tag, key, row, d, claims):
    if tag in ("C01", "C02", "C03", "C06"):
        args = window_input(tag, key, d, claims)
    elif tag == "B11":
        args = lag_input(key, d, claims)
    elif tag in ("C04", "C05"):
        args = analytic_input(tag, key, d, claims)
    elif tag in ("B01", "B02", "B03", "B04", "B05", "B06"):
        args = bridge_input(tag, key, d, claims)
    else:
        args = transfer_input(tag, key, d, claims)
    def question(params):
        goal = dict(format=GOAL, kind=row["kind"], op=row["op"], **params)
        want = dict(op=row["op"])
        assumptions = obligations(tag, key, d, params)
        if assumptions:
            want.update(assessment="conditional", obligations=assumptions)
        objective = dict(scope=row["scope"], allowed_assumptions=[], conclusion=want)
        return dict(goal=goal, objective=objective)
    return list(map(question, args)) if type(args) is list else question(args)


def nested(req, tag, role, row, d, claims, registry):
    """Match the exact child question. Its allocation is paid by the parent."""
    kind = row["kind"]
    if tag == "C06":
        r = claims["selection"]["hit"]
        if role == "energy":
            fields = dict(level=r, n=d["n"], formula="literalG-v1", measure="dx/x^2", sign="refined")
            target = dict(field="strict", relation="eq", value=True)
        elif role == "spectral":
            fields = dict(level=r, n=d["n"], shift=d["shift"], rank_one=d["rank_one"],
                          delta=d["delta"], metric="euclidean", complement="complete")
            target = dict(field="margin", relation="ge", value="0")
        elif role == "green":
            fields = dict(level=r, order=1, epsilon=d["epsilon"], energy=d["energy"],
                          method=d["method"], background="local-short")
            target = dict(field="upper", relation="ge", value="0")
        else:
            raise ValueError("unregistered window proof")
        child = dict(kind=kind, version=1, data=fields, target=target)
    else:
        child = d[{"family":"family", "inverse":"operator", "joint":"presentation"}[role]]
        need(child.get("kind") == kind, "inherited scope mismatch")
    rule, = [r for r in registry["rules"] if r["kind"] == kind and r["rule"] == row["method"]]
    limits = req["limits"]
    count = len(rule["slots"])
    # Suballocations are deterministic. Charge the whole reservation, even
    # when a child returns early. Never treat a child as a single solver call.
    if tag == "C06":
        review = child_reservations(d["method"],r,claims["scale"]["dimension"])[role]
        build = review
    else:
        review, build = 25000, 250000
    if min(build, review) < 1:
        raise OverflowError("no child allocation")
    attempts = max(count, 2)
    reserved = dict(limits, max_nodes=count, max_depth=count, max_attempts=attempts,
                    replay_work=review, construct_work=build)
    return dict(format=req["format"], subject="child", objects=dict(child=deepcopy(child)),
                objective=dict(**registry["contracts"][kind], required_rule=row["method"],
                               allowed_assumptions=[], formal=tag in ("B11", "B12")),
                policy=dict(version=2, allowed_operations=rule["requires"], allow_experimental=False),
                limits=reserved)


def application(s, row, key, tag, facts):
    return calculation(tag, key, row, s["data"], facts)


def private_units(tag, d, method):
    """Conservative per-role bounds before any private arithmetic is invoked."""
    if method == "a13_lag_domination":
        n = d["stop"]
        limbs = 1 + (n*max(d["weight_base"], d["input_base"]).bit_length()+63)//64
        return 512 + 4*n*(limbs+n.bit_length())
    if method == "a13_short_proof":
        x = d["level"]**3
        if d["method"] == "direct_cells":
            # The signed direct reviewer visits every multiple with a
            # 256+M charge per cell and can also integrate from floor(A).
            return 8192 + x*(320+d["level"]**2)
        if d["method"] == "finite_bernoulli":
            # M < r^2/8 since log(X)>16 and r^(1/4)<5.
            return 6400 + 16*d["level"]**2
        return 6400 + x*96
    if method in ("a13_recurrence_route", "a13_moment_observations"):
        return 8192
    if method in ("a13_signed_pick", "a13_physical_gram"):
        return 8000
    return 1024


class Allocation:
    """One budget for all roles. The same charges are reconstructed on replay."""
    def __init__(self, req, choice, structural=0):
        self.limits = req["limits"]
        self.replay = self.attempts = self.build = self.nodes = 0
        self.structural = structural
        self.price = choice["estimate"]["min_replay_work"]
        self.bits = self.limits["max_bits"]
        if (self.limits["max_attempts"] < choice["estimate"]["min_attempts"]
                or self.price > min(self.build_left, self.left)):
            raise OverflowError("insufficient composition allocation")

    @property
    def left(self):
        return self.limits["replay_work"]-self.replay-self.structural

    @property
    def build_left(self):
        return self.limits["construct_work"]-self.build

    def pay(self, units, build=None, attempts=0, nodes=0):
        build = units if build is None else build
        self.attempts += attempts
        self.nodes += nodes
        if (units > self.left or build > self.build_left or self.nodes > self.limits["max_nodes"]
                or self.attempts > self.limits["max_attempts"]):
            raise OverflowError("aggregate composition budget")
        self.replay += units
        self.build += build

    def begin(self, s, raw):
        self.pay(32+(len(raw(s))+15)//16, attempts=1, nodes=1)

    def reserve_child(self, request):
        alloc = request["limits"]
        self.pay(alloc["replay_work"], alloc["construct_work"], alloc["max_attempts"], alloc["max_nodes"])

    def report(self):
        return dict(attempts=self.attempts, nodes=self.nodes, construct=self.build,
                    replay=self.replay, billing="sum_with_reserved_children")


def met(target, claim):
    name, want, relation = target["field"], target["value"], target["relation"]
    value = claim[name]
    if type(want) is bool:
        return type(value) is bool and value is want
    a, b = Q(value), Q(want)
    return {"lt":a < b, "le":a <= b, "eq":a == b, "ge":a >= b, "gt":a > b}[relation]


def leaf_met(question, c):
    want = question["objective"]["conclusion"]
    status = c.get("assessment")
    if status in ("conditional", "unresolved") and (want.get("assessment") != status or
            (status == "conditional" and want.get("obligations") != c.get("obligations"))):
        return False
    if c.get("type") == "spectral.flow" and c.get("op") == "bracket":
        if any(k in want and c.get(k) is None for k in ("existence", "unique")):
            return False
    return all(key in c and json.dumps(c[key],sort_keys=True) == json.dumps(value,sort_keys=True)
               for key, value in want.items())


def atom_input(d, exponent, *, signed=False, center=0):
    """Preserve labels, including repeated abscissae and zero masses."""
    xs = list(map(Q, d["nodes"]))
    values = [str((x-center)**exponent) for x in xs]
    f = dict(kind="observations", values=values)
    atoms = [dict(x=str(x), weight=weight, label=f"atom_{i}")
             for i, (x,weight) in enumerate(zip(xs, d["masses"], strict=True))]
    g = dict(measure=dict(kind="atomic_v1", atoms=atoms, normalization="mass"),
             weight="1", window=[str(min(xs)), str(max(xs))])
    if signed:
        return dict(g, function=f, convention="integer", p="1")
    return dict(g, left=f, right=constant("1"), powers=["1","1"])


def constant(x):
    return dict(kind="power", coefficient=str(x), exponent="0")


def mixed(left, right, window, measure="dx"):
    return dict(left=constant(left), right=constant(right), powers=["1","1"],
                window=window, measure=measure, weight="1")


def transfer_domain(tag, d):
    if tag == "B07":
        f = d["family"]
        need(f.get("kind") == "parametric" and f.get("variables") == ["a","b"]
             and f.get("assembly") in ("sum","product") and f.get("ring") == "Z"
             and f.get("law") == dict(type="shift", successor=[1,0], weights=["a","b"],
                                      q=[2,2], d=[1,1], block="pivot"), "wrong shift family")
        need(len(d["assignment"]) == 2 and all(type(v) is int and abs(v) < 2**31 for v in d["assignment"])
             and number(d["budget"]) >= 0 and len(d["window"]) == 2
             and number(d["window"][0]) < number(d["window"][1]), "energy domain")
    elif tag == "B08":
        premise(d["norm"] == "derivative", "whole_cell_modulus")
        a, b = map(number, d["domain"])
        grid = list(map(number, d["grid"]))
        need(a < b and 2 <= len(grid) <= 64 and grid == sorted(set(grid))
             and a == grid[0] and b == grid[-1] and number(d["diagonal"]) > 0,
             "expected an ordered grid covering the interval")
        number(d["slope"])
    elif tag == "B09":
        premise(d["law"] == "all_indices", "model_identity")
        m = d["model"]
        need(set(m) == {"matrix","initial","output"} and
             all(type(m[k]) is list and len(m[k]) == 2 for k in m), "two-mode model")
        (a,b), (c,e) = m["matrix"]
        need(b == c == "0" and number(a,16) > number(e,16) > 0 and
             all(number(x,16) > 0 for x in m["initial"]+m["output"]), "positive diagonal model")
        integer(d["start"], 1, 64)
        premise(0 < number(d["weight"],16)*number(a) < 1, "geometric_convergence")
    elif tag == "B10":
        need(1 <= len(d["nodes"]) == len(d["masses"]) <= 12, "observation count")
        for x in d["nodes"]:
            integer(x,-16,16)
        for mass in d["masses"]:
            number(mass,64)
        integer(d["center"], -16, 16)
        integer(d["through"], 0, 10)
    else:
        need(d["measure"] == "dx" and d["level"] <= 400, "ordinary cubic moment")
        number(d["left"], 32)
        number(d["right"], 32)
        p = d["presentation"]
        need(p.get("kind") == "joint_tensor_lift" and p.get("ring") == "Z" and p.get("factors") is None
             and p.get("left") == [dict(id="x", order="0", degree=1)]
             and p.get("right") == [dict(id="y", order="0", degree=1)],
             "fixed degree-one integer presentation")
        need(type(p.get("panels")) is list and 1 <= len(p["panels"]) <= 2, "one or two panels")


def transfer_input(tag, key, d, c):
    if tag == "B07":
        if key == "moment":
            x = c["assignment"]["assignment"]["a"]
            return mixed(x, x, d["window"])
        if key == "energy":
            return compare(c["moment"]["moment"], d["budget"])
    if tag == "B08":
        a, b = d["diagonal"], d["slope"]
        path = [[[a,"0"],["0",a]], [["0",b],[b,"0"]]]
        if key == "action":
            return dict(operator=dict(d=["0","0"], psi=["0",b]), vector=["1","0"], precision_bits=64)
        if key == "samples":
            return [dict(path=path, parameter=t, subspace="full", metric="identity") for t in d["grid"]]
        if key == "jets":
            return dict(path=path, parameter="0", subspace="full", z="0", order=1)
        if key == "bound":
            return compare(c["coverage"]["lower"], c["coverage"]["sample_lower"])
    if tag == "B09":
        if key == "weight":
            return dict(base=d["weight"], exponent=str(d["start"]), precision_bits=96)
        if key == "tails":
            return [dict(ratio=t["ratio"], first=str(Q(t["coefficient"])*Q(t["ratio"])**d["start"]),
                         threshold=d["start"]) for t in c["law"]["modes"]]
        if key == "total":
            return combine([c["head"]["value"]]+[v["upper"] for v in c["tails"]], exact=True)
    if tag == "B10":
        centered = key == "centered"
        return [atom_input(d, i, signed=not centered, center=d["center"] if centered else 0)
                for i in range(d["through"]+1)]
    if tag == "B12":
        r = d["level"]
        if key == "mixed":
            return mixed(d["left"], d["right"], [str(r*r), str(r**3)], d["measure"])
        if key == "witness":
            return dict(selection=dict(start=2,end=r), scale="cubic", parents=dict(Y="r^2", X="r^3"),
                        predicates=[dict(variable="Y", relation=">=", threshold=r*r),
                                    dict(variable="X", relation=">=", threshold=r**3)])
    raise ValueError("unregistered transfer projection")


def rec_problem(d):
    return dict(format="encabulator/recurrence-route-problem-v1", scope="given_initial_state",
                degree_cap=2, model=d["model"])


def observations(d):
    return dict(operation="moment_observations", data={k:d[k] for k in ("nodes", "center", "through")})


WEIGHT = "Lambda(nu)*(1-Legendre(nu,d))"


def analytic_domain(tag, d):
    if tag == "C04":
        # The all-primes premise is never supplied by this fixed prime.
        need(d["kernel"] == "s(s-1)" and 2 < number(d["x"]) <= 100000 and
             Q(1,2) < number(d["beta"]) < 1 and number(d["epsilon"]) > 0
             and number(d["rate_constant"]) >= 0 and
             Q(1,2) <= number(d["strip_beta"]) < number(d["sigma"]) < 1, "strip data")
        premise(set(d["budgets"]) == {"right","left","top","bottom"}, "segment_budgets")
        need(all(number(v) >= 0 for v in d["budgets"].values()), "negative segment allowance")
    else:
        premise(d["continuation"] == "complete_exp_sum", "complete_pole_data")
        rate = number(d["rate"], 32)
        h = number(d["shift"], 32)
        pole = rate-h
        need(0 < number(d["c"]) < number(d["L"]) and 0 < number(d["theta"])-h < 1
             and number(d["theta"]) < rate < 2 and pole <= 2 and (2*pole-1).denominator <= 64,
             "window, shift, or pole domain")
        need(number(d["weight"]) * (pole**2-Q(1,4)) > 0, "positive filtered residue at a real pole required")


def exponential(terms, s, mellin=False):
    mode, domain, name = (("negative_log",["0","1"],"x^(s-1)") if mellin
                          else ("exp_sum",["0","infinity"],"exp(-su)"))
    return dict(function=dict(kind=mode, terms=terms), domain=domain, argument=s, convention=name,
                tails="integrated")


def isolating_radius(nodes, i):
    # These three positive masses contribute at -x/2. Keep the closed
    # discs strictly disjoint even for the nearest pair of rational nodes.
    poles = [-Q(x)/2 for x in nodes]
    return str(min(Q(1,8), min(abs(poles[i]-p) for j,p in enumerate(poles) if j!=i)/3))


def germ(values, radius="1/8"):
    return dict(principal=[[str(x),"0"] for x in values], radius=radius)


def local_filter(centers, parts, radius="1/8"):
    return dict(trial="local", regularity="local_germ", multiplier="s^2-1/4",
                centers=centers, series=[dict(principal=p, radius=radius) for p in parts])


def weighted_sample(d):
    return dict(weight=WEIGHT, support="prime_powers",
                character=dict(d=d["prime"],modulus=18480,**{"class":1}),
                domain=["1",d["x"]], endpoints="closed")


def analytic_input(tag, key, d, c):
    if tag == "C04":
        x = d["x"]
        integrand = dict(kind="-zeta'/zeta", x=x, kernel=d["kernel"], normalization="1/(2*pi*i)")
        if key == "sum":
            return weighted_sample(d)
        if key == "centered":
            return dict(sum=weighted_sample(d), argument=x, centering="Re(logDerivMean(d,18480,1))", scale=x)
        if key == "principal":
            return dict(weight=WEIGHT, beta=d["beta"], primes="all_admissible",
                        quantifiers="forall_beta_forall_d_eventually_x",
                        **{"class":dict(modulus=18480,d=9239,nu=1)})
        if key == "rate":
            return dict(weight=WEIGHT, prime=d["prime"], epsilon=d["epsilon"], rate_constant=d["rate_constant"],
                        supplier="exists_fixed_d_K_before_late_Y", onset="depends_on(d,epsilon,K)", domain="eventually")
        if key == "line":
            return dict(integrand=integrand, c="2", height="64", majorant=dict(through=8,beyond="log_integral"),
                        orientation="up")
        if key == "shift":
            rectangle = dict(real=[d["sigma"],"2"], imag=["-64","64"],
                             edges=["right_up","top_left","minus_left_up","bottom_right"])
            return dict(integrand=integrand, contour=rectangle, regularity="conditional_zeta_nonzero_on_rectangle_except_1",
                        singularities=[dict(pole=["1","0"],order=2)], tails=d["budgets"])
        if key == "tails":
            return combine([c["line"]["tail"]]+[c["shift"]["errors"][k] for k in ("right","top","left","bottom")])
        if key == "strip":
            return dict(integrand=integrand, beta=d["strip_beta"], sigma=d["sigma"],
                        zero_free=c["bridge"]["strip"], growth="fixed_strip_log_derivative")
        if key == "energy":
            envelope = c["strip"]["envelope"]
            return dict(window=[envelope["onset"],x], exponents=envelope["exponent"],
                        bounds=envelope["constant"], side="positive", model="strip_envelope")
    if tag == "C05":
        h = Q(d["shift"])
        p = Q(d["rate"])-h
        tr = exponential([dict(rate=d["rate"], degree=0, weight=d["weight"])], "3")
        if key == "transform":
            return tr
        if key == "shifted":
            return dict(transform=dict(tr,op="laplace"), convention=tr["convention"], shift=str(h), domain=tr["domain"])
        if key == "series":
            return dict(series=[germ([d["weight"]])], centers=[[c["shifted"]["poles"][0],"0"]],
                        orders=[1], neighborhood="disjoint_discs")
        if key == "filtered":
            return local_filter([[str(p),"0"]], c["series"]["principal_parts"])
        if key == "moment":
            # dx/x, x=exp(u). The power normalization costs x^(-1/2).
            # A finite check of the actual filtered exponential never
            # replaces the quantified cofinal majorant.
            residue = Q(d["weight"])*(p*p-Q(1,4))
            return dict(function=dict(kind="power", coefficient=str(residue), exponent=str(p)),
                        window=["1",str(2**(2*p-1).denominator)], measure="dx/x", weight="1", p="2")
        transform = dict(terms=[dict(exponent=[d["rate"],"0"], weight=c["filtered"]["residues"][0])],
                         shift=str(h), kernel="exp(-su)", domain=["0","infinity"])
        if key == "pole":
            return dict(transform=transform, neighborhood=dict(center=[str(p),"0"],radius="1/8"),
                        series=dict(principal=c["filtered"]["principal_parts"][0],radius="1/8"),
                        isolation="all_denominators")
        if key == "conflict":
            data = c["pole"]["witness"]
            return dict(transform=transform, pole_data=[dict(pole=data["pole"], residue=data["residue"])],
                        growth=dict(exponent="2", bound=data["residue"][0]), window_rule=c["window"]["rule"])
    raise ValueError("unregistered analytic projection")


def obligations(tag, key, d, args):
    """Make every surviving hypothesis part of the subordinate objective."""
    if tag == "C04":
        if key == "centered":
            return ["independent_enclosure_of_logDerivMean"]
        if key == "principal":
            return [dict(name="PrincipalWeightedUpper", beta=d["beta"], primes="all_admissible", weight=WEIGHT)]
        if key == "rate":
            return [dict(name="weighted_rate", epsilon=d["epsilon"], d=d["prime"], rate_constant=d["rate_constant"],
                         onset=args["onset"], energy="positive_part_xR_d_dx/x^2", quantifiers=args["supplier"])]
        if key == "shift":
            return [dict(name="nonvanishing_away_from_one",rectangle=args["contour"]),
                    dict(name="proved_segment_budgets", integrand=args["integrand"],
                         contour=args["contour"], amounts=args["tails"])]
        if key == "strip":
            return [dict(name="zeta_nonzero",premise=args["zero_free"]),
                    dict(name="fixed_strip_log_derivative",sigma=d["sigma"],beta=d["strip_beta"])]
        if key == "energy":
            return [dict(name="absolute_strip_envelope", sigma=d["sigma"], constant=args["bounds"], onset="2")]
    if tag == "C05" and key == "conflict":
        return [dict(name="WindowHypU", theta=str(Q(d["theta"])-Q(d["shift"])),
                     delta=str(Q(d["L"])/Q(d["c"])-1), source=args["transform"],
                     bound="integral_R_exp(-theta*u)<=exp(eta*U)", rule=args["window_rule"])]
    return None


def bridge_domain(tag, d):
    need(len(d["nodes"]) == len(d["masses"]) == 3, "three labeled atoms required")
    x = list(map(number,d["nodes"]))
    w = list(map(number,d["masses"]))
    need(x == sorted(set(x)) and x[0] > 0 and min(w) > 0
         and all(max(v.numerator.bit_length(), v.denominator.bit_length()) <= 16 for v in x+w),
         "ordered positive atoms within capacity")
    if tag == "B01":
        premise(d["kernel"] == "product_square" and x[0] == 1 and x[2] == x[1]**2 and w == [1,2,1],
                "product_representation")
        need(len(d["probe"]) == 3 and 0 <= number(d["allowance"]) < Q(1,300), "probe or allowance")
        for t in d["probe"]:
            number(t,16)
        number(d["change"],16)
    elif tag == "B02":
        premise(d["complement"] == "positive", "positive_complement")
        a,b = map(number,d["interval"])
        need(a < 0 < b and number(d["scalar"]) > 0, "stationary contact interval")
        m0,m1,m2 = moments(d,3)
        premise(m0+a > 0 and (m0+a)*(m2+a) > m1*m1, "positive_complement")
    elif tag == "B03":
        need(d["training"] == [0,1] and d["recovery"] == [0,1,2]
             and all(type(v) is int for v in d["training"]+d["recovery"])
             and len(d["dual"]) == 2, "wrong training rows")
        for y in d["dual"]:
            number(y,32)
        m0,m1 = moments(d,2)
        premise(m1 >= m0*x[1], "dual_at_lower_face")
    elif tag == "B04":
        premise(d["tails"] == "integrated", "integrable_tails")
        need(d["substitution"] == "x=exp(-t)" and number(d["rate"]) == -Q(1,2)
             and number(d["argument"]) > -Q(1,2) and x[0] == 1, "confluent Laplace convention")
    elif tag == "B05":
        need(d["cutoff"] == 5 and d["metric"] == "euclidean" and d["chart"] == "1+i^2"
             and number(d["shift"],16) >= 1, "metric, shift or coordinate chart")
        premise(number(d["translate"],16)+x[0] > d["cutoff"], "separated_poles")
    elif tag == "B06":
        premise(d["model"] == "atomic_moments", "all_index_model")
        need(d["axis"] == 0 and d["panels"] == ["H","J"] and d["holdouts"] == [6,7,8,9]
             and all(type(v) is int for v in d["holdouts"]), "flattening, panel order or holdouts")


def moments(d, count):
    return [sum(Q(m)*Q(x)**j for m,x in zip(d["masses"], d["nodes"], strict=True)) for j in range(count)]


def hankel(m,n):
    return [[str(x) for x in m[i:i+n]] for i in range(n)]


def contact_path(d):
    m = list(map(str,moments(d,5)))
    return [[[m[0],m[1],"0"],[m[1],m[2],"0"],["0","0","0"]],
            [["1","0",m[2]],["0","1",m[3]],[m[2],m[3],"0"]],
            [["0","0","0"],["0","0","0"],["0","0",d["scalar"]]]]


def zero_cost():
    return dict(source="0", action="0", truncation="0", compression="0")


def bridge_input(tag, key, d, c):
    if key in ("mixed", "moments"):
        return [atom_input(d,j) for j in range({"B01":9, "B03":3, "B06":7}[tag])]
    if tag == "B01":
        if key == "rank":
            return inertia(c["block"]["K"])
        if key == "decision":
            s = c["range"]
            test = dict(kind="lower",margin="0") if s["compatible"] else dict(direction=s["direction"])
            return dict(operator=dict(matrix=s["extension"]), subspace="full", costs=zero_cost(), test=test)
    if tag == "B02":
        if key in ("inverse","jets"):
            path = [hankel(moments(d,3),2), [["1","0"],["0","1"]]]
            args = dict(parameter="0", subspace="full", path=path, z="0")
            return dict(args, order=2) if key == "jets" else args
        path = contact_path(d)
        if key == "inertia":
            return dict(inertia(path[0]), path=path)
        if key == "bracket":
            return dict(path=path, endpoints=d["interval"], subspace="full", continuity="polynomial")
    if tag == "B03":
        if key == "unknown":
            return atom_input(d,3,signed=True)
        if key == "check":
            return compare(c["bound"]["prediction"], c["moments"][2]["moment"], "lt")
    if tag == "B04":
        series = [dict(rate=str(Q(x)*Q(d["rate"])),degree=0,weight=w)
                  for x,w in zip(d["nodes"],d["masses"],strict=True)]
        series.append(dict(rate=d["rate"],degree=1,weight="1"))
        if key in ("laplace","mellin"):
            return exponential(series,d["argument"],key=="mellin")
        center = [d["rate"],"0"]
        radius = isolating_radius(d["nodes"], 0)
        if key == "part":
            return dict(series=[germ([1,d["masses"][0]],radius)], centers=[center], orders=[2],
                        neighborhood="disjoint_discs")
        if key == "filter":
            return local_filter([center],c["part"]["principal_parts"],radius)
        if key == "remaining":
            return dict(series=dict(principal=c["filter"]["principal_parts"][0],radius=radius),
                        center=center, order=1)
    if tag == "B05":
        if key == "poles":
            return [dict(series=germ([w],isolating_radius(d["nodes"],i)),center=[str(-Q(x)/2),"0"],order=1)
                    for i,(x,w) in enumerate(zip(d["nodes"],d["masses"],strict=True))]
        k = d["cutoff"]
        if key == "source":
            return dict(source=dict(kind="pick",poles=c["pick"]["poles"],weights=c["pick"]["weights"]),
                        basis=list(map(str,range(-k,k+1))), shift=d["shift"], precision_bits=64)
        if key == "action":
            return dict(operator={name:c["source"][name] for name in ("d","psi")},
                        vector=["0"]*(2*k)+["1"],precision_bits=64)
        img = dict(kind="synthetic",level=5,cutoff=k,matrix=c["pick"]["matrix"])
        if key == "proj":
            return dict(source=img, basis="centered",reflection="reversal",metric="identity",slices="ambient")
        basis = c["basis"]["image"]
        if key == "bound":
            return dict(operator=dict(d=c["source"]["d"], psi=c["source"]["psi"]), subspace=basis,
                        costs=zero_cost(), test=dict(kind="lower",margin="1"))
        if key == "pair":
            return dict(source=img, scale=dict(level=5,cutoff=k), even=basis[:2], odd=basis[2:],
                        tolerance=["0","0"])
    if tag == "B06" and key == "pencil":
        j,h = c["hankel"]["J"], c["hankel"]["H"]
        return dict(inertia(j), path=[j,[[str(-Q(x)) for x in row] for row in h]])
    raise ValueError("unregistered atomic projection")


def relation(c, mode):
    """Distinguish two independent targets from one shared coefficient vector."""
    def vector(v):
        return [["m"+str(i),str(x)] for i,x in enumerate(v) if Q(x)]

    m = [v["moment"] for v in c["moments"]]
    h,j = c["hankel"]["H"], c["hankel"]["J"]
    batch = mode == "batch"
    left = dict(id="h", columns=[vector(col) for col in zip(*h)])
    if batch:
        left["targets"] = [vector(m[3:6]),vector(m[4:7])]
        blocks = [left]
    else:
        left["target"] = vector(m[3:6])
        rhs = m[4:7]
        if mode == "changed":
            rhs[-1] = str(Q(rhs[-1])+1)
        blocks = [left, dict(id="j", columns=[vector(col) for col in zip(*j)], target=vector(rhs))]
    goal = dict(format=GOAL, kind="relation.batch" if batch else "relation.member",
                ring="Q", variables=["c0","c1","c2"], blocks=blocks)
    return dict(goal=goal, objective=dict(scope="finite_dictionary", conclusion=dict(decided=True),
                                          allowed_assumptions=[]))


def shared_questions(req, role, row, claims, registry, contracts, book):
    """Project a named receiver onto the one authorized shared-cell plan.

    A single scale, signed integration and physical source serve all roles.
    Each additional solver application costs one node and one attempt.
    There are no nested proofs or reset limits in this layout.
    """
    s = req["objects"][req["subject"]]
    spec = contracts["common_window"]["shared_cells_v1"]
    child = nested(req, "C06", role, row, s["data"], claims, registry)
    target = child["objects"]["child"]
    profile = contracts[target["kind"]]
    d = target["data"]
    preflight(profile["id"], d, profile, req["limits"])
    steps = spec["applications"][role]
    # Account for the exact inequalities, parity trials, auxiliary projections
    # and shared child conclusions on top of all metered solver calls.
    cost = {"energy": 256, "spectral": 1024+64*claims["scale"]["dimension"],
            "green": (2048+16*d["level"]**2 if d.get("method")=="finite_bernoulli"
                      else 2048+32*d["level"]**3)}[role]
    book.pay(cost, attempts=len(steps), nodes=len(steps))
    prior = dict(scale=claims["scale"], positive=claims.get("energy"), full=claims.get("energy"))
    goals = {name: calculation(profile["id"], name, profile["roles"][name], d, prior)
             for name in steps}
    return target, goals
