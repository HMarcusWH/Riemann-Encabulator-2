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
