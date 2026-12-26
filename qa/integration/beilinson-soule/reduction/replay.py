"""Replay a split-window reduction and reconstruct it in original symbols (issue #52, M1).

Standard library only, with verification/check_linear.py for the linear certificate.

    python3 -IB qa/integration/beilinson-soule/reduction/replay.py CASE CERTIFICATE S T [--manifest MANIFEST]

Two levels of evidence are checked separately:

1. **The linear certificate.** `check_linear.check` replays the `reduce` document
   against the supplied S and T: Y S = 0, Y U = I and T = S X + U C on every row.
2. **The case.** The case document binds the field, window, row labels, column
   origins and target order. With `--manifest`, the S and T digests, shapes and
   source pin must equal the independently supplied manifest entry, so a
   certificate for a cropped or mutated problem is rejected even when it replays.

The reconstruction then works in the original symbol space, before the declared
reductions. It recomputes the projection (degree one dropped, three-term sums
eliminated) from the labels and checks that it gives exactly S and T. It
re-derives the eight points of every relation from its quad and checks
admissibility and completeness in the relation window, restricting labels and
never their pair sums. For each target it expands T = S X + U C back to original
symbols and recovers the degree-one and three-term corrections, requiring exact
cancellation on all original rows. For each dual row it composes Y with the
projection and rechecks every original relation column and the target pairings.

The original e_column of each quad is taken from the export. Regenerating it from
the quad needs the research tables of E and stays an upstream check.
"""
import argparse
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "verification"))
import check_linear  # noqa: E402

CASE_FORMAT = "encabulator/reduction-case-v1"


class CaseRejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise CaseRejected(why)


def tupled(value):
    return tuple(tupled(v) for v in value) if isinstance(value, list) else value


# ----------------------------------------------------------------- the projection
def degree_one(case, key):
    """Every vertex is a pair containing the identity (t = infinity)."""
    P, zero = case["group"]["P"], tuple(case["group"]["zero"])
    (x, y), z = key
    return all(v != P and zero in v[1:] for v in (x, y, z))


def project(case, column):
    """The split coordinates of an original column {symbol key: coefficient}."""
    out = {}
    for key, value in column.items():
        if degree_one(case, key):
            continue
        (x, y), z = key
        tri = tuple(sorted((x, y, z), key=repr))
        i = tri.index(z)
        for row, sign in (((tri, 0), -1), ((tri, 1), -1)) if i == 2 else (((tri, i), 1),):
            out[row] = out.get(row, 0) + sign * value
    return {k: v for k, v in out.items() if v}


def triangle_keys(tri):
    """The three symbol keys of a triangle, one per choice of the third vertex."""
    a, b, c = tri
    pair = lambda u, v: tuple(sorted((u, v), key=repr))  # noqa: E731
    return [(pair(b, c), a), (pair(a, c), b), (pair(a, b), c)]


# ----------------------------------------------------------------- admissibility
class Group:
    def __init__(self, mods, window):
        self.mods, self.window = tuple(mods), window

    def norm(self, a):
        return tuple(x % n if n else x for x, n in zip(a, self.mods))

    def add(self, *xs):
        return self.norm(tuple(sum(c) for c in zip(*xs)))

    def sub(self, a, b):
        return self.add(a, self.norm(tuple(-x for x in b)))

    def elements(self):
        return list(product(*[range(n) if n else range(-self.window, self.window + 1) for n in self.mods]))

    def inside(self, *xs):
        return all(abs(x) <= self.window for a in xs for x, n in zip(a, self.mods) if not n)


def points(G, pi, p0, p1, q5):
    """The eight labels of an instance of E, as in roadmap/w3local.py e_points."""
    return {"pi": pi, "p0": p0, "p1": p1, "q1": G.sub(G.add(p1, q5), pi), "q2": G.sub(G.add(p0, pi), p1),
            "q3": G.sub(G.add(p0, p0), p1), "q4": G.sub(G.add(p0, q5), pi), "q5": q5}


def valid(G, pi, p0, p1, q5):
    s = G.add(p1, q5)
    return len({pi, p0, p1}) == 3 and q5 != pi and s != G.add(pi, pi) and s != G.add(pi, p0)


# ----------------------------------------------------------------- the checks
def bind(case, certificate, S_doc, T_doc, expected=None):
    """Check the case document and its binding to the certificate and inputs."""
    require(case.get("format") == CASE_FORMAT, "unsupported case format")
    require(case.get("coefficient_field") == "Q", "reductions are certified over Q")
    S, T = check_linear.Matrix(S_doc), check_linear.Matrix(T_doc)
    require(S.digest() == case["S"]["sha256"] and T.digest() == case["T"]["sha256"],
            "S or T differs from the case document")
    require(certificate.get("S_sha256") == S.digest() and certificate.get("T_sha256") == T.digest(),
            "the certificate names other inputs")
    if expected is not None:
        for key in ("S", "T"):
            for field in ("rows", "columns", "nonzeros", "sha256"):
                require(case[key][field] == expected[key][field],
                        f"{key} {field} differs from the independently supplied case")
        require(case["source"]["commit"] == expected["source"]["commit"]
                and case["source"]["arguments"] == expected["source"]["arguments"],
                "the case comes from another source or window")
    require(len(case["row_labels"]) == S.rows == T.rows, "row labels and matrices differ in length")
    require(len(case["relations"]) == S.columns and len(case["targets"]) == T.columns,
            "column origins and matrices differ in length")
    return S, T


def regenerate(case, S, T):
    """Recompute S and T from the original columns and check admissibility and completeness."""
    rows = [(tupled(t), i) for t, i in case["row_labels"]]
    require(rows == sorted(set(rows), key=repr), "row labels must be distinct in frozen repr order")
    position = {r: k for k, r in enumerate(rows)}
    symbols = [tupled(k) for k in case["symbols"]]
    require(len(set(symbols)) == len(symbols), "symbols repeat")

    def columns(originals):
        out = []
        for col in originals:
            reduced = project(case, col)
            require(all(r in position for r in reduced), "a column leaves the frozen rows")
            out.append({position[r]: v for r, v in reduced.items()})
        return out

    def matrix_columns(m):
        out = [dict() for _ in range(m.columns)]
        for i, j, v in m.entries:
            out[j][i] = v
        return out

    originals = [{symbols[s]: Fraction(v) for s, v in r["column"]} for r in case["relations"]]
    targets = [{symbols[s]: Fraction(1)} for s in case["targets"]]
    require(columns(originals) == matrix_columns(S), "the projection of the relations differs from S")
    require(columns(targets) == matrix_columns(T), "the projection of the targets differs from T")
    g = case["group"]
    Grel = Group(g["mods"], g["relation_window"])
    seen = []
    for r in case["relations"]:
        quad = tupled(r["quad"])
        pts = points(Grel, *quad)
        require({k: tupled(v) for k, v in r["points"].items()} == pts, "the points do not follow from the quad")
        require(valid(Grel, *quad) and Grel.inside(*pts.values()), "an inadmissible instance")
        seen.append(quad)
    admissible = [q for q in product(Grel.elements(), repeat=4)
                  if valid(Grel, *q) and Grel.inside(*points(Grel, *q).values())]
    require(seen == admissible, "the relations are not exactly the admissible instances in the window")
    return symbols, originals, targets


def reconstruct(case, body, symbols, originals, targets):
    """Expand the reduction to original symbols, with corrections, and pull back each dual row."""
    selected = body["I"]
    X, C, Y = (check_linear.Matrix(body[k]) for k in ("X", "C", "Y"))
    x_cols, c_cols = check_linear.by_column(X), check_linear.by_column(C)
    corrections = []
    for j, target in enumerate(targets):
        rest = dict(target)
        for k, a in x_cols.get(j, ()):
            for key, v in originals[k].items():
                rest[key] = rest.get(key, 0) - a * v
        for l, a in c_cols.get(j, ()):
            for key, v in targets[selected[l]].items():
                rest[key] = rest.get(key, 0) - a * v
        rest = {k: v for k, v in rest.items() if v}
        degree = {k: v for k, v in rest.items() if degree_one(case, k)}
        three = {}
        for key, v in rest.items():
            if key not in degree:
                (x, y), z = key
                tri = tuple(sorted((x, y, z), key=repr))
                three.setdefault(tri, set()).add(v)
        total = dict(rest)
        for key, v in degree.items():
            total[key] -= v
        for tri, values in three.items():
            require(len(values) == 1, f"target {j}: the remainder is not a three-term multiple on {tri}")
            c = next(iter(values))
            for key in triangle_keys(tri):
                total[key] = total.get(key, 0) - c
        require(not any(total.values()), f"target {j}: no exact cancellation on the original rows")
        corrections.append({"degree_one": len(degree), "three_term": len(three)})
    rows = [(tupled(t), i) for t, i in case["row_labels"]]
    position = {r: k for k, r in enumerate(rows)}
    pullbacks = []
    for r, row in enumerate(Y.by_row):
        y = dict(row)

        def value(column):
            return sum((y.get(position[k], 0) * v for k, v in project(case, column).items()), Fraction(0))

        require(all(value(col) == 0 for col in originals), f"dual row {r} pairs with an original relation")
        tris = {tuple(sorted((*k[0], k[1]), key=repr)) for k in symbols}
        require(all(value({k: 1 for k in triangle_keys(t)}) == 0 for t in tris),
                f"dual row {r} pairs with a three-term relation")
        require(all(value({k: 1}) == 0 for k in symbols if degree_one(case, k)),
                f"dual row {r} pairs with a degree-one symbol")
        pairing = [value(t) for t in targets]
        require([pairing[s] for s in selected] == [Fraction(int(l == r)) for l in range(len(selected))],
                f"dual row {r} is not dual to the representatives")
        pullbacks.append(sum(1 for p in pairing if p))
    return corrections, pullbacks


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("case")
    ap.add_argument("certificate")
    ap.add_argument("S")
    ap.add_argument("T")
    ap.add_argument("--manifest", help="manifest.json holding the independently supplied case")
    a = ap.parse_args(argv)
    load = lambda p: json.loads(Path(p).read_bytes())  # noqa: E731
    case, cert, S_doc, T_doc = load(a.case), load(a.certificate), load(a.S), load(a.T)
    expected = None
    if a.manifest:
        entries = {c["id"]: c for c in load(a.manifest)["cases"]}
        require(case["case"] in entries, "the manifest has no such case")
        expected = entries[case["case"]]
    try:
        S, T = bind(case, cert, S_doc, T_doc, expected)
        linear = check_linear.check(cert, matrix=S_doc, second=T_doc)
        symbols, originals, targets = regenerate(case, S, T)
        corrections, pullbacks = reconstruct(case, cert["certificate"], symbols, originals, targets)
    except (CaseRejected, check_linear.Rejected, KeyError, TypeError) as error:
        print(json.dumps({"error": f"case rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps({"case": case["case"], "checked": True, "linear": linear,
                      "relations": len(originals), "targets": len(targets), "symbols": len(symbols),
                      "expanded_targets": len(corrections),
                      "degree_one_corrections": sum(c["degree_one"] for c in corrections),
                      "three_term_corrections": sum(c["three_term"] for c in corrections),
                      "dual_rows_pulled_back": len(pullbacks), "independent_manifest": expected is not None},
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
