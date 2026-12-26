"""A bounded single-prime transfer chart (B11, VANISHING §3.1).

S(a,b,c,d) is the closure of z=(x-a)(y-c)/((x-b)(y-d)) in the open
cube, with 1 removed from each P¹. Numerator and denominator are coprime.
The two base points (a,d),(b,c) are interior and the graph equation there
allows the entire z line. Neither fibre is an extra surface component. The z=0
and infinity divisors are reduced unions of free-coordinate lines and
vanish modulo degeneracies. At x,y corners z is finite and nonzero.
The remaining four sections are scaled Möbius graphs G. All zeros
and poles are simple, finite, nonzero and away from 1. Products use
disjoint coordinates. d uses alternating zero minus infinity.

The residue cycle v is (dS)^(m-1). The degree 2m-2 equals twice its
codimension. Prepend h to get degree 2m-1 in codimension m. Its generic
filling is -[h] × S × (dS)^(m-2) if S is in the search dictionary.
A different surface dictionary changes only A, never the input.

For E=Q[α]/P, the graph h=t-α pushes to P(t-h)=0. Recovering α=t-h
makes the map onto its image degree one. The zero face retains α=t;
there is no pole on A¹. All other cells descend from Q and are rational,
so the same inverse works on their faces. After t -> t+u^j the same
argument applies with α=t+u^j-h. No comparison theorem is checked.
"""
from collections import Counter
from fractions import Fraction
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_translate_rank as tr
from check_linear import canonical, require


def surface(params):
    require(type(params) is list and len(params) == 4 and
            all(type(x) is int and 2 <= x <= 1000 for x in params) and
            len(set(params)) == 4, "bad intersection or unsupported surface")
    return ("S", *params)


def faces(cell):
    if cell[0] == "S":
        _, a, b, c, d = cell
        return [(1, ("G", c, d, Fraction(a, b))), (-1, ("G", c, d, Fraction(1))),
                (-1, ("G", a, b, Fraction(c, d))), (1, ("G", a, b, Fraction(1)))]
    if cell[0] == "G":
        _, a, b, k = cell
        return [(sign, ("point", q)) for sign, q in
                ((1, k*a/b), (-1, k), (-1, a), (1, b)) if q != 1]
    if cell[0] == "relative":
        # At h=0 retain just the prime of the affine base. The leading
        # coefficient checked in transfer excludes infinity.
        return [(1, ("vertical", tuple(term for term in cell[1] if term[2] == 0)))]
    require(cell[0] in ("point", "generic", "vertical"), "unrecognized chart")
    return []


def boundary(chain):
    out = Counter()
    for cells, coeff in chain.items():
        for i, cell in enumerate(cells):
            for sign, face in faces(cell):
                out[cells[:i] + (face,) + cells[i+1:]] += sign * coeff
            if cell[0] not in ("G", "vertical"):  # two and zero coordinates
                coeff = -coeff
    return {k: v for k, v in out.items() if v}


def product(left, right):
    return {x + y: a*b for x, a in left.items() for y, b in right.items()}


def equation(prime, j):
    """Expand P(t + shift - h) in t,u,h. j=0 means no shift."""
    linear = {(1, 0, 0): 1, (0, 0, 1): -1}
    if j:
        linear[0, j, 0] = 1
    poly = {}
    for coeff in reversed(prime):
        out = Counter({(0, 0, 0): coeff})
        for x, a in poly.items():
            for y, b in linear.items():
                out[tuple(i+k for i, k in zip(x, y))] += a*b
        poly = {k: v for k, v in out.items() if v}
    return tuple(sorted((*xyz, c) for xyz, c in poly.items()))


def transfer(prime, j):
    require(type(prime) is list and len(prime) in (2, 3) and
            all(type(x) is int and abs(x) <= 10000 for x in prime) and prime[-1] == 1,
            "only monic linear and irreducible quadratic Q primes supported")
    degree = len(prime)-1
    if degree == 2:
        disc = prime[1]**2 - 4*prime[0]
        require(disc < 0 or isqrt(disc)**2 != disc, "repeated or split quadratic")
    poly = equation(prime, j)
    zero = [list(term) for term in poly if term[2] == 0]
    leading = [term for term in poly if term[2] == degree]
    require(leading == [(0, 0, degree, (-1)**degree)], "pole face")
    # P(t+shift) stays irreducible under transcendental extension and
    # translation. Its t-degree gives the residue field degree.
    residue_degree = max(term[0] for term in zero)
    image_degree = max(term[2] for term in poly)
    require(residue_degree == image_degree == degree, "wrong zero divisor")
    # In E the equation h=t+shift-α has a simple zero. Also check
    # transversality for the pushed equation at the first face. Its
    # h-linear coefficient is nonzero mod P(t+shift) by t-degree.
    order = min(h for _, _, h, _ in poly if h)
    require(order == 1 and max(t for t, _, h, _ in poly if h == order) < residue_degree,
            "non-simple first face")
    return ("generic", poly), dict(
        j=j, equation=list(map(list, poly)), zero=zero, residue_degree=residue_degree,
        zero_multiplicity=order, push_degree=degree//image_degree,
        face_push_degree=degree//residue_degree, finite_poles=[])


def matrices(goal):
    require(type(goal) is dict and set(goal) == {
        "model", "weight", "n", "prime", "surface", "dictionary"
    } and goal["model"] == "Q(t)/single-prime-transfer-v1" and
            type(goal["weight"]) is int and goal["weight"] in (3, 4) and
            type(goal["n"]) is int and goal["n"] == 2,
            "blocked: only rational surface products at weights 3,4 and n=2; "
            "no arbitrary extension-chain or positive-characteristic comparison")
    require(type(goal["dictionary"]) is list and len(goal["dictionary"]) <= 12,
            "surface dictionary limit")
    S = surface(goal["surface"])
    charts = [surface(p) for p in goal["dictionary"]]
    seed = boundary({(S,): 1})
    tail = {(): 1}
    for _ in range(goal["weight"] - 2):
        tail = product(tail, seed)
    v = product(seed, tail)
    require(v and not boundary(v), "nonclosed residue chain")
    A, T, sections, planted = [], [], [], []
    for j in (0, 1, 2):
        g, section = transfer(goal["prime"], j)
        sections.append(section)
        relative = product({(("relative", g[1]),): section["push_degree"]}, v)
        vertical = ("vertical", tuple(map(tuple, section["zero"])))
        expected = product({(vertical,): section["face_push_degree"]}, v)
        require(boundary(relative) == expected and not boundary(expected), "wrong finite residue")
        cycle = product({(g,): section["push_degree"]}, v)
        require(not boundary(cycle), "nonclosed generic fibre")
        if not j:
            continue
        T.append(cycle)
        for chart in charts:
            # Each filling candidate is an external product over the
            # generic field. The odd h factor reverses the sign of d.
            col = boundary(product({(g, chart): -1}, tail))
            require(not boundary(col), "nonclosed boundary")
            if chart == S:
                planted.append(len(A))
            A.append(col)
    require(len({canonical(s["zero"]) for s in sections}) == 3, "reused translation")
    ids = {k: i for i, k in enumerate(sorted(set().union(*A, *T)))}

    def matrix(columns):
        return dict(format="encabulator/sparse-matrix-v1", rows=len(ids), columns=len(columns),
                    entries=sorted([ids[key], j, str(c)] for j, col in enumerate(columns)
                                   for key, c in col.items()))

    # D on the actual input support, without calling a filling oracle.
    face_cols = [boundary({cells: Fraction(1)}) for cells in v]
    nullity = len(v) - tr.rank(face_cols)
    require(nullity > 0, "empty input kernel")
    return matrix(A), matrix(T), dict(sections=sections, planted=planted,
                                     residue_terms=len(v), support_nullity=nullity)


def check_prime_transfer(goal, evidence):
    A, T, geom = matrices(goal)
    require(type(evidence) is dict and {"A", "T", "geometry"} <= set(evidence) <=
            {"A", "T", "geometry", "witness", "dependence"} and
            canonical([A, T, geom]) == canonical([evidence["A"], evidence["T"], evidence["geometry"]]),
            "transfer, face multiplicity or row mismatch")
    case = {k: v for k, v in evidence.items() if k != "geometry"}
    if "witness" in case:
        L = case["witness"]["L"]
        require(type(L["columns"]) is int and 0 <= L["columns"] < 2, "oversized remainder")
    result = tr.check_case(dict(case, format="encabulator/translate-rank-case-v1",
                                mode="rank_only", n=2, inputs=1))
    require(result["r_n"] == 2 or "dependence" in case, "missing dependence")
    _, cols = tr.columns_of(A)
    unplanted = tr.rank([col for j, col in enumerate(cols) if j not in geom["planted"]])
    return dict(result, model=goal["model"], weight=goal["weight"],
                input_list=[dict(prime=goal["prime"], surface=goal["surface"], known_boundary=True)],
                support_nullity=geom["support_nullity"],
                planted_rank_increment=result["rank_A"] - unplanted,
                open_obligations=tr.CLOSURE_HYPOTHESES, charted=True)
