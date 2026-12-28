"""Fresh offline kernel and transitive axiom audit of the integral Schur modules.

python3 -IB companions/boardman/tests/test_schur_lean.py /absolute/path/to/lean
"""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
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


SPEC = spec_from_file_location("integral", ROOT / "verification/check_composition_schur.py")
integral = module_from_spec(SPEC)
SPEC.loader.exec_module(integral)


def audit(compiler, work, name, source):
    checked, n, _ = integral.audit(compiler, work, name, source)
    print(f"PASS {name}: {checked} named declarations including {n} theorems")


def qualify(lean):
    compiler = formal._compiler(lean)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for mod in dict.fromkeys(MODULES + integral.MODULES):
            audit(compiler, work, mod, (LEAN / (mod + ".lean")).read_text(encoding="utf-8"))
        audit(compiler, work, "SchurControls", CONTROLS)


if __name__ == "__main__":
    qualify(sys.argv[1] if len(sys.argv) > 1 else "lean")
