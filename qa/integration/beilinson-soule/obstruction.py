"""Write a proof-v1 packet showing that a gap representative is outside the span of S.

    python -I qa/integration/beilinson-soule/obstruction.py GAP_CERTIFICATE S OUTPUT_DIR

GAP_CERTIFICATE comes from `encabulator-linear gap ... --out`. The packet is a
`rationalLinearSystem` S x = z, where z is the first gap representative, and a
`linearInconsistency` step whose left witness is the dual functional: it
vanishes on every column of S and pairs to 1 with z. The system has more than
24 variables, so it needs the version 2 policy from `linear-policy`.
"""
import json
from pathlib import Path
import sys

PROOF = "riemann-encabulator/proof-v1"


def wire(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def dense(entries, length):
    out = ["0"] * length
    for i, v in entries:
        out[i] = v
    return out


def main(certificate, matrix, output):
    cert = json.loads(Path(certificate).read_bytes())
    S = json.loads(Path(matrix).read_bytes())
    if cert.get("kind") != "gap" or cert["certificate"]["gap"] < 1:
        raise SystemExit("expected a gap certificate with a positive gap")
    part = cert["certificate"]["total"]
    rows, columns = S["rows"], S["columns"]
    a = [["0"] * columns for _ in range(rows)]
    for i, j, v in S["entries"]:
        a[i][j] = v
    system = {"variables": columns, "matrix": a,
              "rhs": dense(part["representatives"][0], rows)}
    statement = {"type": "linearSystemInconsistent", "system": system}
    proof = {"format": PROOF, "conclusion": "outside-span", "statement": statement, "steps": [
        {"id": "system", "rule": "rationalLinearSystem", "premises": [], "witness": system},
        {"id": "outside-span", "rule": "linearInconsistency", "premises": ["system"],
         "witness": {"left": dense(part["functionals"][0], rows)}},
    ]}
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    (out / "proof.json").write_bytes(wire(proof))
    (out / "goal.json").write_bytes(wire(statement))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
