module
public import Mathlib.Data.Real.Basic
public import Mathlib.Tactic.Linarith

@[expose] public section
namespace EncabulatorOptimality

/-- One trace and one Frobenius energy give a bound for every slope,
including the degenerate zero-capacity case. -/
def SlopeBound (r x e u : ℝ) : Prop :=
  0 ≤ r → 0 ≤ e → x ^ 2 ≤ r * e → 2 * u * x - r * u ^ 2 ≤ e

/-- Two scalar trace-square bounds give a dual certificate on the capped domain.
The traces may be signed. The ranks and the block energies are nonnegative. -/
def AggregateDual (r p a T x z e f u v : ℝ) : Prop :=
  0 ≤ r → 0 ≤ p → 0 ≤ e → 0 ≤ f →
  x ^ 2 ≤ r * e → z ^ 2 ≤ p * f → x ≤ a → T ≤ x + z →
  0 ≤ u → u ≤ v →
  2 * (v * T - (v - u) * a) - r * u ^ 2 - p * v ^ 2 ≤ e + f

end EncabulatorOptimality

namespace EncabulatorOptimality

theorem slope_bound (r x e u : ℝ) : SlopeBound r x e u := by
  intro hr he hx
  rcases hr.eq_or_lt with hzero | hpos
  · subst r
    rw [zero_mul] at hx
    have h : x = 0 := sq_eq_zero_iff.mp (le_antisymm hx (sq_nonneg x))
    rw [h, mul_zero, zero_mul, sub_zero]
    exact he
  · apply (mul_le_mul_iff_right₀ hpos).mp
    linarith only [hx, sq_nonneg (x - r * u)]

theorem aggregate_dual (r p a T x z e f u v : ℝ) :
    AggregateDual r p a T x z e f u v := by
  intro hr hp he hf hx hz hcap htotal hu huv
  have hfirst := slope_bound r x e u hr he hx
  have hsecond := slope_bound p z f v hp hf hz
  have hsum := mul_le_mul_of_nonneg_left htotal (hu.trans huv)
  have hdeficit := mul_le_mul_of_nonneg_left hcap (sub_nonneg.mpr huv)
  linarith only [hfirst, hsecond, hsum, hdeficit]

end EncabulatorOptimality

#print axioms EncabulatorOptimality.slope_bound
#print axioms EncabulatorOptimality.aggregate_dual
