import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

namespace S06

theorem level_coefficient (lam nu alpha : ℚ) :
    lam * (lam - alpha)^2 - nu * (nu - alpha) * (lam - alpha) =
      (lam - alpha) * (lam - nu) * (lam + nu - alpha) := by
  ring

theorem level_coefficient_nonnegative (lam nu alpha : ℚ)
    (hnu : nu < 0) (ha : alpha ≤ nu) (hlevel : lam = nu ∨ 0 ≤ lam) :
    0 ≤ lam * (lam - alpha)^2 - nu * (nu - alpha) * (lam - alpha) := by
  rw [level_coefficient]
  rcases hlevel with rfl | hn
  · simp
  · exact mul_nonneg (mul_nonneg (by linarith) (by linarith)) (by linarith)

theorem parity_gap (lam floor norm source moment energy : ℚ)
    (he : energy = lam * norm + source * moment) (hf : floor * norm ≤ energy) :
    (floor - lam) * norm ≤ source * moment := by
  rw [he] at hf
  linarith

theorem centered_gap (gap norm shiftedNorm product : ℚ)
    (hg : 0 ≤ gap) (hn : norm ≤ 4 * shiftedNorm) (hp : gap * shiftedNorm ≤ product) :
    gap * norm ≤ 4 * product := by
  calc
    gap * norm ≤ gap * (4 * shiftedNorm) := mul_le_mul_of_nonneg_left hn hg
    _ = 4 * (gap * shiftedNorm) := by ring
    _ ≤ 4 * product := mul_le_mul_of_nonneg_left hp (by decide)

theorem sharp_radius_le_outer (shell pairing shift norm : ℚ)
    (hs : 0 ≤ shell) (hl : shift ≤ 0) (hn : 0 ≤ norm) :
    shell * (pairing + shift * norm) ≤ shell * pairing :=
  mul_le_mul_of_nonneg_left (by linarith [mul_nonpos_of_nonpos_of_nonneg hl hn]) hs

end S06

#print axioms S06.level_coefficient
#print axioms S06.level_coefficient_nonnegative
#print axioms S06.parity_gap
#print axioms S06.centered_gap
#print axioms S06.sharp_radius_le_outer
