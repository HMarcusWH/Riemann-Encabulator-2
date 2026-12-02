import Mathlib.Algebra.BigOperators.Ring.Finset
import Mathlib.Data.Real.Basic
import Mathlib.Tactic

open scoped BigOperators

noncomputable section

namespace FiniteMomentAudit

/-- The diagonal chart transports moment `j` using moments `j` and `j+2`. -/
theorem chart_moment {ι : Type*} (s : Finset ι) (n y : ι → ℝ) (beta : ℝ) (j : ℕ) :
    ∑ i ∈ s, (beta + n i ^ 2) * y i * n i ^ j =
      beta * (∑ i ∈ s, y i * n i ^ j) + ∑ i ∈ s, y i * n i ^ (j + 2) := by
  rw [Finset.mul_sum, ← Finset.sum_add_distrib]
  apply Finset.sum_congr rfl
  intro i _
  rw [pow_add]
  ring

/-- A zero center is the condition for recovering a vector by shift after unshift. -/
theorem shift_unshift (n y : ℝ) (hcenter : n = 0 → y = 0) :
    n * (if n = 0 then 0 else y / n) = y := by
  split_ifs with h
  · simp [h, hcenter h]
  · field_simp

private def l1 (t : ℝ) : ℝ := (t-4)*(t-9)*(t-16) / ((1-4)*(1-9)*(1-16))
private def l2 (t : ℝ) : ℝ := (t-1)*(t-9)*(t-16) / ((4-1)*(4-9)*(4-16))
private def l3 (t : ℝ) : ℝ := (t-1)*(t-4)*(t-16) / ((9-1)*(9-4)*(9-16))
private def l4 (t : ℝ) : ℝ := (t-1)*(t-4)*(t-9) / ((16-1)*(16-4)*(16-9))

/-- The four fixed squared anchors reproduce the four moment monomials. -/
theorem reproduce (t : ℝ) :
    (l1 t + l2 t + l3 t + l4 t = 1) ∧
    (l1 t + 4*l2 t + 9*l3 t + 16*l4 t = t) ∧
    (l1 t + 4^2*l2 t + 9^2*l3 t + 16^2*l4 t = t^2) ∧
    (l1 t + 4^3*l2 t + 9^3*l3 t + 16^3*l4 t = t^3) := by
  dsimp [l1, l2, l3, l4]
  exact ⟨by ring, by ring, by ring, by ring⟩

/-- Pointwise physical norm bounds on a chart coordinate. -/
theorem chart_weight_bounds (beta nSquared cutoffSquared : ℝ) (hbeta : 0 < beta)
    (hn : 0 ≤ nSquared) (hcutoff : nSquared ≤ cutoffSquared) :
    beta^2 ≤ (beta+nSquared)^2 ∧ (beta+nSquared)^2 ≤ (beta+cutoffSquared)^2 := by
  have hmid : 0 ≤ beta+nSquared := by linarith
  constructor
  · exact pow_le_pow_left₀ hbeta.le (by linarith) 2
  · exact pow_le_pow_left₀ hmid (by linarith) 2

end FiniteMomentAudit

#print axioms FiniteMomentAudit.chart_moment
#print axioms FiniteMomentAudit.shift_unshift
#print axioms FiniteMomentAudit.reproduce
#print axioms FiniteMomentAudit.chart_weight_bounds
