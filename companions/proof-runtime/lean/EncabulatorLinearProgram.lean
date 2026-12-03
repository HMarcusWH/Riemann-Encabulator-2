import Mathlib.Algebra.Order.BigOperators.Ring.Finset
import Mathlib.Data.Matrix.Mul
import Mathlib.Data.Real.Basic

namespace Encabulator.LinearProgram

open Matrix

/-- A Farkas multiplier is an obstruction to feasibility in equality form with nonnegative variables. -/
theorem farkas_infeasible {m n : Type*} [Fintype m] [Fintype n]
    (A : Matrix m n ℝ) (b y : m → ℝ)
    (hy : ∀ j, 0 ≤ (y ᵥ* A) j) (hb : y ⬝ᵥ b < 0) :
    ¬ ∃ x : n → ℝ, (∀ j, 0 ≤ x j) ∧ A *ᵥ x = b := by
  rintro ⟨x, hx, hAx⟩
  have hnonnegative : 0 ≤ (y ᵥ* A) ⬝ᵥ x :=
    Finset.sum_nonneg fun j _ => mul_nonneg (hy j) (hx j)
  rw [← dotProduct_mulVec, hAx] at hnonnegative
  exact (not_lt_of_ge hnonnegative) hb

end Encabulator.LinearProgram
