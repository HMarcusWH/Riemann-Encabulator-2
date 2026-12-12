module
public import Mathlib.Data.Real.Basic
public import Mathlib.Tactic.Linarith
public import Mathlib.Tactic.Ring

@[expose] public section
namespace EncabulatorOptimality

noncomputable def cost (r p T z : ℝ) : ℝ := z ^ 2 / r + (T - z) ^ 2 / p

noncomputable def clipped (r p T a : ℝ) : ℝ := min a (T * r / (r + p))

/-- The candidate belongs to the constrained interval. -/
def Feasible (r p T a : ℝ) : Prop :=
  0 < r → 0 < p → 0 ≤ T → 0 ≤ a →
  let x := clipped r p T a
  0 ≤ x ∧ x ≤ T ∧ x ≤ a

/-- Quantitative optimality holds on the entire half-line y ≤ a. -/
def StrongGap (r p T a y : ℝ) : Prop :=
  0 < r → 0 < p → y ≤ a →
  let x := clipped r p T a
  (r + p) * (y - x) ^ 2 ≤ r * p * (cost r p T y - cost r p T x)

/-- Exact scalar minimization on the original closed feasible interval. -/
def ClippedMinimum (r p T a y : ℝ) : Prop :=
  0 < r → 0 < p → 0 ≤ T → 0 ≤ a → 0 ≤ y → y ≤ T → y ≤ a →
  let x := min a (T * r / (r + p))
  x ^ 2 / r + (T - x) ^ 2 / p ≤ y ^ 2 / r + (T - y) ^ 2 / p

/-- Equality characterizes the unique minimizing point. -/
def UniqueMinimum (r p T a y : ℝ) : Prop :=
  0 < r → 0 < p → y ≤ a →
  (cost r p T y = cost r p T (clipped r p T a) ↔ y = clipped r p T a)

end EncabulatorOptimality

namespace EncabulatorOptimality

theorem feasible (r p T a : ℝ) : Feasible r p T a := by
  intro hr hp hT ha
  have hsum := add_pos hr hp
  have hupper : T * r / (r + p) ≤ T := by
    apply (div_le_iff₀ hsum).mpr
    rw [mul_add]
    exact le_add_of_nonneg_right (mul_nonneg hT hp.le)
  exact ⟨le_min ha (div_nonneg (mul_nonneg hT hr.le) hsum.le),
    (min_le_right _ _).trans hupper, min_le_left _ _⟩

theorem strong_gap (r p T a y : ℝ) : StrongGap r p T a y := by
  intro hr hp hya
  let x := clipped r p T a
  have hsum := add_pos hr hp
  have hscale (z : ℝ) : r * p * cost r p T z = z ^ 2 * p + r * (T - z) ^ 2 := by
    rw [cost, div_add_div _ _ hr.ne' hp.ne', mul_div_cancel₀ _ (mul_pos hr hp).ne']
  have hprojection : 0 ≤ (y - x) * (x * (r + p) - T * r) := by
    dsimp only [x, clipped]
    rcases le_total a (T * r / (r + p)) with hcap | hinterior
    · rw [min_eq_left hcap]
      exact mul_nonneg_of_nonpos_of_nonpos (sub_nonpos.mpr hya)
        (sub_nonpos.mpr ((le_div_iff₀ hsum).mp hcap))
    · rw [min_eq_right hinterior, div_mul_cancel₀ _ hsum.ne', sub_self, mul_zero]
  change (r + p) * (y - x) ^ 2 ≤ r * p * (cost r p T y - cost r p T x)
  rw [mul_sub, hscale, hscale]
  linarith only [hprojection]

theorem clipped_minimum (r p T a y : ℝ) : ClippedMinimum r p T a y := by
  intro hr hp _ _ _ _ hya
  have hgap := strong_gap r p T a y hr hp hya
  have h := (mul_nonneg (add_pos hr hp).le (sq_nonneg _)).trans hgap
  exact sub_nonneg.mp (nonneg_of_mul_nonneg_right h (mul_pos hr hp))

theorem unique_minimum (r p T a y : ℝ) : UniqueMinimum r p T a y := by
  intro hr hp hya
  constructor
  · intro hcost
    have hgap := strong_gap r p T a y hr hp hya
    dsimp only at hgap
    rw [hcost, sub_self, mul_zero] at hgap
    have heq := le_antisymm hgap (mul_nonneg (add_pos hr hp).le (sq_nonneg _))
    exact sub_eq_zero.mp (sq_eq_zero_iff.mp
      ((mul_eq_zero.mp heq).resolve_left (add_pos hr hp).ne'))
  · intro h
    rw [h]

end EncabulatorOptimality

#print axioms EncabulatorOptimality.feasible
#print axioms EncabulatorOptimality.strong_gap
#print axioms EncabulatorOptimality.clipped_minimum
#print axioms EncabulatorOptimality.unique_minimum
