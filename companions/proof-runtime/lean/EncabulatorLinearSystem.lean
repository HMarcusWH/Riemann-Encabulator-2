import Mathlib.Data.Matrix.Mul
import Mathlib.Data.Real.Basic

namespace Encabulator.LinearSystem

open Matrix

/-- A left obstruction to the original system excludes every real solution. -/
theorem inconsistent {m n : Type*} [Fintype m] [Fintype n]
    (A : Matrix m n ℝ) (b y : m → ℝ)
    (annihilates : y ᵥ* A = 0) (obstructs : y ⬝ᵥ b ≠ 0) :
    ¬ ∃ x : n → ℝ, A *ᵥ x = b := by
  rintro ⟨x, hx⟩
  apply obstructs
  rw [← hx, dotProduct_mulVec, annihilates, zero_dotProduct]

end Encabulator.LinearSystem
