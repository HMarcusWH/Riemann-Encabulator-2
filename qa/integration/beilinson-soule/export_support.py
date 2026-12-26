"""Export the Campaign 22 minimum-support search input as engine fixtures.

Run with the research repository's environment (SymPy 1.14.0):

    python -B qa/integration/beilinson-soule/export_support.py RESEARCH_ROOT [OUTPUT_DIR]

This builds D (the new-symbol rows of the extended relation matrix) and the
target z (the dual functional applied to the old-symbol rows) exactly as
campaign22/search.py does before calling discover(), and records the support
and subset counts that search.json pins.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def main():
    research = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parent).resolve()
    sys.path[:0] = [str(research / "campaign22"), str(research / "campaign6"), str(research / "campaign22" / "pilot")]
    import check_lift  # noqa: E402
    commit = subprocess.run(["git", "-C", research, "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    evidence = json.loads((research / "campaign22/pilot/evidence.json").read_bytes())
    old, new = evidence["cases"][-2:]
    ids, B = check_lift.build(old)
    ext, C = check_lift.build(new)
    inside = [ext[check_lift.parse(k)] for k in old["symbols"]]
    outside = sorted(set(range(C.rows)) - set(inside))
    target = old["checks"][0]
    ell = check_lift.vector(B.rows, target["dual_relative"])
    D, z = C[outside, :], ell.T * C[inside, :]
    entries = [[i, j, str(D[i, j])] for i in range(D.rows) for j in range(D.cols) if D[i, j] != 0]
    body = ",".join(f'[{i},{j},"{v}"]' for i, j, v in entries)
    matrix = (f'{{"format":"encabulator/sparse-matrix-v1","rows":{D.rows},"columns":{D.cols},'
              f'"entries":[{body}]}}').encode()
    (out / "campaign22-D.json").write_bytes(matrix)
    vector = {"length": D.cols, "entries": [[j, str(z[0, j])] for j in range(D.cols) if z[0, j] != 0]}
    (out / "campaign22-z.json").write_text(json.dumps(vector, separators=(",", ":")) + "\n")
    frozen = json.loads((research / "campaign22/search.json").read_bytes())
    manifest = {"format": "encabulator/support-fixture-v1", "research_commit": commit,
                "source": "campaign22/search.py run() before discover()",
                "matrix": {"file": "campaign22-D.json", "sha256": hashlib.sha256(matrix).hexdigest(),
                           "rows": D.rows, "columns": D.cols},
                "target": "campaign22-z.json",
                "expected": {"support": frozen["columns"], "counts": frozen["counts"]}}
    (out / "campaign22-support.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps(manifest["matrix"]), manifest["expected"])


if __name__ == "__main__":
    main()
