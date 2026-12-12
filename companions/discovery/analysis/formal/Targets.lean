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
