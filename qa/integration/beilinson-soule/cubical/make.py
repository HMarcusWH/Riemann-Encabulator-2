"""Regenerate the B3 cubical fixtures (issue #52). Standard library only.

    python3 -IB qa/integration/beilinson-soule/cubical/make.py --out DIR

DIR must be new. For each example it writes NAME.problem.json and NAME.trace.json, the
thinned flat witness of mixed-zero-totals, the synthetic linear controls on the nine-sum v,
and manifest.json with every replay summary. Compare a fresh DIR with the committed copy
byte for byte. verification/test_cubical.py replays the committed copy.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    out = ap.parse_args(argv).out
    cubical = load("_cubical", "companions/discovery/cubical.py")
    check = load("_cubical_check", "verification/check_cubical.py")
    linear = load("_cubical_linear", "verification/check_linear.py")
    out.mkdir()
    cases = []
    for name, problem in cubical.examples().items():
        trace = cubical.reduce(problem)
        result = check.check(trace)
        (out / f"{name}.problem.json").write_bytes(canonical(problem))
        (out / f"{name}.trace.json").write_bytes(canonical(trace))
        cases.append({"name": name, "trace_sha256": check.digest(trace), "result": result})
        if name == "mixed-zero-totals":
            flat, sizes = cubical.thin(trace)
            (out / f"{name}.flat.json").write_bytes(canonical(flat))
            cases.append({"name": f"{name}.flat", "trace_sha256": check.digest(flat),
                          "result": dict(check.check(flat), thinning=sizes)})
    controls = cubical.synthetic_controls()
    replays = {
        "gap": linear.check(controls["gap"], matrix=controls["J"], second=controls["S_plus_v"]),
    }
    for key in ("blocked", "cancelled"):
        part = controls[key]
        m = linear.Matrix(part["matrix"])
        # The shared solve grammar (issue #52, U4): both keys, exactly one null.
        body = {"solution": part.get("solution"), "witness": part.get("witness")}
        cert = {"format": linear.CERTIFICATE_FORMAT, "kind": "solve", "matrix_sha256": m.digest(),
                "rhs_sha256": linear.sha256(linear.sparse_text(linear.vector(part["rhs"], m.rows))), "certificate": body}
        controls[key]["certificate"] = cert
        replays[key] = linear.check(cert, matrix=part["matrix"], rhs=part["rhs"])
    (out / "synthetic-controls.json").write_bytes(canonical(controls))
    (out / "manifest.json").write_bytes(canonical({
        "format": "encabulator/cubical-fixtures-v1", "dictionary": check.DICTIONARY, "source": check.SOURCE,
        "command": "python3 -IB qa/integration/beilinson-soule/cubical/make.py --out DIR",
        "cases": cases, "synthetic": {"replays": replays, "note": controls["note"]}}))
    print(json.dumps({"cases": len(cases), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
