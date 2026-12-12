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

namespace EncabulatorSourceTransfer

open scoped BigOperators

variable {I : Type*} [Fintype I]

private theorem coordinate_bound (e r u v : ℝ) (h : |e| ≤ r) :
    |e * (u * v)| ≤ r * (u ^ 2 + v ^ 2) / 2 := by
  have hr : 0 ≤ r := (abs_nonneg e).trans h
  have square_bound : |u| * |v| ≤ (u ^ 2 + v ^ 2) / 2 := by
    nlinarith only [sq_nonneg (|u| - |v|), sq_abs u, sq_abs v]
  calc
    |e * (u * v)| = |e| * (|u| * |v|) := by rw [abs_mul, abs_mul u v]
    _ ≤ r * (|u| * |v|) :=
      mul_le_mul_of_nonneg_right h (mul_nonneg (abs_nonneg u) (abs_nonneg v))
    _ ≤ r * ((u ^ 2 + v ^ 2) / 2) := mul_le_mul_of_nonneg_left square_bound hr
    _ = r * (u ^ 2 + v ^ 2) / 2 := by ring

theorem radiusTransfer (H M R : I → I → ℝ) (δ : ℝ) :
    RadiusTransfer H M R δ := by
  intro bounds x
  obtain ⟨entry, symmetric, rows⟩ := bounds
  have row_bound : (∑ i, ∑ j, R i j * x i ^ 2) ≤ δ * energy x := by
    unfold energy
    rw [Finset.mul_sum]
    apply Finset.sum_le_sum
    intro i _
    rw [← Finset.sum_mul]
    exact mul_le_mul_of_nonneg_right (rows i) (sq_nonneg (x i))
  have col_bound : (∑ i, ∑ j, R i j * x j ^ 2) ≤ δ * energy x := by
    rw [Finset.sum_comm]
    calc
      (∑ i, ∑ j, R j i * x i ^ 2) = ∑ i, ∑ j, R i j * x i ^ 2 := by
        apply Finset.sum_congr rfl
        intro i _
        apply Finset.sum_congr rfl
        intro j _
        rw [symmetric j i]
      _ ≤ δ * energy x := row_bound
  have diff_form : form H x - form M x = ∑ i, ∑ j, (H i j - M i j) * (x i * x j) := by
    unfold form
    rw [← Finset.sum_sub_distrib]
    apply Finset.sum_congr rfl
    intro i _
    rw [← Finset.sum_sub_distrib]
    apply Finset.sum_congr rfl
    intro j _
    rw [sub_mul]
  let e (i j : I) := (H i j - M i j) * (x i * x j)
  rw [diff_form]
  change |∑ i, ∑ j, e i j| ≤ δ * energy x
  calc
    |∑ i, ∑ j, e i j| ≤ ∑ i, |∑ j, e i j| :=
      Finset.abs_sum_le_sum_abs _ _
    _ ≤ ∑ i, ∑ j, |e i j| := by
      exact Finset.sum_le_sum (fun i _ => Finset.abs_sum_le_sum_abs (e i) _)
    _ ≤ ∑ i, ∑ j, R i j * (x i ^ 2 + x j ^ 2) / 2 := by
      exact Finset.sum_le_sum (fun i _ => Finset.sum_le_sum
        (fun j _ => coordinate_bound _ _ _ _ (entry i j)))
    _ = ((∑ i, ∑ j, R i j * x i ^ 2) + (∑ i, ∑ j, R i j * x j ^ 2)) / 2 := by
      simp only [mul_add, add_div, Finset.sum_add_distrib, ← Finset.sum_div]
    _ ≤ δ * energy x := by linarith only [row_bound, col_bound]

theorem lowerTransfer (H M R : I → I → ℝ) (δ a : ℝ) :
    LowerTransfer H M R δ a := by
  intro bounds strict x hx
  have e := radiusTransfer H M R δ bounds x
  have h := strict x hx
  rw [add_mul] at h
  linarith only [e, neg_abs_le (form H x - form M x), h]

#print axioms radiusTransfer
#print axioms lowerTransfer

end EncabulatorSourceTransfer
