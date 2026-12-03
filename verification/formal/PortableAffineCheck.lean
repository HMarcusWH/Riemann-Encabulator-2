import EncabulatorAffineQuadratic
import Mathlib.Data.Rat.BigOperators
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.NormNum

namespace Encabulator.PortableAffine

open Matrix

abbrev Vec (n : ℕ) := Fin n → ℚ
abbrev Mat (m n : ℕ) := Matrix (Fin m) (Fin n) ℚ
abbrev matEq (A B : Mat m n) := (List.finRange m).all
  (fun i => (List.finRange n).all (fun j => decide (A i j = B i j))) = true
abbrev vecEq (a b : Vec n) := ∀ i, a i = b i

private theorem ext_of_check {A B : Mat m n} (h : matEq A B) : A = B := by
  apply Matrix.ext
  simpa [matEq, List.all_eq_true] using h

/-- Check the finite certificate against the externally supplied quadratic,
constraints, point and value. C and R witness coverage of the full kernel. -/
def check (H : Mat n n) (A : Mat m n) (b : Vec m) (c x : Vec n) (value : ℚ)
    (Z : Mat n r) (C : Mat r n) (R : Mat n m) (L inv : Mat r r) (D : Vec r) : Bool :=
  decide (matEq Hᵀ H ∧ vecEq (A *ᵥ x) b ∧ matEq (A * Z) 0 ∧ matEq (C * Z) 1 ∧ matEq (Z * C + R * A) 1 ∧
    vecEq (Zᵀ *ᵥ (H *ᵥ x + c)) 0 ∧ matEq (Zᵀ * H * Z) (L * diagonal D * Lᵀ) ∧ matEq (inv * Lᵀ) 1 ∧
    (∀ i, L i i = 1 ∧ 0 < D i) ∧ matEq L (fun i j => if i < j then 0 else L i j) ∧
    (x ⬝ᵥ (H *ᵥ x)) / 2 + c ⬝ᵥ x = value)

noncomputable section

def realMat (A : Mat m n) : Matrix (Fin m) (Fin n) ℝ := fun i j => (A i j : ℝ)
def realVec (x : Vec n) : Fin n → ℝ := fun i => (x i : ℝ)

@[local simp] private theorem m_mul (A : Mat m n) (B : Mat n r) :
    realMat (A * B) = realMat A * realMat B := by
  ext i j
  simp [realMat, Matrix.mul_apply, Rat.cast_sum, Rat.cast_mul]

@[local simp] private theorem m_add (A B : Mat m n) :
    realMat (A + B) = realMat A + realMat B := by ext i j; simp [realMat]

@[local simp] private theorem m_transpose (A : Mat m n) :
    realMat Aᵀ = (realMat A)ᵀ := rfl

@[local simp] private theorem m_diag (D : Vec r) :
    realMat (diagonal D) = diagonal (realVec D) := by
  ext i j
  by_cases h : i = j <;> simp [realMat, realVec, h]

@[local simp] private theorem m_one : realMat (1 : Mat n n) = 1 := by
  ext i j
  by_cases h : i = j <;> simp [realMat, Matrix.one_apply, h]

@[local simp] private theorem v_zero : realVec (0 : Vec n) = 0 := by ext i; simp [realVec]

@[local simp] private theorem v_add (x y : Vec n) : realVec (x+y) = realVec x + realVec y := by
  ext i
  simp [realVec]

@[local simp] private theorem v_mul (A : Mat m n) (x : Vec n) :
    realVec (A *ᵥ x) = realMat A *ᵥ realVec x := by
  ext i
  simp [realMat, realVec, Matrix.mulVec, dotProduct, Rat.cast_sum, Rat.cast_mul]

@[local simp] private theorem v_dot (x y : Vec n) :
    ((x ⬝ᵥ y : ℚ) : ℝ) = realVec x ⬝ᵥ realVec y := by
  simp [realVec, dotProduct, Rat.cast_sum, Rat.cast_mul]

/-- Acceptance implies feasibility, the bound objective and strict minimality
against all other feasible real vectors in the original coordinates. -/
theorem check_sound (H : Mat n n) (A : Mat m n) (b : Vec m) (c x : Vec n) (value : ℚ)
    (Z : Mat n r) (C : Mat r n) (R : Mat n m) (L inv : Mat r r) (D : Vec r)
    (h : check H A b c x value Z C R L inv D = true) :
    realMat A *ᵥ realVec x = realVec b ∧
    AffineQuadratic.objective (realMat H) (realVec c) (realVec x) = (value : ℝ) ∧
    ∀ y, realMat A *ᵥ y = realVec b → y ≠ realVec x →
      AffineQuadratic.objective (realMat H) (realVec c) (realVec x) <
        AffineQuadratic.objective (realMat H) (realVec c) y := by
  obtain ⟨symm, feasible, _, _, span, stationary, factor, inverse, pos, _, val⟩ := of_decide_eq_true h
  have hrH : (realMat H)ᵀ = realMat H := by simpa only [m_transpose] using congrArg realMat (ext_of_check symm)
  have hrAx : realMat A *ᵥ realVec x = realVec b := by simpa only [v_mul] using congrArg realVec (funext feasible)
  refine ⟨hrAx, ?_, ?_⟩
  · unfold AffineQuadratic.objective
    rw [← val]
    simp
  · apply AffineQuadratic.strict_minimum (realMat H) (realMat A) (realMat Z) (realMat C) (realMat R)
      (realVec b) (realVec c) (realVec x) hrH hrAx
    · simpa only [m_add, m_mul, m_one] using congrArg realMat (ext_of_check span)
    · simpa only [v_mul, v_add, m_transpose, v_zero] using congrArg realVec (funext stationary)
    · apply AffineQuadratic.positive_of_ldl _ (realMat L) (realMat inv) (realVec D)
      · simpa only [m_mul, m_transpose, m_diag] using congrArg realMat (ext_of_check factor)
      · simpa only [m_mul, m_transpose, m_one] using congrArg realMat (ext_of_check inverse)
      · intro i
        change 0 < (D i : ℝ)
        exact_mod_cast (pos i).2

end
end Encabulator.PortableAffine

#print axioms Encabulator.PortableAffine.check_sound
