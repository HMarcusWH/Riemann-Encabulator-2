"""Replay a selected law independently. Solver attempts and timings never confer validity."""

import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("_orbit_checker", ROOT / "verification/check_law_support.py")
law = importlib.util.module_from_spec(spec)
spec.loader.exec_module(law)
require = law.require
PROBLEM = "encabulator/recurrence-route-problem-v1"
EVIDENCE = "encabulator/recurrence-route-v1"
BYTES = 256 * 1024


def load(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(BYTES + 1)
    require(len(raw) <= BYTES, "document exceeds byte cap")
    return law.strict_load(raw)


def coefficients(values, cap):
    require(type(values) is list and 1 <= len(values) <= cap + 1, "wrong coefficient count")
    require(all(type(x) is str and len(x) <= 257 for x in values), "oversize coefficient")
    parsed = [law.rational(x) for x in values]
    require(sum(x.denominator.bit_length() for x in parsed) <= 4096,
            "rational denominator budget exceeded")
    return parsed


def inputs(p):
    require(len(law.canonical(p)) <= BYTES, "problem exceeds byte cap")
    law.exact(p, ("format", "scope", "degree_cap"), ("samples", "model", "stored", "fixed_order"))
    require(p["format"] == PROBLEM and p["scope"] in ("samples", "all_states", "given_initial_state"),
            "unknown format or scope")
    cap = law.natural(p["degree_cap"], 65, "degree cap")
    law.natural(p.get("fixed_order", min(1, cap)), cap + 1, "fixed order")
    bank = p.get("stored", [])
    require(type(bank) is list and len(bank) <= 32, "at most 32 stored laws")
    for taps in bank:
        require(coefficients(taps, 64)[-1] == 1, "stored taps must be monic")
    if p["scope"] == "samples":
        require("model" not in p and "samples" in p, "need samples alone")
        u = coefficients(p["samples"], 255)
        require(len(u) >= 2, "need at least two samples")
        return u, 0, len(u)
    require("samples" not in p and type(p.get("model")) is dict, "need a model alone")
    model = p["model"]
    universal = p["scope"] == "all_states"
    if universal and "initial" not in model:
        require(type(model.get("output")) is list and len(model["output"]) <= 64, "invalid output")
        model = dict(model, initial=["0"] * len(model["output"]))
    a, out, x, *_ = law.read_problem(dict(format=law.PROBLEM, scope=p["scope"], model=model,
                                         degree_cap=cap, max_terms=1, domain="Q"))
    require(model["matrix"] == [list(map(str, row)) for row in a]
            and model["output"] == list(map(str, out)) and model["initial"] == list(map(str, x)),
            "model entries must be canonical decimal strings")
    n = len(a)
    return (a, out, x), n, (cap + 1 if universal else n + cap) * (n * n + n)


def data(p, source, n):
    return law.orbit_data(*source, p["degree_cap"], p["scope"]) if n else source


def poly(values, i):
    return sum(a * i**j for j, a in enumerate(values))


def check(problem, evidence):
    source, n, _ = inputs(problem)
    require(len(law.canonical(evidence)) <= BYTES, "proof exceeds byte cap")
    law.exact(evidence, ("format", "scope", "assumptions", "problem_sha256", "law"))
    require(evidence["format"] == EVIDENCE and evidence["scope"] == problem["scope"]
            and evidence["assumptions"] == [] and evidence["problem_sha256"] == law.digest(problem),
            "different target, scope or assumptions")
    u = data(problem, source, n)
    rule = evidence["law"]
    cap = problem["degree_cap"]
    if type(rule) is dict and "taps" in rule:
        law.exact(rule, ("taps",))
        taps = coefficients(rule["taps"], cap)
        require(taps[-1] == 1, "law must be monic")
        if n:
            values = [x for row in u for x in row] if problem["scope"] == "all_states" else u
            growth = max(abs(x).bit_length() for x in values) + 8
            growth += max(abs(x.numerator).bit_length() for x in taps)
            growth += sum(x.denominator.bit_length() for x in taps if x.denominator > 1)
            require(growth <= law.MAX_BITS, "model replay bit limit")
            require(law.law_holds(u, n, taps), "model replay failed")
        else:
            require(len(taps) <= len(u), "no observed windows")
            for j in range(len(u) - len(taps) + 1):
                require(sum(a * u[j+i] for i, a in enumerate(taps)) == 0, "sample mismatch")
    else:
        require(not n and cap >= 1, "ratio fitting is for samples only")
        law.exact(rule, ("numerator", "denominator"))
        num, den = (coefficients(rule[key], 3) for key in ("numerator", "denominator"))
        require(den[-1] == 1, "ratio denominator must be monic")
        for i in range(len(u) - 1):
            q = poly(den, i)
            require(q and q * u[i+1] == poly(num, i) * u[i], "undefined ratio or sample mismatch")
    return {"scope": problem["scope"], "status": "verified" if n else "sample_fit",
            "checked": True, "law": rule}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: check_recurrence_route.py PROBLEM EVIDENCE")
    try:
        print(json.dumps(check(load(sys.argv[1]), load(sys.argv[2])), sort_keys=True))
    except (ValueError, RecursionError, OSError) as exc:
        sys.exit(f"rejected: {exc}")


TRACE = "encabulator/trace-recurrence-v1"
FACTOR = "encabulator/trace-factor-v1"


def _checker(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "verification" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def trace_index(goal):
    # The observed sequence belongs to an action and a probe. Its quantifier
    # can vary across searches. No result is imported at a stronger quantifier.
    keys = ("action", "generators", "word", "basis", "probe")
    return law.digest(dict(domain="Q", **{key: goal[key] for key in keys}))


def _integral(entries):
    from math import lcm
    scale = 1
    for x in entries:
        scale = lcm(scale, x.denominator)
        require(scale.bit_length() <= 128, "trace denominator budget exceeded")
    return [str(int(x * scale)) for x in entries], scale


def trace_request(goal):
    """Build Y -> P Y P^-1 on row-major units from column-encoded generators."""
    require(len(law.canonical(goal)) <= BYTES, "trace problem exceeds byte cap")
    law.exact(goal, ("action", "transport", "generators", "word", "probe", "basis", "scope",
                     "degree_cap"), ("initial", "memory", "parent_digests"))
    require(goal["basis"] == "row_major_matrix_units", "unknown matrix-unit basis")
    require(goal["scope"] in ("given_initial_state", "all_states") and
            ("initial" in goal) == (goal["scope"] == "given_initial_state"), "initial scope")
    law.natural(goal["degree_cap"], 17, "degree cap")
    checker = _checker("check_shtuka")
    action = goal["action"]
    checker.check("trace_transport", action, goal["transport"])
    c, a = checker.COMMON, checker.load("check_shtuka_applications")
    n = len(action["conjugator"])
    generators = a._matrices(c, goal["generators"], n, 16)
    for generator in generators:
        a._inverse(c, generator)
    product = a._eye(n)
    word = goal["word"]
    require(type(word) is list and 1 <= len(word) <= 16, "need one to sixteen actions")
    for slot in word:
        factor = generators[law.natural(slot, len(generators), "generator index")]
        product = a._product(factor, product)
        require(all(max(abs(x.numerator), x.denominator).bit_length() <= 4096
                    for x in a._flatten(product)), "trace word bit limit")
    require(product == a._cols(c, action["conjugator"], n, n, n), "wrong generator order")
    inverse = a._inverse(c, product)
    units = [(i, j) for i in range(n) for j in range(n)]
    matrix, scale = _integral([product[k][i]*inverse[j][l]
                               for i, j in units for k, l in units])
    probe = law.natural(goal["probe"], len(action["source"]), "source probe")
    z = a._cols(c, action["source"][probe], n, n, n)
    # tr(X Z) = sum_ij X_ij Z_ji. Scaling the row and start by nonzero
    # constants preserves the law, scaling the operator rescales its taps.
    output, _ = _integral(a._flatten(z))
    size = len(units)
    model = dict(matrix=[matrix[i:i+size] for i in range(0, size**2, size)], output=output)
    if "initial" in goal:
        x = a._cols(c, goal["initial"], n, n, n)
        model["initial"], _ = _integral([x[j][i] for i, j in units])
    request = dict(format=PROBLEM, model=model, degree_cap=goal["degree_cap"], scope=goal["scope"])
    inputs(request)
    return request, scale


def checked_factor(goal):
    if "memory" not in goal:
        return None
    item = goal["memory"]
    law.exact(item, ("format", "index_sha256", "source", "evidence"))
    source = item["source"]
    require(type(source) is dict and "memory" not in source, "nested trace memory")
    require(item["format"] == FACTOR and trace_index(goal) == item["index_sha256"] ==
            trace_index(source), "stale trace factor")
    check_trace(source, item["evidence"])
    return [law.rational(x) for x in item["evidence"]["recurrence"]["law"]["taps"]]


def check_trace(goal, evidence):
    from fractions import Fraction
    require(len(law.canonical(evidence)) <= BYTES, "trace evidence exceeds byte cap")
    law.exact(evidence, ("format", "source_sha256", "request", "recurrence"))
    request, scale = trace_request(goal)
    require(evidence["format"] == TRACE and evidence["source_sha256"] == law.digest(goal)
            and law.canonical(request) == law.canonical(evidence["request"]), "trace source mismatch")
    checked_factor(goal)
    verdict = check(request, evidence["recurrence"])
    contract = _checker("check_case_contract")
    source, n, _ = inputs(request)
    orbit = data(request, source, n)
    taps = list(map(law.rational, verdict["law"]["taps"]))
    degree = len(taps) - 1
    columns = (law.column(orbit, n, i) for i in range(degree))
    require(degree <= n and contract.first_dependence(columns, law.MAX_BITS) is None,
            "trace law is not minimal")
    physical = [law.text(tap / Fraction(scale)**(degree-i)) for i, tap in enumerate(taps)]
    return dict(verdict, law=dict(taps=physical), minimal=True, operator_scale=str(scale),
                index_sha256=trace_index(goal))
