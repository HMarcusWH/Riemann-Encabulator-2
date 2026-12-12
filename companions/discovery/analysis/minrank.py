"""Exact feasible minimum rank from four partial aggregate constraints."""
from fractions import Fraction as Q
from math import ceil
import re


def _read(value, width=48):
    if (type(value) is not str or len(value) > width
            or not re.fullmatch(r"-?[0-9]+(/[1-9][0-9]*)?", value)):
        raise ValueError("expected a bounded rational string")
    answer = Q(value)
    if str(answer) != value:
        raise ValueError("noncanonical input")
    return answer


def _parse(goal):
    if (type(goal) is not dict or set(goal) != {"kind", "n", "p", "a", "T", "F"}
            or goal["kind"] != "hidden-rank" or type(goal["n"]) is not int
            or type(goal["p"]) is not int or not 0 <= goal["p"] <= goal["n"] <= 10**9
            or goal["n"] == 0):
        raise ValueError("invalid hidden-rank goal")
    a, total, energy = (_read(goal[key], 512) for key in ("a", "T", "F"))
    if min(a, energy) < 0:
        raise ValueError("negative budget")
    return goal["n"], goal["p"], a, max(Q(0), total), energy


def propose(goal):
    n, p, a, total, energy = _parse(goal)
    if not p and total > a:
        return {"infeasible": "trace"}
    if not total:
        return {"rank": 0, "signal_trace": "0", "dual": []}

    def allocation(r):
        x = min(a, total * r / (r + p)) if r + p else Q(0)
        y = total - x
        value = x * x / r if r else Q(0)
        value += y * y / p if p else Q(0)
        return x, y, (value <= energy and (p != 0 or y == 0))

    infeasible_rank = n - p + 1
    low = infeasible_rank
    if energy > 0:
        # Without the cap on signal trace, the minimum energy is T²/(r+p).
        low = min(infeasible_rank, max(0, ceil(total * total / energy) - p))
        if p and low < infeasible_rank and total * low > a * (low + p):
            # The unconstrained signal trace increases with r, so the cap
            # stays active. The residual energy must cover a²/r.
            slack = energy - (total - a)**2 / p
            low = min(infeasible_rank, ceil(a * a / slack)) if slack > 0 else infeasible_rank
    dual = []
    if low:
        r = low - 1
        x, y, _ = allocation(r)
        if p:
            v = y / p
            u = x / r if r else v
        elif r:
            u = v = total / r
        else:
            u = v = energy / total + 1
        dual = [str(u), str(v)]
    if low > n - p:
        return {"infeasible": "energy", "dual": dual}
    return {"rank": low, "signal_trace": str(allocation(low)[0]), "dual": dual}


def verify(goal, cert):
    """Use opposing primal and separating witnesses. No minimization on replay."""
    n, p, a, total, energy = _parse(goal)
    if type(cert) is not dict:
        raise ValueError("bad aggregate certificate")
    if set(cert) == {"infeasible"} and cert["infeasible"] == "trace":
        if p or total <= a:
            raise ValueError("false trace obstruction")
        return {"status": "established", "feasible": False, "obstruction": "trace"}
    if set(cert) == {"infeasible", "dual"} and cert["infeasible"] == "energy":
        competitor = n - p
        result = {"status": "established", "feasible": False, "obstruction": "energy"}
    elif set(cert) == {"rank", "signal_trace", "dual"}:
        k = cert["rank"]
        if type(k) is not int or not 0 <= k <= n - p:
            raise ValueError("invalid rank")
        x = _read(cert["signal_trace"], 2048)
        y = total - x
        if (not 0 <= x <= a or y < 0 or bool(x) != bool(k) or (not p and y)):
            raise ValueError("the diagonal blocks miss the trace obligations")
        first, second = x / k if k else Q(0), y / p if p else Q(0)
        cost = k * first**2 + p * second**2
        if cost > energy:
            raise ValueError("witness exceeds the Frobenius budget")
        result = {"status": "established", "feasible": True, "minimum_rank": k,
                  "diagonal_blocks": [[k, str(first)], [p, str(second)], [n - k - p, "0"]],
                  "used_energy": str(cost)}
        competitor = k - 1
    else:
        raise ValueError("unknown aggregate certificate")
    dual = cert["dual"]
    if competitor < 0:
        if dual != []:
            raise ValueError("extraneous obstruction")
    else:
        if type(dual) is not list or len(dual) != 2:
            raise ValueError("a lower-bound witness is required")
        u, v = (_read(s, 2048) for s in dual)
        if not 0 <= u <= v:
            raise ValueError("wrong order for dual slopes")
        lower = 2 * (v * total - (v - u) * a) - competitor * u**2 - p * v**2
        if lower <= energy:
            raise ValueError("dual bound fails to exclude the competing rank")
        result["excluded_through_rank"] = competitor
        result["strict_energy_gap"] = str(lower - energy)
    return result


def samples():
    return [
        {"kind": "hidden-rank", "n": 4, "p": 1, "a": "3", "T": "12", "F": "84"},
        {"kind": "hidden-rank", "n": 4, "p": 1, "a": "3", "T": "12", "F": "83"},
        {"kind": "hidden-rank", "n": 1000000000, "p": 100, "a": "100",
         "T": "100", "F": "1/100"},
    ]
