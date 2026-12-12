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
