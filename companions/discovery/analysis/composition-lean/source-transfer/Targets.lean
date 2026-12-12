module
public import Mathlib.Analysis.InnerProductSpace.Basic
public import Mathlib.Tactic.Linarith
public import Mathlib.Tactic.Ring

@[expose] public section

namespace EncabulatorSourceTransfer

open scoped BigOperators

variable {I : Type*} [Fintype I]

/-- Squared norm in the source coefficient metric. -/
noncomputable def energy (x : I → ℝ) : ℝ := ∑ i, x i ^ 2

/-- Quadratic form of a finite real matrix in the same coordinates. -/
noncomputable def form (H : I → I → ℝ) (x : I → ℝ) : ℝ :=
  ∑ i, ∑ j, H i j * (x i * x j)

/-- Caller-established entry enclosures with a symmetric radius matrix.
The final clause checks a uniform upper bound on its row sums. -/
def EntryBounds (H M R : I → I → ℝ) (δ : ℝ) : Prop :=
  (∀ i j, |H i j - M i j| ≤ R i j) ∧
  (∀ i j, R i j = R j i) ∧
  ∀ i, ∑ j, R i j ≤ δ

/-- Pointwise transfer from the full verified entry enclosure. -/
def RadiusTransfer (H M R : I → I → ℝ) (δ : ℝ) : Prop :=
  EntryBounds H M R δ →
  ∀ x, |form H x - form M x| ≤ δ * energy x

/-- A strict midpoint certificate at shift a + δ implies the source lower bound. -/
def LowerTransfer (H M R : I → I → ℝ) (δ a : ℝ) : Prop :=
  EntryBounds H M R δ →
  (∀ x, 0 < energy x → (a + δ) * energy x < form M x) →
  ∀ x, 0 < energy x → a * energy x < form H x

end EncabulatorSourceTransfer
