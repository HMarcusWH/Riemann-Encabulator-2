import Mathlib.Algebra.Order.Star.Real
import Mathlib.Data.Complex.Basic
import Mathlib.LinearAlgebra.Matrix.PosDef
import Mathlib.Tactic.Ring

noncomputable section

namespace Encabulator.SingularSchur

open Matrix

variable {ι : Type*} [Fintype ι]

/-- A nonnegative LDL decomposition proves positivity on the original predecessor. -/
theorem predecessor_psd [DecidableEq ι] (A L : Matrix ι ι ℝ) (D : ι → ℝ)
    (hfactor : A = L * diagonal D * Lᵀ) (hdiag : ∀ i, 0 ≤ D i) : A.PosSemidef := by
  rw [hfactor]
  simpa only [conjTranspose_eq_transpose_of_trivial] using
    (Matrix.PosSemidef.diagonal hdiag).mul_mul_conjTranspose_same L

/-- In the original matrix coordinates, the padded kernel vector couples only
to the final shell coordinate. The shell component of the witness equals one. -/
theorem resonant_energy (A : Matrix ι ι ℂ) (k e w : ι → ℂ) (s c : ℂ)
    (hA : Aᵀ = A) (hk : A *ᵥ k = c • e) (hke : k ⬝ᵥ e = 0)
    (hee : e ⬝ᵥ e = 1) (hw : w = s • k + e) :
    w ⬝ᵥ (A *ᵥ w) = e ⬝ᵥ (A *ᵥ e) + 2 * s * c := by
  have hcross : k ⬝ᵥ (A *ᵥ e) = c := by
    rw [dotProduct_mulVec, ← mulVec_transpose, hA, hk, smul_dotProduct, hee, smul_eq_mul, mul_one]
  simp only [hw, mulVec_add, mulVec_smul, dotProduct_add, add_dotProduct, smul_dotProduct,
    dotProduct_smul, hk, hke, hee, hcross, smul_eq_mul]
  ring

end Encabulator.SingularSchur
