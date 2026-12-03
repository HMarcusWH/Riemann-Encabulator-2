import PortableShiftedCheck
import EncabulatorAffineQuadratic
import Mathlib.LinearAlgebra.Matrix.Block

namespace Encabulator.PortableLDL
open Matrix Encabulator.PortableShifted
open Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness

def check (A L : Mat n n) (D : Fin n → ℚ) : Bool :=
  symmetric A &&
    (List.finRange n).all (fun i => decide (L i i = 1 ∧ 0 < D i)) &&
    (List.finRange n).all (fun i => (List.finRange n).all fun j =>
      decide ((i < j → L i j = 0) ∧ A i j = ∑ k, L i k * D k * L j k))

theorem check_sound (A L : Mat n n) (D : Fin n → ℚ) (h : check A L D = true) :
    (lift A)ᵀ = lift A ∧ ∀ x : Fin n → ℝ, x ≠ 0 → 0 < quad (lift A) x := by
  have bounds : ((∀ i j, A i j = A j i) ∧ (∀ i, L i i = 1 ∧ 0 < D i)) ∧
      ∀ i j, (j ≤ i ∨ L i j = 0) ∧ A i j = ∑ k, L i k * D k * L j k := by
    simpa [check, symmetric, List.all_eq_true] using h
  obtain ⟨⟨symm, diag⟩, entries⟩ := bounds
  have tri : (lift L).IsLowerTriangular := by
    intro i j hij
    change (L i j : ℝ) = 0
    rw [(entries i j).1.resolve_left (not_le_of_gt hij), Rat.cast_zero]
  have hdet : (lift L).det = 1 := by
    rw [Matrix.det_of_isLowerTriangular _ tri]
    apply Finset.prod_eq_one
    intro i _
    simp [lift, (diag i).1]
  have unit : IsUnit ((lift L)ᵀ).det := by simp [Matrix.det_transpose, hdet]
  let pivots : Fin n → ℝ := fun i => (D i : ℝ)
  have hfactor : lift A = lift L * diagonal pivots * (lift L)ᵀ := by
    apply Matrix.ext
    intro i j
    rw [Matrix.mul_apply]
    simp only [Matrix.mul_diagonal, Matrix.transpose_apply, lift, pivots, (entries i j).2,
      Rat.cast_sum, Rat.cast_mul]
  have positive (i : Fin n) : 0 < pivots i := by
    change 0 < (D i : ℝ)
    exact_mod_cast (diag i).2
  have pd := Encabulator.AffineQuadratic.positive_of_ldl _ (lift L) ((lift L)ᵀ)⁻¹ pivots
    hfactor (Matrix.nonsing_inv_mul _ unit) positive
  constructor
  · apply Matrix.ext
    intro i j
    simp only [Matrix.transpose_apply, lift, symm j i]
  · intro x hx
    simpa only [quad, star_trivial, Matrix.mulVec, dotProduct, Finset.mul_sum, mul_assoc]
      using pd.dotProduct_mulVec_pos hx

end Encabulator.PortableLDL

#print axioms Encabulator.PortableLDL.check_sound
