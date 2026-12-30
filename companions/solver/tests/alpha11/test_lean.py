"""Rebuild the generic modules in isolation and audit every named declaration."""
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sc = runpy.run_path(str(ROOT / "verification/check_composition_schur.py"))
MODULES = sc["MODULES"] + (
    "CausalSchur", "VariableLag", "TowerSections", "TorsionLag", "StableSweep", "SweepExamples",
    "FiniteFilteredTarget", "FiniteLimit", "CausalTarget", "ZeroThreadLimit",
)


def audit(lean):
    compiler = sc["formal"]._compiler(lean)
    with tempfile.TemporaryDirectory() as work:
        for name in MODULES:
            source = (ROOT / f"companions/boardman/lean/{name}.lean").read_text(encoding="utf-8")
            declarations, theorems, axioms = sc["audit"](compiler, Path(work), name, source)
            print(name, declarations, theorems, axioms, flush=True)


if __name__ == "__main__":
    audit(sys.argv[1])
