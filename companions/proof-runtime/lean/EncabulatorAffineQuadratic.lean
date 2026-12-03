import Mathlib.Algebra.Order.Star.Real
import Mathlib.LinearAlgebra.Matrix.PosDef
import Mathlib.Tactic.Abel
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

noncomputable section

namespace Encabulator.AffineQuadratic

open Matrix

variable {n m r : Type*} [Fintype n] [Fintype m] [Fintype r]

def objective (H : Matrix n n ℝ) (c x : n → ℝ) : ℝ :=
  (x ⬝ᵥ (H *ᵥ x)) / 2 + c ⬝ᵥ x

omit [Fintype m] [Fintype r] in
private theorem objective_add (H : Matrix n n ℝ) (c x d : n → ℝ) (hH : Hᵀ = H) :
    objective H c (x + d) = objective H c x + ((H *ᵥ x + c) ⬝ᵥ d) + (d ⬝ᵥ (H *ᵥ d)) / 2 := by
  have hcross : x ⬝ᵥ (H *ᵥ d) = (H *ᵥ x) ⬝ᵥ d := by
    rw [dotProduct_mulVec, ← mulVec_transpose, hH]
  simp only [objective, mulVec_add, dotProduct_add, add_dotProduct, hcross]
  rw [dotProduct_comm d (H *ᵥ x)]
  ring

omit [Fintype n] [Fintype m] in
/-- Verify positivity of the supplied restricted LDL product. -/
theorem positive_of_ldl [DecidableEq r] (S L R : Matrix r r ℝ) (D : r → ℝ)
    (hfactor : S = L * diagonal D * Lᵀ) (hleft : R * Lᵀ = 1)
    (hdiag : ∀ i, 0 < D i) : S.PosDef := by
  have hinj : Function.Injective Lᵀ.mulVec := by
    intro u v huv
    have h := congrArg (fun z => R *ᵥ z) huv
    change R *ᵥ (Lᵀ *ᵥ u) = R *ᵥ (Lᵀ *ᵥ v) at h
    simpa only [mulVec_mulVec, hleft, one_mulVec] using h
  have hpositive := (Matrix.PosDef.diagonal hdiag).conjTranspose_mul_mul_same hinj
  rw [hfactor]
  simpa only [conjTranspose_eq_transpose_of_trivial, transpose_transpose] using hpositive

/-- Strict minimality follows from exact feasibility, verified coverage of the
constraint kernel, stationarity and strict curvature on its coordinates. -/
theorem strict_minimum [DecidableEq n] (H : Matrix n n ℝ) (A : Matrix m n ℝ)
    (Z : Matrix n r ℝ) (C : Matrix r n ℝ) (R : Matrix n m ℝ)
    (b : m → ℝ) (c x : n → ℝ) (hH : Hᵀ = H) (hfeasible : A *ᵥ x = b)
    (hspan : Z * C + R * A = 1) (hstationary : Zᵀ *ᵥ (H *ᵥ x + c) = 0)
    (hpositive : (Zᵀ * H * Z).PosDef) :
    ∀ y, A *ᵥ y = b → y ≠ x → objective H c x < objective H c y := by
  intro y hy hne
  let d := y - x
  let u := C *ᵥ d
  have hker : A *ᵥ d = 0 := by
    simp [d, mulVec_sub, hy, hfeasible]
  have hz : Z *ᵥ u = d := by
    have h := congrArg (fun M : Matrix n n ℝ => M *ᵥ d) hspan
    change (Z * C + R * A) *ᵥ d = (1 : Matrix n n ℝ) *ᵥ d at h
    rw [add_mulVec, ← mulVec_mulVec, ← mulVec_mulVec, hker, mulVec_zero, add_zero, one_mulVec] at h
    exact h
  have hu : u ≠ 0 := by
    intro hu
    rw [hu, mulVec_zero] at hz
    exact hne (sub_eq_zero.mp hz.symm)
  have hpos : 0 < u ⬝ᵥ ((Zᵀ * H * Z) *ᵥ u) := by
    simpa only [star_trivial] using hpositive.dotProduct_mulVec_pos hu
  have hquad : u ⬝ᵥ ((Zᵀ * H * Z) *ᵥ u) = d ⬝ᵥ (H *ᵥ d) := by
    rw [← mulVec_mulVec, ← mulVec_mulVec, dotProduct_mulVec, vecMul_transpose, hz]
  have hlinear : (H *ᵥ x + c) ⬝ᵥ d = 0 := by
    rw [← hz, dotProduct_mulVec, ← mulVec_transpose, hstationary, zero_dotProduct]
  have hshift : y = x + d := by
    dsimp [d]
    abel
  rw [hquad] at hpos
  rw [hshift, objective_add H c x d hH, hlinear, add_zero]
  linarith

end Encabulator.AffineQuadratic
