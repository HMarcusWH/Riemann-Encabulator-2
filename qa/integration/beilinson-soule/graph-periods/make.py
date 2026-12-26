"""Regenerate the B4 graph-period fixtures (issue #52). Standard library only.

    python3 -IB qa/integration/beilinson-soule/graph-periods/make.py --out DIR

DIR must be new. Each example writes NAME.goal.json and NAME.claims.json; labels.json holds
the finite PARITY section 7 label test and manifest.json lists everything. Compare a fresh
DIR with the committed copy byte for byte.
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
    proposer = load("_graph_periods", "companions/discovery/graph_periods.py")
    gp = proposer.gp
    out.mkdir()
    cases = []
    for name, goal in proposer.examples().items():
        claims = proposer.prove(goal)
        (out / f"{name}.goal.json").write_bytes(canonical(goal))
        (out / f"{name}.claims.json").write_bytes(canonical(claims))
        r = claims["result"]
        t = r["transgression"]
        cases.append({"name": name, "goal_sha256": claims["goal_sha256"], "sector": r["sector"],
                      "sector_dimension": r["cycle_sector_dimension"], "image": r["image_dimension"],
                      "kernel": r["kernel_dimension"], "zero_loop_span": r["zero_loop_span"],
                      "descent": t.get("descent"), "target_zero": t.get("target_zero")})
    labels = gp.labels(32)
    (out / "labels.json").write_bytes(canonical(labels))
    (out / "manifest.json").write_bytes(canonical({
        "format": "encabulator/graph-periods-fixtures-v1",
        "command": "python3 -IB qa/integration/beilinson-soule/graph-periods/make.py --out DIR",
        "labels": {"command": "python3 -IB verification/check_graph_periods.py --labels 32", "status": labels["status"],
                   "tuples": labels["tuples"]},
        "cases": cases}))
    print(json.dumps({"cases": len(cases), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
