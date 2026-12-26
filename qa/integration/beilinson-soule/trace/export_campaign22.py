"""Reconstruct the R2 two-window fixture from an explicit read-only trusted checkout."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "verification"))
from pivot_common import doc, linear, require  # noqa: E402
from check_enlargement import check_sequence  # noqa: E402

PIN = "e639d12716cb8626b615a9c94b430b1246593dbd"


def build(root):
    require(subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == PIN,
            "wrong research pin")
    pilot = root / "campaign22" / "pilot"
    sys.path.insert(0, str(pilot))
    import check_lift as upstream
    data = json.loads((pilot / "evidence.json").read_bytes())
    search = json.loads((pilot.parent / "search.json").read_bytes())
    old, new = data["cases"][-2:]
    _, B = upstream.build(old)
    ext, C = upstream.build(new)
    rows = [ext[upstream.parse(k)] for k in old["symbols"]]
    symbols = new["symbols"]
    b = upstream.vector(B.rows, old["checks"][0]["target"])
    ell = upstream.vector(B.rows, old["checks"][0]["dual_relative"])
    detector = upstream.vector(C.cols, list(zip(search["columns"], [v[0] for v in search["weights"]])))
    correction = upstream.vector(B.cols, search["correction"])
    require((ell.T * B).is_zero_matrix and ell.dot(b) == 1, "old obstruction")
    require((C * detector)[rows, :] / 2 + B * correction == b, "correction")
    outside = sorted(set(range(C.rows)) - set(rows))
    require((C * detector)[outside, :].is_zero_matrix, "exterior detector")
    rels = []
    for j in range(B.cols):
        destinations = [k for k in range(C.cols) if k not in rels and
                        C[rows, k] == B[:, j] and C[outside, k].is_zero_matrix]
        require(destinations, "missing old relation")
        rels.append(destinations[0])
    names = [f"relation-{i}" for i in range(C.cols)]
    target = upstream.vector(C.rows, data["lift"]["target"])

    def convert(a):
        return doc(a.rows, a.cols, ((i, j, v) for (i, j), v in a.todok().items()))

    def stage(S, T, row_ids, col_ids):
        return dict(rows=row_ids, relations=col_ids, targets=["b"], S=convert(S), T=convert(T))

    def cert(stage, body):
        return dict(format=linear.CERTIFICATE_FORMAT, kind="reduce", certificate=body,
                    S_sha256=linear.Matrix(stage["S"]).digest(), T_sha256=linear.Matrix(stage["T"]).digest())

    before = stage(B, b, [symbols[i] for i in rows], [names[j] for j in rels])
    after = stage(C, target, symbols, names)
    embedding = dict(rows=rows, relations=rels, targets=[0],
                     added_relations=[x for i, x in enumerate(names) if i not in rels])
    goal = dict(stages=[before, after], transitions=[embedding], stop_on_success=True)
    first = cert(before, dict(I=[0], X=doc(B.cols, 1), C=doc(1, 1, [(0, 0, 1)]), Y=convert(ell.T)))
    answer = detector / 2
    for j, index in enumerate(rels):
        answer[index] += correction[j]
    last = cert(after, dict(I=[], X=convert(answer), C=doc(0, 1), Y=doc(0, C.rows)))
    evidence = dict(certificates=[first, last])
    check_sequence(goal, evidence)
    return dict(goal=goal, evidence=evidence, pin=PIN, correction=search["correction"],
                detector=[[j, str(detector[j])] for j in search["columns"]])


if __name__ == "__main__":
    with Path(sys.argv[2]).open("x", encoding="utf-8") as out:
        print(json.dumps(build(Path(sys.argv[1]).resolve()), sort_keys=True, separators=(",", ":")), file=out)
