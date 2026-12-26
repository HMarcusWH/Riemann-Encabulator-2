"""Build the batch-reduction fixtures and their manifest (issue #52, M0/M1).

    python3 -B qa/integration/beilinson-soule/reduction/build.py --linear PATH/encabulator-linear \
        [--research RESEARCH_ROOT --commit SHA] [--out DIR]

Writes small cases, two graph cases, the whole-kernel cases and, with a research
checkout or archive at the pinned commit, the split windows and the literal
presentation. Each case gets S.json, T.json and a `reduce` certificate from the
native command; the certificate is then replayed by verification/check_linear.py.
Negative cases carry a certificate and the reason it must fail. The manifest
records shapes, nonzeros, SHA-256 digests, sources and the expected invariants:
the residual dimension and which targets reduce individually. Representatives
and witnesses are not invariants and are not pinned.

The radii-1/3 split window (881 x 4,952) is regenerated, not stored: the
manifest pins its digests and acceptance.py reruns it.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "verification")]
import check_linear  # noqa: E402
import sparse_columns  # noqa: E402

PIN = "e639d12716cb8626b615a9c94b430b1246593dbd"
FORMAT = "encabulator/reduction-fixtures-v1"
KERNEL_CASES = ("local-c4", "local-c6", "w3-deg2-F2")


def dense_case(out, case_id, rows, S, T, note):
    """A case from dense columns over rows 0..rows-1."""
    labels = list(range(rows))
    col = lambda c: {i: v for i, v in enumerate(c) if v}  # noqa: E731
    return {"id": case_id, "kind": "small", "note": note,
            "S": sparse_columns.write(out / f"{case_id}-S.json", labels, [col(c) for c in S]),
            "T": sparse_columns.write(out / f"{case_id}-T.json", labels, [col(c) for c in T])}


def graph(edges, cycles):
    """Columns of signed edges for each cycle; checks that each is a cycle."""
    index = {e: k for k, e in enumerate(edges)}
    columns = []
    for cycle in cycles:
        col, balance = {}, {}
        for a, b in zip(cycle, cycle[1:] + cycle[:1]):
            e, sign = ((a, b), 1) if (a, b) in index else ((b, a), -1)
            col[index[e]] = col.get(index[e], 0) + sign
            balance[a] = balance.get(a, 0) - 1
            balance[b] = balance.get(b, 0) + 1
        assert not any(balance.values()), "incidence times a cycle must vanish"
        columns.append({k: v for k, v in col.items() if v})
    return columns


def graph_cases(out):
    cases = []
    # Oriented square 1-2-3-4 with diagonal 1->3; edges 12, 23, 34, 41, 13 in that order.
    edges = [(1, 2), (2, 3), (3, 4), (4, 1), (1, 3)]
    triangles = graph(edges, [[1, 2, 3], [3, 4, 1]])
    perimeter = graph(edges, [[1, 2, 3, 4]])
    labels = list(range(len(edges)))
    for case_id, S, note in (("square-diagonal", triangles, "both triangles sum to the perimeter"),
                             ("square-one-triangle", triangles[:1], "the perimeter is unreachable")):
        cases.append({"id": case_id, "kind": "graph", "note": note, "edges": [list(e) for e in edges],
                      "S": sparse_columns.write(out / f"{case_id}-S.json", labels, S),
                      "T": sparse_columns.write(out / f"{case_id}-T.json", labels, perimeter)})
    # A 3 x 3 grid of squares without its centre face: a genuine obstruction.
    vertex = lambda r, c: 4 * r + c  # noqa: E731
    edges = sorted({(vertex(r, c), vertex(r, c + 1)) for r in range(4) for c in range(3)}
                   | {(vertex(r, c), vertex(r + 1, c)) for r in range(3) for c in range(4)})
    square = lambda r, c: [vertex(r, c), vertex(r, c + 1), vertex(r + 1, c + 1), vertex(r + 1, c)]  # noqa: E731
    faces = [square(r, c) for r in range(3) for c in range(3) if (r, c) != (1, 1)]
    inner, outer = square(1, 1), [vertex(0, c) for c in range(4)] + [vertex(r, 3) for r in (1, 2, 3)] \
        + [vertex(3, c) for c in (2, 1, 0)] + [vertex(r, 0) for r in (2, 1)]
    labels = list(range(len(edges)))
    cases.append({"id": "annulus", "kind": "graph", "edges": [list(e) for e in edges],
                  "note": "targets: inner boundary, outer boundary, one face; the boundaries differ by the faces",
                  "S": sparse_columns.write(out / "annulus-S.json", labels, graph(edges, faces)),
                  "T": sparse_columns.write(out / "annulus-T.json", labels,
                                            graph(edges, [inner, outer, faces[0]]))})
    return cases


def small_cases(out):
    p = 2147483647
    return [
        dense_case(out, "exterior-row", 2, [[1, 1]], [[1, 0]],
                   "dropping the second coordinate gives the historical false zero"),
        dense_case(out, "exterior-row-closed", 2, [[1, 1], [0, 1]], [[1, 0]],
                   "appending (0,1) closes the target with coefficients (1,-1)"),
        dense_case(out, "prime-multiple", 2, [[1, p]], [[1, 0]],
                   "reduces modulo p, not over Q"),
        dense_case(out, "dual-update", 2, [], [[1, 0], [1, 1], [3, 1]],
                   "the third target has coordinates (2,1); catches a stale first dual row"),
        dense_case(out, "repeated-targets", 3, [[1, 1, 0]],
                   [[1, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 0], [Fraction(1, 2), Fraction(-2, 3), 0]],
                   "repeated, zero and dependent targets; the sum of 0 and 2 is the relation"),
        dense_case(out, "zero-ambient", 0, [[], []], [[]], "no rows"),
    ]


def run(linear, *args):
    out = subprocess.run([str(linear), *map(str, args)], capture_output=True, text=True, check=False)
    reply = json.loads(out.stdout)
    if out.returncode:
        raise RuntimeError(f"{args}: {reply}")
    return reply


def certify(linear, out, case):
    stem = case["id"]
    S, T = out / case["S"]["file"], out / case["T"]["file"]
    reply = run(linear, "reduce", S, T, "--out", out / f"{stem}-reduce.json")
    cert = json.loads((out / f"{stem}-reduce.json").read_bytes())
    replay = check_linear.check(cert, matrix=sparse_columns.load(S), second=sparse_columns.load(T))
    assert replay["residual_dimension"] == reply["residual_dimension"]
    case["certificate"] = {"file": f"{stem}-reduce.json",
                           "sha256": hashlib.sha256((out / f"{stem}-reduce.json").read_bytes()).hexdigest()}
    case["expected"] = {"residual_dimension": replay["residual_dimension"],
                        "reducible_targets": replay["reducible_targets"]}
    return cert


def negative(out, case, name, body, reason):
    """A certificate that must fail against the case's own S and T."""
    cert = json.loads((out / case["certificate"]["file"]).read_bytes())
    cert["certificate"] = body
    path = out / f"{case['id']}-{name}.json"
    path.write_text(json.dumps(cert, separators=(",", ":"), sort_keys=True) + "\n")
    try:
        check_linear.check(cert, matrix=sparse_columns.load(out / case["S"]["file"]),
                           second=sparse_columns.load(out / case["T"]["file"]))
    except check_linear.Rejected as error:
        case.setdefault("negative", []).append({"file": path.name, "reason": reason, "rejection": str(error)})
        return
    raise AssertionError(f"{path.name} was accepted")


def kernel_cases(out, research, linear):
    cases = []
    for name in KERNEL_CASES:
        for part in ("J", "S"):
            shutil.copyfile(research / f"roadmap/evidence/{name}/{part}.json", out / f"{name}-{part}.json")
        J, S = (sparse_columns.load(out / f"{name}-{p}.json") for p in ("J", "S"))
        run(linear, "kernel", out / f"{name}-J.json", "--out", out / f"{name}-kernel.json")
        kernel = json.loads((out / f"{name}-kernel.json").read_bytes())
        assert check_linear.check(kernel, matrix=J)["rank"] == J["columns"] - len(kernel["certificate"]["kernel"]["vectors"])
        basis = kernel["certificate"]["kernel"]["vectors"]
        labels = list(range(J["columns"]))
        T = sparse_columns.write(out / f"{name}-T.json", labels, [[(i, v) for i, v in z] for z in basis])
        case = {"id": name, "kind": "kernel",
                "note": "T is the certified kernel basis of J; J S = 0 and g = 0 give span S = ker J",
                "source": {"commit": PIN, "files": {f"roadmap/evidence/{name}/{p}.json":
                                                    hashlib.sha256((out / f"{name}-{p}.json").read_bytes()).hexdigest()
                                                    for p in ("J", "S")}},
                "J": {"file": f"{name}-J.json", "sha256": check_linear.Matrix(J).digest()},
                "kernel_certificate": f"{name}-kernel.json",
                "S": {"file": f"{name}-S.json", "rows": S["rows"], "columns": S["columns"],
                      "nonzeros": len(S["entries"]), "sha256": check_linear.Matrix(S).digest()},
                "T": T}
        cases.append(case)
    return cases


def split_cases(out, research, commit, linear):
    exporter = HERE / "export_split.py"
    cases = []
    for args, tag, literal in (("2,0 1 2", "r12", False), ("0,2 1 2", "r12", True)):
        cmd = [sys.executable, "-B", exporter, research, *args.split(), "--tag", tag, "--commit", commit,
               "--out", out] + (["--literal"] if literal else [])
        subprocess.run(list(map(str, cmd)), check=True, capture_output=True)
        stem = f"{'literal' if literal else 'split'}-{tag}"
        case_doc = json.loads((out / f"{stem}-case.json").read_bytes())
        cases.append({"id": stem, "kind": "literal" if literal else "split", "case": f"{stem}-case.json",
                      "source": {k: case_doc["source"][k] for k in ("commit", "generator", "arguments", "files")},
                      "S": case_doc["S"], "T": case_doc["T"]})
    # The same targets with every row outside their support dropped: a different problem.
    S, T = (sparse_columns.load(out / f"split-r12-{p}.json") for p in ("S", "T"))
    keep = sorted({i for i, _, _ in T["entries"]})

    def crop(m):
        columns = [[] for _ in range(m["columns"])]
        for i, j, v in m["entries"]:
            if i in keep:
                columns[j].append((keep.index(i), v))
        return columns

    labels = list(range(len(keep)))
    cases.append({"id": "split-r12-cropped", "kind": "cropped",
                  "note": "split-r12 restricted to the rows its targets meet; the linear certificate is valid "
                          "for this problem, which is not the one the case manifest asks about",
                  "S": sparse_columns.write(out / "split-r12-cropped-S.json", labels, crop(S)),
                  "T": sparse_columns.write(out / "split-r12-cropped-T.json", labels, crop(T))})
    return cases


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--linear", required=True)
    ap.add_argument("--research")
    ap.add_argument("--commit", default=PIN)
    ap.add_argument("--out", default=str(HERE))
    a = ap.parse_args(argv)
    out, linear = Path(a.out).resolve(), Path(a.linear).resolve()
    cases = small_cases(out) + graph_cases(out)
    if a.research:
        research = Path(a.research).resolve()
        cases += kernel_cases(out, research, linear) + split_cases(out, research, a.commit, linear)
    for case in cases:
        certify(linear, out, case)
    byid = {c["id"]: c for c in cases}
    negative(out, byid["exterior-row"], "cropped", {
        "I": [], "X": {"rows": 1, "columns": 1, "entries": [[0, 0, "1"]]},
        "C": {"rows": 0, "columns": 1, "entries": []}, "Y": {"rows": 0, "columns": 2, "entries": []}},
        "claims the target reduces by ignoring the exterior row")
    negative(out, byid["exterior-row-closed"], "stale-separator", {
        "I": [0], "X": {"rows": 2, "columns": 1, "entries": []},
        "C": {"rows": 1, "columns": 1, "entries": [[0, 0, "1"]]},
        "Y": {"rows": 1, "columns": 2, "entries": [[0, 0, "1"], [0, 1, "-1"]]}},
        "the separator of exterior-row pairs with the appended relation (0,1)")
    negative(out, byid["prime-multiple"], "modular-zero", {
        "I": [], "X": {"rows": 1, "columns": 1, "entries": [[0, 0, "1"]]},
        "C": {"rows": 0, "columns": 1, "entries": []}, "Y": {"rows": 0, "columns": 2, "entries": []}},
        "(1,p) equals (1,0) only modulo p")
    negative(out, byid["dual-update"], "stale-dual", {
        "I": [0, 1], "X": {"rows": 0, "columns": 3, "entries": []},
        "C": {"rows": 2, "columns": 3, "entries": [[0, 0, "1"], [0, 2, "2"], [1, 1, "1"], [1, 2, "1"]]},
        "Y": {"rows": 2, "columns": 2, "entries": [[0, 0, "1"], [1, 0, "-1"], [1, 1, "1"]]}},
        "the first dual row was not cleared on the second target")
    manifest = {"format": FORMAT, "research_commit": a.commit,
                "conventions": {"columns": "S holds relations and T targets, in one ordered row space",
                                "field": "Q", "certificate": "encabulator/linear-certificate-v1 kind reduce",
                                "invariants": "residual_dimension and reducible_targets; witnesses may differ"},
                "regenerated": {"split-r13": {
                    "command": "export_split.py RESEARCH_ROOT 2,0 1 3 --tag r13",
                    "S": {"rows": 881, "columns": 4952, "nonzeros": 78216,
                          "sha256": "81b73ca6204a513f5136f40067ada9c84dc48822e47ccc415a1819bd96a38248"},
                    "T": {"rows": 881, "columns": 15, "nonzeros": 20,
                          "sha256": "d11bd31ca5f1266a522a8e1359a82f17b2edb8b274b2ae04ab0385c67867079a"},
                    "expected": {"residual_dimension": 5, "reducible_targets": []}}},
                "cases": cases}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    for c in cases:
        print(c["id"], c["S"]["rows"], c["S"]["columns"], c["T"]["columns"], json.dumps(c["expected"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
