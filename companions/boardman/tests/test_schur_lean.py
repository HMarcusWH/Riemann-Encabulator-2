"""Fresh offline kernel and transitive axiom audit of the integral Schur modules.

python3 -IB companions/boardman/tests/test_schur_lean.py /absolute/path/to/lean
"""

from hashlib import sha256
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
import CausalSupport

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

open RE2.Compression.CausalSchur RE2.Compression.CausalSchur.ShiftExample
open RE2.Compression.CausalTarget

-- A product inverse can send a finite impulse outside the direct sum.
theorem causal_support :
    pivot.a.f (pivot.u.f impulse) = impulse ∧
      ¬ (CausalSupport.finite Int).mem (pivot.u.f impulse) :=
  ⟨pivot.right _,fun h => no_sum_inverse.2 ⟨_,h.1,pivot.right _⟩⟩

-- A valid contraction need not have a single-delay residual.
theorem causal_not_monomial (m : Coeff Int Int) (k : Nat) :
    ¬ Delayed (Blocks.schur pivot (word [one]) (word [one]) (Op.nil _ _)) m k := by
  intro h
  have e := h.tail impulse 1
  rw [infinite_schur,show impulse 1 = 0 by rfl,m.linear.1] at e
  exact (by decide : (-1:Int) ≠ 0) e

-- A finite unrestricted head does not obstruct completeness.
theorem causal_sum_identity (k : Nat) : Couple.Complete (CausalSupport.F one k) := by
  apply CausalSupport.complete_iff.mpr
  refine ⟨fun x => Layer.Rep.ext x.ok,?_⟩
  intro y
  refine Quotient.inductionOn y ?_
  exact fun a => ((imageM one).cls_zero a).mpr ⟨a,rfl⟩

-- The same residual 2z has different product and direct-sum conclusions.
theorem causal_torsion :
    Benchmark.source.couple.Strong
      ((colimit Benchmark.delayed Benchmark.projection).F (twoTerm Benchmark.residual).couple) ∧
      ¬ Couple.Complete (CausalSupport.F Benchmark.two 1) :=
  ⟨Benchmark.strong_integral,CausalSupport.torsion_failure⟩
end RE2.SchurControls
"""


SPEC = spec_from_file_location("integral", ROOT / "verification/check_composition_schur.py")
integral = module_from_spec(SPEC)
SPEC.loader.exec_module(integral)
causal = integral.module("check_composition_causal")

# Per-instance replay only imports CausalSchur. Audit the target and support
# proofs independently so their conclusions stay separate from the receipt.
TARGET_PINS = {
    "CausalTarget": "c0f749f56e4fa69bbbc7865a6e8ba6a365e8c8a4f0473e456c086f831b06e565",
    "CausalSupport": "56e08b97742c162ccd9430c7bfd2903ea73ef7a0f853ef7a09ac131d2dcdff2d",
}


def audit(compiler, work, name, source):
    checked, n, _ = integral.audit(compiler, work, name, source)
    print(f"PASS {name}: {checked} named declarations including {n} theorems")


def qualify(lean):
    compiler = formal._compiler(lean)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        pins = {**causal.PINS, **TARGET_PINS}
        if set(causal.MODULES) != set(causal.PINS):
            raise ValueError("causal replay modules do not match the pinned sources")
        for mod in dict.fromkeys(MODULES + causal.MODULES + tuple(TARGET_PINS)):
            raw = (LEAN / (mod + ".lean")).read_bytes()
            if mod in pins and sha256(raw).hexdigest() != pins[mod]:
                raise ValueError(f"unqualified theorem source {mod}")
            audit(compiler, work, mod, raw.decode("utf-8"))
        audit(compiler, work, "SchurControls", CONTROLS)


if __name__ == "__main__":
    qualify(sys.argv[1] if len(sys.argv) > 1 else "lean")
