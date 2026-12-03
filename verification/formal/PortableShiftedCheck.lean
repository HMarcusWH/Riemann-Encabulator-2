import Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness
import Mathlib.Data.Rat.BigOperators
import Mathlib.Data.Rat.Cast.Order

namespace Encabulator.PortableShifted
open Matrix Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness

abbrev Mat (n m : ℕ) := Matrix (Fin n) (Fin m) ℚ

def residualSquared (A : Mat n n) (F : Mat n m) (shift : ℚ) : ℚ :=
  ∑ i, ∑ j, (A i j - (if i = j then shift else 0) - ∑ k, F i k * F j k)^2

def symmetric (A : Mat n n) : Bool :=
  (List.finRange n).all fun i => (List.finRange n).all fun j => decide (A i j = A j i)

def check (A : Mat n n) (F : Mat n m) (shift : ℚ) : Bool :=
  symmetric A && decide (0 < shift ∧ residualSquared A F shift < shift^2)

noncomputable def lift (A : Mat n m) : Matrix (Fin n) (Fin m) ℝ := fun i j => (A i j : ℝ)

private theorem residual_cast (A : Mat n n) (F : Mat n m) (s : ℚ) :
    froSq (lift A - (s : ℝ) • (1 : Matrix (Fin n) (Fin n) ℝ) - lift F * (lift F)ᵀ)
      = ((residualSquared A F s : ℚ) : ℝ) := by
  simp only [froSq, residualSquared, Rat.cast_sum]
  apply Finset.sum_congr rfl
  intro i _
  apply Finset.sum_congr rfl
  intro j _
  by_cases ij : i = j <;> simp [Matrix.sub_apply, Matrix.smul_apply,
    Matrix.mul_apply, Matrix.transpose_apply, lift, ij, Rat.cast_sum, Rat.cast_mul]

theorem check_sound (A : Mat n n) (F : Mat n m) (s : ℚ) (accepted : check A F s = true) :
    (lift A)ᵀ = lift A ∧ ∀ x : Fin n → ℝ, x ≠ 0 → 0 < quad (lift A) x := by
  obtain ⟨symmetry, bounds⟩ := Bool.and_eq_true_iff.mp accepted
  obtain ⟨positive, bound⟩ := of_decide_eq_true bounds
  have symm : ∀ i j, A i j = A j i := by simpa [symmetric, List.all_eq_true] using symmetry
  constructor
  · apply Matrix.ext
    intro i j
    simp only [Matrix.transpose_apply, lift, symm j i]
  · intro x hx
    apply posDef_of_shifted_factor (lift A) (lift F) (τ := (s : ℝ)) _ _ hx
    · exact_mod_cast positive
    · rw [residual_cast]
      exact_mod_cast bound

end Encabulator.PortableShifted

#print axioms Encabulator.PortableShifted.check_sound
