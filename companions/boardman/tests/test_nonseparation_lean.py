"""Audit the source-independent deep-class criterion in a clean Lean kernel."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT / "verification"))
import check_composition_schur as sc

MODULES = ("Boardman ObstructionTransport QuotientLayers ObstructionIso FilteredContraction "
           "IndexedCompression IntegralCoordinates CausalSchur CausalTarget CausalSupport "
           "FiniteFilteredTarget CausalAssembly CausalNonseparation").split()


def main():
    compiler = sc.formal._compiler(sys.argv[1])
    with TemporaryDirectory() as work:
        for module in MODULES:
            source = (sc.formal.ROOT/(module+".lean")).read_text(encoding="utf-8")
            declarations = sc.audit(compiler,Path(work),module,source)
        print("PASS shifted_deep and nonseparated",declarations)


if __name__ == "__main__":
    main()
