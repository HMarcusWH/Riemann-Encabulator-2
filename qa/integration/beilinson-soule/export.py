"""Export the Beilinson–Soulé pilot matrices as encabulator/sparse-matrix-v1 fixtures.

Run with the research repository's environment (SymPy 1.14.0, python-flint 0.9.0):

    python -B qa/integration/beilinson-soule/export.py RESEARCH_ROOT [OUTPUT_DIR]

RESEARCH_ROOT is a checkout of HMarcusWH/beilinson-soule-encabulator. For each arm
and degree this writes J, S and the p-free (old) column list exactly as
roadmap/nonsplit.py builds them, and records the numbers that script prints with
FLINT. The engine tests replay these files without the research code.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

FORMAT = "encabulator/sparse-matrix-v1"


def canonical(rows, columns, entries):
    body = ",".join(f'[{i},{j},"{v}"]' for i, j, v in entries)
    return (f'{{"format":"{FORMAT}","rows":{rows},"columns":{columns},"entries":[{body}]}}').encode()


def write_matrix(path, rows, columns, value):
    entries = []
    for i in range(rows):
        for j in range(columns):
            v = int(value(i, j))
            if v:
                entries.append((i, j, str(v)))
    data = canonical(rows, columns, entries)
    path.write_bytes(data + b"\n")
    return {"file": path.name, "rows": rows, "columns": columns, "nonzeros": len(entries),
            "sha256": hashlib.sha256(data).hexdigest()}


def study(N, P, depth, letters, prime):
    """The matrix construction of nonsplit.study, with its printed numbers."""
    E = P.build(depth, letters)
    K = sorted(set(P.key(t) for t in E.values()))
    T = {k: P.theta(E[k]) for k in K}
    J = [r for r in sorted(set().union(*T.values())) if any('x' in u for u in r)]
    rels = P.relations(E)
    relcols = [dict(c) for _, _, c in rels]
    base = [k for k in K if 'x' not in k]
    span_cols = relcols + [{k: 1} for k in base]
    touch = {i for i, k in enumerate(K) if N.touches(E[k], prime)}
    old = [i for i in range(len(K)) if i not in touch]
    jval = lambda i, j: T[K[j]].get(J[i], 0)  # noqa: E731
    sval = lambda i, j: span_cols[j].get(K[i], 0)  # noqa: E731
    A = N.mat(len(J), len(K), jval)
    S = N.mat(len(K), len(span_cols), sval)
    Z, kdim = A.nullspace()
    span = S.rank()
    Zo, nul = N.mat(len(J), len(old), lambda i, j: T[K[old[j]]].get(J[i], 0)).nullspace()
    SK = N.mat(len(K), len(span_cols) + nul,
               lambda i, j: span_cols[j].get(K[i], 0) if j < len(span_cols)
               else (Zo[old.index(i), j - len(span_cols)] if i in old else 0))
    inherited = SK.rank() - span
    gap = kdim - span
    expected = {"rank_J": len(K) - kdim, "kernel_J": kdim, "rank_S": span, "gap": gap,
                "inherited": inherited, "new": gap - inherited, "symbols": len(K),
                "p_symbols": len(touch)}
    return (len(J), len(K), jval), (len(K), len(span_cols), sval), old, expected


def main():
    research = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parent).resolve()
    sys.path[:0] = [str(research / "campaign22" / "pilot"), str(research / "roadmap")]
    import pilot as P  # noqa: E402
    import nonsplit as N  # noqa: E402
    import encoder2 as E2  # noqa: E402
    commit = subprocess.run(["git", "-C", research, "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    original = (P.divisor, P.build)
    plan = [("control", N.ARMS[0], d, False) for d in (4, 5)]
    plan += [("elliptic", N.ARMS[1], d, False) for d in (4, 5)]
    plan += [("encoder2-control", N.ARMS[0], 3, True), ("encoder2-secant", N.ARMS[-1], 3, True)]
    cases = []
    for name, (label, letters, prime), depth, second in plan:
        P.divisor, P.build = (E2.divisor, E2.build2) if second else original
        j, s, old, expected = study(N, P, depth, letters, prime)
        stem = f"{name}-d{depth}"
        cases.append({
            "id": stem, "arm": label, "degree": depth, "encoder": 2 if second else 1,
            "J": write_matrix(out / f"{stem}-J.json", *j),
            "S": write_matrix(out / f"{stem}-S.json", *s),
            "old_columns": {"file": f"{stem}-old.json", "count": len(old)}, "expected": expected,
        })
        (out / f"{stem}-old.json").write_text(json.dumps(old, separators=(",", ":")) + "\n")
        print(stem, json.dumps(expected), flush=True)
    manifest = {"format": "encabulator/pilot-fixtures-v1", "research_commit": commit,
                "source": "roadmap/nonsplit.py and roadmap/encoder2.py", "cases": cases}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")


if __name__ == "__main__":
    main()
