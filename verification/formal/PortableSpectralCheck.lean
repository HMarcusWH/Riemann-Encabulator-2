import EncabulatorSpectralCore
import Mathlib.Data.Rat.BigOperators
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.NormNum

namespace Encabulator.PortableSpectral

open Matrix
open scoped ComplexOrder BigOperators

abbrev Mat (m n : ℕ) := Matrix (Fin m) (Fin n) ℚ
abbrev matEq (A B : Mat m n) := (List.finRange m).all
  (fun i => (List.finRange n).all (fun j => decide (A i j = B i j))) = true

private theorem ext_of_check {A B : Mat m n} (h : matEq A B) : A = B := by
  apply Matrix.ext
  simpa [matEq, List.all_eq_true] using h
def fro (A : Mat n n) : ℚ := ∑ i, ∑ j, (A i j)^2

/-- Original matrix, target lower bound, basis and coordinate map are independent
typed inputs. Check the entire complement and the shifted core on those same inputs. -/
def check (H P : Mat n n) (B : Mat n r) (C : Mat r n) (L : Mat r r) (D : Fin r → ℚ)
    (lower ε η : ℚ) : Bool :=
  decide (matEq Hᵀ H ∧ matEq Pᵀ P ∧ matEq (P * P) P ∧ matEq (C * B) 1 ∧ matEq (P * B) B ∧
    matEq P (B * C) ∧ r ≤ n ∧ 0 ≤ ε ∧ 0 ≤ η ∧ η ≤ ε/4 ∧ fro (H - P * H) ≤ η^2 ∧
    (∀ i, L i i = 1 ∧ 0 ≤ D i) ∧ matEq L (fun i j => if i < j then 0 else L i j) ∧
    matEq (Bᵀ * H * B + (11 * ε / 12) • (Bᵀ * B)) (L * diagonal D * Lᵀ) ∧ lower = -ε)

noncomputable section

def lift (A : Mat m n) : Matrix (Fin m) (Fin n) ℂ := fun i j => ((A i j : ℝ) : ℂ)
def pivots (D : Fin r → ℚ) : Fin r → ℂ := fun i => ((D i : ℝ) : ℂ)

private theorem c_mul (A : Mat m n) (B : Mat n r) : lift (A * B) = lift A * lift B := by
  ext i j
  simp [lift, Matrix.mul_apply, Rat.cast_sum, Rat.cast_mul]

private theorem c_add (A B : Mat m n) : lift (A + B) = lift A + lift B := by
  ext i j
  simp [lift]

private theorem c_sub (A B : Mat m n) : lift (A - B) = lift A - lift B := by
  ext i j
  simp [lift]

private theorem c_star (A : Mat m n) : lift Aᵀ = (lift A)ᴴ := by
  ext i j
  simp [lift, Matrix.conjTranspose_apply]

private theorem c_smul (t : ℚ) (A : Mat m n) : lift (t • A) = ((t : ℝ) : ℂ) • lift A := by
  ext i j
  simp [lift, smul_eq_mul]

private theorem c_diag (D : Fin r → ℚ) : lift (diagonal D) = diagonal (pivots D) := by
  ext i j
  by_cases h : i = j <;> simp [lift, pivots, h]

private theorem c_fro (A : Mat n n) : SpectralCore.frobeniusSquared (lift A) = (fro A : ℝ) := by
  simp [SpectralCore.frobeniusSquared, fro, lift, sq_abs,
    Rat.cast_sum, Rat.cast_pow]

/-- The accepted bound holds for every complex ambient vector, including
directions outside the supplied core. -/
theorem check_sound (H P : Mat n n) (B : Mat n r) (C : Mat r n) (L : Mat r r) (D : Fin r → ℚ)
    (lower ε η : ℚ) (h : check H P B C L D lower ε η = true) :
    (lift H).IsHermitian ∧ ∀ x : EuclideanSpace ℂ (Fin n),
      (lower : ℝ) * ‖x‖^2 ≤ (inner ℂ (SpectralCore.lin (lift H) x) x).re := by
  obtain ⟨symm, _, _, _, _, proj, _, _, eta, budget, leak, diag, _, fac, bound⟩ := of_decide_eq_true h
  have hH : (lift H).IsHermitian := by
    change (lift H)ᴴ = lift H
    rw [← c_star, ext_of_check symm]
  refine ⟨hH, ?_⟩
  intro x
  rw [bound, Rat.cast_neg]
  apply SpectralCore.shift_bound (lift H) (lift P) (lift B) (lift C) (η := (η : ℝ)) hH
  · simpa only [c_mul] using congrArg lift (ext_of_check proj)
  · exact_mod_cast eta
  · exact_mod_cast budget
  · rw [← c_mul, ← c_sub, c_fro]
    exact_mod_cast leak
  · have hfac := congrArg lift (ext_of_check fac)
    simp only [c_add, c_mul, c_star, c_smul, c_diag, Rat.cast_div, Rat.cast_mul, Rat.cast_ofNat] at hfac
    rw [hfac]
    apply Matrix.PosSemidef.mul_mul_conjTranspose_same
    apply Matrix.PosSemidef.diagonal
    intro i
    apply Complex.nonneg_iff.mpr
    constructor
    · change 0 ≤ (D i : ℝ)
      exact_mod_cast (diag i).2
    · simp [pivots]

end
end Encabulator.PortableSpectral

#print axioms Encabulator.PortableSpectral.check_sound
