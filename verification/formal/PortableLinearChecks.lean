import EncabulatorLinearProgram
import EncabulatorLinearProgramBounds
import EncabulatorLinearSystem
import Mathlib.Data.Rat.BigOperators
import Mathlib.Data.Rat.Cast.Order
import Mathlib.Tactic.NormNum

namespace Encabulator.PortableLinear
open Matrix

abbrev Vec (n : ℕ) := Fin n → ℚ
abbrev Mat (m n : ℕ) := Matrix (Fin m) (Fin n) ℚ

def checkInconsistency (A : Mat m n) (b y : Vec m) : Bool :=
  decide ((∀ j, (y ᵥ* A) j = 0) ∧ y ⬝ᵥ b ≠ 0)

def checkFarkas (A : Mat m n) (b y : Vec m) : Bool :=
  decide ((∀ j, 0 ≤ (y ᵥ* A) j) ∧ y ⬝ᵥ b < 0)

def checkOptimal (A : Mat m n) (b : Vec m) (c x : Vec n) (y : Vec m) (value : ℚ) : Bool :=
  decide ((∀ j, 0 ≤ x j) ∧ (∀ i, (A *ᵥ x) i = b i) ∧ c ⬝ᵥ x = value ∧
    (∀ j, (y ᵥ* A) j ≤ c j) ∧ y ⬝ᵥ b = value)

def checkUnbounded (A : Mat m n) (b : Vec m) (c x ray : Vec n) : Bool :=
  decide ((∀ j, 0 ≤ x j) ∧ (∀ i, (A *ᵥ x) i = b i) ∧ (∀ j, 0 ≤ ray j) ∧
    (∀ i, (A *ᵥ ray) i = 0) ∧ c ⬝ᵥ ray < 0)

noncomputable section

def realVec (x : Vec n) : Fin n → ℝ := fun i => (x i : ℝ)
def realMat (A : Mat m n) : Matrix (Fin m) (Fin n) ℝ := fun i j => (A i j : ℝ)

private theorem dot_real (x y : Vec n) : realVec x ⬝ᵥ realVec y = ((x ⬝ᵥ y : ℚ) : ℝ) := by
  simp [realVec, dotProduct, Rat.cast_sum, Rat.cast_mul]

private theorem left_real (A : Mat m n) (y : Vec m) (j : Fin n) :
    (realVec y ᵥ* realMat A) j = ((y ᵥ* A) j : ℚ) := by
  simp [realVec, realMat, Matrix.vecMul, dotProduct, Rat.cast_sum, Rat.cast_mul]

private theorem right_real (A : Mat m n) (x : Vec n) (i : Fin m) :
    (realMat A *ᵥ realVec x) i = ((A *ᵥ x) i : ℚ) := by
  simp [realVec, realMat, Matrix.mulVec, dotProduct, Rat.cast_sum, Rat.cast_mul]

private theorem nonneg_real (x : Vec n) (h : ∀ j, 0 ≤ x j) : ∀ j, 0 ≤ realVec x j := by
  intro j
  unfold realVec
  exact_mod_cast h j

private theorem feasible_real (A : Mat m n) (x : Vec n) (b : Vec m) (h : ∀ i, (A *ᵥ x) i = b i) :
    realMat A *ᵥ realVec x = realVec b := by
  funext i
  rw [right_real, h i]
  rfl

theorem inconsistency_sound (A : Mat m n) (b y : Vec m) (h : checkInconsistency A b y = true) :
    ¬ ∃ x : Fin n → ℝ, realMat A *ᵥ x = realVec b := by
  obtain ⟨annihilates, obstructs⟩ := of_decide_eq_true h
  apply Encabulator.LinearSystem.inconsistent _ _ (realVec y)
  · funext j
    rw [left_real, annihilates j]
    simp
  · rw [dot_real]
    exact_mod_cast obstructs

theorem farkas_sound (A : Mat m n) (b y : Vec m) (h : checkFarkas A b y = true) :
    ¬ ∃ x : Fin n → ℝ, (∀ j, 0 ≤ x j) ∧ realMat A *ᵥ x = realVec b := by
  obtain ⟨dual, contradiction⟩ := of_decide_eq_true h
  apply Encabulator.LinearProgram.farkas_infeasible _ _ (realVec y)
  · intro j
    rw [left_real]
    exact_mod_cast dual j
  · rw [dot_real]
    exact_mod_cast contradiction

theorem optimal_sound (A : Mat m n) (b : Vec m) (c x : Vec n) (y : Vec m) (value : ℚ)
    (h : checkOptimal A b c x y value = true) :
    (∀ j, 0 ≤ realVec x j) ∧ realMat A *ᵥ realVec x = realVec b ∧
    realVec c ⬝ᵥ realVec x = (value : ℝ) ∧
    ∀ q : Fin n → ℝ, (∀ j, 0 ≤ q j) → realMat A *ᵥ q = realVec b → (value : ℝ) ≤ realVec c ⬝ᵥ q := by
  obtain ⟨positive, feasible, primalValue, dual, dualValue⟩ := of_decide_eq_true h
  refine ⟨nonneg_real _ positive, feasible_real _ _ _ feasible, ?_, ?_⟩
  · rw [dot_real, primalValue]
  · apply Encabulator.LinearProgramBounds.dual_bound _ _ (realVec y)
    · intro j
      rw [left_real]
      unfold realVec
      exact_mod_cast dual j
    · rw [dot_real, dualValue]

theorem unbounded_sound (A : Mat m n) (b : Vec m) (c x ray : Vec n)
    (h : checkUnbounded A b c x ray = true) :
    ∀ B : ℝ, ∃ q : Fin n → ℝ, (∀ j, 0 ≤ q j) ∧ realMat A *ᵥ q = realVec b ∧ realVec c ⬝ᵥ q < B := by
  obtain ⟨positive, feasible, rayPositive, kernel, decreases⟩ := of_decide_eq_true h
  apply Encabulator.LinearProgramBounds.unbounded_below _ _ _ (realVec x) (realVec ray)
    (nonneg_real _ positive) (feasible_real _ _ _ feasible) (nonneg_real _ rayPositive)
  · funext i
    rw [right_real, kernel i]
    simp
  · rw [dot_real]
    exact_mod_cast decreases

end
end Encabulator.PortableLinear

#print axioms Encabulator.PortableLinear.inconsistency_sound
#print axioms Encabulator.PortableLinear.farkas_sound
#print axioms Encabulator.PortableLinear.optimal_sound
#print axioms Encabulator.PortableLinear.unbounded_sound
