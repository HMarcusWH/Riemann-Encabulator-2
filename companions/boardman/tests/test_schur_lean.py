"""Fresh offline kernel and transitive axiom audit of the integral Schur modules.

python3 -IB companions/boardman/tests/test_schur_lean.py /absolute/path/to/lean
"""

from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
LEAN = ROOT / "companions/boardman/lean"
MODULES = ("Boardman", "IntegralSchur", "QuotientLayers", "ObstructionTransport", "IntegralCouple")
SPEC = spec_from_file_location("formal", ROOT / "verification/check_composition_formal.py")
formal = module_from_spec(SPEC)
SPEC.loader.exec_module(formal)

# The controls use only the modules under test. In particular a pair of
# zero morphisms can run both ways even when no retraction exists.
CONTROLS = """
import IntegralSchur
import QuotientLayers
import ObstructionTransport

namespace RE2.SchurControls
open RE2.Boardman RE2.Compression RE2.IntegralSchur

theorem half_scale :
    (∃ q : Rat, 2*q = 1) ∧ ¬ (∃ z : Int, 2*z = 1) := by
  refine ⟨⟨(2:Rat)⁻¹, Rat.mul_inv_cancel 2 (by grind)⟩, ?_⟩
  rintro ⟨z,e⟩
  omega

theorem torsion_control :
    (∃ v, D v = (0,2)) ∧ ¬ (∃ v, D v = (0,1)) :=
  ⟨⟨(-1,1),torsion.2.2.2⟩,torsion.2.2.1⟩

theorem flag_control :
    (∀ s x, flag 0 0 s x → flag 1 0 s (D x)) ∧ ¬ Filtered 0 0 1 0 :=
  ⟨incompatible_flag.1,incompatible_flag.2.2.2.2⟩

def zeroMap {X Y : Type} [Group X] [Group Y] (C D : Couple X Y) : Morphism C D where
  a _ _ := 0
  e _ _ := 0
  la _ := ⟨rfl,fun _ _ => (Group.sub0 _).symm⟩
  le _ := ⟨rfl,fun _ _ => (Group.sub0 _).symm⟩
  mapA _ := (D.groupA _).1
  mapE _ := (D.groupE _).1
  i _ _ := (D.li _ _).1.symm
  j _ := (D.lj _).1.symm
  k _ := (D.lk _).1.symm

def emptyFamily : Bars.Family where
  alive _ _ := False
  convex _ _ h _ := False.elim h

theorem no_section {X : Type} [Group X] (a : X) (ne : a ≠ 0) :
    let C := Bars.couple emptyFamily X
    let D := Bars.couple (Bars.intervals (fun n => some (-(n:Int))) (fun n => some n)) X
    Nonempty (Morphism C D) ∧ Nonempty (Morphism D C) ∧
      C.WZero ∧ ¬ D.WZero ∧ ¬ Nonempty (Retract C D) := by
  intro C D
  have vanish : C.WZero := by
    apply C.crossingW
    apply C.exitingCrossing
    refine ⟨0,fun _ _ x hx => ?_⟩
    funext j
    exact Classical.byContradiction (fun g => hx.2 j g Iff.rfl)
  have survives : ¬ D.WZero := Bars.symmetric_nonzero a ne
  exact ⟨⟨zeroMap C D⟩,⟨zeroMap D C⟩,vanish,survives,
    fun r => r.elim (fun f => survives (f.whole_zero vanish))⟩

example {X Y : Type} [Group X] [Group Y] (C D : Couple X Y)
    (_p : Morphism C D) (_s : Morphism D C) (f : Retract C D)
    (w : C.WZero) (re : C.REZero) : D.WZero ∧ D.REZero := by
  fail_if_success exact ⟨Retract.whole_zero _p w, f.cycles_zero re⟩
  fail_if_success exact ⟨f.whole_zero w, Retract.cycles_zero _s re⟩
  fail_if_success exact ⟨f.whole_zero w, f.cycles_zero w⟩
  exact ⟨f.whole_zero w, f.cycles_zero re⟩
end RE2.SchurControls
"""


def inventory(source):
    """Public and private named declarations, including nested namespaces."""
    stack, found = [], {}
    source = re.sub(r"/-.*?-/", "", source, flags=re.S)
    for line in source.splitlines():
        line = line.partition("--")[0].strip()
        if re.search(r"\b(axiom|admit|sorry|unsafe|partial)\b|^#print", line):
            raise ValueError(f"unexpected source construct: {line}")
        if line.startswith("namespace "):
            stack.append(line.split()[1])
        elif line.startswith("end "):
            if not stack or stack.pop() != line.split()[1]:
                raise ValueError(f"unmatched namespace: {line}")
        else:
            m = re.match(r"(?:@\[[^]]+\]\s*)?(private )?(?:noncomputable )?"
                         r"(theorem|abbrev|def|structure|inductive|class) ([\w.']+)", line)
            if m:
                name = ".".join([*stack, m[3]])
                if name in found:
                    raise ValueError(f"duplicate declaration {name}")
                found[name] = m[2], bool(m[1])
    if stack or not any(kind == "theorem" for kind, _ in found.values()):
        raise ValueError("unclosed namespace or empty theorem inventory")
    return found


def audit(compiler, work, name, source):
    decls = inventory(source)
    prints = "".join(f"#print axioms {n}\n" for n in decls)
    path = work / (name + ".lean")
    path.write_bytes((source + "\n" + prints).encode())
    env = dict(os.environ, LEAN_PATH=str(work))
    env.pop("LEAN_SYSROOT", None)
    run = subprocess.run(
        [compiler, "-DwarningAsError=true", "-o", name + ".olean", path.name],
        cwd=work, env=env, encoding="utf-8", stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, timeout=120,
    )
    if run.returncode:
        raise ValueError(f"{name} rejected by Lean\n{run.stdout[:4096]}")
    checked = set()
    for line in run.stdout.splitlines():
        m = re.fullmatch(
            r"'([\w.']+)' (?:does not depend on any axioms|depends on axioms: \[(.*?)\])", line
        )
        if m is None:
            raise ValueError(f"unexpected Lean output: {line}")
        label = re.sub(rf"^_private\.{name}\.\d+\.", "", m[1])
        if label not in decls or label in checked or decls[label][1] != (label != m[1]):
            raise ValueError(f"unexpected declaration: {line}")
        if m[2] and set(m[2].split(", ")) - formal.TRUSTED:
            raise ValueError(f"unexpected dependency: {line}")
        checked.add(label)
    if checked != decls.keys():
        raise ValueError(f"missing checks for {decls.keys() - checked}")
    n = sum(kind == "theorem" for kind, _ in decls.values())
    print(f"PASS {name}: {len(checked)} named declarations including {n} theorems")


def qualify(lean):
    compiler = formal._compiler(lean)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for mod in MODULES:
            audit(compiler, work, mod, (LEAN / (mod + ".lean")).read_text(encoding="utf-8"))
        audit(compiler, work, "SchurControls", CONTROLS)


if __name__ == "__main__":
    qualify(sys.argv[1] if len(sys.argv) > 1 else "lean")
