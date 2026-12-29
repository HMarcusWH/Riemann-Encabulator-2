"""Portable replay of promoted conclusions. Finite ranks alone prove no tail claim."""
from collections import Counter
import json
from math import prod

FORMAT = "encabulator/solver-goal-v1"


def _bar(degree, left, right, domain="N"):
    return dict(module="Q", domain=domain, degree=degree, left=left, right=right)


def _boardman(c, pair, bars, theorem, route):
    c.fields(pair, "goal evidence")
    question = dict(format=FORMAT, kind="convergence.strong", method="convergence_boardman",
                    data=dict(couple=dict(grading="cohomological", bars=bars),
                              target="colimit", theorem=theorem, obstruction=route))
    c.same(pair["goal"], question)
    claim = c.solver_leaf(question, pair["evidence"])
    c.same([claim[k] for k in ("scope", "target", "theorem", "conditional",
                                "boardman_applied", "strong_convergence")],
           ["all_degrees_of_input_family", "colimit", theorem, True, True, True])
    return pair["evidence"]["result"]["proof"]["facts"]["couple"]


def _translated(c, data, result):
    c.fields(result, "local basis pairs survivors boardman summary")
    c.replay("boardman_pages", data, result["local"])
    g = data["tower"]
    step = g["step"]
    whole = g["method"] == "boardman_whole"
    theorem = "8.2" if whole else "7.1"
    proof = result["local"]["pages"]["evidence"]["result"]["proof"]
    f, deg = proof["filtration"], proof["degrees"]
    n = len(f)
    d = c.columns(g["complex"]["d"], n, n)
    basis = c.columns(result["basis"], n, n, bits=4096)
    c.need(c.rank(basis) == n and len(basis) == n, "not a basis")
    # Full rank and containment imply equality for the span at every
    # filtration cutoff. We do not require any particular pivot choices.
    for j, v in enumerate(basis):
        c.need(len(v) == n and all(not x or (f[i] >= f[j] and deg[i] == deg[j])
                                    for i, x in enumerate(v)), "unfiltered or inhomogeneous vector")
    pairs, survivors = result["pairs"], result["survivors"]
    c.need(type(pairs) is list and type(survivors) is list, "interval list")
    c.same(sorted([i for pair in pairs for i in pair] + survivors), list(range(n)))
    arrows = dict(pairs)
    for i, x in enumerate(basis):
        actual = [sum(a*b for a, b in zip(row, x, strict=True)) for row in zip(*d, strict=True)]
        expected = basis[arrows[i]] if i in arrows else [0]*n
        c.need(expected == actual, "incorrect interval differential")
    c.need(Counter((deg[i], f[i], f[j]) for i, j in pairs) ==
           Counter((row["degree"], p, q) for row in proof["images"] for p, q in row["joint"]),
           "intervals disagree with image ranks")
    # For d(v)=w, H(F^s) has one generator for p<s<=q. Equal
    # levels contribute no A-interval. Survivors have no lower endpoint.
    c.need(step > max(deg) - min(deg) + 1, "adjacent translates overlap")
    bars = []
    summands = [(j, f[i]+1) for i, j in pairs if f[i] < f[j]] + [(j, None) for j in survivors]
    for j, left in summands:
        for origin, stride in ([(0, step), (-step, -step)] if whole else [(0, step)]):
            def translate(level):
                return [level + origin, stride, 0]
            bars.append(_bar(translate(deg[j]), None if left is None else translate(left),
                             translate(f[j])))
    _boardman(c, result["boardman"], bars, theorem, "auto")
    c.same(result["summary"], dict(scope="degreewise_translated_blocks", shift=[step, step],
           target="colimit", theorem=theorem, strong_convergence=True))


def _sparse(c, data, result):
    c.fields(data, "source block route")
    formal = c.load("check_composition_formal")
    couple = formal.indexed_couple()
    formal.validate(data["source"], couple, "colimit", "8.2", data["route"])
    _boardman(c, result["boardman"], couple["bars"], "8.2", data["route"])
    # Direct coordinate calculation rather than reading a displayed rank.
    n = c.integer(data["block"], -1_000_000, 1_000_000)
    x, y, z = [a + b*n + d*abs(n) for a, b, d in data["source"]["levels"]]
    i, j, k = [a + b*n for a, b in data["source"]["degrees"]]
    event = {"page": y-x, "from": [x, i-x], "to": [y, j-y], "rank": 1}
    c.need(y-x == abs(n)+1 and j == i+1, "incorrect registered translation")
    c.same(result, dict(boardman=result["boardman"], bar_indices=[0, 1] if n >= 0 else [2, 3],
           parameter=n if n >= 0 else -n-1, event=event, survivor=[z, k-z], constant_before=[0, y-x, 3],
           stable_from=y-x+1, stable_dimension=1, uniform_stable_from=None,
           unbounded_witness=dict(bound_domain="N", block=[0, 1], active_page=[1, 1]),
           materialization=dict(min_block=-16, max_block=7, available=-16 <= n <= 7),
           source_transfer="requires_formal_composition"))


def _family(c, data, result):
    c.fields(data, "source route")
    c.fields(result, "events boardman summary")
    c.need(data["route"] in ("direct", "crossing"), "unknown obstruction route")
    s = data["source"]
    c.fields(s, "model coefficients grading assembly differential head positive negative")
    c.same([s[k] for k in ("model", "coefficients", "grading", "assembly", "differential")],
           ["split_blocks_v1", "Q", "cohomological", "degreewise_direct_sum",
            [[0, 0, 0], [1, 0, 0], [0, 0, 0]]])
    head = s["head"]
    c.need(type(head) is list and len(head) <= 14, "finite head")
    bars, events = [], []
    stable = 0
    for b, block in enumerate([*head, s["positive"], s["negative"]]):
        c.fields(block, "degree x y z")
        singleton = b < len(head)
        def affine(key):
            row = [block[key], 0] if singleton else block[key]
            c.need(type(row) is list and len(row) == 2, "affine law")
            return [c.integer(v, -9999, 9999) for v in row]
        deg, x, y, z = map(affine, ("degree", "x", "y", "z"))
        c.need(singleton or deg[1] != 0, "missing degreewise finiteness")
        page = [v-u for u, v in zip(x, y, strict=True)]
        c.need(page[0] > 0 and page[1] >= 0, "invalid delay somewhere on the ray")
        stable = max(stable, page[0] + 1) if stable is not None and not page[1] else None
        index = [b, 0] if singleton else [len(head), 1] if b == len(head) else [-1, -1]
        events.append(dict(index=index, page=page, bars=[len(bars), len(bars)+1]))
        degree = [deg[0]+1, deg[1], 0]
        domain = "one" if singleton else "N"
        bars.append(_bar(degree, [x[0]+1, x[1], 0], [*y, 0], domain))
        bars.append(_bar(degree, None, [*z, 0], domain))
    c.same(result["events"], events)
    facts = _boardman(c, result["boardman"], bars, "8.2", data["route"])
    c.same(facts["uniform_stable_from"], stable)
    c.same(result["summary"], dict(scope="all_integer_blocks", assembly="degreewise_direct_sum",
           target="colimit", strong_convergence=True, uniform_stable_from=stable))


def _symbolic(c, data, result):
    c.fields(data, "assembly variables law assignment")
    c.fields(result, "subject root scope family_status quantifiers implication evaluations instance")
    target = {"shift": "ordinary_cohomology", "polynomial": "ordinary_cohomology",
              "affine": "exactness", "shear": "ML", "differential": "chain_bound",
              "crossing": "chain_bound"}[data["law"]["type"]]
    subject = dict(kind="parametric", ring="Z", index="N", grading="cochain",
                   assembly=data["assembly"], filtration="tail", target=target,
                   variables=data["variables"], law=data["law"])
    c.same(result["subject"], subject)
    review = c.load("check_composition_conditions")
    claim, met = review.check(subject, result["root"], 63, 2_000_000)
    c.need(met, "unverified family condition")
    c.same(result["scope"], "specified_integral_family")
    c.same(result["family_status"], claim["status"])
    c.same(result["quantifiers"], ["for_all_parameters", "for_all_levels"])
    c.same(result["implication"], "necessary_and_sufficient" if claim["equivalence"] else "sufficient")
    point = data["assignment"]
    for v in point.values():
        c.integer(v, -1_000_000, 1_000_000)
    c.same(result["instance"], review.specialize(subject, claim, point, 63, 2_000_000))
    evaluations = []
    for clause in claim["formula"]:
        value = sum(a*prod(point[x] for x in xs) for a, xs in clause["terms"])
        evaluations.append(dict(value=value, holds=abs(value) == int(clause["test"] == "unit")))
    c.same(result["evaluations"], evaluations)


def _contracted(c, subject, result, projection=False):
    """Check all solution nodes and dependency links against a locally fixed policy."""
    c.fields(result, "request candidate")
    comp = c.load("check_composition")
    kind = "contracted_convergence"
    rule = "projected_cokernel_v1" if projection else "contraction_to_couple_v1"
    strategy = "projected_refutation" if projection else "derived_source"
    required = next(r["requires"] for r in comp.REGISTRY["rules"] if r["rule"] == rule)
    policy = dict(version=2, allowed_operations=required, allow_experimental=False)
    objective = dict(comp.REGISTRY["contracts"][kind], required_rule=rule, formal=False,
                     allowed_assumptions=[])
    limits = dict(max_nodes=16, max_depth=16, max_attempts=32, construct_work=1_000_000,
                  replay_work=1_000_000, max_bits=4096, max_request_bytes=262144,
                  max_result_bytes=524288)
    req = dict(format="encabulator/composition-request-v1", objects=dict(problem=subject),
               subject="problem", objective=objective, policy=policy, limits=limits)
    c.same(result["request"], req)
    comp.validate(req)
    choice = comp.selected(req, subject, rule, strategy)
    _, proofs = comp.bound_evidence(req, subject, choice, result["candidate"])
    claim, _, _ = c.load("check_contracted_convergence").check(
        req, subject, choice, proofs, comp.load, comp.digest, comp.raw)
    return claim, proofs


def _causal(c, data, result):
    c.fields(data, "source levels")
    c.fields(result, "prefix prefix_scope polynomial route source_proof summary")
    levels = c.integer(data["levels"], 1, 6)
    subject = data["source"]
    c.fields(subject, "kind source grading target")
    s = subject["source"]
    c.need(subject["kind"] == "contracted_convergence" and subject["grading"] == "cohomological"
           and (subject["target"] == "colimit" or
                (subject["target"] == "limit" and s["assembly"] != "direct_sum"))
           and s["kind"] == "causal_complex" and s["objective"] == "strong", "wrong causal goal")
    claim = c.load("check_ic").check(s, result["polynomial"])
    bands = s["bands"]
    h, w = len(bands[0]), len(bands[0][0])
    n = levels*(w+h)
    c.need(n <= 12 and max(h, w) <= 6, "prefix extent")
    groups = [(degree, t, i) for degree, width in enumerate((w, h))
              for t in range(levels) for i in range(width)]
    # Coefficient of z^b in D(z)(e_j z^a) is D_{b-a} e_j.
    d = [[bands[b-a][i][j] if (k, l) == (0, 1) and 0 <= b-a < len(bands) else "0"
          for l, b, i in groups] for k, a, j in groups]
    complex_ = dict(grading="cochain", degrees=[x[0] for x in groups], d=d)
    goal = dict(format=FORMAT, kind="spectral.page_ranks", method="filtered_page_ranks",
                ring="Q", filtration=[x[1] for x in groups], complex=complex_)
    request = dict(operation="filtered_page_ranks", data=dict(goal=goal),
                   stable_by=levels, chain_at_most=1)
    c.replay("discover_conditions", request, result["prefix"])
    c.same(result["prefix_scope"], "rational_mod_z_power")
    scope = dict(assembly=s["assembly"], target=subject["target"])
    if claim["status"] == "unknown":
        c.same(result["summary"], dict(scope, source_status="open", strong_convergence=None))
        c.same([result["route"], result["source_proof"]], ["open", None])
        return
    projection = "projection" in result["polynomial"]["witness"]
    c.same(result["route"], "one_way_refutation" if projection else "filtered_contraction")
    root, nodes = _contracted(c, subject, result["source_proof"], projection)
    c.same(result["summary"], dict(scope, source_status=root["status"],
                                   strong_convergence=root["strong_convergence"]))
    c.same(nodes["projection" if projection else "reduction"], result["polynomial"])
    if projection:
        c.need(not claim["compression"] and not root["strong_convergence"], "one-way projection")


def _groups(section):
    x, y = section["coordinates"]
    diag = (section["smith"][0] or {}).get("diagonal", [])
    return dict(h0_free=len(x)-len(diag),
                h1=dict(free_rank=len(y)-len(diag), torsion=[v for v in diag if v != "1"]))


def _integral(c, data, result):
    c.fields(result, "schur_pages finite_proof sections h1_transitions summary")
    source = data["source"]
    c.replay("schur_pages", data, result["schur_pages"])
    dims = list(map(len, source["weights"]))
    c.need(len(dims) == 2 and min(dims) > 0 and max(dims) <= 6, "two-term integral block")
    f = result["schur_pages"]["pages"]["goal"]["filtration"]
    block = dict(source, weights=[f[:dims[0]], f[dims[0]:]], index=None)
    subject = dict(kind="contracted_convergence", grading="cohomological", target="colimit", source=block)
    root, proofs = _contracted(c, subject, result["finite_proof"])
    c.need(root["strong_convergence"], "no finite colimit proof")
    c.same(root["image_member"], result["schur_pages"]["summary"]["integral_member"])
    rows = proofs["couples"]["source"]
    groups = [dict(level=row["level"], filtered=_groups(row["A"]), associated_graded=_groups(row["E"]))
              for row in rows]
    c.same(result["sections"], groups)
    c.same(result["summary"], dict(scope="selected_integral_block", block=data["block"],
           h1=groups[0]["filtered"]["h1"], integral_member=root["image_member"],
           finite_colimit_strong=True, assembly_convergence=None))

    def restricted(xy):
        return [[source["differentials"][0][i][j] for j in xy[0]] for i in xy[1]]

    transitions = result["h1_transitions"]
    c.need(type(transitions) is list and len(transitions)+1 == len(rows), "missing transition")
    for lo, hi, entry in zip(rows[:-1], rows[1:], transitions, strict=True):
        src, dst = hi["A"]["coordinates"], lo["A"]["coordinates"]
        expected = {"from": hi["level"], "to": lo["level"], "degree": 1}
        if not src[1]:
            c.same(entry, dict(expected, kind="zero_domain"))
            continue
        inclusion = [[str(int(i == j)) for j in src[1]] for i in dst[1]]
        obj = dict(kind="presented_map", objective="section", source_relations=restricted(src),
                   target_relations=restricted(dst), map=inclusion, rhs=["0"]*len(dst[1]))
        cert = entry["certificate"]
        verdict = c.load("check_ic_presented").check(obj, cert)
        c.same(verdict["source"], _groups(hi["A"])["h1"])
        c.same(verdict["target"], _groups(lo["A"])["h1"])
        c.same(entry, dict(expected, kind="presented_map", subject=obj, certificate=cert,
                           section_status=verdict["section_status"]))


def _height(a):
    if type(a) is list:
        return max(map(_height, a), default=0)
    return abs(int(a)).bit_length()


def _pivots(c, data, result):
    c.fields(data, "source pools")
    c.fields(result, "scope score_fields fallback ranked candidates selected_source")
    c.same(result["fallback"], 0)
    c.same(result["score_fields"], ["remaining_rank", "peak_bits", "retraction_macs_plus_wire_bytes"])
    s, pools = data["source"], data["pools"]
    c.need(type(pools) is list and len(pools) <= 7, "pivot pool extent")
    api = c.load("check_integral_schur")
    levels = api.levels(s)
    n = sum(map(len, levels))
    c.need(n <= 12, "planner dimension")
    c.same(result["scope"], "listed_pools_and_fallback" if pools else "singletons_and_fallback")
    if not pools:
        api.validate(s)
        j = s["degree"]

        def permitted(axis, i):
            return s["pivot"] is None or i in s["pivot"][axis]

        pools = [dict(rows=[a], columns=[b])
                 for a, wa in enumerate(levels[j+1]) for b, wb in enumerate(levels[j])
                 if wa == wb and permitted("rows", a) and permitted("columns", b)
                 and s["pivot"] != dict(rows=[a], columns=[b])]
    candidates = result["candidates"]
    c.need(n <= 12 and type(candidates) is list and len(candidates) == len(pools)+1,
           "candidate count")
    ranks = []
    invariant = None
    for i, (pool, record) in enumerate(zip([s["pivot"], *pools], candidates, strict=True)):
        c.fields(record, "pool score evidence")
        c.same(record["pool"], pool)
        evidence = record["evidence"]
        c.fields(evidence, "root response contraction")
        root, _ = api.check(dict(s, pivot=pool), evidence, 4096, 10_000_000)
        if i:
            c.fields(pool, "rows columns")
            if s["pivot"] is not None:
                for key in ("rows", "columns"):
                    c.need(set(pool[key]) <= set(s["pivot"][key]), "widened pivot pool")
            j = s["degree"]
            # Full coefficient tuples distinguish indexed weights that happen
            # to agree at the origin but differ elsewhere.
            values = [levels[j][k] for k in pool["columns"]] + [levels[j+1][k] for k in pool["rows"]]
            c.need(len(set(values)) == 1, "unequal symbolic weights")
        identity = [root["smith_diagonal"], root["image_member"]]
        if i:
            c.same(identity, invariant)
        invariant = identity
        contraction = evidence["contraction"]
        bits = max(_height(contraction["reduced"]["differentials"]),
                   *(_height(contraction[k]) for k in ("projection", "inclusion", "homotopy")))
        units = len(json.dumps(evidence, separators=(",", ":"), ensure_ascii=False).encode())
        units += sum(len(p)**2 * len(v) for p, v in
                     zip(contraction["projection"], contraction["inclusion"], strict=True))
        score = [n-2*root["cancelled"], bits, units]
        c.same(record["score"], score)
        ranks.append((score, i))
    order = [i for _, i in sorted(ranks)]
    c.same(result["ranked"], order)
    c.same(result["selected_source"], dict(s, pivot=candidates[order[0]]["pool"]))


def check(op, data, result, c):
    handlers = {"translated_couple": _translated, "integral_pages": _integral,
                "symbolic_conditions": _symbolic, "sparse_family_pages": _sparse,
                "indexed_family_pages": _family, "causal_pages": _causal, "pivot_plan": _pivots}
    try:
        handlers[op](c, data, result)
    except (KeyError, TypeError, IndexError, ArithmeticError, AssertionError, AttributeError) as exc:
        raise ValueError(f"invalid advanced evidence: {exc}") from exc
