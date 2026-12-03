import Mathlib.Algebra.Order.BigOperators.Ring.Finset
import Mathlib.Data.Matrix.Mul
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith

namespace Encabulator.LinearProgramBounds

open Matrix

variable {m n : Type*} [Fintype m] [Fintype n]

/-- Every feasible cost is bounded below by the value of a feasible dual multiplier. -/
theorem dual_bound (A : Matrix m n ℝ) (b y : m → ℝ) (c : n → ℝ) (v : ℝ)
    (hy : ∀ j, (y ᵥ* A) j ≤ c j) (hvalue : y ⬝ᵥ b = v) :
    ∀ q : n → ℝ, (∀ j, 0 ≤ q j) → A *ᵥ q = b → v ≤ c ⬝ᵥ q := by
  intro q hq hAq
  rw [← hvalue, ← hAq, dotProduct_mulVec]
  exact Finset.sum_le_sum fun j _ => mul_le_mul_of_nonneg_right (hy j) (hq j)

omit [Fintype m] in
/-- A feasible starting point and a nonnegative improving null ray reach below
every real lower bound. The parameter is chosen for the supplied bound. -/
theorem unbounded_below (A : Matrix m n ℝ) (b : m → ℝ) (c x d : n → ℝ)
    (hx : ∀ j, 0 ≤ x j) (hAx : A *ᵥ x = b) (hd : ∀ j, 0 ≤ d j)
    (hAd : A *ᵥ d = 0) (himprove : c ⬝ᵥ d < 0) :
    ∀ B : ℝ, ∃ q : n → ℝ, (∀ j, 0 ≤ q j) ∧ A *ᵥ q = b ∧ c ⬝ᵥ q < B := by
  intro B
  let threshold := (c ⬝ᵥ x - B) / -(c ⬝ᵥ d)
  let t := max 0 threshold + 1
  have ht : 0 ≤ t := by dsimp [t]; linarith [le_max_left (0 : ℝ) threshold]
  have hlt : threshold < t := by dsimp [t]; linarith [le_max_right (0 : ℝ) threshold]
  have hbound := (div_lt_iff₀ (neg_pos.mpr himprove)).mp hlt
  refine ⟨x + t • d, fun j => add_nonneg (hx j) (mul_nonneg ht (hd j)), ?_, ?_⟩
  · simp only [mulVec_add, mulVec_smul, hAx, hAd, smul_zero, add_zero]
  · simp only [dotProduct_add, dotProduct_smul, smul_eq_mul]
    linarith

end Encabulator.LinearProgramBounds
