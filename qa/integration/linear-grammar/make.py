"""Build the shared residue and certificate grammar cases (issue #52, U4).

    python3 -IB qa/integration/linear-grammar/make.py --out DIR

Standard library only. It reads the producer outputs in positive/, which
`encabulator-linear` wrote, and derives malformed variants. Each case names the
certificate, its input files and the verdict every checker must give:
verification/check_linear.py and `encabulator-linear check` alike. The grammar:

- **Matrices.** The entries field is a JSON array, including for a zero matrix.
- **Nullability.** A rank certificate's `kernel` is absent or null when there is
  none. A solve body has exactly the keys `solution` and `witness`, one of them null.
- **Indices.** Sparse entries have strictly increasing natural indices in range;
  minor and free columns are distinct.
- **Residues.** A modular residue is a canonical decimal string for a value in
  (0, p): no integer, float, sign, space or leading zero.
- **Rationals.** A value is an integer or a reduced rational string, never zero
  in a sparse entry.
- **Counts.** A kernel has n - rank vectors and n - rank free columns.
"""
import argparse
import copy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True) + "\n").encode()


def changed(base, path, value=None, delete=False):
    out = copy.deepcopy(base)
    node = out
    for key in path[:-1]:
        node = node[key]
    if delete:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return out


def cases():
    load = lambda name: json.loads((HERE / "positive" / f"{name}.json").read_bytes())  # noqa: E731
    mod, sol, inc = load("modular-kernel"), load("solve-solution"), load("solve-inconsistent")
    full, ranked, deficient = load("rank-full"), load("rank-kernel"), load("rank-deficient")
    a, ab, bc = ["A.json"], ["A.json", "rhs-b.json"], ["B.json", "rhs-c.json"]
    zero = load("rank-zero")
    vec = ("certificate", "kernel", 0)
    out = [("modular kernel", mod, a, "accept"), ("solve solution", sol, ab, "accept"),
           ("solve inconsistent", inc, bc, "accept"), ("rank with kernel", ranked, a, "accept"),
           ("rank, kernel null", full, ["B.json"], "accept"),
           ("rank, kernel absent", changed(full, ("certificate", "kernel"), delete=True), ["B.json"], "accept"),
           # Rank 2 equals the row count of A, so no kernel basis is needed for rank <= 2.
           ("rank equal to the row count, kernel absent", changed(ranked, ("certificate", "kernel"), delete=True), a,
            "accept"),
           ("rank deficient", deficient, ["C.json"], "accept"),
           ("rank deficient, kernel absent", changed(deficient, ("certificate", "kernel"), delete=True), ["C.json"],
            "reject"),
           ("rank deficient, kernel null", changed(deficient, ("certificate", "kernel"), None), ["C.json"], "reject"),
           ("solution integer value", changed(sol, ("certificate", "solution"), [[0, 1], [1, "1"]]), ab, "accept")]
    for name, value in (("integer", 2), ("plus sign", "+2"), ("leading zero", "02"), ("space", " 2"),
                        ("float", 2.0), ("zero", "0"), ("equal to p", "7"), ("above p", "9"), ("negative", "-5"),
                        ("empty", ""), ("null", None)):
        out.append((f"residue {name}", changed(mod, vec + (0, 1), value), a, "reject"))
    out += [
        ("residue index repeated", changed(mod, vec, [[0, "2"], [0, "2"], [1, "6"], [2, "1"]]), a, "reject"),
        ("residue indices unsorted", changed(mod, vec, [[1, "6"], [0, "2"], [2, "1"]]), a, "reject"),
        ("residue index as string", changed(mod, vec + (0, 0), "0"), a, "reject"),
        ("residue index out of range", changed(mod, vec, [[0, "2"], [1, "6"], [3, "1"]]), a, "reject"),
        ("residue entry of length three", changed(mod, vec + (0,), [0, "2", "x"]), a, "reject"),
        ("kernel vector count", changed(mod, ("certificate", "kernel"), mod["certificate"]["kernel"] * 2), a, "reject"),
        ("free columns repeated", changed(mod, ("certificate", "free_columns"), [2, 2]), a, "reject"),
        ("prime as string", changed(mod, ("certificate", "prime"), "7"), a, "reject"),
        ("rank as string", changed(mod, ("certificate", "rank"), "2"), a, "reject"),
        ("solve without witness key", changed(sol, ("certificate", "witness"), delete=True), ab, "reject"),
        ("solve without solution key", changed(inc, ("certificate", "solution"), delete=True), bc, "reject"),
        ("solve with both null", changed(sol, ("certificate", "solution"), None), ab, "reject"),
        ("solve with both present", changed(inc, ("certificate", "solution"), [[0, "1"]]), bc, "reject"),
        ("solve with an extra key", changed(sol, ("certificate", "note"), "x"), ab, "reject"),
        ("solution indices unsorted", changed(sol, ("certificate", "solution"), [[1, "1"], [0, "1"]]), ab, "reject"),
        ("solution explicit zero", changed(sol, ("certificate", "solution"), [[0, "1"], [1, "1"], [2, "0"]]), ab,
         "reject"),
        ("solution unreduced rational", changed(sol, ("certificate", "solution"), [[0, "2/2"], [1, "1"]]), ab,
         "reject"),
    ]
    out.extend([
        ("empty entries array", zero, ["zero.json"], "accept"),
        ("empty entries object", zero, ["zero-object.json"], "reject"),
        ("empty entries string", zero, ["zero-string.json"], "reject"),
    ])
    return [{"name": n, "certificate": c, "inputs": i, "expect": e} for n, c, i, e in out]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args(argv).out
    out.mkdir(parents=True, exist_ok=True)
    for folder in ("inputs", "positive"):
        (out / folder).mkdir(exist_ok=True)
        for path in sorted((HERE / folder).glob("*.json")):
            (out / folder / path.name).write_bytes(path.read_bytes())
    built = cases()
    (out / "cases.json").write_bytes(canonical({"format": "encabulator/linear-grammar-cases-v1",
                                                "command": "python3 -IB qa/integration/linear-grammar/make.py --out DIR",
                                                "cases": built}))
    print(json.dumps({"cases": len(built), "accept": sum(c["expect"] == "accept" for c in built)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
