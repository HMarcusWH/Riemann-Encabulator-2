"""R3 finite W3 trace replay. No imports from the BS generator or native solver."""
from functools import lru_cache
from heapq import heappop, heappush
from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pivot_common import cli, fields, linear, require  # noqa: E402
from check_pivot_trace import add  # noqa: E402


def combine(mods, a, b, sign=1):
    return tuple((x + sign*y) % m if m else x+sign*y for m, x, y in zip(mods, a, b, strict=True))


def point(mods, a):
    require(isinstance(a, (list, tuple)) and len(a) == len(mods)
            and all(type(i) is int and (not m or 0 <= i < m) for m, i in zip(mods, a)),
            "invalid point")
    return tuple(a)


def read(mods, terms, target=False):
    require(isinstance(terms, list), "expected list")
    result = {}
    for pair in terms:
        require(isinstance(pair, list) and len(pair) == 2, "expected [label,value]")
        label, v = pair
        if target:
            X, Y = (tuple(point(mods, a) for a in p) for p in label)
            require(len(X) == len(Y) == 2 and X != Y and X[0] <= X[1] and Y[0] <= Y[1]
                    and combine(mods, *X) == combine(mods, *Y), "invalid edge")
            key = X, Y
        else:
            key = tuple(point(mods, a) for a in label)
            require(len(key) == 4, "expected four point tuple")
        require(key not in result, "duplicate term")
        result[key] = linear.rational(v)
        require(result[key], "zero term")
    return result


def boundary(chain):
    out = {}
    for (X, Y), weight in chain.items():
        for a in X:
            for b in Y:
                add(out, (b, a), weight)
            for b in X:
                add(out, (b, a), -weight)
    return out


@lru_cache(maxsize=16384)
def expand(mods, q, window):
    g, u, v, w = q

    def fourth(a, b, c):
        return combine(mods, combine(mods, a, b), c, -1)

    t, d, r, z = fourth(v, w, g), fourth(g, u, v), fourth(u, u, v), fourth(u, w, g)
    require(len({g, u, v}) == 3 and g != w and t not in (g, u), "inadmissible E tuple")
    if window:
        lo, hi = window
        require(all(lo <= a[0] <= hi for a in (*q, t, d, r, z)), "escaped window")
    out = {}
    # Directed edge expansion of Lemma C. Repeated points are allowed.
    for sign, pairs in ((1, ((u,z,t,r), (g,z,u,w), (g,u,v,d), (u,d,g,r), (u,t,v,z), (d,t,u,w))),
                        (-1, ((d,z,w,r), (g,z,d,t), (d,t,g,z), (u,u,v,r), (g,t,v,w)))):
        for a,b,c,e in pairs:
            X, Y = tuple(sorted((a,b))), tuple(sorted((c,e)))
            if X != Y:
                add(out, (X,Y), sign)
    require(not boundary(out), "E is not closed")
    return tuple(out.items())


def widths(edge):
    return tuple(X[1][0] - X[0][0] for X in edge)


@lru_cache(maxsize=16384)
def order(edge):
    X, Y = edge
    a, b = widths(edge)
    parity = X[0][1] ^ X[1][1]
    return (max(a,b), a, b, min(X[0][0],Y[0][0]), int((a,b,parity) == (0,2,0)),
            X[0][1], Y[0][1], parity)


def moments(mods, rem):
    wedges, totals, intervals = {}, {}, set()
    for (X,Y), v in rem.items():
        if max(widths((X,Y))) == 0:
            continue
        i = X[0][0]
        intervals.add(i)
        a, b = X[0][1:], X[1][1:]
        h = combine(mods[1:], Y[0][1:], a, -1)
        if any(h):
            add(totals, (i,h), v)
        for j,k,l in combinations(range(mods.count(0)-1), 3):
            det = (a[j]*(b[k]*h[l]-b[l]*h[k]) + a[k]*(b[l]*h[j]-b[j]*h[l])
                   + a[l]*(b[j]*h[k]-b[k]*h[j]))
            add(wedges, (i,j,k,l), det*v)
    return wedges, {i for i,h in totals}, intervals


def measure(mods, rem):
    if any(a > 1 or b > 2 for a,b in map(widths, rem)):
        return "high", (5,0,0)
    if any(b == 2 for a,b in map(widths, rem)):
        return "two", (4,0,0)
    w, t, active = moments(mods, rem)
    if w:
        return "wedge", (3,0,0)
    if active:
        flag = int(min(active) in t)
        return ("total" if flag else "unit"), (2,len(active),flag)
    return "slices", (1,0,0)


def replay(mods, target, groups, window):
    require(isinstance(groups, list) and len(groups) <= 100_000, "bad step list")
    require(not boundary(target), "input is not closed")
    flat, rem = {}, target.copy()

    heap = []

    def queue(e):
        heappush(heap, (tuple(-x for x in order(e)),e))

    def lead():
        while heap and heap[0][1] not in rem:
            heappop(heap)
        return order(heap[0][1])

    if mods == (0,2):
        for e in rem:
            queue(e)

    def apply(witness):
        for q, c in witness.items():
            add(flat, q, c)
            for e, v in expand(mods, q, window):
                if mods == (0,2) and e not in rem:
                    queue(e)
                add(rem, e, -v*c)

    for k, step in enumerate(groups):
        phase = step.get("phase")
        where = f"step {k}: {phase}"
        require(rem, f"{where}: extra step")
        if mods == (0,2):
            fields(step, "phase key terms")
            before = lead()
            require(phase == "pivot" and isinstance(step["key"], list)
                    and all(type(x) is int for x in step["key"]) and list(before) == step["key"],
                    f"{where}: expected binary key {before}")
            apply(read(mods, step["terms"]))
            require(not rem or lead() < before, f"{where}: no pivot descent")
        elif 0 not in mods or mods == (0,):
            fields(step, "phase terms")
            require(phase == "base", f"{where}: missing base")
            apply(read(mods, step["terms"]))
            require(not rem, f"{where}: incomplete base")
        elif phase == "slices":
            fields(step, "phase children")
            slices = {}
            for (X,Y), c in rem.items():
                require(max(widths((X,Y))) == 0, f"{where}: interval remains")
                stripped = tuple(tuple(a[1:] for a in p) for p in (X,Y))
                slices.setdefault(X[0][0], {})[stripped] = c
            for child in step["children"]:
                fields(child, "slice steps")
                i = child["slice"]
                require(type(i) is int and i in slices, f"{where}: unknown or repeated slice")
                part = slices.pop(i)
                if mods[1:] == (3,):
                    rescue = read(mods, child["steps"])
                    require(len(rescue) == 5, "expected C3 rescue")
                    lifted = {}
                    for q, c in rescue.items():
                        for e, v in expand(mods, q, window):
                            add(lifted, e, c*v)
                    require(lifted == {tuple(tuple((i, *a) for a in p) for p in e): c
                                       for e,c in part.items()}, "bad auxiliary cancellation")
                    apply(rescue)
                else:
                    answer = replay(mods[1:], part, child["steps"], ())
                    apply({tuple((i,*a) for a in q): c for q,c in answer.items()})
            require(not slices and not rem, f"{where}: missing child or residual")
        else:
            fields(step, "phase terms")
            expected, before = measure(mods, rem)
            require(phase == expected and phase != "slices", f"{where}: expected {expected}")
            active = set() if phase not in ("total","unit") else moments(mods, rem)[2]
            apply(read(mods, step["terms"]))
            require(measure(mods, rem)[1] < before, f"{where}: no phase descent")
            if active:
                w, t, after = moments(mods, rem)
                require(not w and min(active) not in t and
                        after == (active if phase == "total" else active-{min(active)}),
                        f"{where}: wrong interval or wedge")
    require(not rem, f"incomplete, {len(rem)} surviving rows")
    # Second pass over accumulated original coefficients, even for cancelled groups.
    rem = target.copy()
    for q, c in flat.items():
        for e, v in expand(mods, q, window):
            add(rem, e, -v*c)
    require(not rem, "flattened equality failed")
    return flat


def check_w3_trace(goal, evidence):
    fields(goal, "mods target window")
    require(isinstance(evidence.get("steps"), list) and all(isinstance(s, dict) for s in evidence["steps"]),
            "expected group records")
    fields(evidence, "steps")
    mods = tuple(goal["mods"])
    require(1 <= len(mods) <= 12 and all(type(m) is int and (m == 0 or m >= 2) for m in mods)
            and mods[:mods.count(0)] == (0,)*mods.count(0), "invalid group")
    window = tuple(goal["window"])
    target = read(mods, goal["target"], target=True)
    if window:
        lo, hi = window
        require(mods[0] == 0 and type(lo) is type(hi) is int and lo <= hi
                and all(lo <= a[0] <= hi for e in target for p in e for a in p), "invalid window")
    flat = replay(mods, target, evidence["steps"], window)
    if mods == (0,2) and all(v.denominator == 1 for v in target.values()):
        require(all(v.denominator <= 2 for v in flat.values()), "binary denominator")
    return dict(checked=True, residual_dimension=0, support=len(flat))




def unit_windows(case):
    """The allowed unit moves first, then the explicit zero-span child lifts.

    This control binds both finite dictionaries to a replayed rank-one trace.
    The target is the complete remainder immediately before the unit solve.
    """
    from pivot_common import doc
    check_w3_trace(**case)
    goal = case["goal"]
    mods = tuple(goal["mods"])
    require(len(mods) == 2 and mods[0] == 0 and mods[1] > 3, "rank-one finite transverse fixture")
    total, unit, slices = case["evidence"]["steps"]
    require([s["phase"] for s in (total,unit,slices)] == ["total","unit","slices"],
            "expected one interval with a child lift")
    residual = read(mods, goal["target"], target=True)
    for q,c in read(mods,total["terms"]).items():
        for e,v in expand(mods,q,()):
            add(residual,e,-c*v)
    primary = read(mods, unit["terms"])
    extra = {}
    for child in slices["children"]:
        i = child["slice"]
        step, = child["steps"]
        for q,c in read(mods[1:], step["terms"]).items():
            add(extra, tuple((i,*a) for a in q), c)
    stages = []
    for columns in (primary, {**primary, **extra}):
        images = [expand(mods,q,()) for q in columns]
        labels = sorted(set(residual).union(e for img in images for e,v in img))
        index = {x:i for i,x in enumerate(labels)}
        stages.append(dict(rows=list(map(str, labels)), relations=list(map(str, columns)),
                           targets=["complete unit residual"],
                           S=doc(len(labels), len(columns), ((index[e],j,v) for j,img in enumerate(images)
                                                              for e,v in img)),
                           T=doc(len(labels), 1, ((index[e],0,v) for e,v in residual.items()))))
    row_map = {r:i for i,r in enumerate(stages[1]["rows"])}
    transition = dict(rows=[row_map[r] for r in stages[0]["rows"]], targets=[0],
                      relations=list(range(len(primary))), added_relations=list(map(str, extra)))
    return dict(stop_on_success=False, stages=stages, transitions=[transition])


RULE = {
    "format": "encabulator/w3-rule-v1",
    "id": "unit-interval",
    "source": "e639d12716cb8626b615a9c94b430b1246593dbd",
    "assumptions": ["closed", "one-free-axis", "cyclic-transverse-order-at-least-four"],
    "substitutions": ["translate-free-coordinate", "replace-transverse-order"],
    "decrease": ["wedge", "active-intervals", "total-in-first-interval", "free-rank"],
    "expansion": "E-eleven-directed-terms",
    "base": "closed-slices",
    "checker": "w3_trace-v1",
    "counterexamples": ["cropped-positive-span-only"],
    "open": ["universal-coverage", "termination-for-all-inputs"],
}


def check_unit_rule(rule, case, limit):
    """Finite R10 instance only. Refusal and an unavailable search remain distinct."""
    require(rule == RULE, "wrong unit rule")
    require(type(limit) is int and limit >= 0, "work limit")
    if len(linear.canonical(case)) > limit:
        return {"checked": False, "status": "inconclusive"}
    goal = unit_windows(case)
    # Both families come from columns(B,i,h,k,a,b) in the trusted generator.
    # Recover h,k from the transverse labels and test their premises independently.
    mods = case["goal"]["mods"]
    m = mods[1]
    for q in read(mods,case["evidence"]["steps"][1]["terms"]):
        (i,a),(j,b),(l,c),(r,d) = q
        if (j,l,r) == (i,i,i+1):
            h, k = (c-a)%m, (b-c)%m
        else:
            require((j,l,r) == (i+1,i+1,i), "not a permitted interval generator")
            h, k = (d-a-b+c)%m, (b-c)%m
        require(h and k and (h+k)%m, "degenerate displacement")
    return {"checked": True, "status": "finite-instance", "open": list(rule["open"]),
            "stage_hashes": [linear.sha256(stage) for stage in goal["stages"]]}


if __name__ == "__main__":
    cli(check_w3_trace)
