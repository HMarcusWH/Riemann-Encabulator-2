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

namespace EncabulatorStrategy

variable {K V Y : Type*}

section Calculus
variable [CommRing K] {ι : Type*} [Fintype ι]

theorem affine_chain (p : MvPolynomial ι K) (x v : ι → K) : AffineChain p x v := by
  classical
  let T := MvPolynomial.eval₂Hom (R := K) (S₁ := Polynomial K) Polynomial.C
    (fun i => Polynomial.C (x i) + Polynomial.C (v i) * Polynomial.X)
  change (T p).derivative = ∑ i, Polynomial.C (v i) * T (MvPolynomial.pderiv i p)
  induction p using MvPolynomial.induction_on with
  | C a =>
      simp [T]
  | add p q hp hq =>
      simp only [map_add, hp, hq, mul_add, Finset.sum_add_distrib]
  | mul_X p j hp =>
      rw [map_mul, Polynomial.derivative_mul, hp]
      simp only [MvPolynomial.pderiv_mul, map_add, map_mul, mul_add, Finset.sum_add_distrib]
      have hfirst : (∑ i, Polynomial.C (v i) * (T (MvPolynomial.pderiv i p) * T (MvPolynomial.X j))) =
          (∑ i, Polynomial.C (v i) * T (MvPolynomial.pderiv i p)) * T (MvPolynomial.X j) := by
        rw [Finset.sum_mul]
        apply Finset.sum_congr rfl
        intro i _
        ac_rfl
      have hsecond : (∑ i, Polynomial.C (v i) * (T p * T (MvPolynomial.pderiv i (MvPolynomial.X j)))) =
          T p * Polynomial.C (v j) := by
        rw [Finset.sum_eq_single j]
        · simp [mul_comm]
        · intro i _ ne
          simp [MvPolynomial.pderiv_X_of_ne ne.symm]
        · intro h
          exact (h (Finset.mem_univ _)).elim
      rw [hfirst, hsecond]
      simp [T, MvPolynomial.coe_eval₂Hom]

omit [Fintype ι] in
private theorem eval_affine (p : MvPolynomial ι K) (x v : ι → K) (t : K) :
    (affineLine p x v).eval t = MvPolynomial.eval (x + t • v) p := by
  change Polynomial.evalRingHom t (MvPolynomial.eval₂ Polynomial.C _ p) = _
  rw [MvPolynomial.hom_eval₂]
  have coefficients : (Polynomial.evalRingHom t).comp Polynomial.C = RingHom.id K := by
    ext a
    simp
  rw [coefficients, MvPolynomial.eval₂_id]
  have points : (fun i => (Polynomial.evalRingHom t)
      (Polynomial.C (x i) + Polynomial.C (v i) * Polynomial.X)) = x + t • v := by
    funext i
    change (Polynomial.C (x i) + Polynomial.C (v i) * Polynomial.X).eval t =
      x i + t * v i
    rw [Polynomial.eval_add, Polynomial.eval_C, Polynomial.eval_mul,
      Polynomial.eval_C, Polynomial.eval_X, mul_comm (v i) t]
  rw [points]

private theorem derivative_eval (p : MvPolynomial ι K) (x v : ι → K) (t : K) :
    (affineLine p x v).derivative.eval t =
      ∑ i, v i * MvPolynomial.eval (x + t • v) (MvPolynomial.pderiv i p) := by
  have chain := affine_chain p x v
  unfold AffineChain at chain
  rw [chain]
  change Polynomial.evalRingHom t (∑ i, _) = _
  rw [map_sum]
  simp [eval_affine]

end Calculus

section Field
variable [Field K] [CharZero K] {ι J : Type*} [Fintype ι]
variable [AddCommGroup Y] [Module K Y]

theorem polynomial_fibres (D : (ι → K) →ₗ[K] Y) (p : MvPolynomial ι K) :
    PolynomialFibres D p := by
  let _ : Infinite K := Infinite.of_injective (fun n : ℕ => (n : K)) Nat.cast_injective
  constructor
  · intro constant x v hv
    have line : affineLine p x v = Polynomial.C (MvPolynomial.eval x p) := by
      apply Polynomial.funext
      intro t
      rw [eval_affine, Polynomial.eval_C]
      apply constant
      simp [hv]
    simpa [line] using (derivative_eval p x v (0 : K)).symm
  · intro zero x y xy
    let v := y - x
    have hv : D v = 0 := by simp [v, xy]
    have derivative : (affineLine p x v).derivative = 0 := by
      apply Polynomial.funext
      intro t
      rw [derivative_eval, Polynomial.eval_zero]
      exact zero (x + t • v) v hv
    have constant := Polynomial.eq_C_of_derivative_eq_zero derivative
    calc
      MvPolynomial.eval x p = (affineLine p x v).eval 0 := by simp [eval_affine]
      _ = (affineLine p x v).eval 1 := by rw [constant]; simp
      _ = MvPolynomial.eval y p := by
        rw [eval_affine]
        simp [v]

theorem quotient_solve (D : (ι → K) →ₗ[K] Y) (S : Y →ₗ[K] (ι → K))
    (p : J → MvPolynomial ι K) : QuotientSolve D S p := by
  intro sectionRight zero j x
  exact (polynomial_fibres D (p j)).mpr (zero j) x (S (D x)) (sectionRight (D x)).symm

end Field


section Composition
variable {X Y Z O : Type*}

theorem vector_field_composition (D : X → Y) (E : Y → Z)
    (f : X → X) (g : Y → Y) (h : Z → Z)
    (c : X → O) (d : Y → O) (e : Z → O) :
    VectorFieldComposition D E f g h c d e := by
  intro first second firstOutput secondOutput x
  exact ⟨congrArg E (first x) |>.trans (second (D x)),
    (firstOutput x).trans (secondOutput (D x))⟩

end Composition

section Blocks
variable [Field K] [AddCommGroup V] [Module K V]

theorem projection_split (P : V →ₗ[K] V) : ProjectionSplit P := by
  intro h x
  have act (z : V) : P (P z) = P z := LinearMap.congr_fun h z
  refine ⟨(P x, x - P x), ⟨act x, ?_, ?_⟩, ?_⟩
  · simp [act]
  · exact (add_comm _ _).trans (sub_add_cancel x (P x))
  · rintro ⟨u, v⟩ ⟨hu, hv, hsum⟩
    have hu' : u = P x := by rw [← hsum, map_add, hu, hv, add_zero]
    have hv' : v = x - P x := by
      calc
        v = (u + v) - u := (add_sub_cancel_left u v).symm
        _ = x - P x := congrArg₂ (· - ·) hsum hu'
    exact Prod.ext hu' hv'

theorem commuting_split (P A : V →ₗ[K] V) : CommutingSplit P A := by
  intro comm u v b hu hv
  have run (x : V) : A (P x) = P (A x) := LinearMap.congr_fun comm x
  have core : P (A u) = A u := by rw [← run, hu]
  have tail : P (A v) = 0 := by rw [← run, hv, map_zero]
  constructor
  · intro h
    have head : A u = P b := by rw [← h, map_add, map_add, core, tail, add_zero]
    refine ⟨head, ?_⟩
    calc
      A v = (A u + A v) - A u := (add_sub_cancel_left _ _).symm
      _ = b - P b := congrArg₂ (· - ·) (by rwa [← map_add]) head
  · rintro ⟨head, rest⟩
    rw [map_add, head, rest]
    exact (add_comm _ _).trans (sub_add_cancel b (P b))

theorem scalar_commutant {I : Type*} (A : I → V →ₗ[K] V) (B : V → V → K) :
    ScalarCommutant A B := by
  intro hypothesis P idem comm adj
  obtain ⟨t, hs⟩ := hypothesis P comm adj
  by_cases ht : t = 1
  · right
    simpa [ht] using hs
  · left
    ext x
    have h : (t - 1) • P x = 0 := by
      have step : P (P x) = P x := LinearMap.congr_fun idem x
      have changeScalar : t • P x = P (P x) := by
        rw [hs]
        simp
      simp [sub_smul, changeScalar, step]
    exact (smul_eq_zero.mp h).resolve_left (sub_ne_zero.mpr ht)

end Blocks

section Displacements
variable [Field K] {ι κ : Type*}

theorem diagonal_displacement (m : ι → K) (n : κ → K) :
    DiagonalDisplacement m n := by
  intro sep a b hab
  funext i j
  have eq := congrFun (congrFun hab i) j
  have h : (m i - n j) * a i j = (m i - n j) * b i j := by
    calc
      (m i - n j) * a i j = m i * a i j - a i j * n j := by ring
      _ = m i * b i j - b i j * n j := eq
      _ = (m i - n j) * b i j := by ring
  exact (mul_left_cancel₀ (sub_ne_zero.mpr (sep i j))) h

end Displacements

section Tangents
variable [NontriviallyNormedField K]
variable [NormedAddCommGroup V] [NormedSpace K V]
variable [NormedAddCommGroup Y] [NormedSpace K Y]

theorem tangent_quotient (D : V →L[K] Y) (f : V → V) (g : Y → Y)
    (A : V → V →L[K] V) (R : Y → Y →L[K] Y) :
    TangentQuotient D f g A R := by
  intro intertwine hf hg
  have transport (p : V) : D.comp (A p) = (R (D p)).comp D := by
    have first := (D.hasFDerivAt (x := f p)).comp p (hf p)
    have second := (hg (D p)).comp p (D.hasFDerivAt (x := p))
    have same : (D : V → Y) ∘ f = g ∘ D := funext intertwine
    rw [same] at first
    exact first.unique second
  refine ⟨transport, ?_⟩
  intro ps
  induction ps with
  | nil => intro v; rfl
  | cons p ps ih =>
      intro v
      simp only [tangentWord]
      rw [ih]
      have step : D (A p v) = R (D p) (D v) := by
        exact DFunLike.congr_fun (transport p) v
      rw [step]

end Tangents

end EncabulatorStrategy

#print axioms EncabulatorStrategy.affine_chain
#print axioms EncabulatorStrategy.polynomial_fibres
#print axioms EncabulatorStrategy.quotient_solve
#print axioms EncabulatorStrategy.vector_field_composition
#print axioms EncabulatorStrategy.projection_split
#print axioms EncabulatorStrategy.commuting_split
#print axioms EncabulatorStrategy.scalar_commutant
#print axioms EncabulatorStrategy.diagonal_displacement
#print axioms EncabulatorStrategy.tangent_quotient
