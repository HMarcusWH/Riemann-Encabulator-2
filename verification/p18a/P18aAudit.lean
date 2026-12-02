import Zeta23.OPICARound6.PrimeFactorPaths.FiniteSelectorEnergy
import Zeta23.OPICARound6.PrimeFactorPaths.ParityDeficitProduct

open Zeta23.OPICARound6.PrimeFactorPaths

#check FiniteSelectorEnergy.posSq_sub_le
#print axioms FiniteSelectorEnergy.posSq_sub_le
#check FiniteSelectorEnergy.signed_weight_energy_comparison
#print axioms FiniteSelectorEnergy.signed_weight_energy_comparison
#check FiniteSelectorEnergy.weighted_energy_comparison
#print axioms FiniteSelectorEnergy.weighted_energy_comparison
#check FiniteSelectorEnergy.weighted_sq_distance_le
#print axioms FiniteSelectorEnergy.weighted_sq_distance_le
#check ParityDeficitProduct.quadrant_remainder
#print axioms ParityDeficitProduct.quadrant_remainder
#check ParityDeficitProduct.weighted_absolute_remainder
#print axioms ParityDeficitProduct.weighted_absolute_remainder
#check ParityDeficitProduct.forced_coefficient
#print axioms ParityDeficitProduct.forced_coefficient

namespace P18aAudit

-- The pinned source states the remainder bound. This local consequence
-- identifies the opposed product with a clipped square difference.
theorem opposed_product_eq (e o : ℝ) :
    4 * max e 0 * max (-o) 0 = max ((max (e - o) 0) ^ 2 - (e + o) ^ 2) 0 := by
  by_cases h : 0 ≤ e ∧ o ≤ 0
  · obtain ⟨he, ho⟩ := h
    have hno : 0 ≤ -o := neg_nonneg.mpr ho
    rw [max_eq_left he, max_eq_left hno, max_eq_left (sub_nonneg.mpr (ho.trans he))]
    rw [show (e - o) ^ 2 - (e + o) ^ 2 = 4 * e * (-o) by ring]
    exact (max_eq_left (mul_nonneg (mul_nonneg (by norm_num) he) hno)).symm
  · have hz : 4 * max e 0 * max (-o) 0 = 0 := by
      rcases not_and_or.mp h with he | ho
      · rw [max_eq_right (le_of_lt (lt_of_not_ge he)), mul_zero, zero_mul]
      · rw [max_eq_right (neg_nonpos.mpr (le_of_lt (lt_of_not_ge ho))), mul_zero]
    have hb := (ParityDeficitProduct.quadrant_remainder e o).2
    rw [hz, sub_zero] at hb
    rw [hz, max_eq_right (sub_nonpos.mpr hb)]

#check opposed_product_eq
#print axioms opposed_product_eq

end P18aAudit
