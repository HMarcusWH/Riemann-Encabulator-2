"""Check finite graph periods and character projections (issue #52, B4).

    python3 -IB verification/check_graph_periods.py GOAL.json [CLAIMS.json]
    python3 -IB verification/check_graph_periods.py --labels [N]

Exact rational linear algebra on an ordinary graph:

- **Graph and walks.** Oriented edges have IDs and are kept distinct when parallel. A walk is
  a signed list of edge IDs and must close, edge by edge. The incidence D has -1 at the tail
  and +1 at the head; a self-loop has zero incidence. A claimed cycle basis Z must satisfy
  D Z = 0, be independent and have |E| - rank D elements.
- **Actions.** Each action maps vertices, and maps edges with a sign. A sign of -1 means the
  edge is reversed, so its tail goes to the image's head. Relator words must act as the
  identity on vertices, edges and the period target. The cycle action is recomputed in the
  basis Z.
- **Sectors.** "all", "odd" = (I - iota)/2, and "faithful" =
  (I - iota)/2 (I - (I + sigma + sigma^2)/3), on cycles and on the target. Each projector
  must be idempotent.
- **Periods.** The period matrix acts on cycle coordinates and must be equivariant. A
  further quotient of the cycle space gets its own ID; it must be invariant and killed by
  the periods modulo the target relations. Declared zeros are verified closed walks or
  chains, whose periods must lie in the span of the target relations, or stabilizer
  matrices, which are recorded as no loop. On the selected sector the checker reports the
  sector, the kernel modulo the relations, the image, and the span of the projected zero
  loops. It reports kernel coverage only when that span equals the kernel, by containment
  and dimension.
- **Polynomial periods.** The rule needs the six vectors and the extended automorphism over
  one polynomial subring, and lists the unipotent, polynomial, hyperplane-extension and
  group-to-graph comparisons as dependencies. Pfaffian, Gram or seven-column data alone is
  refused.
- **Transgression (AF5).** The intermediate quotient is the period target modulo its
  relation columns A. The goal gives a transgression T on a source with its own actions,
  and a primitive map R with its relations and actions. Descent, T x in im A implies
  R x = 0, is tested first; with a counterexample no induced map is reported. The checker
  then reports, separately:
  - the source sector and the domain, the image of T modulo A;
  - the tested intersection {x : P a - T x = A y} and the rank of its primitive values;
  - coverage of im T by the tested periods plus im A, by a rank comparison;
  - whether the induced map is zero, whether it is surjective onto the sector of the
    primitive target, and the target zero, which holds only for a verified surjective zero
    map.

  A missing T or R is reported as missing, never as a zero matrix.

`--labels` runs the separate finite label test of PARITY §7. It outputs
`finite_label_separation` for that test alone: labels do not prove that a walk closes or that
a period vanishes.
"""
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys

GOAL = "encabulator/graph-periods-goal-v1"
CLAIMS = "encabulator/graph-periods-claims-v1"
LIMITS = {"vertices": 4096, "edges": 8192, "walk": 8192, "cycles": 512, "target": 512}
POLYNOMIAL_DEPENDENCIES = ["unipotent", "polynomial", "hyperplane-extension", "group-to-graph"]
_RATIONAL = re.compile(r"^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$")


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def q(value):
    require(isinstance(value, (str, int)) and not isinstance(value, bool), "entries are integers or rational strings")
    if isinstance(value, str):
        require(_RATIONAL.match(value) is not None, f"bad rational {value!r}")
    return Fraction(value)


def text(x):
    x = Fraction(x)
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


# --- exact linear algebra on lists of Fractions ---------------------------------------------

def matrix(rows, nrows, ncols, what):
    require(isinstance(rows, list) and len(rows) == nrows, f"{what} has {nrows} rows")
    out = []
    for r in rows:
        require(isinstance(r, list) and len(r) == ncols, f"{what} has {ncols} columns")
        out.append([q(x) for x in r])
    return out


def identity(n):
    return [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]


def mul(a, b):
    if not a:
        return []
    m = len(b[0]) if b else 0
    return [[sum((a[i][k] * b[k][j] for k in range(len(b)) if a[i][k]), Fraction(0)) for j in range(m)]
            for i in range(len(a))]


def apply(a, v):
    return [sum((x * y for x, y in zip(row, v) if x), Fraction(0)) for row in a]


def columns(a):
    return [list(c) for c in zip(*a)] if a else []


def add(a, b, s=1):
    return [[x + s * y for x, y in zip(r, t)] for r, t in zip(a, b)]


def scale(a, s):
    return [[x * s for x in r] for r in a]


def echelon(vectors):
    """Reduced basis rows and pivot positions of the span of the vectors."""
    basis, pivots = [], []
    for v in vectors:
        v = list(v)
        for b, p in zip(basis, pivots):
            if v[p]:
                f = v[p]
                v = [x - f * y for x, y in zip(v, b)]
        p = next((i for i, x in enumerate(v) if x), None)
        if p is None:
            continue
        v = [x / v[p] for x in v]
        for k, (b, bp) in enumerate(zip(basis, pivots)):
            if b[p]:
                f = b[p]
                basis[k] = [x - f * y for x, y in zip(b, v)]
        basis.append(v)
        pivots.append(p)
    return basis, pivots


def rank(vectors):
    return len(echelon(vectors)[0])


def in_span(vectors, v):
    return rank(list(vectors) + [v]) == rank(vectors)


def nullspace(cols, n):
    """Basis of {c : sum c_j cols[j] = 0}, cols are vectors of one length, n of them."""
    if n == 0:
        return []
    m = len(cols[0]) if cols else 0
    rows = [[cols[j][i] for j in range(n)] for i in range(m)]
    basis, pivots = echelon(rows)
    free = [j for j in range(n) if j not in pivots]
    out = []
    for f in free:
        z = [Fraction(0)] * n
        z[f] = Fraction(1)
        for b, p in zip(basis, pivots):
            z[p] = -b[f]
        out.append(z)
    return out


def solve(cols, v):
    """Coefficients c with sum c_j cols[j] = v, or None."""
    n = len(cols)
    aug = cols + [[-x for x in v]]
    for z in nullspace(aug, n + 1):
        if z[n]:
            return [x / z[n] for x in z[:n]]
    return None if any(v) else [Fraction(0)] * n


# --- the graph ------------------------------------------------------------------------------

class Graph:
    def __init__(self, goal):
        vertices, edges = goal["vertices"], goal["edges"]
        require(isinstance(vertices, list) and 1 <= len(vertices) <= LIMITS["vertices"], "vertices are a list")
        require(len(set(vertices)) == len(vertices) and all(isinstance(v, str) for v in vertices), "vertex ids repeat")
        require(isinstance(edges, list) and len(edges) <= LIMITS["edges"], "edges are a list")
        self.vertices = vertices
        self.vindex = {v: i for i, v in enumerate(vertices)}
        self.edges, self.eindex = [], {}
        for e in edges:
            require(isinstance(e, dict) and set(e) == {"id", "tail", "head"}, "an edge is {id, tail, head}")
            require(isinstance(e["id"], str) and e["id"] not in self.eindex, "edge ids are unique strings")
            require(e["tail"] in self.vindex and e["head"] in self.vindex, f"edge {e['id']} has an unknown endpoint")
            self.eindex[e["id"]] = len(self.edges)
            self.edges.append((e["id"], e["tail"], e["head"]))
        n, m = len(vertices), len(self.edges)
        self.D = [[Fraction(0)] * m for _ in range(n)]
        for j, (_, t, h) in enumerate(self.edges):
            if t != h:
                self.D[self.vindex[t]][j] -= 1
                self.D[self.vindex[h]][j] += 1

    def walk(self, wid, steps):
        require(isinstance(steps, list) and 1 <= len(steps) <= LIMITS["walk"], f"walk {wid} is a nonempty list")
        vec = [Fraction(0)] * len(self.edges)
        start = end = None
        for k, step in enumerate(steps):
            require(isinstance(step, list) and len(step) == 2 and step[0] in self.eindex and step[1] in (1, -1),
                    f"walk {wid}: a step is [edge id, 1 or -1]")
            _, t, h = self.edges[self.eindex[step[0]]]
            a, b = (t, h) if step[1] == 1 else (h, t)
            require(end is None or a == end, f"walk {wid}: step {k} starts at {a}, not at {end}")
            start = a if start is None else start
            end = b
            vec[self.eindex[step[0]]] += step[1]
        require(start == end, f"walk {wid} does not close: it starts at {start} and ends at {end}")
        require(not any(apply(self.D, vec)), f"walk {wid}: D z is not zero")
        return vec


def read_action(graph, name, doc, k):
    require(isinstance(doc, dict) and set(doc) == {"vertices", "edges", "target"}, f"action {name} needs vertices, "
            "edges and target")
    vmap = doc["vertices"]
    require(isinstance(vmap, dict) and set(vmap) == set(graph.vertices)
            and sorted(vmap.values()) == sorted(graph.vertices), f"action {name} is not a bijection on vertices")
    emap = doc["edges"]
    require(isinstance(emap, dict) and set(emap) == set(graph.eindex), f"action {name} must map every edge")
    images = []
    for e, (img, sign) in ((e, tuple(v)) for e, v in emap.items()):
        require(img in graph.eindex and sign in (1, -1), f"action {name}: edge {e} maps to [edge, sign]")
        _, t, h = graph.edges[graph.eindex[e]]
        _, t2, h2 = graph.edges[graph.eindex[img]]
        want = (vmap[t], vmap[h]) if sign == 1 else (vmap[h], vmap[t])
        require((t2, h2) == want, f"action {name}: edge {e} is not transported with its orientation")
        images.append(img)
    require(len(set(images)) == len(images), f"action {name} is not a bijection on edges")
    m = len(graph.edges)
    E = [[Fraction(0)] * m for _ in range(m)]
    for e, (img, sign) in ((e, tuple(v)) for e, v in emap.items()):
        E[graph.eindex[img]][graph.eindex[e]] = Fraction(sign)
    return {"vmap": vmap, "E": E, "T": matrix(doc["target"], k, k, f"action {name} target")}


def compose(graph, a, b):
    """The action a after b."""
    return {"vmap": {v: a["vmap"][b["vmap"][v]] for v in graph.vertices}, "E": mul(a["E"], b["E"]),
            "T": mul(a["T"], b["T"])}


def inverse(graph, a):
    inv = {w: v for v, w in a["vmap"].items()}
    return {"vmap": inv, "E": [list(r) for r in zip(*a["E"])], "T": invert(a["T"])}


def invert(a):
    n = len(a)
    cols = columns(a)
    out = []
    for i in range(n):
        e = [Fraction(int(i == j)) for j in range(n)]
        c = solve(cols, e)
        require(c is not None, "a target action is not invertible")
        out.append(c)
    return [list(r) for r in zip(*out)]


def word(graph, actions, w):
    out = {"vmap": {v: v for v in graph.vertices}, "E": identity(len(graph.edges)), "T": identity(len(actions[
        next(iter(actions))]["T"]))}
    require(isinstance(w, list) and w, "a relator is a nonempty word")
    for item in w:
        require(isinstance(item, list) and len(item) == 2 and item[0] in actions and type(item[1]) is int
                and item[1] != 0 and abs(item[1]) <= 12, "a word letter is [action, nonzero exponent]")
        g = actions[item[0]] if item[1] > 0 else inverse(graph, actions[item[0]])
        for _ in range(abs(item[1])):
            out = compose(graph, out, g)
    return out


def projector(sector, iota, sigma, n):
    if sector == "all":
        return identity(n)
    odd = scale(add(identity(n), iota, -1), Fraction(1, 2))
    if sector == "odd":
        return odd
    avg = scale(add(add(identity(n), sigma), mul(sigma, sigma)), Fraction(1, 3))
    return mul(odd, add(identity(n), avg, -1))


def span_basis(vectors):
    return echelon(vectors)[0]


FRAME_KEYS = {"subring", "six_vectors", "extended_automorphism"}
INSUFFICIENT = {"pfaffian", "gram", "seven_columns"}


def read_zero(entry, vec, Z, premises):
    """One declared zero: a verified graph loop or chain, or a stabilizer matrix that is no loop."""
    require(isinstance(entry, dict) and "reason" in entry, "a zero entry has a reason")
    if "stabilizer_matrix" in entry:
        require(set(entry) == {"stabilizer_matrix", "reason"} and entry["reason"] == "stabilizer",
                "a stabilizer matrix is {stabilizer_matrix, reason: stabilizer}")
        return {"kind": "stabilizer_matrix", "graph_loop": None}, None, set()
    require(set(entry) <= {"walk", "chain", "reason", "frame"} and ("walk" in entry) != ("chain" in entry),
            "a zero loop names one walk or one chain of walks")
    chain = [[entry["walk"], 1]] if "walk" in entry else entry["chain"]
    require(isinstance(chain, list) and chain and all(isinstance(c, list) and len(c) == 2 and c[0] in vec
                                                      and type(c[1]) is int and c[1] for c in chain),
            "a chain lists [walk id, nonzero integer]")
    z = [Fraction(0)] * len(next(iter(vec.values())))
    for wid, c in chain:
        z = [x + c * y for x, y in zip(z, vec[wid])]
    require(any(z), "a zero loop chain cancels to nothing")
    coords = solve(Z, z)
    require(coords is not None, "a zero loop is outside the span of the cycle basis")
    deps = set()
    if entry["reason"] == "polynomial-period":
        frame = entry.get("frame")
        require(isinstance(frame, dict), "the polynomial-period rule needs a frame")
        require(not (set(frame) & INSUFFICIENT and not FRAME_KEYS <= set(frame)),
                "descent of the Pfaffian, Gram data or seven columns alone is insufficient: supply the six vectors "
                "and the extended automorphism")
        require(FRAME_KEYS <= set(frame) and isinstance(frame["subring"], str)
                and isinstance(frame["six_vectors"], list) and len(frame["six_vectors"]) == 6
                and isinstance(frame["extended_automorphism"], list) and frame["extended_automorphism"],
                "the polynomial-period rule needs six vectors and the extended automorphism over one subring")
        missing = [d for d in POLYNOMIAL_DEPENDENCIES if d not in premises]
        require(not missing, f"the polynomial-period rule needs the premises {missing}")
        deps = set(POLYNOMIAL_DEPENDENCIES)
    else:
        require(entry["reason"] == "computed" and "frame" not in entry, "a zero loop is computed or polynomial-period")
    return {"kind": None, "graph_loop": "verified_closed_walk" if "walk" in entry else "verified_cycle_chain",
            "id": entry.get("walk") or "+".join(f"{c}*{w}" for w, c in chain)}, coords, deps


def evaluate(goal):
    keys = {"format", "level_id", "vertices", "edges", "walks", "cycle_basis", "cycle_quotient", "actions", "relators",
            "sector", "period_map", "known_zero_loops", "target_relations", "transgression", "primitive_map",
            "premises"}
    require(isinstance(goal, dict) and set(goal) == keys, f"the goal needs exactly {sorted(keys)}")
    require(goal["format"] == GOAL, "unknown goal format")
    require(isinstance(goal["level_id"], str) and goal["level_id"], "a level id names the graph")
    graph = Graph(goal)
    walks = goal["walks"]
    require(isinstance(walks, dict) and walks, "walks are an object of signed edge lists")
    vec = {wid: graph.walk(wid, steps) for wid, steps in walks.items()}
    basis = goal["cycle_basis"]
    require(isinstance(basis, list) and all(w in vec for w in basis) and len(basis) <= LIMITS["cycles"],
            "the cycle basis lists walk ids")
    Z = [vec[w] for w in basis]
    rank_d = rank(graph.D)
    require(rank(Z) == len(Z), "the cycle basis is dependent")
    require(len(Z) == len(graph.edges) - rank_d, f"the cycle basis has {len(Z)} loops, not |E| - rank D = "
            f"{len(graph.edges) - rank_d}: kernel incomplete")
    n = len(Z)
    pm = goal["period_map"]
    require(isinstance(pm, dict) and set(pm) == {"target_dimension", "matrix"}, "the period map needs its matrix")
    k = pm["target_dimension"]
    require(type(k) is int and 0 < k <= LIMITS["target"], "the target dimension is positive")
    P = matrix(pm["matrix"], k, n, "the period matrix")
    acts = goal["actions"]
    require(isinstance(acts, dict) and set(acts) <= {"iota", "sigma"}, "actions are iota and sigma")
    actions = {name: read_action(graph, name, doc, k) for name, doc in acts.items()}
    cycle = {}
    for name, a in actions.items():
        cols = []
        for z in Z:
            c = solve(Z, apply(a["E"], z))
            require(c is not None, f"action {name} does not preserve the cycle space")
            cols.append(c)
        cycle[name] = [list(r) for r in zip(*cols)]
        require(mul(P, cycle[name]) == mul(a["T"], P), f"the period map is not {name}-equivariant")
    relators = goal["relators"]
    require(isinstance(relators, list), "relators are a list of words")
    for w in relators:
        g = word(graph, actions, w)
        require(g["vmap"] == {v: v for v in graph.vertices} and g["E"] == identity(len(graph.edges))
                and g["T"] == identity(k), f"the relator {w} does not act trivially")
    relations = goal["target_relations"]
    require(isinstance(relations, list), "target relations are a list of vectors")
    rel = [[q(x) for x in r] for r in relations]
    require(all(len(r) == k for r in rel), "a target relation has the target dimension")
    for name, a in actions.items():
        require(all(in_span(rel, apply(a["T"], r)) for r in rel), f"target relations are not {name}-invariant")
    quotient = goal["cycle_quotient"]
    W, quotient_id = [], None
    if quotient is not None:
        require(isinstance(quotient, dict) and set(quotient) == {"id", "relations"} and isinstance(quotient["id"], str)
                and quotient["id"], "a further quotient is {id, relations}")
        quotient_id = quotient["id"]
        W = [[q(x) for x in r] for r in quotient["relations"]]
        require(all(len(r) == n for r in W), "quotient relations are cycle coordinate vectors")
        for name, c in cycle.items():
            require(all(in_span(W, apply(c, r)) for r in W), f"action {name} does not preserve the quotient relations")
        require(all(in_span(rel, apply(P, r)) for r in W), "the period map does not descend to the quotient")
    sector = goal["sector"]
    require(sector in ("all", "odd", "faithful"), "the sector is all, odd or faithful")
    require(sector == "all" or "iota" in actions, "odd sectors need iota")
    require(sector != "faithful" or "sigma" in actions, "the faithful sector needs sigma")
    e_cyc = projector(sector, cycle.get("iota"), cycle.get("sigma"), n)
    e_tgt = projector(sector, actions["iota"]["T"] if "iota" in actions else None,
                      actions["sigma"]["T"] if "sigma" in actions else None, k)
    for name, e in (("cycles", e_cyc), ("target", e_tgt)):
        require(mul(e, e) == e, f"the {sector} projector on {name} is not idempotent")
    sector_basis = span_basis(columns(e_cyc))
    sector_dim = rank(W + sector_basis) - rank(W)
    images = [apply(P, b) for b in sector_basis]
    image_dim = rank(rel + images) - rank(rel)
    kernel_dim = sector_dim - image_dim
    premises = goal["premises"]
    require(isinstance(premises, list) and all(isinstance(p, str) for p in premises), "premises are strings")
    zero = goal["known_zero_loops"]
    require(isinstance(zero, list), "zero loops are a list")
    kinds, projected, dependencies = [], [], set()
    for entry in zero:
        record, coords, deps = read_zero(entry, vec, Z, premises)
        dependencies |= deps
        if coords is None:
            kinds.append(record)
            continue
        value = apply(P, coords)
        require(in_span(rel, value), f"zero loop {record['id']} has a period outside the target relations")
        record["kind"] = "zero_period" if not any(value) else "killed_by_supplied_relation"
        kinds.append(record)
        projected.append(apply(e_cyc, coords))
    zero_dim = rank(W + projected) - rank(W)
    covered = zero_dim == kernel_dim
    out = {"level_id": goal["level_id"], "sector": sector, "cycle_quotient": quotient_id,
           "vertices": len(graph.vertices), "edges": len(graph.edges), "rank_D": rank_d, "cycles": n,
           "cycle_sector_dimension": sector_dim, "target_sector_dimension": rank(columns(e_tgt)),
           "image_dimension": image_dim, "kernel_dimension": kernel_dim, "zero_loop_span": zero_dim,
           "kernel": "equals the span of the supplied zero loops" if covered else
           "the supplied zero loops span a proper subspace of the kernel",
           "zero_loops": kinds, "dependencies": sorted(dependencies | set(premises))}
    out["transgression"] = transgression(goal, P, sector_basis, rel, actions, sector)
    return out


def transgression(goal, P, sector_basis, rel, actions, sector):
    """AF5 on a common intermediate quotient: descent first, then the induced map, each reported apart."""
    tr, prim = goal["transgression"], goal["primitive_map"]
    if tr is None or prim is None:
        return {"status": "not supplied", "missing": [n for n, v in (("transgression", tr), ("primitive_map", prim))
                                                     if v is None]}
    k = len(P)
    require(isinstance(tr, dict) and set(tr) == {"source_dimension", "matrix", "source_actions"},
            "the transgression needs source_dimension, matrix and source_actions")
    nx = tr["source_dimension"]
    require(type(nx) is int and 0 < nx <= LIMITS["target"], "the source dimension is positive")
    T = matrix(tr["matrix"], k, nx, "the transgression")
    A = rel
    require(isinstance(tr["source_actions"], dict), "source actions are an object")
    src = {}
    for name, m in tr["source_actions"].items():
        require(name in actions, f"source action {name} has no intermediate counterpart")
        src[name] = matrix(m, nx, nx, f"source action {name}")
        require(mul(T, src[name]) == mul(actions[name]["T"], T), f"the transgression is not {name}-equivariant")
    require(sector == "all" or "iota" in src, "the source needs iota for this sector")
    require(sector != "faithful" or "sigma" in src, "the source needs sigma for the faithful sector")
    e_src = projector(sector, src.get("iota"), src.get("sigma"), nx)
    require(mul(e_src, e_src) == e_src, "the source projector is not idempotent")
    xs = span_basis(columns(e_src))
    require(isinstance(prim, dict) and set(prim) == {"target_dimension", "matrix", "relations", "actions"},
            "the primitive map needs target_dimension, matrix, relations and actions")
    kp = prim["target_dimension"]
    require(type(kp) is int and 0 < kp <= LIMITS["target"], "the primitive target dimension is positive")
    R = matrix(prim["matrix"], kp, nx, "the primitive map")
    prel = [[q(x) for x in c] for c in prim["relations"]]
    require(all(len(c) == kp for c in prel), "primitive relations have the primitive dimension")
    require(isinstance(prim["actions"], dict) and set(prim["actions"]) == set(src),
            "the primitive target carries the same actions as the source")
    prim_actions = {}
    for name, m in prim["actions"].items():
        a = prim_actions[name] = matrix(m, kp, kp, f"primitive action {name}")
        require(mul(R, src[name]) == mul(a, R), f"the primitive map is not {name}-equivariant")
        require(all(in_span(prel, apply(a, c)) for c in prel), f"primitive relations are not {name}-invariant")
    e_prim = projector(sector, prim_actions.get("iota"), prim_actions.get("sigma"), kp)
    require(mul(e_prim, e_prim) == e_prim, "the primitive projector is not idempotent")
    prim_sector = columns(e_prim)
    periods = [apply(P, b) for b in sector_basis]
    tx = [apply(T, x) for x in xs]
    # Descent: T x in im A must force R x into the primitive relations.
    failures = []
    for s in nullspace(tx + [[-v for v in c] for c in A], len(tx) + len(A)):
        x = sum_combination(xs, s[:len(tx)])
        if any(x) and not in_span(prel, apply(R, x)):
            failures.append([text(v) for v in x])
    out = {"status": "checked", "source_sector_dimension": len(xs),
           "primitive_sector_dimension": rank(prel + prim_sector) - rank(prel),
           "domain_dimension": rank(A + tx) - rank(A),
           "coverage": "im T lies in the tested periods plus im A" if rank(periods + A + tx) == rank(periods + A)
           else "im T leaves the tested periods plus im A",
           "periods_in_transgression_image": rank(tx + A + periods) == rank(tx + A),
           "descent": not failures, "descent_counterexample": failures[0] if failures else None}
    if failures:
        out.update({"tested_intersection_dimension": None, "primitive_value_rank": None, "induced_map_zero": None,
                    "surjective": None, "target_zero": None})
        return out
    # Tested intersection: P a - T x = A y on the sector; project a solution basis to x.
    sols = nullspace(periods + [[-v for v in t] for t in tx] + [[-v for v in c] for c in A],
                     len(periods) + len(tx) + len(A))
    tested = span_basis([sum_combination(xs, s[len(periods):len(periods) + len(tx)]) for s in sols])
    values = [apply(R, x) for x in xs]
    induced_zero = all(in_span(prel, v) for v in values)
    surjective = rank(prel + values) == rank(prel + prim_sector)
    out.update({"tested_intersection_dimension": rank(A + [apply(T, x) for x in tested]) - rank(A),
                "primitive_value_rank": rank(prel + [apply(R, x) for x in tested]) - rank(prel),
                "induced_map_zero": induced_zero, "surjective": surjective,
                "target_zero": induced_zero and surjective})
    return out


def sum_combination(vectors, coeffs):
    n = len(vectors[0]) if vectors else 0
    out = [Fraction(0)] * n
    for c, v in zip(coeffs, vectors):
        if c:
            out = [x + c * y for x, y in zip(out, v)]
    return out


def compare_levels(a, b, identification=None):
    """A difference between two graphs needs the same level or a verified identification."""
    if a["level_id"] == b["level_id"]:
        return {"levels": "same"}
    require(isinstance(identification, dict) and identification.get("from") == a["level_id"]
            and identification.get("to") == b["level_id"] and isinstance(identification.get("evidence"), str),
            "the two levels differ and no identification is supplied")
    return {"levels": "identified", "evidence": identification["evidence"]}


# --- PARITY §7 labels -------------------------------------------------------------------------

def m2(a, b):
    return ((a[0][0] * b[0][0] + a[0][1] * b[1][0], a[0][0] * b[0][1] + a[0][1] * b[1][1]),
            (a[1][0] * b[0][0] + a[1][1] * b[1][0], a[1][0] * b[0][1] + a[1][1] * b[1][1]))


def inv2(a):
    """Inverse of a determinant-one integer matrix."""
    require(a[0][0] * a[1][1] - a[0][1] * a[1][0] == 1, "labels have determinant one")
    return ((a[1][1], -a[0][1]), (-a[1][0], a[0][0]))


def power(a, k):
    out = ((1, 0), (0, 1))
    base = a if k >= 0 else inv2(a)
    for _ in range(abs(k)):
        out = m2(out, base)
    return out


def N(a):
    return ((1, 0), (a, 1))


P_MATRIX = ((0, -1), (1, 1))
Q_MATRIX = ((0, -1), (1, -1))
SIX = [((1, 0), (0, 1)), N(2), ((-1, -2), (0, -1)), ((-1, 0), (0, -1)), ((-1, 0), (-2, -1)), ((1, 2), (0, 1))]


def labels(count=32, order="QP", indices=None, third_inverse=True):
    """The finite label separation of PARITY §7 for n = 1..count, or the given indices."""
    neg = ((-1, 0), (0, -1))
    require(power(P_MATRIX, 3) == neg and power(Q_MATRIX, 3) == ((1, 0), (0, 1)), "P^3 = -I and Q^3 = I fail")
    factors = [m2(power(Q_MATRIX, j), power(P_MATRIX, -j)) if order == "QP" else
               m2(power(P_MATRIX, -j), power(Q_MATRIX, j)) for j in range(6)]
    require(factors == SIX, "the six factors Q^j P^-j differ from PARITY §7")
    ns = list(range(1, count + 1)) if indices is None else list(indices)
    tuples = []
    for n in ns:
        for f in factors:
            lab = m2(N(10 * n), f)
            base = (lab, lab, inv2(lab) if third_inverse else lab)
            for r in range(3):
                rot = base[r:] + base[:r]
                tuples.append(rot)
                tuples.append(tuple(inv2(x) for x in rot))
    for n in ns:
        target = (N(10 * n + 2), N(10 * n + 2), N(-10 * n - 2))
        hits = sum(1 for t in tuples if t == target)
        require(hits == 1, f"the tuple for n = {n} occurs {hits} times")
    # The identity coefficient of e = (1 - iota)/2 (1 - (1 + sigma + sigma^2)/3) in Q[C2 x C3].
    e = {}
    for i, a in ((0, Fraction(1, 2)), (1, Fraction(-1, 2))):
        for s, b in ((0, Fraction(2, 3)), (1, Fraction(-1, 3)), (2, Fraction(-1, 3))):
            e[(i, s)] = e.get((i, s), 0) + a * b
    require(e[(0, 0)] == Fraction(1, 3), "the identity coefficient of e is not 1/3")
    return {"status": "finite_label_separation", "indices": len(ns), "tuples": len(tuples),
            "identity_coefficient_of_e": "1/3",
            "scope": "these labels alone: no walk is shown to close and no period to vanish"}


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def check(goal, claims):
    require(isinstance(claims, dict) and claims.get("format") == CLAIMS, "unknown claims format")
    require(claims.get("goal_sha256") == digest(goal), "the claims answer another goal")
    got = evaluate(goal)
    require(claims.get("result") == got, "the claimed result differs from the recomputation")
    return got


def strict_load(data):
    def pairs(items):
        keys = [k for k, _ in items]
        require(len(keys) == len(set(keys)), "duplicate JSON keys")
        return dict(items)

    def no_float(_):
        raise Rejected("floats are not allowed")
    return json.loads(data, object_pairs_hook=pairs, parse_float=no_float)


def main(argv):
    try:
        if argv and argv[0] == "--labels":
            out = labels(int(argv[1]) if len(argv) > 1 else 32)
        elif len(argv) in (1, 2):
            goal = strict_load(Path(argv[0]).read_bytes())
            out = evaluate(goal) if len(argv) == 1 else check(goal, strict_load(Path(argv[1]).read_bytes()))
        else:
            print((__doc__ or "usage: GOAL.json [CLAIMS.json]").partition("\n")[0], file=sys.stderr)
            return 2
    except (Rejected, json.JSONDecodeError, ValueError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(out, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
