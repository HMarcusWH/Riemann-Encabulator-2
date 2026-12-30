"""Fresh kernel and axiom checks for graph-specific shift equivalences.

python3 -IB companions/boardman/tests/test_weighted_lean.py /absolute/path/to/lean
"""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
LEAN = ROOT / "companions/boardman/lean"
SPEC = spec_from_file_location("schur", ROOT / "verification/check_composition_schur.py")
schur = module_from_spec(SPEC)
SPEC.loader.exec_module(schur)
weighted = schur.module("check_composition_weighted")


def clause(*variables):
    return {"test": "zero", "terms": [[1, list(variables)]]}


def instance(nxt, weights, cycles, clauses, product=False, block=False):
    subject = {
        "kind": "parametric",
        "ring": "Z",
        "index": "N",
        "grading": "cochain",
        "assembly": "product" if product else "sum",
        "filtration": "tail",
        "target": "ordinary_cohomology",
        "variables": sorted({x for x in weights if type(x) is str}),
        "law": {
            "type": "shift",
            "successor": nxt,
            "weights": weights,
            "q": [i + 1 for i in range(len(nxt))],
            "d": [1_000_000 - i for i in range(len(nxt))],
            "block": "torsion" if block else "pivot",
        },
    }
    evidence = {
        "certificate": {"cycles": cycles, "pivot_formula": clauses, "residual": 2 if block else None},
        "formula": [clause()] if block and not product else clauses,
    }
    return weighted.source(subject, evidence)


def run(compiler, work):
    for name in weighted.MODULES:
        schur.audit(compiler, work, name, (LEAN / f"{name}.lean").read_text(encoding="utf-8"))
    # Two distinct cycles and a transient branch colliding at state 1.
    graph = ([1, 0, 3, 4, 2, 1], list("abcdef"), [[0, 1], [2, 3, 4]])
    clauses = [clause("a", "b"), clause("c", "d", "e")]
    schur.audit(compiler, work, "Cycles", instance(*graph, clauses))
    schur.audit(compiler, work, "Residual", instance(*graph, [], product=True, block=True))
    schur.audit(compiler, work, "Blocked", instance(*graph, clauses, block=True))
    mixed = instance(
        [1, 0, 2, 3], ["def", "def", 0, -1_000_000], [[0, 1], [2], [3]], [clause("def"), clause()]
    )
    schur.audit(compiler, work, "Mixed", mixed)
    schur.audit(compiler, work, "Zero", instance([0], [0], [[0]], []))
    # The kernel must catch both a missing cycle and a spurious transient factor.
    for i, bad in enumerate([clauses[:1], [clause("a", "b", "f"), clauses[1]]]):
        forged = instance(*graph, bad)
        try:
            schur.audit(compiler, work, f"Broken{i}", forged)
        except ValueError as exc:
            if "rejected by Lean" not in str(exc):
                raise
        else:
            raise AssertionError("incorrect pivot condition admitted")
    print("Weighted shifts: positive and negative kernel controls passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        run(Path(sys.argv[1]).resolve(strict=True), Path(directory))
