"""Checked trace-action recurrence proposals, with optional reusable source factors."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("_recurrence", Path(__file__).with_name("recurrence_route.py"))
rr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rr)
judge = rr.judge
law = rr.law


def remember(goal, evidence):
    """Export a one-hop factor, never a proof for a new target."""
    law.require("memory" not in goal, "export a fresh source, without prior memory")
    judge.check_trace(goal, evidence)
    return dict(format=judge.FACTOR, source=goal, evidence=evidence,
                index_sha256=judge.trace_index(goal))


def _residual(request, factor):
    # Horner evaluation of c F(T) for the integral model.
    (a, c, _), n, _ = judge.inputs(request)
    row = list(c)
    for coefficient in reversed(factor[:-1]):
        row = [sum(x*y for x, y in zip(row, col)) + coefficient*value
               for col, value in zip(zip(*a), c)]
    values = list(map(law.text, row))
    if any("/" in s or len(s) > 41 for s in values):
        return None
    return dict(request, model=dict(request["model"], output=values),
                degree_cap=request["degree_cap"] + 1 - len(factor))


def propose(goal):
    request, _ = judge.trace_request(goal)
    factor = judge.checked_factor(goal)
    route = dict(memory_supplied=factor is not None, memory_hit=False, search_work=0,
                 index_sha256=judge.trace_index(goal))

    def search(problem):
        report = rr.propose(problem)
        route["search_work"] += report["work_limit"] - report["remaining"]
        return report.get("evidence")

    def wrap(proof):
        return dict(format=judge.TRACE, source_sha256=law.digest(goal),
                    request=request, recurrence=proof)

    if factor and 1 < len(factor) <= request["degree_cap"] + 1:
        residual = _residual(request, factor)
        other = search(residual) if residual else None
        if other:
            taps = list(map(law.rational, other["law"]["taps"]))
            product = [0] * (len(factor) + len(taps) - 1)
            for i, a in enumerate(factor):
                for j, b in enumerate(taps):
                    product[i+j] += a*b
            proof = dict(other, problem_sha256=law.digest(request),
                         law=dict(taps=list(map(law.text, product))))
            try:
                judge.check_trace(goal, wrap(proof))
            except ValueError:
                pass  # An annihilator can be non-minimal on the new start.
            else:
                return wrap(proof), dict(route, memory_hit=True)
    proof = search(request)
    if proof is None:
        return None, dict(reason="bounded search open")
    result = wrap(proof)
    judge.check_trace(goal, result)
    return result, route
