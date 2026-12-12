"""Exact feasible minimum rank from four partial aggregate constraints."""
from fractions import Fraction as Q
from math import ceil, lcm
import re


MULTIPLICITY_RULE = "hidden-rank-multiplicity-v1"


def _read(value, width=48):
    if (type(value) is not str or len(value) > width
            or not re.fullmatch(r"-?[0-9]+(/[1-9][0-9]*)?", value)):
        raise ValueError("expected a bounded rational string")
    answer = Q(value)
    if str(answer) != value:
        raise ValueError("noncanonical input")
    return answer


def _parse(goal):
    if (type(goal) is not dict or set(goal) - {"positive_multiplicity"} != {"kind", "n", "p", "a", "T", "F"}
            or goal["kind"] != "hidden-rank" or type(goal["n"]) is not int
            or type(goal["p"]) is not int or not 0 <= goal["p"] <= goal["n"] <= 10**9
            or goal["n"] == 0):
        raise ValueError("invalid hidden-rank goal")
    if "positive_multiplicity" in goal:
        b = goal["positive_multiplicity"]
        if type(b) is not int or not 1 <= b <= goal["n"] or goal["n"] % b:
            raise ValueError("positive multiplicity must divide n")
    a, total, energy = (_read(goal[key], 512) for key in ("a", "T", "F"))
    if min(a, energy) < 0:
        raise ValueError("negative budget")
    return goal["n"], goal["p"], a, max(Q(0), total), energy


def _blocks(n, p, b, r):
    """(size, cost per unit trace) for each block of the positive spectrum."""
    m = min(n - p, r)
    h = m % b
    return ((p, Q(0)), (m - h, Q(1)), (h, Q(b, h) if h else Q(0)))


def _allocation(n, p, b, r, a, total):
    """Price the rank cap r. A partial terminal block costs a full b copies."""
    groups = _blocks(n, p, b, r)
    q, h = groups[1][0], groups[2][0]
    count = p + q + h
    if not total:
        v = u = Q(0)
    elif not count or (not p and total > a):
        return None
    elif (q + (b if h else 0)) * total <= count * a:
        v, u = total / count, Q(0)
    elif not a:
        v = u = total / p
    else:
        # Solve the two active linear constraints for t_i = v - u*c_i.
        s = q + (b if h else 0)
        w = q + (Q(b * b, h) if h else Q(0))
        determinant = count * w - s * s
        v = (w * total - s * a) / determinant
        u = (s * total - count * a) / determinant
        if h and h * v <= b * u:
            # The last rate would be nonpositive. Remove that group.
            v = (total - a) / p
            u = v - a / q
    rates = [max(Q(0), v - u * c) if d else Q(0) for d, c in groups]
    cost = sum(d * t * t for (d, _), t in zip(groups, rates))
    return cost, rates, [v, u]


def _propose_multiple(n, p, b, a, total, energy):
    # Feasibility is monotone. Even n=10**9 takes at most 30 bisections.
    lo, hi = 0, n // b + 1
    while lo < hi:
        mid = (lo + hi) // 2
        trial = _allocation(n, p, b, mid * b, a, total)
        if trial is None or trial[0] > energy:
            lo = mid + 1
        else:
            hi = mid
    rank = lo * b if lo <= n // b else None
    rates = [] if rank is None else list(map(str, _allocation(n, p, b, rank, a, total)[1]))
    lower = []
    if lo:
        previous = _allocation(n, p, b, (lo - 1) * b, a, total)
        lower = "trace" if previous is None else list(map(str, previous[2]))
    return {"rule": MULTIPLICITY_RULE, "positive_multiplicity": b,
            "rank": rank, "rates": rates, "lower": lower}


def _nonnegative_vector(raw, count):
    if type(raw) is not list or len(raw) != count:
        raise ValueError("bad multiplicity witness dimensions")
    values = [_read(s, 2304) for s in raw]
    if (any(x < 0 or x.numerator.bit_length() > 3750 for x in values)
            or lcm(*(x.denominator for x in values)).bit_length() > 3750):
        raise ValueError("negative or oversized multiplicity witness")
    return values


def _verify_multiple(n, p, b, a, total, energy, cert):
    """Check a diagonal pair and a dual inequality, without pricing or search."""
    if (set(cert) != {"rule", "positive_multiplicity", "rank", "rates", "lower"}
            or cert["rule"] != MULTIPLICITY_RULE or type(cert["positive_multiplicity"]) is not int
            or cert["positive_multiplicity"] != b):
        raise ValueError("bad multiplicity certificate")
    rank = cert["rank"]
    result = {"status": "established", "feasible": rank is not None, "positive_multiplicity": b}
    if rank is None:
        if cert["rates"] != []:
            raise ValueError("unexpected attainment")
        competitor = n
    else:
        if type(rank) is not int or not 0 <= rank <= n or rank % b:
            raise ValueError("invalid rank for multiplicity")
        free, full, tail = _nonnegative_vector(cert["rates"], 3)
        complete = min(rank, n - p)
        h = complete % b
        q = complete - h
        if (not p and free) or (not q and full) or (not h and tail):
            raise ValueError("unused rates must vanish")
        extra = b - h if h else 0
        # Each triple is (number of entries, A entry, A+B entry).
        blocks = [(q, full, full), (h, tail, tail), (extra, tail, free),
                  (p - extra, Q(0), free), (n - p - complete, Q(0), Q(0))]
        cost = sum(d * z**2 for d, _, z in blocks)
        if (any(d < 0 for d, _, _ in blocks)
                or sum(d for d, x, _ in blocks if x) != rank
                or sum(d for d, x, z in blocks if z > x) > p
                or sum(d * x for d, x, _ in blocks) > a
                or sum(d * z for d, _, z in blocks) != total or cost > energy):
            raise ValueError("diagonal pair misses the multiplicity constraints")
        result.update(minimum_rank=rank, used_energy=str(cost),
                      signal_and_sum_blocks=[[d, str(x), str(z)] for d, x, z in blocks if d])
        competitor = rank - b
    lower = cert["lower"]
    if competitor < 0:
        if lower != []:
            raise ValueError("extraneous rank exclusion")
        return result
    result["excluded_through_rank"] = competitor
    if lower == "trace":
        if p or not total or (competitor and total <= a):
            raise ValueError("false trace exclusion")
        reason = "trace"
    else:
        v, u = _nonnegative_vector(lower, 2)
        bound = 2 * (v * total - u * a)
        for size, price in _blocks(n, p, b, competitor):
            bound -= size * max(Q(0), v - u * price)**2
        if bound <= energy:
            raise ValueError("non-strict multiplicity exclusion")
        reason = "energy"
    result["obstruction" if rank is None else "excluded_by"] = reason
    return result


def propose(goal):
    n, p, a, total, energy = _parse(goal)
    if "positive_multiplicity" in goal:
        return _propose_multiple(n, p, goal["positive_multiplicity"], a, total, energy)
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
    if "positive_multiplicity" in goal:
        return _verify_multiple(n, p, goal["positive_multiplicity"], a, total, energy, cert)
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
