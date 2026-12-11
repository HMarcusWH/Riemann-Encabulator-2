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
