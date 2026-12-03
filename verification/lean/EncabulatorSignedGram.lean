import Zeta23.ExceptionalZero.ProbeGramNegativity
import Mathlib.Data.Rat.Cast.Order

namespace Encabulator.SignedGram
open Matrix Zeta23.ExceptionalZero

/-- Rational input premises for the signed Gram witness rule in dimension `n`. -/
structure Premises (n : Nat) where
  left : Fin n → ℚ
  right : Fin n → ℚ
  weight : ℚ
  determinant : ℚ

def gram {n : Nat} (left right : Fin n → ℚ) : ℚ :=
  (left ⬝ᵥ left) * (right ⬝ᵥ right) - (left ⬝ᵥ right) * (left ⬝ᵥ right)

/-- Verify the weight and exact Gram determinant claims by rational arithmetic. -/
def check {n : Nat} (p : Premises n) : Bool :=
  decide (0 < p.weight ∧ gram p.left p.right = p.determinant ∧ p.determinant ≠ 0)

noncomputable def lift {n : Nat} (v : Fin n → ℚ) : Fin n → ℂ :=
  fun i => (v i : ℂ)

theorem lift_star {n : Nat} (v : Fin n → ℚ) : star (lift v) = lift v := by
  funext i
  simp [lift]

theorem gramDet_lift {n : Nat} (left right : Fin n → ℚ) :
    gramDet (lift left) (lift right) = (gram left right : ℂ) := by
  simp [gramDet, gram, lift, dotProduct, Rat.cast_sub, Rat.cast_mul, Rat.cast_sum]

noncomputable def block {n : Nat} (p : Premises n) : Matrix (Fin n) (Fin n) ℂ :=
  pairBlock (p.weight : ℝ) (lift p.left) (lift p.right)

noncomputable def witness {n : Nat} (p : Premises n) : Fin n → ℂ :=
  orthoWitness (lift p.left) (lift p.right)

noncomputable def energy {n : Nat} (p : Premises n) : ℝ :=
  (star (witness p) ⬝ᵥ (block p *ᵥ witness p)).re

/-- Every accepting Boolean result proves the exact negative energy of the
constructor's complex block and its explicit witness. -/
theorem check_sound {n : Nat} (p : Premises n) (accepted : check p = true) :
    energy p = ((-p.weight * (p.determinant * p.determinant) : ℚ) : ℝ) ∧ energy p < 0 := by
  have hp := of_decide_eq_true accepted
  have hw : (0 : ℝ) < (p.weight : ℝ) := by exact_mod_cast hp.1
  have hd : gramDet (lift p.left) (lift p.right) = (p.determinant : ℂ) := by
    rw [gramDet_lift, hp.2.1]
  have hne : gramDet (lift p.left) (lift p.right) ≠ 0 := by
    rw [hd]
    exact_mod_cast hp.2.2
  constructor
  · unfold energy block witness
    rw [dotProduct_pairBlock_orthoWitness (lift_star p.left) (lift_star p.right), hd]
    simp [Rat.cast_mul, Rat.cast_neg, Complex.mul_re]
  · exact dotProduct_pairBlock_orthoWitness_neg (lift_star p.left) (lift_star p.right) hw hne

end Encabulator.SignedGram

#print axioms Encabulator.SignedGram.check_sound
