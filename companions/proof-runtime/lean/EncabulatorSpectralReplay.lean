import EncabulatorSpectralCore
import Mathlib.Analysis.Complex.Norm

open Matrix
open scoped BigOperators

namespace Encabulator.SpectralReplay

noncomputable def lift {n m : Nat} (M : Matrix (Fin n) (Fin m) ℚ) : Matrix (Fin n) (Fin m) ℂ :=
  fun i j => (M i j : ℂ)

theorem lift_mul {n m p : Nat} (A : Matrix (Fin n) (Fin m) ℚ) (B : Matrix (Fin m) (Fin p) ℚ) :
    lift (A * B) = lift A * lift B := by
  ext i j
  simp [lift, Matrix.mul_apply, Rat.cast_sum, Rat.cast_mul]

theorem lift_sub {n m : Nat} (A B : Matrix (Fin n) (Fin m) ℚ) :
    lift (A - B) = lift A - lift B := by
  ext i j
  simp [lift, Rat.cast_sub]

def frobenius {n : Nat} (M : Matrix (Fin n) (Fin n) ℚ) : ℚ := ∑ i, ∑ j, (M i j) ^ 2

theorem frobenius_lift {n : Nat} (M : Matrix (Fin n) (Fin n) ℚ) :
    SpectralCore.frobeniusSquared (lift M) = (frobenius M : ℝ) := by
  simp [SpectralCore.frobeniusSquared, frobenius, lift, Complex.norm_ratCast, sq_abs,
    Rat.cast_sum, Rat.cast_pow]

/-- Replay symmetry and the full leakage bound by rational arithmetic. The
factored product avoids multiplying two dense ambient matrices. -/
def check {n r : Nat} (H : Matrix (Fin n) (Fin n) ℚ) (B : Matrix (Fin n) (Fin r) ℚ)
    (C : Matrix (Fin r) (Fin n) ℚ) (η : ℚ) : Bool :=
  ((List.finRange n).all fun i =>
    (List.finRange n).all fun j => decide (H j i = H i j)) &&
  decide (frobenius (H - B * (C * H)) ≤ η ^ 2)

/-- Kernel-checked acceptance gives the exact complex premises used by `shift_bound`. -/
theorem sound {n r : Nat} (H : Matrix (Fin n) (Fin n) ℚ) (B : Matrix (Fin n) (Fin r) ℚ)
    (C : Matrix (Fin r) (Fin n) ℚ) (η : ℚ) (accepted : check H B C η = true) :
    (lift H).IsHermitian ∧
      SpectralCore.frobeniusSquared (lift H - lift B * lift C * lift H) ≤ (η : ℝ) ^ 2 := by
  have ⟨sym, bound⟩ := Bool.and_eq_true_iff.mp accepted
  constructor
  · change (lift H)ᴴ = lift H
    ext i j
    have row := List.all_eq_true.mp sym i (List.mem_finRange i)
    have h : H j i = H i j := of_decide_eq_true (List.all_eq_true.mp row j (List.mem_finRange j))
    simp [Matrix.conjTranspose_apply, lift, h]
  · rw [Matrix.mul_assoc, ← lift_mul, ← lift_mul, ← lift_sub, frobenius_lift]
    exact_mod_cast of_decide_eq_true bound

end Encabulator.SpectralReplay

#print axioms Encabulator.SpectralReplay.sound
