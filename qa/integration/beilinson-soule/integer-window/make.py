"""Regenerate the B5 integer-window fixtures (issue #52). Standard library only.

    python3 -IB qa/integration/beilinson-soule/integer-window/make.py --out DIR

DIR must be new. Each case writes NAME.goal.json and NAME.result.json, and manifest.json
lists them. Compare a fresh DIR with the committed copy byte for byte.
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


def goals(w):
    def goal(window, sector, materialize=False):
        return {"format": w.GOAL, "dictionary_digest": w.DICTIONARY_DIGEST, "rule_version": w.RULE_VERSION,
                "sector": sector, "window": window, "materialize": materialize}
    out = {}
    for L, R, small in ((5, 4, True), (5, 5, True), (6, 5, True), (8, 6, True), (1000000, 1000000, False)):
        for sector in ("full", "odd"):
            out[f"L{L}-R{R}-{sector}"] = goal({"L": L, "R": R}, sector, small)
    out["saturated-L5-R100-full"] = goal({"L": 5, "R": 100}, "full")
    out["below-four-L9-R3-full"] = goal({"L": 9, "R": 3}, "full")
    nine = list(range(-4, 5))
    out["missing-sum-0-full"] = goal({"points": list(range(-5, 6)), "sums": [s for s in nine if s != 0]}, "full")
    out["cyclic-8-full"] = goal({"group": "cyclic", "modulus": 8, "points": list(range(8)), "sums": list(range(8))},
                                "full")
    out["explicit-complete-L5-R5-odd"] = goal({"points": list(range(-5, 6)), "sums": list(range(-5, 6))}, "odd", True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    out = ap.parse_args(argv).out
    w = load("_window", "verification/check_integer_window.py")
    out.mkdir()
    cases = []
    for name, goal in goals(w).items():
        result = w.evaluate(goal)
        (out / f"{name}.goal.json").write_bytes(canonical(goal))
        (out / f"{name}.result.json").write_bytes(canonical(result))
        value = result["formula_value"] if result["formula_value"] is not None else result["materialized_gap"]
        cases.append({"name": name, "value": value, "comparison": result["comparison"]})
    (out / "manifest.json").write_bytes(canonical({
        "format": "encabulator/integer-window-fixtures-v1", "dictionary_digest": w.DICTIONARY_DIGEST,
        "command": "python3 -IB qa/integration/beilinson-soule/integer-window/make.py --out DIR", "cases": cases}))
    print(json.dumps({"cases": len(cases), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
