import EncabulatorSingularSchur
import PortableLinearChecks
import PortableShiftedCheck

namespace Encabulator.PortableSchur
open Matrix Encabulator.PortableLinear

def predecessor (A : Mat (n+1) (n+1)) : Mat n n := fun i j => A i.castSucc j.castSucc
def coupling (A : Mat (n+1) (n+1)) (k : Vec n) : ℚ := ∑ i, A (Fin.last n) i.castSucc * k i
def direction (s : ℚ) (k : Vec n) : Vec (n+1) := Fin.snoc (fun i => s * k i) 1
def energyQ (A : Mat n n) (w : Vec n) : ℚ := w ⬝ᵥ (A *ᵥ w)

def predecessorLDL (P L : Mat n n) (D : Vec n) : Bool :=
  (List.finRange n).all (fun i => decide (L i i = 1 ∧ 0 ≤ D i)) &&
  (List.finRange n).all (fun i => (List.finRange n).all fun j =>
    decide ((i < j → L i j = 0) ∧ P i j = ∑ a, L i a * D a * L j a))

def check (A : Mat (n+1) (n+1)) (point : Vec (n+1)) (value : ℚ)
    (L : Mat n n) (D k : Vec n) (s : ℚ) : Bool :=
  PortableShifted.symmetric A && predecessorLDL (predecessor A) L D &&
  decide ((∀ i, (predecessor A *ᵥ k) i = 0) ∧ coupling A k ≠ 0 ∧
    (∀ i, point i = direction s k i) ∧ energyQ A point = value ∧ value < 0)

noncomputable def energy (A : Mat n n) (v : Fin n → ℝ) : ℝ :=
  let w : Fin n → ℂ := fun i => (v i : ℂ)
  let H : Matrix (Fin n) (Fin n) ℂ := fun i j => (A i j : ℂ)
  (star w ⬝ᵥ (H *ᵥ w)).re

private theorem energy_cast (A : Mat n n) (point : Vec n) :
    energy A (realVec point) = ((energyQ A point : ℚ) : ℝ) := by
  have id : star (fun i => ((realVec point i : ℝ) : ℂ)) ⬝ᵥ
      ((fun i j => (A i j : ℂ)) *ᵥ (fun i => ((realVec point i : ℝ) : ℂ))) = (energyQ A point : ℂ) := by
    simp [realVec, energyQ, Matrix.mulVec, dotProduct, Rat.cast_sum, Rat.cast_mul]
  simpa [energy] using congrArg Complex.re id

private theorem predecessor_sound (P L : Mat n n) (D : Vec n) (h : predecessorLDL P L D = true) :
    (realMat P).PosSemidef := by
  have bounds : (∀ i, L i i = 1 ∧ 0 ≤ D i) ∧
      ∀ i j, (j ≤ i ∨ L i j = 0) ∧ P i j = ∑ a, L i a * D a * L j a := by
    simpa [predecessorLDL, List.all_eq_true] using h
  apply Encabulator.SingularSchur.predecessor_psd _ (realMat L) (realVec D)
  · apply Matrix.ext
    intro i j
    rw [Matrix.mul_apply]
    simp only [Matrix.mul_diagonal, Matrix.transpose_apply, realMat, realVec, (bounds.2 i j).2,
      Rat.cast_sum, Rat.cast_mul]
  · intro i
    change 0 ≤ (D i : ℝ)
    exact_mod_cast (bounds.1 i).2

theorem check_sound (A : Mat (n+1) (n+1)) (point : Vec (n+1)) (value : ℚ)
    (L : Mat n n) (D k : Vec n) (s : ℚ) (h : check A point value L D k s = true) :
    (realMat (predecessor A)).PosSemidef ∧ predecessor A *ᵥ k = 0 ∧ coupling A k ≠ 0 ∧
    point = direction s k ∧ energy A (realVec point) = (value : ℝ) ∧
    ¬ (∀ w : Fin (n+1) → ℝ, 0 ≤ energy A w) := by
  obtain ⟨header, data⟩ := Bool.and_eq_true_iff.mp h
  obtain ⟨_, pred⟩ := Bool.and_eq_true_iff.mp header
  obtain ⟨kernel, nonzero, witness, exactValue, negative⟩ := of_decide_eq_true data
  have eq : energy A (realVec point) = (value : ℝ) := by rw [energy_cast, exactValue]
  refine ⟨predecessor_sound _ _ _ pred, funext kernel, nonzero, funext witness, eq, ?_⟩
  intro positive
  have bound := positive (realVec point)
  rw [eq] at bound
  exact (not_lt_of_ge bound) (by exact_mod_cast negative)

end Encabulator.PortableSchur

#print axioms Encabulator.PortableSchur.check_sound
