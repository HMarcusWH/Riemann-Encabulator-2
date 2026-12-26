"""Finite AF5 and AF6 adapters. Never promote arithmetic premises from samples.

An independent goal fixes every input, place, orientation and coordinate map.
The proposed evidence consists of the exact claimed output (AF5), or a sequence
of signed rational lifts in the supplied, pre-collision basis (AF6).
"""

import hashlib
import importlib.util
import json
from fractions import Fraction
from pathlib import Path


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).with_name(name + ".py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


linear = _load("check_linear")
graph = _load("check_graph_periods")
require = linear.require


def exact(doc, keys):
    return linear.exact_keys(doc, keys.split(), "finite case")


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def signed_image(goal):
    """Descend the primitive map to im T and verify a split even quotient.

    Decomposables are source columns. The optional target relations are
    columns of a quotient of the primitive target. Report the odd target.
    """
    exact(goal, "T R source intermediate target relations D L decomposable")
    n, m, p = (len(goal[key]) for key in ("source", "intermediate", "target"))
    d = len(goal["D"])
    require(
        min(n, m, p, d) > 0 and max(n, m, p, d) <= 64,
        "finite adapter supports dimensions 1 to 64",
    )

    def matrix(key, h, w):
        raw = graph.matrix(goal[key], h, w, key)
        require(
            all(
                v.numerator.bit_length() + v.denominator.bit_length() <= 512
                for row in raw
                for v in row
            ),
            "coefficient limit",
        )
        return raw

    a, b, c = (
        matrix(key, k, k)
        for key, k in zip(("source", "intermediate", "target"), (n, m, p))
    )
    for inv in (a, b, c):
        require(
            graph.mul(inv, inv) == graph.identity(len(inv)), "action is not involutive"
        )
    T, R, D, L = (
        matrix("T", m, n),
        matrix("R", p, n),
        matrix("D", d, m),
        matrix("L", m, d),
    )
    require(
        graph.mul(T, a) == graph.mul(b, T) and graph.mul(R, a) == graph.mul(c, R),
        "map fails equivariance",
    )
    require(len(goal["relations"]) + len(goal["decomposable"]) <= 64, "column limit")
    rel = matrix("relations", len(goal["relations"]), p)
    dec = matrix("decomposable", len(goal["decomposable"]), n)
    require(
        all(graph.in_span(rel, graph.apply(c, v)) for v in rel),
        "unstable target quotient",
    )

    def killed(x):
        return graph.in_span(rel, graph.apply(R, x))

    tc = graph.columns(T)
    require(
        all(killed(v) for v in graph.nullspace(tc, n)), "primitive map fails descent"
    )
    require(all(killed(v) for v in dec), "claimed decomposable has primitive image")
    require(
        graph.mul(D, L) == graph.identity(d)
        and graph.mul(b, L) == L
        and graph.mul(D, b) == D,
        "even section or detector fails",
    )
    for v in graph.columns(L):
        lift = graph.solve(tc, v)
        require(
            lift is not None and killed(lift),
            "section outside image or primitive value survives",
        )

    def odd(inv):
        P = graph.scale(graph.add(graph.identity(len(inv)), inv, -1), Fraction(1, 2))
        return graph.span_basis(graph.columns(P))

    xs = odd(a)
    domain = graph.rank([graph.apply(T, x) for x in xs])
    image = graph.rank(rel + [graph.apply(R, x) for x in xs]) - graph.rank(rel)
    target = graph.rank(rel + odd(c)) - graph.rank(rel)
    require(image <= min(target, domain), "sector dimension mismatch")
    return {
        "scope": "finite_signed_image",
        "odd_domain_rank": domain,
        "odd_image_rank": image,
        "odd_target_rank": target,
        "odd_domain_zero": domain == 0,
        "induced_odd_map_zero": image == 0,
        "induced_odd_map_surjective": image == target,
        "target_zero": target == 0,
        "split_even_rank": d,
    }


def check_signed_image(goal, evidence):
    replay = signed_image(goal)
    require(
        linear.canonical(replay) == linear.canonical(evidence),
        "signed image claims differ",
    )
    return replay


def check_quadratic_dependency(goal, evidence):
    """Bind the proposed SWAP reduction without claiming any K-group vanishing."""
    exact(goal, "characteristic field involution weight")
    p, q = goal["characteristic"], goal["weight"]
    require(type(q) is int and q > 0, "positive weight required")
    require(
        type(p) is int and (p == 0 or 2 <= p < 2**63 and linear.is_prime(p)),
        "invalid characteristic",
    )
    field, involution = (
        ("C/R", "conjugation")
        if p == 0
        else ("Frac(Omega tensor_c Omega)/fixed", "swap")
    )
    require(
        goal["field"] == field and goal["involution"] == involution,
        "wrong field or involution",
    )
    exact(evidence, "goal_sha256 source")
    require(
        evidence["goal_sha256"] == digest(goal)
        and evidence["source"]
        == "70ad208b24cc9705f9b3b37f71b89f5e28d5c7dc:roadmap/SWAP.md",
        "wrong dependency",
    )
    return dict(
        goal,
        scope="research_dependency",
        conditional_on=["quadratic_reduction"],
        open=["odd_vanishing", "all_characteristics", "all_positive_weights"],
    )


def check_relative(goal, evidence):
    """Check a finite affine filling under a declared subcomplex and cost.

    The absent rows are outside the allowed support of every free column.
    The boundary equations themselves always include these rows.
    """
    exact(goal, "incidence boundary charged_columns absent_rows next")
    a = linear.Matrix(goal["incidence"])
    charged = linear.charge_list(goal["charged_columns"], a.columns)
    c = set(charged)
    absent = goal["absent_rows"]
    require(isinstance(absent, list), "missing subcomplex row list")
    for i in linear.charge_list(absent, a.rows):
        require(
            all(j in c for j, _ in a.by_row[i]), "free column leaves the subcomplex"
        )
    nxt = goal["next"]
    if nxt is not None:
        d = linear.Matrix(nxt)
        require(linear.product_is_zero(d, a), "not a chain complex")
        require(
            not any(d.apply(linear.vector(goal["boundary"], a.rows))),
            "target not a cycle",
        )
    require(
        evidence["kind"] == "affine_support", "expected an affine filling certificate"
    )
    replay = linear.check(
        evidence,
        matrix=goal["incidence"],
        rhs=goal["boundary"],
        charged_columns=charged,
    )
    total = len(charged) == a.columns
    return dict(
        replay,
        scope="finite_relative_filling",
        window_sha256=digest(goal),
        total_optimality_requested=total,
        total_optimality_proved=total and replay["status"] == "optimal",
        conditional_on=["geometric_column_classification"] if not total else [],
    )


def check_retraction(full, rhs, panel, target, P, H, costs, panel_costs):
    """Check P A = J H and P b = target together with support contraction.

    A matching optimum also needs a checked original lift. This function
    checks only the lower-bound transfer, on the finite spaces supplied.
    """
    a, j = linear.Matrix(full), linear.Matrix(panel)
    p = linear.shaped(P, j.rows, a.rows, "P")
    h = linear.shaped(H, j.columns, a.columns, "H")
    b = linear.vector(rhs, a.rows)
    require(p.apply(b) == linear.vector(target, j.rows), "retraction target mismatch")
    c = set(linear.charge_list(costs, a.columns))
    g = set(linear.charge_list(panel_costs, j.columns))
    Hcols = linear.by_column(h)
    for k in range(a.columns):
        require(
            sum(i in g for i, _ in Hcols.get(k, ())) <= int(k in c),
            "projection can increase charged support",
        )
    for i in range(j.rows):

        def row(m, i=i):
            x = [Fraction(0)] * m.columns
            for k, v in m.by_row[i]:
                x[k] = v
            return x

        require(
            a.apply_left(row(p)) == h.apply_left(row(j)), "retraction does not commute"
        )
    return {"lower_bound_transfer": "supplied_finite_universe"}


def label(x):
    require(isinstance(x, str) and 0 < len(x) <= 256, "nonempty finite label required")
    return x


def check_places(goal, evidence):
    """One finite ledger. A place never certifies an infinite sequence.

    Signs on collision maps encode orientation. A row map specializes
    the fixed rational boundary into the incidence basis at each place.
    """
    exact(
        goal,
        "cycle_id number_field model_pin basis boundary excluded_places good_reduction "
        "coefficient_field action_id origin sign primitive_evidence normalization "
        "rank slope_bound cost_unit places",
    )
    for k in (
        "cycle_id",
        "number_field",
        "model_pin",
        "action_id",
        "origin",
        "normalization",
        "cost_unit",
    ):
        label(goal[k])
    require(
        type(goal["sign"]) is int
        and goal["sign"] in (-1, 1)
        and goal["coefficient_field"] == "Q",
        "expected signed rational chains",
    )
    require(
        goal["origin"] != "pontryagin_square"
        or (goal["sign"] == 1 and goal["primitive_evidence"] == "zero"),
        "even decomposable square cannot witness odd primitive survival",
    )
    label(goal["primitive_evidence"])
    n, B = goal["rank"], goal["slope_bound"]
    require(
        type(n) is int and n >= 2 and type(B) is int and B >= 0, "bad slope parameters"
    )
    basis = goal["basis"]
    require(
        isinstance(basis, list)
        and 0 < len(basis) <= 4096
        and len(set(map(label, basis))) == len(basis),
        "invalid oriented basis",
    )
    original = linear.vector(goal["boundary"], len(basis))
    excluded = goal["excluded_places"]
    require(
        isinstance(excluded, list) and len(set(map(label, excluded))) == len(excluded),
        "excluded places",
    )
    predicates = goal["good_reduction"]
    require(
        isinstance(predicates, list)
        and predicates
        and len(set(map(label, predicates))) == len(predicates),
        "missing good-reduction predicates",
    )
    exact(evidence, "cycle_sha256 packets")
    cycle = digest({k: v for k, v in goal.items() if k != "places"})
    require(evidence["cycle_sha256"] == cycle, "unrelated cycle or model")
    places, packets = goal["places"], evidence["packets"]
    require(
        isinstance(places, list)
        and isinstance(packets, list)
        and 0 < len(places) == len(packets) <= 256,
        "place coverage mismatch",
    )
    seen = set(excluded)
    rows = []
    for place, packet in zip(places, packets, strict=True):
        exact(
            place,
            "place_id p f q definition_field minimum_field reduction receipts collisions incidence charged_columns",
        )
        exact(packet, "place_sha256 solution minimum")
        key = label(place["place_id"])
        require(
            key not in seen and packet["place_sha256"] == digest(place),
            "bad, repeated or changed place",
        )
        seen.add(key)
        p, f, q = place["p"], place["f"], place["q"]
        require(
            type(p) is int
            and type(f) is int
            and type(q) is int
            and 2 <= p < 2**63
            and 0 < f <= 64
            and linear.is_prime(p)
            and q == p**f,
            "inconsistent residue field",
        )
        label(place["definition_field"])
        label(place["minimum_field"])
        exact_receipts = place["receipts"]
        require(
            isinstance(exact_receipts, dict)
            and set(exact_receipts) == set(predicates)
            and all(label(v) for v in exact_receipts.values()),
            "missing good-reduction receipt",
        )
        incidence = place["incidence"]
        require(
            0 < linear.index(incidence["rows"]) <= 4096
            and 0 < linear.index(incidence["columns"]) <= 4096,
            "incidence dimensions",
        )
        a = linear.Matrix(incidence)
        r = linear.shaped(place["reduction"], a.rows, len(original), "specialization")
        rhs = r.apply(original)
        collisions = place["collisions"]
        require(
            isinstance(collisions, list) and 0 < len(collisions) <= 16384,
            "collision domain",
        )
        raw = linear.sparse(packet["solution"], len(collisions))
        x = [Fraction(0)] * a.columns
        for term, coeff in zip(collisions, raw, strict=True):
            require(
                isinstance(term, list)
                and len(term) == 2
                and type(term[1]) is int
                and term[1] in (-1, 1),
                "signed collision required",
            )
            x[linear.index(term[0], a.columns)] += coeff * term[1]
        require(a.apply(x) == rhs, "specialized boundary differs")
        charges = linear.charge_list(place["charged_columns"], a.columns)
        cost = sum(bool(x[i]) for i in charges)
        minimum = packet["minimum"]
        if minimum is not None:
            require(
                place["definition_field"] == place["minimum_field"],
                "field comparison missing",
            )
            require(minimum["kind"] == "affine_support", "wrong minimum receipt")
            proof = linear.check(
                minimum,
                matrix=incidence,
                rhs=list(map(str, rhs)),
                charged_columns=charges,
            )
            require(
                proof["status"] == "optimal" and proof["objective"] == cost,
                "window minimum not attained",
            )
        rows.append(
            {
                "place_id": key,
                "window_sha256": digest(place),
                "raw": sum(map(bool, raw)),
                "collected": sum(map(bool, x)),
                "charged": cost,
                "window_optimum": minimum is not None,
            }
        )
    return {
        "scope": "finite_observations",
        "cycle_sha256": cycle,
        "width": (n - 1) * (1 + max(1, B)),
        "cost_unit": goal["cost_unit"],
        "observations": rows,
        "conditional_on": ["good_reduction_receipts", "geometric_specialization"],
        "open": [
            "primitive_comparison",
            "infinite_good_places",
            "uniform_support_bound",
        ],
    }


def circle_quotient(goal):
    """Check P6^- -> P5^-/Z -> W on a finite presentation.

    P4, P5, P6 are ambient signed permutation involutions. The finite Z
    generators must already be odd. Image is a supplied map on P5 and
    generators are columns in its codomain, not extra boundary relations.
    """
    exact(goal, "P6 P5 P4 d6 d5 m Z input image generators")
    a, b, c = (len(goal[key]) for key in ("P6", "P5", "P4"))
    w, t = len(goal["m"]), len(goal["image"])
    require(
        min(a, b, c, w, t) > 0
        and max(a, b, c, w, t, len(goal["Z"]), len(goal["generators"])) <= 64,
        "finite circle dimension",
    )

    def signed(key, n):
        A = graph.matrix(goal[key], n, n, key)
        require(
            graph.mul(A, A) == graph.identity(n)
            and all(sum(map(abs, row)) == 1 and sum(map(bool, row)) == 1 for row in A),
            "not a signed involution",
        )
        return A

    p6, p5, p4 = signed("P6", a), signed("P5", b), signed("P4", c)
    d6, d5, m, image = (
        graph.matrix(goal[k], h, n, k)
        for k, h, n in (("d6", b, a), ("d5", c, b), ("m", w, c), ("image", t, b))
    )
    for d, source, target in ((d6, p6, p5), (d5, p5, p4)):
        require(graph.mul(d, source) == graph.mul(target, d), "not equivariant")
    require(not any(map(any, graph.mul(d5, d6))), "boundary composite fails")
    require(graph.mul(m, p4) == graph.scale(m, -1), "moment not odd")
    md = graph.mul(m, d5)
    z = graph.matrix(goal["Z"], len(goal["Z"]), b, "Z")

    def minus(p):
        return graph.span_basis(graph.columns(graph.add(graph.identity(len(p)), p, -1)))

    def odd(p, x):
        return graph.apply(p, x) == [-q for q in x]

    require(all(odd(p5, x) and not any(graph.apply(md, x)) for x in z), "bad Z")
    moves = z + [graph.apply(d6, x) for x in minus(p6)]
    require(not any(any(graph.apply(image, x)) for x in moves), "map fails to descend")
    sector = minus(p5)
    values = [graph.apply(md, x) for x in sector]
    kernel = graph.nullspace(values, len(sector))
    cycles = [graph.sum_combination(sector, v) for v in kernel]
    actual = [graph.apply(image, x) for x in cycles]
    generators = graph.matrix(
        goal["generators"], len(goal["generators"]), t, "generators"
    )
    x = graph.matrix([goal["input"]], 1, b, "input")[0]
    require(odd(p5, x), "input outside the odd sector")
    dz = [graph.apply(d5, x) for x in z]
    return {
        "scope": "finite_circle_quotient",
        "literal_cycle": not any(graph.apply(d5, x)),
        "moment_zero": not any(graph.apply(md, x)),
        "middle_gap": len(kernel) - graph.rank(moves),
        "ker_m_equals_dZ": graph.rank([graph.apply(m, x) for x in minus(p4)])
        + graph.rank(dz)
        == len(minus(p4)),
        "image_zero": graph.rank(actual) == 0,
        "generated": graph.rank(actual + generators) == graph.rank(generators),
        "open": ["field_transfer_comparison"],
    }


def check_circle(goal, evidence):
    result = circle_quotient(goal)
    require(
        linear.canonical(result) == linear.canonical(evidence),
        "circle evidence differs",
    )
    return result
