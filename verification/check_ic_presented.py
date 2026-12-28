"""Replay maps of finitely presented abelian groups using only exact integer identities.

No Smith search, solver or producer imports. Descent, projected syzygies,
section lifts, quotient pivots and ALL claimed group invariants are checked.
"""
import json
from math import prod


def need(test, message):
    if not test:
        raise ValueError(message)


def fields(obj, keys):
    need(type(obj) is dict and obj.keys() == set(keys.split()), "missing or extra presented-map field")


def array(v, n):
    need(type(v) is list and len(v) == n, "presented-map array shape")
    return v


def scalar(v, bits=4096):
    need(type(v) is str and 0 < len(v) <= 1 + (bits * 30103 // 100000 + 1), "integer encoding")
    x = int(v)
    need(str(x) == v and x.bit_length() <= bits, "noncanonical or oversized integer")
    return x


def vector(v, n, bits=4096):
    return [scalar(x, bits) for x in array(v, n)]


def rows(a, m, n):
    return [vector(row, n) for row in array(a, m)]


def input_matrix(a):
    need(type(a) is list and 1 <= len(a) <= 6, "ambient rank outside 1..6")
    need(type(a[0]) is list and len(a[0]) <= 6, "too many columns")
    return [vector(row, len(a[0]), 256) for row in a]


def validate(subject):
    """Check admission. Descent of the map is an additional obligation during replay."""
    fields(subject, "kind source_relations target_relations map rhs objective")
    need(subject["kind"] == "presented_map" and subject["objective"] in ("member", "primitive", "section"),
         "unknown presentation or objective")
    p, q, f = (input_matrix(subject[key]) for key in ("source_relations", "target_relations", "map"))
    need((len(f), len(f[0])) == (len(q), len(p)), "map shape")
    return p, q, f, vector(subject["rhs"], len(q), 256)


def col(a, j):
    return [row[j] for row in a]


def dot(row, v):
    return sum(x * y for x, y in zip(row, v, strict=True))


def apply(a, v):
    return [dot(row, v) for row in a]


def multiply(a, b, width):
    columns = [col(b, j) for j in range(width)]
    return [[dot(row, v) for v in columns] for row in a]


def diagonal(m, n, values):
    return [[values[i] if i == j and i < len(values) else 0 for j in range(n)] for i in range(m)]


def smith(a, width, proof):
    fields(proof, "u v u_inverse v_inverse diagonal")
    m, n = len(a), width
    u, ui = (rows(proof[k], m, m) for k in ("u", "u_inverse"))
    v, vi = (rows(proof[k], n, n) for k in ("v", "v_inverse"))
    for t, ti, d in ((u, ui, m), (v, vi, n)):
        need(multiply(t, ti, d) == diagonal(d, d, [1] * d) == multiply(ti, t, d),
             "Smith coordinate change lacks an inverse")
    raw = proof["diagonal"]
    need(type(raw) is list and len(raw) <= min(m, n), "too many Smith invariants")
    ds = vector(raw, len(raw))
    need(all(x > 0 for x in ds) and all(y % x == 0 for x, y in zip(ds, ds[1:])),
         "invalid Smith divisibility")
    need(multiply(multiply(u, a, n), v, n) == diagonal(m, n, ds), "invalid Smith equation")
    return ds, ui, v, vi


def group(rank, ds):
    return {"free_rank": rank - len(ds), "torsion": [str(d) for d in ds if d != 1]}


def response(a, b, proof):
    """Check either Ax=b or a separating integral character to Z or Z/d."""
    need(type(proof) is dict, "missing response")
    if "solution" in proof:
        fields(proof, "solution")
        need(apply(a, vector(proof["solution"], len(a[0]))) == b, "invalid response")
        return True
    fields(proof, "row modulus")
    y, d = vector(proof["row"], len(b)), scalar(proof["modulus"])
    need(d == 0 or d >= 2, "invalid separator modulus")

    def annihilates(x):
        z = dot(y, x)
        return z % d == 0 if d else z == 0

    need(all(annihilates(c) for c in zip(*a, strict=True)) and not annihilates(b), "invalid separator")
    return False


def retained(f, q, trace):
    n = len(f[0])
    keep = list(range(n))
    for j, evidence in zip(reversed(range(n)), array(trace, n), strict=True):
        others = [i for i in keep if i != j]
        a = [[row[i] for i in others] + rel for row, rel in zip(f, q, strict=True)]
        if response(a, col(f, j), evidence):
            keep = others
    return keep


def section(f, p, q, ds, ui, trace):
    n, m, k, h = len(p), len(q), len(p[0]), len(q[0])
    # Each free/cyclic generator y=U^-1 e_j requires x with Fx=y mod Q
    # and d_j x=0 mod P. A separate lift of y alone would be insufficient.
    all_lift = True
    for j, proof in enumerate(array(trace, m)):
        d = ds[j] if j < len(ds) else 0
        a = [row + rel + [0] * k for row, rel in zip(f, q, strict=True)]
        a += [v + [0] * h + rel for v, rel in zip(diagonal(n, n, [d] * n), p, strict=True)]
        all_lift &= response(a, col(ui, j) + [0] * n, proof)
    return all_lift


def check(subject, certificate):
    """Recover every mathematical conclusion from the input and witness."""
    p, q, f, rhs = validate(subject)
    n, m, k, h = len(p), len(q), len(p[0]), len(q[0])
    fields(certificate, "conclusion witness")
    w = certificate["witness"]
    fields(w, "source target augmented descent response kernel_generators kernel_relations "
              "kernel image reverse_deletion section_lifts")
    source = smith(p, k, w["source"])[0]
    target, ui, vq, _ = smith(q, h, w["target"])
    a = [row + rel for row, rel in zip(f, q, strict=True)]
    ds, _, v, vi = smith(a, n + h, w["augmented"])
    r = len(ds)
    member = response(a, rhs, w["response"])
    relations = []
    for j, proof in enumerate(array(w["descent"], k)):
        x, y = col(p, j), vector(proof, h)
        need(apply(f, x) == apply(q, y), "map fails to respect a source relation")
        relations.append(x + [-t for t in y])
    # A vector in ker[F Q] projects to zero in the source exactly when its
    # source part is a relation. Subtract the certified lift of that relation.
    # The remainder is (0,z), z in ker Q, including all redundant relations.
    relations += [[0] * n + col(vq, j) for j in range(len(target), h)]
    generators = [row[r:] for row in v[:n]]
    need(generators == rows(w["kernel_generators"], n, n + h - r), "wrong projected kernel")
    coords = [apply(vi, x) for x in relations]
    need(all(not any(x[:r]) for x in coords), "relation outside augmented kernel")
    kp = [col(coords, j) for j in range(r, n + h)]
    need(kp == rows(w["kernel_relations"], len(kp), len(relations)), "wrong kernel presentation")
    kernel = smith(kp, len(relations), w["kernel"])[0]
    # The source relations already lie in the lifted kernel. Hence its
    # projection presents the actual quotient of the source by the kernel.
    image = smith(generators, n + h - r, w["image"])[0]
    pivots = retained(f, q, w["reverse_deletion"])
    split = section(f, p, q, target, ui, w["section_lifts"])
    primitive = all(d == 1 for d in ds)
    onto = primitive and r == m
    objective = subject["objective"]
    met = {"member": member, "primitive": primitive, "section": split}[objective]
    answer = dict(status="certified" if met else "obstructed", objective=objective,
                  source=group(n, source), target=group(m, target), kernel=group(n + h - r, kernel),
                  image=group(n, image), cokernel=group(m, ds),
                  image_index=str(prod(ds)) if r == m else None, member=member, primitive=primitive,
                  surjective=onto, section_exists=split, retained_columns=pivots,
                  section_status="split" if split else "nonsplit" if onto else "not_surjective")
    # JSON comparison distinguishes booleans from integers even in nested fields.
    need(json.dumps(answer, sort_keys=True) == json.dumps(certificate["conclusion"], sort_keys=True),
         "presented conclusion differs from independently checked result")
    return answer
