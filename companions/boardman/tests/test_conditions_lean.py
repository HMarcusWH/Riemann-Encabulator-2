"""Audit tower, grading and external adapter proofs in an empty Lean path."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[3]


def load(name):
    path = ROOT / "verification" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def rejected(function, *args):
    try:
        function(*args)
    except ValueError:
        return
    raise AssertionError("mutation accepted")


def audit(path):
    schur = load("check_composition_schur")
    shear = load("check_composition_shear")
    compiler = schur.formal._compiler(path)
    family = json.loads((ROOT / "companions/solver/examples/conditions/shear_squares.json")
                        .read_bytes())["objects"]["family"]
    with tempfile.TemporaryDirectory() as work:
        def check(name, code):
            result = schur.audit(compiler, Path(work), name, code)
            print(name, result)
        for name in (*schur.MODULES[:5], *shear.MODULES[1:], "GradedAdapter", "GradedExample"):
            check(name, (schur.formal.ROOT / (name + ".lean")).read_text(encoding="utf-8"))
        positive = dict(certificate=dict(image=[[1, 0]], cutoff="ceil_sqrt(n)^2+1"), formula=[])
        source = shear.source(family, positive)
        check("SubmittedSquares", source)
        # Recompile against a different zero law. The proof must not typecheck.
        changed = source.replace("action _b squareEps", "action _b (finiteEps [])")
        rejected(schur.audit, compiler, Path(work), "DifferentLaw", changed)
        for i, levels in enumerate(([], [0, 7, 9], list(range(999_937, 1_000_001)))):
            other = deepcopy(family)
            other["law"]["zeros"] = dict(kind="finite", levels=levels)
            evidence = dict(formula=[dict(test="zero", terms=[[1, []]])],
                            certificate=dict(start=levels[-1]+1 if levels else 0,
                                             rhs=[1, 0], modulus_base=4))
            rejected(shear.source, other, positive)
            check(f"SubmittedTail{i}", shear.source(other, evidence))
            evidence["certificate"]["start"] += 1
            rejected(shear.source, other, evidence)
        for field in ("target", "assembly", "grading", "index", "ring", "filtration"):
            rejected(shear.source, dict(family, **{field: "other"}), positive)
        for poly in ([[True, ["t"]]], [[1, ["n\nend Submitted"]]], "0", 1_000_001):
            rejected(shear.source, dict(family, law=dict(family["law"], shear=poly)), positive)
        rejected(shear.source, family, dict(positive, formula=False))
        rejected(shear.source, family, dict(
            positive, certificate=dict(positive["certificate"], image=[[True, False]])))


if __name__ == "__main__":
    audit(sys.argv[1])
