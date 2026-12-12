module
public import Proof
public import Mathlib.Algebra.MvPolynomial.Funext

@[expose] public section
open scoped BigOperators
namespace EncabulatorStrategy

variable {K ι κ : Type*} [Field K] [CharZero K] [Fintype ι]

/-- The linear encoding applied to the vector of field polynomials. -/
noncomputable def projectedPolynomial (d : κ → ι → K) (f : ι → MvPolynomial ι K) (r : κ) :=
  ∑ i, MvPolynomial.C (d r i) * f i

/-- Apply one monomial coefficient of the Jacobian to a direction. -/
noncomputable def coefficientAction (f : ι → MvPolynomial ι K) (m : ι →₀ ℕ) (v : ι → K) :
    ι → K :=
  fun i => ∑ j, MvPolynomial.coeff m (MvPolynomial.pderiv j (f i)) * v j

/-- A pointwise polynomial reduction exists precisely when each Jacobian
coefficient preserves the kernel. A supplied linear section provides an
explicit reduced field by evaluating the projected polynomial on that section. -/
def CoefficientLumping (D : (ι → K) →ₗ[K] (κ → K)) (S : (κ → K) →ₗ[K] (ι → K))
    (d : κ → ι → K) (f : ι → MvPolynomial ι K) : Prop :=
  (∀ x r, D x r = ∑ i, d r i * x i) →
  (∀ y, D (S y) = y) →
  ((∀ x r, MvPolynomial.eval x (projectedPolynomial d f r) =
      MvPolynomial.eval (S (D x)) (projectedPolynomial d f r)) ↔
    (∀ m v, D v = 0 → D (coefficientAction f m v) = 0))

end EncabulatorStrategy

namespace EncabulatorStrategy

variable {K ι κ : Type*} [Field K] [CharZero K] [Fintype ι]

private noncomputable def directionalPolynomial (p : MvPolynomial ι K) (v : ι → K) :=
  ∑ j, MvPolynomial.C (v j) * MvPolynomial.pderiv j p

omit [CharZero K] in
private theorem coefficient_projection (D : (ι → K) →ₗ[K] (κ → K))
    (d : κ → ι → K) (f : ι → MvPolynomial ι K)
    (rows : ∀ x r, D x r = ∑ i, d r i * x i)
    (r : κ) (v : ι → K) (m : ι →₀ ℕ) :
    MvPolynomial.coeff m (directionalPolynomial (projectedPolynomial d f r) v) =
      D (coefficientAction f m v) r := by
  rw [rows]
  simp only [directionalPolynomial, projectedPolynomial, coefficientAction,
    map_sum, MvPolynomial.pderiv_C_mul, MvPolynomial.coeff_sum,
    MvPolynomial.coeff_C_mul, Finset.mul_sum]
  rw [Finset.sum_comm]
  apply Finset.sum_congr rfl
  intro i _
  apply Finset.sum_congr rfl
  intro j _
  ring

theorem coefficient_lumping (D : (ι → K) →ₗ[K] (κ → K)) (S : (κ → K) →ₗ[K] (ι → K))
    (d : κ → ι → K) (f : ι → MvPolynomial ι K) : CoefficientLumping D S d f := by
  intro rows right
  let _ : Infinite K := Infinite.of_injective (fun n : ℕ => (n : K)) Nat.cast_injective
  constructor
  · intro reduction m v hv
    funext r
    have same : ∀ x y, D x = D y →
        MvPolynomial.eval x (projectedPolynomial d f r) =
          MvPolynomial.eval y (projectedPolynomial d f r) := by
      intro x y xy
      rw [reduction x r, reduction y r, xy]
    have gradient := (polynomial_fibres D (projectedPolynomial d f r)).mp same
    have identity : directionalPolynomial (projectedPolynomial d f r) v = 0 := by
      apply MvPolynomial.funext
      intro x
      simpa only [directionalPolynomial, map_sum, map_mul, MvPolynomial.eval_C, map_zero]
        using gradient x v hv
    have equal := congrArg (MvPolynomial.coeff m) identity
    simpa only [coefficient_projection D d f rows, MvPolynomial.coeff_zero, Pi.zero_apply]
      using equal
  · intro coeffZero
    have condition : ∀ r x v, D v = 0 →
        ∑ j, v j * MvPolynomial.eval x (MvPolynomial.pderiv j (projectedPolynomial d f r)) = 0 := by
      intro r x v hv
      have identity : directionalPolynomial (projectedPolynomial d f r) v = 0 := by
        apply MvPolynomial.ext
        intro m
        rw [coefficient_projection D d f rows, MvPolynomial.coeff_zero]
        exact congrFun (coeffZero m v hv) r
      simpa only [directionalPolynomial, map_sum, map_mul, MvPolynomial.eval_C, map_zero]
        using congrArg (fun z => MvPolynomial.eval x z) identity
    intro x r
    exact quotient_solve D S (projectedPolynomial d f) right condition r x

end EncabulatorStrategy

#print axioms EncabulatorStrategy.coefficient_lumping
