"""Regenerate the B2 Laurent fixtures for SUMS equations (2)-(4) (issue #52). Standard library only.

    python3 -IB qa/integration/beilinson-soule/laurent/make.py --out DIR

It writes one goal and one evidence file per case and manifest.json into DIR, which must be
new. The committed copy is qa/integration/beilinson-soule/laurent/; compare a fresh DIR with
it byte for byte. verification/test_laurent.py replays the committed copy and builds its
adverse controls from it, so only the mathematics can refuse them.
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
    laurent = load("_laurent", "companions/discovery/laurent.py")
    check = load("_laurent_check", "verification/check_laurent.py")
    out.mkdir()
    cases = []
    for name, goal in laurent.elliptic_goals().items():
        evidence = laurent.prove(goal)
        result = check.check(goal, evidence)
        (out / f"{name}.goal.json").write_bytes(canonical(goal))
        (out / f"{name}.evidence.json").write_bytes(canonical(evidence))
        cases.append({"name": name, "goal": f"{name}.goal.json", "evidence": f"{name}.evidence.json",
                      "goal_sha256": check.digest(goal), "terms": result["terms"], "extrema": result["extrema"],
                      "checks": result["checks"]})
    (out / "manifest.json").write_bytes(canonical({
        "format": "encabulator/laurent-fixtures-v1", "adapter": "elliptic_sums_laurent", "adapter_version": 1,
        "source": "https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/"
                  "f503121d714ab0901ba7d1a9022ce05ceb423492/roadmap/SUMS.md",
        "command": "python3 -IB qa/integration/beilinson-soule/laurent/make.py --out DIR", "cases": cases}))
    print(json.dumps({"cases": len(cases), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
