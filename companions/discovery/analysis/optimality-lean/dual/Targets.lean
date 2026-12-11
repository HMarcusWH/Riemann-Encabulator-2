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
