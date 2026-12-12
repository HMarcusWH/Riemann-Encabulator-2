module
public import Mathlib.Algebra.MvPolynomial.PDeriv
public import Mathlib.Algebra.MvPolynomial.Eval
public import Mathlib.Algebra.Polynomial.Derivative
public import Mathlib.Algebra.Polynomial.Roots
public import Mathlib.Analysis.Calculus.FDeriv.Comp
public import Mathlib.Analysis.Calculus.FDeriv.Linear
public import Mathlib.LinearAlgebra.Basis.VectorSpace
public import Mathlib.Tactic.Abel
public import Mathlib.Tactic.Ring

@[expose] public section
open scoped BigOperators
namespace EncabulatorStrategy

variable {K V Y U : Type*}

section Calculus
variable [CommRing K] {ι : Type*} [Fintype ι]

/-- Pull a multivariate polynomial back to an exact formal affine line. -/
noncomputable def affineLine (p : MvPolynomial ι K) (x v : ι → K) : Polynomial K :=
  MvPolynomial.eval₂ Polynomial.C (fun i => Polynomial.C (x i) + Polynomial.C (v i) * Polynomial.X) p

/-- Formal chain rule, without any topology or continuity hypotheses. -/
def AffineChain (p : MvPolynomial ι K) (x v : ι → K) : Prop :=
  (affineLine p x v).derivative =
    ∑ i, Polynomial.C (v i) * affineLine (MvPolynomial.pderiv i p) x v

end Calculus

section Field
variable [Field K] [CharZero K] {ι J : Type*} [Fintype ι]
variable [AddCommGroup Y] [Module K Y]

/-- Directional derivatives vanish precisely when the polynomial is constant
on the fibres of the given linear representation over a characteristic-zero field. -/
def PolynomialFibres (D : (ι → K) →ₗ[K] Y) (p : MvPolynomial ι K) : Prop :=
  (∀ x y, D x = D y → MvPolynomial.eval x p = MvPolynomial.eval y p) ↔
    (∀ x v, D v = 0 →
      ∑ i, v i * MvPolynomial.eval x (MvPolynomial.pderiv i p) = 0)

/-- When the projected vector field is represented by p and a fibre criterion
has been checked, a linear right inverse constructs the reduced field. -/
def QuotientSolve (D : (ι → K) →ₗ[K] Y) (S : Y →ₗ[K] (ι → K))
    (p : J → MvPolynomial ι K) : Prop :=
  (∀ y, D (S y) = y) →
  (∀ j x v, D v = 0 →
    ∑ i, v i * MvPolynomial.eval x (MvPolynomial.pderiv i (p j)) = 0) →
  ∀ j x, MvPolynomial.eval x (p j) = MvPolynomial.eval (S (D x)) (p j)

end Field

section Composition
variable {X Y Z O : Type*}

/-- Both the vector-field and output goals cross the same checked interface. -/
def VectorFieldComposition (D : X → Y) (E : Y → Z)
    (f : X → X) (g : Y → Y) (h : Z → Z)
    (c : X → O) (d : Y → O) (e : Z → O) : Prop :=
  (∀ x, D (f x) = g (D x)) → (∀ y, E (g y) = h (E y)) →
  (∀ x, c x = d (D x)) → (∀ y, d y = e (E y)) →
  ∀ x, E (D (f x)) = h (E (D x)) ∧ c x = e (E (D x))

end Composition

section Blocks
variable [Field K] [AddCommGroup V] [Module K V]

/-- A verified projector gives exhaustive and unique original-state coordinates. -/
def ProjectionSplit (P : V →ₗ[K] V) : Prop :=
  P.comp P = P →
  ∀ x, ∃! uv : V × V, P uv.1 = uv.1 ∧ P uv.2 = 0 ∧ uv.1 + uv.2 = x

/-- A commuting projector gives both the forward reduction and the reverse
lifting of a linear equation. No assumption of nonsingularity is needed. -/
def CommutingSplit (P A : V →ₗ[K] V) : Prop :=
  A.comp P = P.comp A →
  ∀ u v b, P u = u → P v = 0 →
    (A (u + v) = b ↔ A u = P b ∧ A v = b - P b)

/-- A scalar self-adjoint commutant proves absence of any proper reducing
projector certified by the specified bilinear metric. -/
def ScalarCommutant {I : Type*} (A : I → V →ₗ[K] V) (B : V → V → K) : Prop :=
  (∀ P : V →ₗ[K] V, (∀ i, P.comp (A i) = (A i).comp P) →
    (∀ u v, B (P u) v = B u (P v)) → ∃ t : K, P = t • LinearMap.id) →
  ∀ P : V →ₗ[K] V, P.comp P = P →
    (∀ i, P.comp (A i) = (A i).comp P) →
    (∀ u v, B (P u) v = B u (P v)) →
    P = 0 ∨ P = LinearMap.id

end Blocks

section Displacements
variable [Field K] {ι κ : Type*}

/-- Disjoint diagonal spectra make the rectangular Sylvester operator
injective, so an exact generator specifies a unique original matrix. -/
def DiagonalDisplacement (m : ι → K) (n : κ → K) : Prop :=
  (∀ i j, m i ≠ n j) →
  Function.Injective (fun a : ι → κ → K => fun i j => m i * a i j - a i j * n j)

end Displacements

section Tangents
variable [NontriviallyNormedField K]
variable [NormedAddCommGroup V] [NormedSpace K V]
variable [NormedAddCommGroup Y] [NormedSpace K Y]

/-- Evaluate a finite sequence of state-dependent linearizations.
The states are given explicitly and need not form an actual trajectory. -/
def tangentWord {S T : Type*} (A : S → T → T) : List S → T → T
  | [], v => v
  | p :: ps, v => tangentWord A ps (A p v)

/-- Exact nonlinear intertwining transports every supplied derivative, then
every finite product of those derivatives on the same pair of spaces. -/
def TangentQuotient (D : V →L[K] Y) (f : V → V) (g : Y → Y)
    (A : V → V →L[K] V) (R : Y → Y →L[K] Y) : Prop :=
  (∀ p, D (f p) = g (D p)) →
  (∀ p, HasFDerivAt f (A p) p) →
  (∀ y, HasFDerivAt g (R y) y) →
  (∀ p, D.comp (A p) = (R (D p)).comp D) ∧
  ∀ ps v, D (tangentWord (fun p z => A p z) ps v) =
    tangentWord (fun p z => R (D p) z) ps (D v)

end Tangents

end EncabulatorStrategy
