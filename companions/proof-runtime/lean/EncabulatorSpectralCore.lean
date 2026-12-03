import Zeta23.OPICARound4.ArithmeticFrontier.SourceColumnCore
import Mathlib.Analysis.Matrix.Hermitian
import Mathlib.LinearAlgebra.Matrix.PosDef
import Mathlib.Algebra.Order.Chebyshev
import Mathlib.Tactic.Linarith

noncomputable section

open scoped ComplexOrder BigOperators
open Matrix WithLp Zeta23.OPICARound4.ArithmeticFrontier

namespace Encabulator.SpectralCore

variable {n r : Type*} [Fintype n] [Fintype r] [DecidableEq n] [DecidableEq r]

abbrev lin (A : Matrix r n ℂ) : EuclideanSpace ℂ n →ₗ[ℂ] EuclideanSpace ℂ r :=
  Matrix.toEuclideanLin A

def frobeniusSquared (A : Matrix n n ℂ) : ℝ := ∑ i, ∑ j, ‖A i j‖ ^ 2

omit [Fintype r] [DecidableEq r] in
private theorem lin_mul_apply {m : Type*} [Fintype m] [DecidableEq m]
    (A : Matrix r m ℂ) (B : Matrix m n ℂ) (x : EuclideanSpace ℂ n) :
    lin (A * B) x = lin A (lin B x) := by
  change toLp 2 ((A * B) *ᵥ ofLp x) = toLp 2 (A *ᵥ (B *ᵥ ofLp x))
  rw [Matrix.mulVec_mulVec]

private theorem lin_adjoint (A : Matrix n r ℂ) :
    (lin A).adjoint = lin Aᴴ := by
  simp only [lin, Matrix.toEuclideanLin_eq_toLin_orthonormal, Matrix.toLin_conjTranspose]

private theorem norm_mul_vec_le (A : Matrix n n ℂ) (x : EuclideanSpace ℂ n) {η : ℝ}
    (hη : 0 ≤ η) (hA : frobeniusSquared A ≤ η ^ 2) :
    ‖lin A x‖ ≤ η * ‖x‖ := by
  apply (sq_le_sq₀ (norm_nonneg _) (mul_nonneg hη (norm_nonneg _))).mp
  have rowBound (i : n) :
      ‖(lin A x) i‖ ^ 2 ≤ (∑ j, ‖A i j‖ ^ 2) * ‖x‖ ^ 2 := by
    have rowNorm : ‖(lin A x) i‖ ≤ ∑ j, ‖A i j‖ * ‖x j‖ := by
      change ‖∑ j, A i j * x j‖ ≤ _
      simpa only [norm_mul] using norm_sum_le (Finset.univ : Finset n) (fun j => A i j * x j)
    calc
      _ ≤ (∑ j, ‖A i j‖ * ‖x j‖) ^ 2 :=
        (sq_le_sq₀ (norm_nonneg _) (le_trans (norm_nonneg _) rowNorm)).mpr rowNorm
      _ ≤ _ := by
        rw [EuclideanSpace.norm_sq_eq x]
        exact Finset.sum_mul_sq_le_sq_mul_sq _ _ _
  calc
    ‖lin A x‖ ^ 2 = ∑ i, ‖(lin A x) i‖ ^ 2 := EuclideanSpace.norm_sq_eq _
    _ ≤ ∑ i, (∑ j, ‖A i j‖ ^ 2) * ‖x‖ ^ 2 := Finset.sum_le_sum fun i _ => rowBound i
    _ = frobeniusSquared A * ‖x‖ ^ 2 := by rw [frobeniusSquared, Finset.sum_mul]
    _ ≤ (η * ‖x‖) ^ 2 := by
      rw [mul_pow]
      exact mul_le_mul_of_nonneg_right hA (sq_nonneg _)

theorem shift_bound (H P : Matrix n n ℂ) (B : Matrix n r ℂ) (C : Matrix r n ℂ)
    {ε η : ℝ} (hH : H.IsHermitian) (hP : P = B * C)
    (hη : 0 ≤ η) (hbudget : η ≤ ε / 4) (hleak : frobeniusSquared (H - P * H) ≤ η ^ 2)
    (hcore : (Bᴴ * H * B + ((11 * ε / 12 : ℝ) : ℂ) • (Bᴴ * B)).PosSemidef) :
    ∀ x : EuclideanSpace ℂ n, -ε * ‖x‖ ^ 2 ≤ (inner ℂ (lin H x) x).re := by
  apply core_shift_certificate_of_columns (lin H) (lin B)
    (Matrix.isSymmetric_toEuclideanLin_iff.mpr hH) hη hbudget
  · intro x q hq
    have hmem : lin (P * H) x ∈ LinearMap.range (lin B) := by
      refine ⟨lin C (lin H x), ?_⟩
      rw [hP, lin_mul_apply, lin_mul_apply]
    have hz : inner ℂ (lin (P * H) x) q = 0 :=
      Submodule.inner_right_of_mem_orthogonal hmem hq
    have hid : inner ℂ (lin (H - P * H) x) q = inner ℂ (lin H x) q := by
      change inner ℂ (Matrix.toEuclideanLin (H - P * H) x) q = _
      simp only [map_sub, LinearMap.sub_apply, inner_sub_left, lin]
      rw [show inner ℂ (Matrix.toEuclideanLin (P * H) x) q = 0 from hz, sub_zero]
    rw [← hid]
    exact (norm_inner_le_norm _ _).trans
      (mul_le_mul_of_nonneg_right (norm_mul_vec_le _ x hη hleak) (norm_nonneg _))
  · intro c
    let K := Bᴴ * H * B + ((11 * ε / 12 : ℝ) : ℂ) • (Bᴴ * B)
    have hpos : 0 ≤ (inner ℂ (lin K c) c).re := by
      have h := (Complex.nonneg_iff.mp (hcore.dotProduct_mulVec_nonneg (ofLp c))).1
      change 0 ≤ RCLike.re (inner ℂ (lin K c) c)
      rw [inner_re_symm (𝕜 := ℂ), EuclideanSpace.inner_eq_star_dotProduct, dotProduct_comm]
      exact h
    have hlin : lin K c = lin Bᴴ (lin H (lin B c)) +
        ((11 * ε / 12 : ℝ) : ℂ) • lin Bᴴ (lin B c) := by
      calc
        lin K c = lin (Bᴴ * H * B) c + ((11 * ε / 12 : ℝ) : ℂ) • lin (Bᴴ * B) c := by
          simp only [K, lin, map_add, map_smul, LinearMap.add_apply, LinearMap.smul_apply]
        _ = _ := by rw [lin_mul_apply, lin_mul_apply, lin_mul_apply]
    rw [hlin, inner_add_left, inner_smul_left, ← lin_adjoint B, LinearMap.adjoint_inner_left,
      LinearMap.adjoint_inner_left, inner_self_eq_norm_sq_to_K] at hpos
    simp only [Complex.add_re, Complex.conj_ofReal, Complex.mul_re,
      Complex.ofReal_re, Complex.ofReal_im, zero_mul, sub_zero] at hpos
    change 0 ≤ (inner ℂ (lin H (lin B c)) (lin B c)).re +
      (11 * ε / 12) * (((‖lin B c‖ : ℝ) : ℂ) ^ 2).re at hpos
    rw [← Complex.ofReal_pow, Complex.ofReal_re] at hpos
    linarith

end Encabulator.SpectralCore
