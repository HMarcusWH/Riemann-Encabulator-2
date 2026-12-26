"""Regenerate the B10 descent witnesses (issue #52). Standard library only.

    python3 -IB qa/integration/beilinson-soule/descent/make.py --out DIR

DIR must be new. Each example writes NAME.witness.json and NAME.result.json, and
manifest.json lists them. Compare a fresh DIR with the committed copy byte for byte.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    out = ap.parse_args(argv).out
    spec = importlib.util.spec_from_file_location("_descent", ROOT / "companions" / "discovery" / "descent.py")
    proposer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(proposer)
    out.mkdir()
    cases = []
    for name, doc in proposer.examples().items():
        result = proposer.cd.check(doc)
        (out / f"{name}.witness.json").write_bytes(canonical(doc))
        (out / f"{name}.result.json").write_bytes(canonical(result))
        cases.append({"name": name, "rule": result["rule"], "status": result["status"],
                      "max_output_defect": result.get("max_output_defect"),
                      "three_plus_one": len(result.get("three_plus_one", []))})
    (out / "manifest.json").write_bytes(canonical({
        "format": "encabulator/descent-fixtures-v1", "source": proposer.cd.SOURCE,
        "command": "python3 -IB qa/integration/beilinson-soule/descent/make.py --out DIR", "cases": cases}))
    print(json.dumps({"cases": len(cases), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
