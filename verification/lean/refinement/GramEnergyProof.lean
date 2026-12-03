import GramEnergyTranslated

namespace Encabulator.Native

theorem gramEnergy_accepts_iff (energy magnitude : Rat) :
    gramEnergyAccepts energy magnitude = true ↔ energy < 0 ∧ energy = -magnitude := by
  have hneg : energy < 0 ↔ energy.num < 0 := by simp [Rat.lt_iff]
  rw [hneg]
  simp only [gramEnergyAccepts, Bool.and_eq_true, decide_eq_true_eq,
    Int.sign_eq_neg_one_iff_neg, Int.sign_eq_one_iff_pos]
  constructor
  · intro ⟨⟨⟨he, hm⟩, ha⟩, hd⟩
    refine ⟨he, Rat.ext ?_ ?_⟩
    · rw [Rat.neg_num]
      rcases Int.natAbs_eq_natAbs_iff.mp ha with h | h <;> omega
    · simpa only [Rat.neg_den] using hd
  · rintro ⟨he, rfl⟩
    simp_all [Rat.neg_num, Rat.neg_den, Int.natAbs_neg] <;> omega

#print axioms gramEnergy_accepts_iff

end Encabulator.Native
