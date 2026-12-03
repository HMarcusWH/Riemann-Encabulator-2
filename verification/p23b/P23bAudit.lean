import Zeta23.OPICARound4.SignedSpectral

open scoped BigOperators
open Zeta23.OPICARound4

namespace P23bAudit

/-- The positive part is the half-sum of signed mass and total variation. -/
theorem positive_mass {ι : Type*} [Fintype ι] (r : ι → ℝ) :
    ((∑ i, |r i|) + ∑ i, r i) / 2 = ∑ i, max (r i) 0 := by
  rw [← Finset.sum_add_distrib, Finset.sum_div]
  apply Finset.sum_congr rfl
  intro i _
  rcases le_total 0 (r i) with h | h
  · rw [abs_of_nonneg h, max_eq_left h]
    ring
  · rw [abs_of_nonpos h, max_eq_right h]
    ring

/-- At one pole, adding signed residues commutes with both finite evaluations. -/
theorem same_pole_group {ι : Type*} (s : Finset ι) (residue : ι → ℝ) (mu lam : ℝ)
    (_haway : mu ≠ lam) :
    (∑ i ∈ s, residue i / (mu - lam)) = (∑ i ∈ s, residue i) / (mu - lam) ∧
    (∑ i ∈ s, residue i / (mu - lam)^2) = (∑ i ∈ s, residue i) / (mu - lam)^2 := by
  constructor <;> rw [Finset.sum_div]

end P23bAudit

#print axioms signed_response_hasDerivAt
#print axioms resolvent_kernel_unit_interval
#print axioms signed_kernel_upper
#print axioms signed_resolvent_upper
#print axioms signed_response_lt_one_of_budget
#print axioms signed_prefix_abel
#print axioms signed_prefix_nonnegative
#print axioms P23bAudit.positive_mass
#print axioms P23bAudit.same_pole_group
