"""Independent theorem application. Only the original presentations supply premises."""
from functools import lru_cache
from contextlib import contextmanager
from contextvars import ContextVar
import importlib.util
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY = HERE.parent/"companions/boardman/data/boardman-claims.json"


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE/(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def need(ok):
    if not ok:
        raise ValueError("invalid or unproved Boardman inference")


def raw(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False, allow_nan=False).encode()


def digest(obj):
    return sha256(raw(obj)+b"\n").hexdigest()


def fields(data, keys):
    need(type(data) is dict and set(data) == set(keys.split()))


def conditions(x, target):
    need(x["exact"] is True)
    needed = {"colimit": [("limit_zero", "A_infty_zero"), ("derived_limit_zero", "RA_infty_zero")],
              "limit": [("colimit_zero", "A_minus_infty_zero")]}
    return [label for key, label in needed[target] if x[key] is not True]


def comparison(data, certify):
    fields(data, "source destination target map")
    t, f = data["target"], data["map"]
    need(f in ("common_survivors", "permute"))
    a, b = data["source"], data["destination"]
    need(a["grading"] == b["grading"])
    x, y = certify(a), certify(b)
    missing = [k+"."+p for k, q in (("source",x),("destination",y)) for p in conditions(q, t)]
    def keep(bar):
        return f == "permute" or bar.get("left") is None or bar.get("right") is None
    # Match each distinguished summand once, with the original maps.
    def indexes(c):
        return sorted((digest(bar), i) for i, bar in enumerate(c["bars"]) if keep(bar))
    pairs = []
    for (_, i), (_, j) in zip(indexes(a), indexes(b), strict=True):
        need(raw(a["bars"][i]) == raw(b["bars"][j]))
        pairs.append([i, j])
    if f != "permute":
        for key in ("RE_zero", "W_zero"):
            if not (x[key] and y[key]):
                missing.append("induced_iso."+key)
    return (dict(target=t, theorem="8.3", boardman_applied=not missing,
                 status="inconclusive" if missing else "proved",
                 filtered_isomorphism=None if missing else True, missing=missing),
            dict(source=x, destination=y, pairs=pairs, map=f, off_map="zero",
                 source_sha256=digest(a), destination_sha256=digest(b)))


def apply(data, method, certify):
    simple = method in ("filtration_verify", "convergence_conditional")
    fields(data, "couple target" if simple else "couple target theorem obstruction")
    t = data["target"]
    x = certify(data["couple"])
    missing = conditions(x, t)
    cond = not missing
    proof = dict(couple=x, couple_sha256=digest(data["couple"]), target=t)
    filtration = x["filtration"][t]
    if simple:
        if method == "filtration_verify":
            return dict(target=t, filtration=filtration), proof
        return dict(target=t, conditional=cond, missing=missing), proof
    rule = data["theorem"]
    mode = data["obstruction"]
    need(mode in ("auto","omit","direct","crossing"))
    if rule == "auto":
        rule = "6.1" if x["exiting"] else "7.1" if x["entering"] else "8.2"
        if (rule == "8.2" and mode == "auto" and t == "limit" and cond and
                x["exact"] and x["RE_zero"] and x["W_zero"] is False):
            rule = "whole_limit"
    restrictions = {"6.1":"exiting","7.1":"entering","7.3":"entering","7.4":"entering",
                    "8.2":"whole","8.10":"whole","8.13":"whole","whole_limit":"whole"}
    direction = {"7.3":"colimit","7.4":"limit","8.10":"colimit","8.13":"limit","whole_limit":"limit"}
    need(rule in restrictions and t == direction.get(rule,t))
    support = restrictions[rule]
    if support != "whole" and not x[support]:
        missing.append(support+"_support")
    if support != "exiting" and not x["RE_zero"]:
        missing.append("RE_infty_zero")
    route = "not_required"
    if support == "whole" and rule != "whole_limit":
        route = mode if mode != "auto" else ("crossing" if x["crossing"] else "direct")
        if route == "omit":
            missing.append("W_certificate")
        elif route == "direct" and not x["W_zero"]:
            missing.append("W_zero")
        elif route == "crossing":
            if not x["crossing"]:
                missing.append("crossing_bound")
            else:
                need(x["W_zero"])
    # The limit criterion gives a conjunction. Negating it cannot decide
    # strong convergence alone.
    negative = (rule == "8.10" and cond and mode in ("auto", "direct") and
                (not x["RE_zero"] or not x["W_zero"]))
    strong = False if negative else None if missing else True
    if strong is not None:
        need(x["exact"] and filtration["strong"] is strong)
    proof["criterion"] = dict(reference=rule, obstruction=route, support=support,
                              direction="necessity" if negative else "sufficiency")
    result = dict(theorem=rule, target=t, conditional=cond, boardman_applied=strong is not None,
                  status={None:"inconclusive", True:"proved", False:"disproved"}[strong],
                  missing=missing, strong_convergence=strong, obstruction_route=route,
                  scope="all_degrees_of_input_family")
    if strong and rule in ("8.13","7.4"):
        need(x["derived_limit_zero"])
        result["RA_infty_zero"] = True
    return result, proof


_phase = ContextVar("couple_phase", default=None)


@contextmanager
def phase():
    """Private one-entry cache. No client-supplied facts, no cross-request state."""
    analyze = load("check_boardman_couples").certify

    @lru_cache(maxsize=1)
    def certified(wire):
        return raw(analyze(json.loads(wire)))

    def derive(data):
        return json.loads(certified(raw(data)))

    token = _phase.set(derive)
    try:
        yield derive
    finally:
        _phase.reset(token)
        certified.cache_clear()


def evaluate(method, data):
    if method.startswith("tower_"):
        direct = method == "tower_colimit"
        need(data["direction"] == ("direct" if direct else "inverse"))
        facts = load("check_boardman_towers").certify(data)
        key = {"tower_limit":"limit_zero","tower_colimit":"colimit_zero",
               "tower_lim1":"lim1_zero","tower_mittag_leffler":"ml"}[method]
        status = {None:"inconclusive",True:"proved",False:"disproved"}[facts[key]]
        return {"direction":data["direction"],key:facts[key],"status":status}, facts
    certify = _phase.get() or load("check_boardman_couples").certify
    if method == "convergence_compare":
        return comparison(data, certify)
    if method in ("convergence_boardman","convergence_explain","filtration_verify","convergence_conditional"):
        return apply(data, method, certify)
    facts = certify(data)
    if method == "spectral_derive":
        return dict(exact=facts["exact"],derived=True,probes=len(facts["probes"])), facts
    if method == "convergence_crossing":
        return dict(criterion=facts["crossing"], W_zero_by_crossing=True if facts["crossing"] else None), facts
    keys = {"exact_couple_verify":["exact","entering","exiting"],
            "spectral_infinity":["E_infty_zero","bounded"],
            "convergence_re_infinity":["RE_zero"],"convergence_whole_obstruction":["W_zero"]}[method]
    return {k:facts[k] for k in keys}, facts


def check(goal, result):
    fields(goal,"format kind method data")
    method, data = goal["method"], goal["data"]
    need(len(raw(data)) <= 131072 and result["route"] == method)
    expected, facts = evaluate(method, data)
    expected["type"] = method
    need(raw(expected) == raw(result["conclusion"]))
    proof = result["proof"]
    fields(proof,"subject_sha256 rules_sha256 lean_sha256 facts")
    need(proof["lean_sha256"] == sha256((REGISTRY.parents[1]/"lean/Boardman.lean").read_bytes()).hexdigest())
    need(proof["rules_sha256"] == sha256(REGISTRY.read_bytes()).hexdigest())
    need(proof["subject_sha256"] == digest(data))
    candidate = proof["facts"]
    if method=="convergence_compare":
        # The order in which the graph of the map is written is immaterial.
        facts["pairs"].sort()
        candidate = dict(candidate, pairs=sorted(candidate["pairs"]))
    need(raw(facts) == raw(candidate))
