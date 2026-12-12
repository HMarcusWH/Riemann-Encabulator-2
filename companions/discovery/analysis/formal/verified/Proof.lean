module
public import Mathlib.Analysis.InnerProductSpace.Basic
public import Mathlib.Tactic.Linarith
public import Mathlib.Tactic.Ring

@[expose] public section
open scoped RealInnerProductSpace

namespace EncabulatorAnalysis

section Block

variable {E F : Type*} [NormedAddCommGroup E] [InnerProductSpace ℝ E]
  [NormedAddCommGroup F] [InnerProductSpace ℝ F]

/-- Quadratic form of the shifted block operator in orthogonal coordinates. -/
noncomputable def blockForm (A : E →ₗ[ℝ] E) (B : F →ₗ[ℝ] E) (V C : F →ₗ[ℝ] F)
    (x : E) (y : F) : ℝ :=
  ⟪x, A x⟫ + 2 * ⟪x, B y⟫ + ⟪y, V y + C y⟫

/-- Two completed vector squares expose three separately testable slacks. -/
def Completion (A : E →ₗ[ℝ] E) (B : F →ₗ[ℝ] E) (V C : F →ₗ[ℝ] F)
    (γ r : ℝ) (x : E) (y : F) : Prop :=
  γ * blockForm A B V C x y =
    γ * (⟪x, A x⟫ - γ * ‖x‖ ^ 2) +
    ‖γ • x + B y‖ ^ 2 +
    (r - (‖B y‖ ^ 2 + ‖C y‖ ^ 2)) +
    (γ * ⟪y, V y⟫ - γ ^ 2 / 4 * ‖y‖ ^ 2 - r) +
    ‖C y + (γ / 2) • y‖ ^ 2

/-- A direction-dependent joint residual budget gives global nonnegativity. -/
def WholeComplement (A : E →ₗ[ℝ] E) (B : F →ₗ[ℝ] E) (V C : F →ₗ[ℝ] F)
    (γ : ℝ) (budget : F → ℝ) : Prop :=
  0 < γ →
  (∀ x, γ * ‖x‖ ^ 2 ≤ ⟪x, A x⟫) →
  (∀ y, ‖B y‖ ^ 2 + ‖C y‖ ^ 2 ≤ budget y) →
  (∀ y, budget y ≤ γ * ⟪y, V y⟫ - γ ^ 2 / 4 * ‖y‖ ^ 2) →
  ∀ x y, 0 ≤ blockForm A B V C x y

end Block

section Witness

variable {E I : Type*} [NormedAddCommGroup E] [InnerProductSpace ℝ E] [Fintype I]

/-- A finite observation vector and its Gram matrix evaluated at one witness. -/
noncomputable def dualValue (r : E) (v : I → E) (c : I → ℝ) : ℝ :=
  2 * (∑ i, c i * ⟪v i, r⟫) -
    ∑ i, ∑ j, c i * (c j * ⟪v i, v j⟫)

/-- Any real coefficient vector yields a lower bound. Exact equality is attained
precisely for a reconstruction, including linearly dependent witness families. -/
def DualBound (r : E) (v : I → E) (c : I → ℝ) : Prop :=
  dualValue r v c ≤ ‖r‖ ^ 2 ∧
  (dualValue r v c = ‖r‖ ^ 2 ↔ (∑ i, c i • v i) = r)

end Witness

/-- A posteriori error for a prescribed fixed point, in a general normed group. -/
def ContractionError {E : Type*} [NormedAddCommGroup E]
    (T : E → E) (u x : E) (q : ℝ) : Prop :=
  0 ≤ q → q < 1 → T u = u →
  (∀ a b, ‖T a - T b‖ ≤ q * ‖a - b‖) →
  ‖x - u‖ ≤ ‖x - T x‖ / (1 - q)

/-- Final scalar maximization in the nested orthogonal shell estimate.
The inputs encode squared norms of the core and removed parts of a unit vector. -/
def ShellFactor {I : Type*} [Fintype I] (a₀ : ℝ) (a : I → ℝ) : Prop :=
  a₀ + ∑ i, a i = 1 →
  2 * (1 - a₀ ^ 2) - ∑ i, (a i) ^ 2 ≤
    4 * (Fintype.card I : ℝ) / (2 * (Fintype.card I : ℝ) + 1)

end EncabulatorAnalysis

namespace EncabulatorAnalysis

open scoped RealInnerProductSpace

section Block

variable {E F : Type*} [NormedAddCommGroup E] [InnerProductSpace ℝ E]
  [NormedAddCommGroup F] [InnerProductSpace ℝ F]

theorem completion (A : E →ₗ[ℝ] E) (B : F →ₗ[ℝ] E) (V C : F →ₗ[ℝ] F)
    (γ r : ℝ) (x : E) (y : F) : Completion A B V C γ r x y := by
  unfold Completion blockForm
  rw [inner_add_right, norm_add_sq_real, norm_add_sq_real,
    real_inner_smul_left, real_inner_smul_right, real_inner_comm y (C y)]
  simp only [norm_smul, mul_pow, Real.norm_eq_abs, sq_abs]
  ring

theorem whole_complement (A : E →ₗ[ℝ] E) (B : F →ₗ[ℝ] E) (V C : F →ₗ[ℝ] F)
    (γ : ℝ) (budget : F → ℝ) : WholeComplement A B V C γ budget := by
  intro hγ hcore hres hshift x y
  have hid := completion A B V C γ (budget y) x y
  unfold Completion at hid
  have h : 0 ≤ γ * blockForm A B V C x y := by
    rw [hid]
    exact add_nonneg
      (add_nonneg
        (add_nonneg
          (add_nonneg (mul_nonneg hγ.le (sub_nonneg.mpr (hcore x))) (sq_nonneg _))
          (sub_nonneg.mpr (hres y)))
        (sub_nonneg.mpr (hshift y)))
      (sq_nonneg _)
  exact nonneg_of_mul_nonneg_right h hγ

end Block

theorem dual_bound {E I : Type*} [NormedAddCommGroup E] [InnerProductSpace ℝ E]
    [Fintype I] (r : E) (v : I → E) (c : I → ℝ) : DualBound r v c := by
  let w := ∑ i, c i • v i
  have hpair : ⟪w, r⟫ = ∑ i, c i * ⟪v i, r⟫ := by
    simp only [w, sum_inner, real_inner_smul_left]
  have hgram : ‖w‖ ^ 2 = ∑ i, ∑ j, c i * (c j * ⟪v i, v j⟫) := by
    rw [← real_inner_self_eq_norm_sq, show w = ∑ i, c i • v i from rfl, sum_inner]
    simp only [real_inner_smul_left]
    simp only [inner_sum, real_inner_smul_right, Finset.mul_sum]
  have hid : dualValue r v c = ‖r‖ ^ 2 - ‖w - r‖ ^ 2 := by
    unfold dualValue
    rw [← hpair, ← hgram, norm_sub_sq_real]
    ring
  unfold DualBound
  rw [hid]
  constructor
  · exact sub_le_self _ (sq_nonneg _)
  · rw [sub_eq_self, sq_eq_zero_iff, norm_eq_zero, sub_eq_zero]

theorem contraction_error {E : Type*} [NormedAddCommGroup E]
    (T : E → E) (u x : E) (q : ℝ) : ContractionError T u x q := by
  intro _ hq hfix hcontract
  have htri : ‖x - u‖ ≤ ‖x - T x‖ + ‖T x - u‖ := by
    simpa only [sub_add_sub_cancel] using norm_add_le (x - T x) (T x - u)
  have hbound := hcontract x u
  rw [hfix] at hbound
  apply (le_div_iff₀ (sub_pos.mpr hq)).mpr
  linarith

theorem shell_factor {I : Type*} [Fintype I] (a₀ : ℝ) (a : I → ℝ) :
    ShellFactor a₀ a := by
  intro hsum
  let n : ℝ := Fintype.card I
  let t : ℝ := 1 / (2 * n + 1)
  have hn : 0 ≤ n := Nat.cast_nonneg _
  have ht : (2 * n + 1) * t = 1 := by
    have hp : 0 < 2 * n + 1 := by linarith
    exact mul_one_div_cancel hp.ne'
  have hsq : 0 ≤ ∑ i, ((a i) ^ 2 - 4 * t * a i + 4 * t ^ 2) := by
    apply Finset.sum_nonneg
    intro i _
    have hid : (a i) ^ 2 - 4 * t * a i + 4 * t ^ 2 = (a i - 2 * t) ^ 2 := by ring
    exact hid.symm ▸ sq_nonneg (a i - 2 * t)
  have hs : ∑ i, a i = 1 - a₀ := by linarith
  rw [Finset.sum_add_distrib, Finset.sum_sub_distrib,
    ← Finset.mul_sum, hs, Finset.sum_const, Finset.card_univ, nsmul_eq_mul] at hsq
  have hratio : 4 * n / (2 * n + 1) = 4 * n * t := by
    simp only [t, div_eq_mul_inv, one_mul]
  change _ ≤ 4 * n / (2 * n + 1)
  rw [hratio]
  change 0 ≤ ∑ i, (a i) ^ 2 - 4 * t * (1 - a₀) + n * (4 * t ^ 2) at hsq
  linarith only [hsq, sq_nonneg (a₀ - t), ht, congrArg (fun w : ℝ => w * t) ht]

end EncabulatorAnalysis

#print axioms EncabulatorAnalysis.completion
#print axioms EncabulatorAnalysis.whole_complement
#print axioms EncabulatorAnalysis.dual_bound
#print axioms EncabulatorAnalysis.contraction_error
#print axioms EncabulatorAnalysis.shell_factor
