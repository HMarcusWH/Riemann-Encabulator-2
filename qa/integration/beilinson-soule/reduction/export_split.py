"""Export a split window of the weight-3 torus model as a batch reduction (issue #52, M1).

Run with the research repository's environment (python-flint 0.9.0 for its imports):

    python -B qa/integration/beilinson-soule/reduction/export_split.py RESEARCH_ROOT MODS WINDOW RELATION_WINDOW \
        --tag TAG [--out DIR] [--commit SHA] [--literal]

RESEARCH_ROOT is a checkout or archive of HMarcusWH/beilinson-soule-encabulator. The
reference command `roadmap/w3torus.py split 2,0 1 2` prints 15 split symbols and 5
not reached; this script extracts the same data from `split_reach` **before**
`_sparse_basis` or `project`:

* the targets, one unit column per split symbol on the lines through P, in the
  order `split_reach` collects them (lines sorted by c, then symbol order);
* the relations, one column per admissible instance of E in the relation window,
  restricting the eight input labels and never their pair sums;
* the rows: the union of target and relation rows after the declared reductions
  (degree one dropped, the three-term sum eliminated by `_split_coordinates`),
  frozen in sorted repr order.

It writes S.json and T.json in sparse-matrix-v1 form, and a case manifest that binds
the field, the window, the row labels, every column's origin (the quad and the
original e_column before reduction) and the target order, so the replay can expand
everything back to original symbols. It does not run any linear algebra.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sparse_columns  # noqa: E402

CASE_FORMAT = "encabulator/reduction-case-v1"
SOURCES = ("roadmap/w3torus.py", "roadmap/w3local.py")


def wire(value):
    """JSON form of a research label: tuples become lists."""
    if isinstance(value, tuple):
        return [wire(v) for v in value]
    return value


def extract(T, G, Grel):
    """The data of split_reach(G, Grel) before any elimination."""
    if G.mods != Grel.mods or G.window > Grel.window:
        raise ValueError("the relation window must contain the inner window")
    lines = {}
    for k in T.symbols(G):
        (x, y), z = k
        if T.P not in (x, y, z) and not T.is_degree_one(G, k):
            lines.setdefault(G.add(*x[1:]), []).append(k)
    targets = [k for c in sorted(lines) for k in lines[c]]
    relations = []
    for quad in T.product(Grel.elements(), repeat=4):
        if T.valid(Grel, *quad):
            pts = T.e_points(Grel, *quad)
            if Grel.inside(*pts.values()):
                relations.append((quad, pts, dict(T.e_column(Grel, pts))))
    reduced_targets = [T._split_coordinates(Grel, {k: 1}) for k in targets]
    reduced_relations = [T._split_coordinates(Grel, col) for _, _, col in relations]
    rows = sorted({r for col in reduced_targets + reduced_relations for r in col}, key=repr)
    return targets, relations, reduced_targets, reduced_relations, rows


def literal(T, G, Grel):
    """The literal presentation of tests/test_plan.py test_w3_exterior_terms.

    Rows are original symbols other than degree one, including exterior pair sums.
    Relations are the instances of E with degree-one symbols dropped, then the
    three-term sum on every triangle met. Targets are the split symbols of G.
    """
    inner = [k for k in T.symbols(G) if T.P not in (*k[0], k[1]) and not T.is_degree_one(G, k)]
    names = set(inner)
    cols = []
    for q in T.product(Grel.elements(), repeat=4):
        if not T.valid(Grel, *q):
            continue
        pts = T.e_points(Grel, *q)
        if not Grel.inside(*pts.values()):
            continue
        col = {k: v for k, v in T.e_column(Grel, pts).items() if not T.is_degree_one(Grel, k)}
        names.update(col)
        cols.append(col)
    triples = {tuple(sorted((*k[0], k[1]), key=repr)) for k in names}
    for x, y, z in sorted(triples, key=repr):
        col = {T.symbol_key(x, y, z): 1, T.symbol_key(y, z, x): 1, T.symbol_key(z, x, y): 1}
        cols.append(col)
        names.update(col)
    rows = sorted(names, key=repr)
    return inner, cols, rows


def main_literal(a, research, out, commit, T):
    mods = [int(x) for x in a.mods.split(",")]
    G, Grel = T.Group(mods, a.window), T.Group(mods, a.relation_window)
    inner, cols, rows = literal(T, G, Grel)
    stem = f"literal-{a.tag}"
    S = sparse_columns.write(out / f"{stem}-S.json", rows, cols)
    Tm = sparse_columns.write(out / f"{stem}-T.json", rows, [{k: 1} for k in inner])
    case = {"format": CASE_FORMAT, "case": stem,
            "source": {"repository": "HMarcusWH/beilinson-soule-encabulator", "commit": commit,
                       "generator": "tests/test_plan.py test_w3_exterior_terms, literal matrix",
                       "arguments": ["literal", a.mods, str(a.window), str(a.relation_window)],
                       "files": {p: hashlib.sha256((research / p).read_bytes()).hexdigest()
                                 for p in SOURCES + ("tests/test_plan.py",)}},
            "coefficient_field": "Q", "group": {"mods": mods, "window": a.window,
                                                "relation_window": a.relation_window},
            "row_labels": [wire(r) for r in rows], "targets": [wire(k) for k in inner], "S": S, "T": Tm}
    (out / f"{stem}-case.json").write_text(json.dumps(case, separators=(",", ":"), sort_keys=True) + "\n")
    print(json.dumps({"case": stem, "S": S, "T": Tm}))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("research")
    ap.add_argument("mods")
    ap.add_argument("window", type=int)
    ap.add_argument("relation_window", type=int)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", default=str(HERE))
    ap.add_argument("--commit", help="the research commit, when RESEARCH_ROOT is an archive without .git")
    ap.add_argument("--literal", action="store_true",
                    help="export the literal presentation of test_w3_exterior_terms instead")
    a = ap.parse_args(argv)
    research, out = Path(a.research).resolve(), Path(a.out).resolve()
    commit = a.commit or subprocess.run(["git", "-C", research, "rev-parse", "HEAD"], capture_output=True,
                                        text=True, check=True).stdout.strip()
    sys.path.insert(0, str(research / "roadmap"))
    import w3torus as T  # noqa: E402
    if a.literal:
        return main_literal(a, research, out, commit, T)
    mods = [int(x) for x in a.mods.split(",")]
    G, Grel = T.Group(mods, a.window), T.Group(mods, a.relation_window)
    targets, relations, reduced_targets, reduced_relations, rows = extract(T, G, Grel)
    stem = f"split-{a.tag}"
    S = sparse_columns.write(out / f"{stem}-S.json", rows, reduced_relations)
    Tm = sparse_columns.write(out / f"{stem}-T.json", rows, reduced_targets)
    symbols = sorted({k for _, _, col in relations for k in col} | set(targets), key=repr)
    number = {k: i for i, k in enumerate(symbols)}
    case = {
        "format": CASE_FORMAT,
        "case": stem,
        "source": {"repository": "HMarcusWH/beilinson-soule-encabulator", "commit": commit,
                   "generator": "roadmap/w3torus.py split_reach, extracted before _sparse_basis",
                   "arguments": ["split", a.mods, str(a.window), str(a.relation_window)],
                   "files": {p: hashlib.sha256((research / p).read_bytes()).hexdigest() for p in SOURCES}},
        "field_of_definition": "a field whose base-point-free lines contain irreducible points; "
                               "torus model of weight 3, t-degree <= 2, centred at an irreducible quadratic P",
        "coefficient_field": "Q",
        "group": {"mods": mods, "window": a.window, "relation_window": a.relation_window,
                  "zero": list(G.zero()), "P": T.P},
        "window": "relations restrict the eight input labels to the relation window, never their pair sums",
        "projection": {"name": "split_coordinates",
                       "rule": "drop degree-one symbols; on each triangle sorted by repr, the symbol whose "
                               "third vertex is position 0 or 1 maps to that row, position 2 maps to minus both"},
        "lower_terms": "degree-one symbols and the three-term sum on each triangle, eliminated by the projection",
        "action": None,
        "filtration": None,
        "row_labels": [wire(r) for r in rows],
        "symbols": [wire(k) for k in symbols],
        "targets": [number[k] for k in targets],
        "relations": [{"quad": wire(q), "points": {n: wire(p) for n, p in pts.items()},
                       "column": sorted([number[k], v] for k, v in col.items() if v)}
                      for q, pts, col in relations],
        "S": S, "T": Tm,
    }
    (out / f"{stem}-case.json").write_text(json.dumps(case, separators=(",", ":"), sort_keys=True) + "\n")
    reference = T.split_reach(G, Grel)
    print(json.dumps({"case": stem, "S": S, "T": Tm, "reference": reference}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
