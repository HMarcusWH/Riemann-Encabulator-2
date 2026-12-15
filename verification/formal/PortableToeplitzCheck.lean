module

public import PortableFilterCheck
public import Mathlib.Analysis.InnerProductSpace.Spectrum
public import Mathlib.Analysis.InnerProductSpace.Projection.Reflection

/-!
A finite Toeplitz moment argument. No strict positivity or inverse is required
of the matrix. Two reflections extend the shift on the Gram vectors to an
orthogonal operator. Its symmetric part supplies a cosine representation of
the moments, so a lower bound applies to every circle-positive competitor.
-/

@[expose] public section

open scoped RealInnerProductSpace
open Submodule

namespace Encabulator.PortableFilter

variable {m n : ℕ}

/-- The diagonal number of an entry of a symmetric Toeplitz matrix. -/
def lag (i j : Fin (n+1)) : Fin (n+1) :=
  ⟨i.val - j.val + (j.val - i.val), by omega⟩

/-- Verify a rational weighted Gram factorization of the shifted matrix.
Triangularity of the supplied factors is unnecessary for soundness. -/
def toeplitz (A : Rows m n) (s q : ℚ) (w : Vec m)
    (L : Fin (n+1) → Vec (n+1)) (D : Vec (n+1)) : Bool :=
  decide ((∀ i, 0 ≤ w i ∧ w i ≤ 1) ∧ (∀ k, 0 ≤ D k) ∧
    ∀ i j, moment A s w (lag i j) - (if i = j then q else 0) =
      ∑ k, L i k * D k * L j k)

def checkToeplitz (A : Rows m n) (signs : List ℚ) (s q : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (lower : ℚ → Fin (n+1) → Vec (n+1))
    (diag : ℚ → Vec (n+1)) (boundary : Option ℕ) : Bool :=
  decide (s ∈ signs ∧ a 0 = 1 ∧ cost A s a = q) &&
    boundaryCheck a boundary &&
    signs.all (fun t => decide (t = -1 ∨ t = 1) &&
      toeplitz A t q (box t) (lower t) (diag t))

section Orbit

variable {E : Type*} [NormedAddCommGroup E] [InnerProductSpace ℝ E]
variable [FiniteDimensional ℝ E]

/-- Reflection in the orthogonal complement of the differences exchanges
paired vectors whenever all the pair sums are orthogonal to the differences. -/
private theorem swapPairs {ι : Type*} (x y : ι → E)
    (h : ∀ i j, ⟪x i - y i, x j + y j⟫ = 0) :
    ∃ R : E ≃ₗᵢ[ℝ] E, ∀ i, R (x i) = y i := by
  let K := Submodule.span ℝ (Set.range fun i => x i - y i)
  refine ⟨Kᗮ.reflection, fun i => ?_⟩
  have hp : x i + y i ∈ Kᗮ := by
    have le : K ≤ (ℝ ∙ (x i + y i))ᗮ := by
      apply Submodule.span_le.mpr
      rintro _ ⟨j, rfl⟩
      exact mem_orthogonal_singleton_iff_inner_left.mpr (h j i)
    exact (K.mem_orthogonal' _).mpr fun _ hu =>
      mem_orthogonal_singleton_iff_inner_right.mp (le hu)
  have hm : x i - y i ∈ K := Submodule.subset_span ⟨i, rfl⟩
  have plus := reflection_mem_subspace_eq_self hp
  have minus := reflection_mem_subspace_orthogonal_precomplement_eq_neg hm
  rw [map_add] at plus
  rw [map_sub] at minus
  apply ext_inner_right ℝ
  intro z
  have p := congrArg (fun u => ⟪u, z⟫) plus
  have q := congrArg (fun u => ⟪u, z⟫) minus
  simp only [inner_add_left, inner_sub_left, inner_neg_left] at p q
  linarith

/-- Reversing the prefix and then the whole sequence advances every vector
except the last by exactly one position. -/
private theorem gramShift (v : Fin (n+1) → E) (r : Fin (n+1) → ℝ)
    (h : ∀ i j, ⟪v i, v j⟫ = r (lag i j)) :
    ∃ U : E ≃ₗᵢ[ℝ] E, ∀ i : Fin n, U (v i.castSucc) = v i.succ := by
  obtain ⟨R, hR⟩ := swapPairs v (fun i => v i.rev) (by
    intro i j
    have h₁ : lag i.rev j.rev = lag i j := by
      apply Fin.ext
      simp only [lag, Fin.val_rev]
      omega
    have h₂ : lag i.rev j = lag i j.rev := by
      apply Fin.ext
      simp only [lag, Fin.val_rev]
      omega
    rw [inner_sub_left, inner_add_right, inner_add_right, h, h, h, h, h₁, h₂]
    ring)
  obtain ⟨S, hS⟩ := swapPairs (fun i : Fin n => v i.castSucc) (fun i => v i.rev.castSucc) (by
    intro i j
    have h₁ : lag i.rev.castSucc j.rev.castSucc = lag i.castSucc j.castSucc := by
      apply Fin.ext
      simp only [lag, Fin.val_castSucc, Fin.val_rev]
      omega
    have h₂ : lag i.rev.castSucc j.castSucc = lag i.castSucc j.rev.castSucc := by
      apply Fin.ext
      simp only [lag, Fin.val_castSucc, Fin.val_rev]
      omega
    rw [inner_sub_left, inner_add_right, inner_add_right, h, h, h, h, h₁, h₂]
    ring)
  refine ⟨S.trans R, fun i => ?_⟩
  change R (S (v i.castSucc)) = v i.succ
  rw [hS, hR]
  congr 1
  apply Fin.ext
  simp only [Fin.val_rev, Fin.val_castSucc, Fin.val_succ]
  omega

omit [FiniteDimensional ℝ E] in
private theorem orbit_eq (v : Fin (n+1) → E) (U : E ≃ₗᵢ[ℝ] E)
    (h : ∀ i : Fin n, U (v i.castSucc) = v i.succ) (j : Fin (n+1)) :
    U^[j.val] (v 0) = v j := by
  induction j using Fin.induction with
  | zero => rfl
  | succ i ih =>
    change U^[i.val + 1] (v 0) = _
    rw [Function.iterate_succ_apply', show U^[i.val] (v 0) = _ from ih, h]

omit [FiniteDimensional ℝ E] in
private theorem dual_iterate (U : E ≃ₗᵢ[ℝ] E) (x y : E) (j : ℕ) :
    ⟪U^[j] x, y⟫ = ⟪x, U.symm^[j] y⟫ := by
  induction j generalizing y with
  | zero => rfl
  | succ j ih =>
    rw [Function.iterate_succ_apply', U.inner_map_eq_flip, ih, Function.iterate_succ_apply]

private theorem cos_step (j : ℕ) (θ : ℝ) :
    Real.cos (((j+2 : ℕ) : ℝ) * θ) + Real.cos (j * θ) =
    2 * Real.cos θ * Real.cos (((j+1 : ℕ) : ℝ) * θ) := by
  have h₁ : ((j+2 : ℕ) : ℝ) * θ = ((j+1 : ℕ) : ℝ) * θ + θ := by push_cast; ring
  have h₂ : (j : ℝ) * θ = ((j+1 : ℕ) : ℝ) * θ - θ := by push_cast; ring
  rw [h₁, h₂, Real.cos_add, Real.cos_sub]
  ring

omit [FiniteDimensional ℝ E] in
private theorem symmOrbit (U : E ≃ₗᵢ[ℝ] E) (x e : E) (θ : ℝ)
    (h : ∀ z, ⟪e, U z⟫ + ⟪e, U.symm z⟫ = 2 * Real.cos θ * ⟪e, z⟫) (j : ℕ) :
    ⟪e, U^[j] x⟫ + ⟪e, U.symm^[j] x⟫ = 2 * ⟪e, x⟫ * Real.cos (j * θ) := by
  induction j using Nat.twoStepInduction with
  | zero => simp [two_mul]
  | one => simpa [mul_assoc, mul_comm, mul_left_comm] using h x
  | more j ih₀ ih₁ =>
    have p := h (U^[j+1] x)
    have q := h (U.symm^[j+1] x)
    rw [← Function.iterate_succ_apply' (f := ⇑U) (j+1),
      show U.symm (U^[j+1] x) = U^[j] x by rw [Function.iterate_succ_apply', U.symm_apply_apply]] at p
    rw [← Function.iterate_succ_apply' (f := ⇑U.symm) (j+1),
      show U (U.symm^[j+1] x) = U.symm^[j] x by rw [Function.iterate_succ_apply', U.apply_symm_apply]] at q
    linarith only [p, q, ih₀, congrArg (fun t : ℝ => 2 * Real.cos θ * t) ih₁,
      congrArg (fun t : ℝ => 2 * ⟪e,x⟫ * t) (cos_step j θ)]

/-- The eigenvectors of U + U⁻¹ give nonnegative squared amplitudes.
This produces a cosine measure without assuming rationality of its nodes. -/
private theorem orbitMeasure (U : E ≃ₗᵢ[ℝ] E) (x : E) :
    ∃ (θ t : Fin (Module.finrank ℝ E) → ℝ), (∀ i, 0 ≤ t i) ∧
      ∀ j : ℕ, ⟪x, U^[j] x⟫ = ∑ i, t i * Real.cos (j * θ i) := by
  let S : E →ₗ[ℝ] E := U.toLinearEquiv.toLinearMap + U.symm.toLinearEquiv.toLinearMap
  have sym : S.IsSymmetric := by
    intro u v
    change ⟪U u + U.symm u, v⟫ = ⟪u, U v + U.symm v⟫
    rw [inner_add_left, U.inner_map_eq_flip, U.symm.inner_map_eq_flip, U.symm_symm,
      inner_add_right, add_comm]
  let e := sym.eigenvectorBasis rfl
  let θ := fun i => Real.arccos ⟪e i, U (e i)⟫
  have char (i) (z : E) :
      ⟪e i, U z⟫ + ⟪e i, U.symm z⟫ = 2 * Real.cos (θ i) * ⟪e i, z⟫ := by
    have eig (y : E) :
        ⟪e i, U y⟫ + ⟪e i, U.symm y⟫ = (sym.eigenvalues rfl i) * ⟪e i, y⟫ := by
      rw [← inner_add_right]
      change ⟪e i, S y⟫ = _
      rw [← sym (e i) y]
      have he : S (e i) = (sym.eigenvalues rfl i) • e i := sym.apply_eigenvectorBasis rfl i
      rw [he, real_inner_smul_left]
    have val := eig (e i)
    rw [← U.inner_map_eq_flip, real_inner_comm (e i) (U (e i)),
      real_inner_self_eq_norm_sq, e.norm_eq_one, one_pow, mul_one, ← two_mul] at val
    have range := real_inner_mem_Icc_of_norm_eq_one (e.norm_eq_one i)
      (show ‖U (e i)‖ = 1 by rw [U.norm_map, e.norm_eq_one])
    unfold θ
    rw [Real.cos_arccos range.1 range.2, val, eig]
  refine ⟨θ, fun i => ⟪x, e i⟫ ^ 2, fun _ => sq_nonneg _, fun j => ?_⟩
  have h : ⟪x, U^[j] x⟫ + ⟪x, U.symm^[j] x⟫ =
      2 * ∑ i, ⟪x, e i⟫ ^ 2 * Real.cos (j * θ i) := by
    rw [← e.sum_inner_mul_inner x (U^[j] x), ← e.sum_inner_mul_inner x (U.symm^[j] x),
      ← Finset.sum_add_distrib, Finset.mul_sum]
    refine Finset.sum_congr rfl fun i _ => ?_
    rw [← mul_add, symmOrbit U x (e i) (θ i) (char i) j, real_inner_comm x (e i)]
    ring
  rw [← dual_iterate U x x j, real_inner_comm x (U^[j] x)] at h
  linarith

/-- Finite real Toeplitz Gram matrices, including singular matrices, have
moments which pair nonnegatively with every nonnegative cosine polynomial. -/
theorem toeplitzGram_nonneg (v : Fin (n+1) → E) (r b : Fin (n+1) → ℝ)
    (h : ∀ i j, ⟪v i, v j⟫ = r (lag i j))
    (hc : ∀ θ : ℝ, 0 ≤ ∑ j : Fin (n+1), b j * Real.cos (j.val * θ)) :
    0 ≤ ∑ j, r j * b j := by
  obtain ⟨U, hU⟩ := gramShift v r h
  obtain ⟨θ, t, ht, repr⟩ := orbitMeasure U (v 0)
  have expansion (j : Fin (n+1)) : r j = ∑ i, t i * Real.cos (j.val * θ i) := by
    have hj : lag 0 j = j := by ext; simp [lag]
    rw [← repr, orbit_eq v U hU j, h, hj]
  calc
    0 ≤ ∑ i, t i * ∑ j, b j * Real.cos (j.val * θ i) :=
      Finset.sum_nonneg fun i _ => mul_nonneg (ht i) (hc (θ i))
    _ = ∑ j, r j * b j := by
      simp only [expansion, Finset.sum_mul, Finset.mul_sum]
      rw [Finset.sum_comm]
      refine Finset.sum_congr rfl fun _ _ => ?_
      refine Finset.sum_congr rfl fun _ _ => ?_
      ring

end Orbit

/-- A nonnegative weighted Gram identity provides the lower bound without
restricting the competitor to rational coefficients or to a finite angle grid. -/
theorem toeplitz_sound (A : Rows m n) (s q : ℚ) (w : Vec m)
    (L : Fin (n+1) → Vec (n+1)) (D : Vec (n+1)) (h : toeplitz A s q w L D = true)
    (b : Fin (n+1) → ℝ) (hb : b 0 = 1)
    (hc : ∀ θ : ℝ, 0 ≤ ∑ j : Fin (n+1), b j * Real.cos (j.val * θ)) :
    (q : ℝ) ≤ realCost A s b := by
  obtain ⟨bounds, diag, gram⟩ := of_decide_eq_true h
  let r : Fin (n+1) → ℝ := fun j => (moment A s w j : ℝ) - if j = 0 then (q : ℝ) else 0
  let v : Fin (n+1) → EuclideanSpace ℝ (Fin (n+1)) :=
    fun i => WithLp.toLp 2 fun k => (L i k : ℝ) * Real.sqrt (D k : ℝ)
  have gram' (i j) : ⟪v i, v j⟫ = r (lag i j) := by
    have ij : lag i j = 0 ↔ i = j := by
      simp only [Fin.ext_iff, lag, Fin.val_zero]
      omega
    have identity := congrArg (fun x : ℚ => (x : ℝ)) (gram i j)
    have shift : ((if i = j then q else 0 : ℚ) : ℝ) =
        (if i = j then (q : ℝ) else 0) := by split <;> simp
    simp only [Rat.cast_sub, shift, Rat.cast_sum, Rat.cast_mul] at identity
    unfold r v
    simp only [ij, EuclideanSpace.inner_toLp_toLp]
    rw [identity]
    unfold dotProduct
    refine Finset.sum_congr rfl fun k _ => ?_
    have d : 0 ≤ (D k : ℝ) := by exact_mod_cast diag k
    simp only [Pi.star_apply, star_trivial]
    calc
      _ = (L i k : ℝ) * (Real.sqrt (D k) * Real.sqrt (D k)) * L j k := by ring
      _ = _ := by rw [Real.mul_self_sqrt d]
  have pos := toeplitzGram_nonneg v r b gram' hc
  have residual : ∑ j, r j * b j = (∑ j, (moment A s w j : ℝ) * b j) - q := by
    simp [r, sub_mul, Finset.sum_sub_distrib, ite_mul, hb]
  rw [residual] at pos
  have pairing : (∑ j, (moment A s w j : ℝ) * b j) =
      ∑ i, (w i : ℝ) * (s * ∑ j, (A i j : ℝ) * b j) := by
    simp only [moment, Rat.cast_sum, Rat.cast_mul, Finset.sum_mul, Finset.mul_sum, mul_assoc]
    exact Finset.sum_comm
  rw [pairing] at pos
  exact (sub_nonneg.mp pos).trans (Finset.sum_le_sum fun i _ =>
    hinge _ _ (by exact_mod_cast (bounds i).1) (by exact_mod_cast (bounds i).2))

/-- The selected feasible polynomial attains the claimed minimum, and every
allowed sign has a valid lower bound against all feasible real competitors. -/
theorem checkToeplitz_sound (A : Rows m n) (signs : List ℚ) (s q : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (lower : ℚ → Fin (n+1) → Vec (n+1))
    (diag : ℚ → Vec (n+1)) (boundary : Option ℕ)
    (h : checkToeplitz A signs s q a box lower diag boundary = true) :
    s ∈ signs ∧ a 0 = 1 ∧ (∀ θ : ℝ, 0 ≤ circle a θ) ∧
    realCost A s (fun j => (a j : ℝ)) = (q : ℝ) ∧
    ∀ t ∈ signs, (t = -1 ∨ t = 1) ∧
      ∀ b : Fin (n+1) → ℝ, b 0 = 1 →
        (∀ θ : ℝ, 0 ≤ ∑ j : Fin (n+1), b j * Real.cos (j.val * θ)) →
        (q : ℝ) ≤ realCost A t b := by
  obtain ⟨first, duals⟩ := Bool.and_eq_true_iff.mp h
  obtain ⟨data, pos⟩ := Bool.and_eq_true_iff.mp first
  obtain ⟨hs, h0, hq⟩ := of_decide_eq_true data
  refine ⟨hs, h0, boundary_sound a boundary h0 pos, ?_, ?_⟩
  · rw [← hq]
    simp [realCost, cost, Rat.cast_sum, Rat.cast_mul, Rat.cast_max]
  · intro t ht
    obtain ⟨admissible, bound⟩ := Bool.and_eq_true_iff.mp (List.all_eq_true.mp duals t ht)
    exact ⟨of_decide_eq_true admissible, toeplitz_sound A t q (box t) (lower t) (diag t) bound⟩

end Encabulator.PortableFilter

#print axioms Encabulator.PortableFilter.toeplitzGram_nonneg
#print axioms Encabulator.PortableFilter.toeplitz_sound
#print axioms Encabulator.PortableFilter.checkToeplitz_sound
