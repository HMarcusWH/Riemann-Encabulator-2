import Zeta23.OPICARound6.PrimeFactorPaths.NativeFullTransfer
import Zeta23.OPICARound6.PrimeFactorPaths.TwoShellCalibration

open Zeta23.OPICARound6.PrimeFactorPaths

namespace P18bAudit

/-- The unclamped survivor center yields the two scalar conservation terms. -/
theorem centered_conservation (N t P M m : ℝ) (h : P + M + t = N) :
    let c := (m - t) / 2
    (P - c) - (M - c) = P - M ∧ (P - c) + (M - c) = N - m := by
  dsimp
  constructor <;> linarith

private theorem local_transfer (R d e o H : ℝ) (hcharge : R - d = e - o)
    (hraw : |R| ≤ H) (hsurvivor : |e - o| ≤ H) :
    (max R 0)^2 ≤ 4 * max e 0 * max (-o) 0 + (e + o)^2 + 2 * H * |d| := by
  have hchange := FiniteSelectorEnergy.posSq_sub_le R (e - o) H hraw hsurvivor
  have hsub : R - (e - o) = d := by linarith
  rw [hsub] at hchange
  have hincrease := (le_abs_self ((max R 0)^2 - (max (e - o) 0)^2)).trans hchange
  linarith [(ParityDeficitProduct.quadrant_remainder e o).2]

private def orient (positive : Bool) (x : ℝ) : ℝ := if positive then x else -x

private def opposed (positive : Bool) (e o : ℝ) : ℝ :=
  if positive then 4 * max e 0 * max (-o) 0 else 4 * max o 0 * max (-e) 0

private theorem oriented_transfer (positive : Bool) (R d e o H : ℝ)
    (hcharge : R - d = e - o) (hraw : |R| ≤ H) (hsurvivor : |e - o| ≤ H) :
    (max (orient positive R) 0)^2 ≤ opposed positive e o + (e + o)^2 + 2 * H * |d| := by
  cases positive
  · have hcharge' : -R - -d = o - e := by linarith
    have hraw' : |-R| ≤ H := by simpa only [abs_neg] using hraw
    have hsurvivor' : |o - e| ≤ H := by rwa [abs_sub_comm]
    simpa [orient, opposed, abs_neg, add_comm o e] using
      local_transfer (-R) (-d) o e H hcharge' hraw' hsurvivor'
  · simpa [orient, opposed] using local_transfer R d e o H hcharge hraw hsurvivor

/-- Finite local transfer with explicit heights and one fixed polarity. -/
theorem finite_transfer {ι : Type*} (s : Finset ι) (positive : Bool)
    (w R d e o H : ι → ℝ) (hw : ∀ i ∈ s, 0 ≤ w i)
    (hcharge : ∀ i ∈ s, R i - d i = e i - o i)
    (hraw : ∀ i ∈ s, |R i| ≤ H i) (hsurvivor : ∀ i ∈ s, |e i - o i| ≤ H i) :
    (∑ i ∈ s, w i * (max (orient positive (R i)) 0)^2) ≤
      (∑ i ∈ s, w i * opposed positive (e i) (o i)) +
      (∑ i ∈ s, w i * (e i + o i)^2) +
      ∑ i ∈ s, w i * (2 * H i * |d i|) := by
  simp only [← Finset.sum_add_distrib, ← mul_add]
  exact Finset.sum_le_sum fun i hi =>
    mul_le_mul_of_nonneg_left
      (oriented_transfer positive (R i) (d i) (e i) (o i) (H i)
        (hcharge i hi) (hraw i hi) (hsurvivor i hi)) (hw i hi)

end P18bAudit

#print axioms RoughNodeCharges.charge_sub_survivors
#print axioms NativeCells.count_conservation
#print axioms NativeCells.survivorCharge_eq_counts
#print axioms NativeCells.deviation_difference
#print axioms NativeCells.deviation_sum
#print axioms NativeCells.weighted_deficit_transfer
#print axioms NativeCells.native_energy_bracket
#print axioms NativeFullTransfer.native_raw_energy_upper
#print axioms TwoShellCalibration.two_shell
#print axioms TwoShellCalibration.weighted_finite
#print axioms P18bAudit.centered_conservation
#print axioms P18bAudit.finite_transfer
