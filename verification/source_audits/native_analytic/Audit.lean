import Zeta23.OPICATerminal.Analytic.LiteralRampBound.ExponentialAutocorrelation
import Zeta23.OPICARound6.PrimeDeficit.Source
import Zeta23.OPICAFollowup.ProfileEulerMaclaurin

namespace EncabulatorNativeAnalytic

open Zeta23.OPICARound6.PrimeDeficit Zeta23.OPICAFollowup

/-- Normalize the finite arithmetic definition directly at the selected window. -/
theorem normalizedLiteral {x : ℝ} (hx : 2 ≤ x) :
    literalG x / x =
      (∑ n ∈ Finset.Icc 1 ⌊x⌋₊,
        ArithmeticFunction.vonMangoldt n * (1 / (n : ℝ) - 1 / x)) -
      Real.log x + (1 + Real.eulerMascheroniConstant) := by
  have hx0 : x ≠ 0 := by linarith
  have hs : (∑ n ∈ Finset.Icc 1 ⌊x⌋₊,
      ArithmeticFunction.vonMangoldt n * (x / (n : ℝ) - 1)) / x =
      ∑ n ∈ Finset.Icc 1 ⌊x⌋₊,
        ArithmeticFunction.vonMangoldt n * (1 / (n : ℝ) - 1 / x) := by
    rw [Finset.sum_div]
    apply Finset.sum_congr rfl
    intro n hn
    have hn0 : (n : ℝ) ≠ 0 := by
      exact_mod_cast (show n ≠ 0 from Nat.ne_of_gt ((Finset.mem_Icc.mp hn).1))
    field_simp [hx0, hn0] <;> ring
  unfold literalG
  rw [add_div, sub_div, hs]
  field_simp [hx0] <;> ring

/-- Pointwise cubic bound used for the native radius on the positive real tail. -/
theorem bernoulliThreeEighth (x : ℝ) : |bernoulliThree x| ≤ 1 / 8 := by
  let f := Int.fract x
  have hf : 0 ≤ f := Int.fract_nonneg _
  have hf' : f ≤ 1 := (Int.fract_lt_one _).le
  have hp : |f * (1 - f)| ≤ 1 / 4 := by
    rw [abs_of_nonneg (mul_nonneg hf (sub_nonneg.mpr hf'))]
    nlinarith [sq_nonneg (f - 1 / 2)]
  have hh : |f - 1 / 2| ≤ 1 / 2 := abs_le.mpr ⟨by linarith, by linarith⟩
  have h : bernoulliThree x = -(f * (1 - f)) * (f - 1 / 2) := by
    dsimp [bernoulliThree, f]
    ring
  rw [h, abs_mul, abs_neg]
  calc
    _ ≤ (1 / 4 : ℝ) * (1 / 2) := mul_le_mul hp hh (abs_nonneg _) (by norm_num)
    _ = _ := by norm_num

open MeasureTheory Set Filter

/-- The native radius bounds the scaled integral remaining after the signed endpoint. -/
theorem scaledTailRadius {s x : ℝ} (hs : 0 < s) (hx : 0 < x) :
    s * (s + 1) * (s + 2) / 6 *
        ‖∫ t in Ioi x, (bernoulliThree t : ℂ) * (t : ℂ) ^ (-(s : ℂ) - 3)‖ ≤
      s * (s + 1) / 48 * x ^ (-s - 2) := by
  have hi : IntegrableOn (fun t : ℝ => t ^ (-s - 3)) (Ioi x) :=
    integrableOn_Ioi_rpow_of_lt (by linarith) hx
  have hnorm : ‖∫ t in Ioi x, (bernoulliThree t : ℂ) * (t : ℂ) ^ (-(s : ℂ) - 3)‖ ≤
      ∫ t in Ioi x, (1 / 8 : ℝ) * t ^ (-s - 3) := by
    apply norm_integral_le_of_norm_le (hi.const_mul (1 / 8))
    apply (ae_restrict_iff' measurableSet_Ioi).mpr
    apply Eventually.of_forall
    intro t ht
    have ht0 : 0 < t := hx.trans ht
    rw [norm_mul, Complex.norm_real, Real.norm_eq_abs, Complex.norm_cpow_eq_rpow_re_of_pos ht0]
    rw [show (-(s : ℂ) - 3).re = -s - 3 by simp]
    exact mul_le_mul_of_nonneg_right (bernoulliThreeEighth _) (Real.rpow_nonneg ht0.le _)
  have hden : s + 2 ≠ 0 := by linarith
  calc
    _ ≤ s * (s + 1) * (s + 2) / 6 * (∫ t in Ioi x, (1 / 8 : ℝ) * t ^ (-s - 3)) :=
      mul_le_mul_of_nonneg_left hnorm (by positivity)
    _ = _ := by
      rw [integral_const_mul, integral_Ioi_rpow_of_lt (by linarith) hx,
        show -s - 3 + 1 = -s - 2 by ring]
      have h : -(x ^ (-s - 2)) / (-s - 2) = x ^ (-s - 2) / (s + 2) := by
        rw [show -s - 2 = -(s + 2) by ring, div_neg, neg_div, neg_neg]
      rw [h]
      field_simp [hden] <;> ring

end EncabulatorNativeAnalytic
