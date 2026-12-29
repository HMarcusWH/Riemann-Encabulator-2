"""Replay the source-to-page maps and compare independent solver witnesses.

Integer maps are target rows per degree. Rational maps are ambient columns.
Only the registered indexed couple receives a Boardman theorem conclusion.
"""
from collections import Counter
from itertools import accumulate

FORMAT = "encabulator/solver-goal-v1"


def _leaf(c, pair, expected):
    c.fields(pair, "goal evidence")
    c.same(pair["goal"], expected)
    conclusion = c.solver_leaf(expected, pair["evidence"])
    return conclusion, pair["evidence"]["result"]["proof"]


def _ranks(c, pair, complex_, filtration):
    expected = dict(format=FORMAT, kind="spectral.page_ranks", method="filtered_page_ranks",
                    ring="Q", complex=complex_, filtration=filtration)
    return _leaf(c, pair, expected)


def _at(schedule, r):
    # A reduced complex may already be stationary at E0.
    conclusion, proof = schedule
    r = min(r, conclusion["stable_from"])
    _, dim, rank = conclusion["pages"][r]
    cells = {(p, q): (d, out) for i, p, q, d, out in proof["cells"] if i == r and d}
    return dim, rank, cells


def _ambient(matrices, source, target, shift):
    """Embed the already-verified degreewise matrices as rational columns."""
    offsets = list(accumulate(map(len, target), initial=0))
    columns = []
    for j, group in enumerate(source):
        for i in range(len(group)):
            col = ["0"] * offsets[-1]
            if j < len(matrices):
                a, b = offsets[j + shift:j + shift + 2]
                col[a:b] = [row[i] for row in matrices[j]]
            columns.append(col)
    return columns


def _levels(subject, n):
    def flat(groups):
        return [v for group in groups for v in group]

    base = flat(subject["weights"])
    family = subject["index"]
    if n == 0:
        return base
    if "head" not in family:
        return [a + n*b + abs(n)*d for a, b, d in
                zip(base, flat(family["linear"]), flat(family["absolute"]), strict=True)]
    head = family["head"]
    radius = len(head) // 2
    if abs(n) <= radius:
        return flat(head[2*abs(n) - (2 if n > 0 else 1)])
    t = abs(n) - radius - 1
    terms = [flat(x) for x in family["positive" if n > 0 else "negative"]]
    return [sum(a * t**i for i, a in enumerate(column)) for column in zip(*terms, strict=True)]


def _schur_schedule(c, pair, s, n):
    groups = s["weights"]
    degrees = [j for j, group in enumerate(groups) for _ in group]
    d = _ambient(s["differentials"], groups, groups, 1)
    complex_ = dict(grading="cochain", degrees=degrees, d=d)
    return _ranks(c, pair, complex_, _levels(s, n))


def _induce(c, pair, src, dst, matrix, before, page=1):
    goal = dict(format=FORMAT, kind="spectral.page", method="filtered_lifts",
                ring="Q", page=page, complex=src["complex"], filtration=src["filtration"],
                target=dict(complex=dst["complex"], filtration=dst["filtration"]), map=matrix)
    claim, proof = _leaf(c, pair, goal)
    d, rank, _ = _at(before, page)
    c.same([claim[k] for k in ("map_rank", "dimension", "d_rank", "next_dimension")],
           [d, d, rank, _at(before, page+1)[0]])
    return proof["comparison"]


def _inverse(c, u, v, n):
    left, right = c.columns(u, n, n), c.columns(v, n, n)
    c.need(all(len(m) == n and all(len(col) == n for col in m)
               for m in (left, right)), "wrong induced map shape")
    for j, col in enumerate(left):
        for i in range(n):
            c.need(sum(col[k] * right[k][i] for k in range(n)) == int(i == j),
                   "induced maps are not inverse")


def _schur(c, data, result, page=1, prepared=None):
    c.fields(data, "source block")
    c.fields(result, "schur pages reduced_pages projection inclusion summary")
    proof = result["schur"]
    c.fields(proof, "root response contraction")
    s = data["source"]
    n = c.integer(data["block"], -1_000_000, 1_000_000)
    c.need(s["index"] is not None or n == 0, "finite source has only block zero")
    c.need(sum(map(len, s["weights"])) <= 12, "finite page support")
    # Rebuild the Smith transforms, integral obstruction, filtered chain
    # homotopy and reduced *symbolic* weights before selecting any block.
    root, compressed = prepared or c.load("check_integral_schur").check(s, proof, 4096, 10_000_000)
    reduced, count = root["reduced"], root["cancelled"]
    before = _schur_schedule(c, result["pages"], s, n)
    after = _schur_schedule(c, result["reduced_pages"], reduced, n)
    dim, rank, _ = _at(after, 0)
    c.same(_at(before, 0)[:2], [dim + 2*count, rank + count])
    end = max(1, before[0]["stable_from"])
    c.same(max(1, after[0]["stable_from"]), end)
    for r in range(1, end + 1):
        c.need(_at(before, r) == _at(after, r), "different ranks after cancellation")
    original, small = result["pages"]["goal"], result["reduced_pages"]["goal"]
    u, v = s["weights"], reduced["weights"]
    maps = proof["contraction"]
    projection = _induce(c, result["projection"], original, small,
                         _ambient(maps["projection"], u, v, 0), before, page)
    inclusion = _induce(c, result["inclusion"], small, original,
                        _ambient(maps["inclusion"], v, u, 0), after, page)
    for r, key in enumerate(("page", "next"), page):
        _inverse(c, projection[key], inclusion[key], _at(before, r)[0])
    c.same(result["summary"], dict(scope="selected_rational_block", block=n, cancelled=count,
           status="compressed" if compressed else "no_cancellation",
           integral_member=root["image_member"], from_page=1,
           stable_dimension=before[0]["stable_dimension"]))


def compare_tower(g, ranks, result, common):
    """Reuse a previously replayed schedule after checking the exact block."""
    c = common
    c.fields(result, "tower summary")
    c.need(g["method"] in ("boardman_half", "boardman_whole"), "translated tower required")
    c.same(ranks["goal"]["complex"], g["complex"])
    c.same(ranks["goal"]["filtration"], g["filtration"])
    evidence = ranks["evidence"]["result"]
    schedule = evidence["conclusion"], evidence["proof"]
    claim, proof = _leaf(c, result["tower"], g)
    stable = schedule[0]["stable_from"]
    h = len(proof["block"]["cohomology"])
    c.need(stable <= claim["uniform_stable_by"] and h == schedule[0]["stable_dimension"],
           "wrong translated stable comparison")
    for r, basis in ((1, proof["cycle_tower"]["E1"]), (stable, proof["block"]["stable"])):
        cells = _at(schedule, r)[2]
        c.need(Counter(map(tuple, basis["bidegrees"])) == {k: v[0] for k, v in cells.items()},
               "incorrect tower bidegrees")
    if g.get("compute_W"):
        rows = [[x["level"], x["dimensions"]] for x in proof["whole_plane"]["towers"]]
        c.same(schedule[1]["block_8_7"], rows)
    c.same(result["summary"], dict(scope="translated_tower", index_set=proof["index_set"],
           stable_from=stable, stable_dimension=h, translated_strong=claim["translated_strong"],
           boardman_applied=claim["boardman_applied"], RE_infty_zero=claim["RE_infty_zero"],
           W_zero=claim.get("W_zero"), obligations=proof["obligations"]))


def _tower(c, data, result):
    c.fields(data, "tower")
    c.fields(result, "tower pages summary")
    g = data["tower"]
    _ranks(c, result["pages"], g["complex"], g["filtration"])
    compare_tower(g, result["pages"], dict(tower=result["tower"], summary=result["summary"]), c)


def _family(c, data, result):
    c.fields(data, "source block route")
    c.fields(result, "boardman pages summary")
    s, route = data["source"], data["route"]
    n = c.integer(data["block"], -16, 7)
    formal = c.load("check_composition_formal")
    couple = formal.indexed_couple()
    # Descriptor validation binds the two presentations. This is not a
    # substitute for the Lean composition check on the source family.
    formal.validate(s, couple, "colimit", "8.2", route)
    degrees = [a + b*n for a, b in s["degrees"]]
    levels = [a + b*n + d*abs(n) for a, b, d in s["levels"]]
    d = [list(map(str, column)) for column in zip(*s["differential"], strict=True)]
    complex_ = dict(grading="cochain", degrees=degrees, d=d)
    ranks = _ranks(c, result["pages"], complex_, levels)

    first, k = (0, n) if n >= 0 else (2, -n - 1)
    finite, ray = couple["bars"][first:first+2]

    def value(terms):
        return sum(a * k**i for i, a in enumerate(terms))

    c.same([value(finite["degree"]), value(finite["left"]), value(finite["right"])],
           [degrees[1], levels[0] + 1, levels[1]])
    c.same([value(ray["degree"]), ray["left"], value(ray["right"])],
           [degrees[2], None, levels[2]])
    r = 1 + abs(n)
    c.same(ranks[0]["stable_from"], r + 1)
    c.same(ranks[0]["stable_dimension"], 1)
    c.same(ranks[0]["pages"], [[i, 3, int(i == r)] for i in range(r + 1)] + [[r + 1, 1, 0]])
    c.need(_at(ranks, r)[2][n, n] == (1, 1) and _at(ranks, r+1)[2] == {(n, n+1): (1, 0)},
           "family differential or survivor differs from bars")

    goal = dict(format=FORMAT, kind="convergence.strong", method="convergence_boardman",
                data=dict(couple=couple, theorem="8.2", obstruction=route, target="colimit"))
    claim, _ = _leaf(c, result["boardman"], goal)
    c.same([claim[x] for x in ("scope", "boardman_applied", "strong_convergence", "obstruction_route")],
           ["all_degrees_of_input_family", True, True, route])
    c.same(result["summary"], dict(scope="selected_block_and_registered_couple", block=n,
           parameter=k, bar_indices=[first, first+1], differential_page=r, stable_from=r+1,
           stable_dimension=1, couple_strong=True, source_transfer="requires_formal_composition"))


def check(op, data, result, common):
    try:
        verify = {"schur_pages": _schur, "boardman_pages": _tower, "family_pages": _family}
        verify[op](common, data, result)
    except (KeyError, TypeError, IndexError, ArithmeticError, AssertionError, AttributeError) as exc:
        raise ValueError(f"invalid page comparison: {exc}") from exc
