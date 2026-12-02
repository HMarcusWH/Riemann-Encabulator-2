import Zeta23.ExceptionalZero.TwoTranslateSpectrum
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

open Zeta23.ExceptionalZero

#check twoTranslateWeilMatrix_det_sub_smul_one_factor
#print axioms twoTranslateWeilMatrix_det_sub_smul_one_factor
#check twoTranslateWeilMatrix_eigenvalue_iff
#print axioms twoTranslateWeilMatrix_eigenvalue_iff

namespace X01

theorem real_psd_signs (d c : ℚ) :
    0 ≤ d + c ∧ 0 ≤ d - c ↔ 0 ≤ d ∧ 0 ≤ d ^ 2 - c ^ 2 := by
  constructor
  · rintro ⟨hp, hm⟩
    exact ⟨by linarith, by nlinarith [mul_nonneg hp hm]⟩
  · rintro ⟨hd, hdet⟩
    constructor
    · by_contra! hp
      have hm : 0 < d - c := by linarith
      nlinarith [mul_neg_of_neg_of_pos hp hm]
    · by_contra! hm
      have hp : 0 < d + c := by linarith
      nlinarith [mul_neg_of_neg_of_pos hm hp]

theorem zero_diagonal_witness_energy (c : ℚ) :
    2 * c * (-c) * 1 = -2 * c ^ 2 := by ring

theorem schur_witness_energy (d c : ℚ) :
    d * ((-c) ^ 2 + d ^ 2) + 2 * c * (-c) * d = d * (d ^ 2 - c ^ 2) := by ring

end X01

#print axioms X01.real_psd_signs
#print axioms X01.zero_diagonal_witness_energy
#print axioms X01.schur_witness_energy
