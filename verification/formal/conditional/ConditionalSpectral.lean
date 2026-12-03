import Mathlib.Data.Rat.Cast.Order
import Mathlib.Algebra.Order.BigOperators.Ring.Finset
import Mathlib.Data.Real.Basic
import Mathlib.LinearAlgebra.Matrix.Notation
import Mathlib.Tactic.NormNum

namespace Encabulator.ConditionalSpectral

open scoped BigOperators

abbrev Mat (n : ℕ) := Matrix (Fin n) (Fin n) ℚ

inductive Goal where
  | lower (n : ℕ) (matrix : Mat n) (bound : ℚ)
  | positive (n : ℕ) (matrix : Mat n)
  deriving DecidableEq

/-- Every checked atomic judgment has a symmetric square matrix in the native size domain. -/
def validMatrix (n : ℕ) (A : Mat n) : Bool :=
  decide (1 ≤ n ∧ n ≤ 24 ∧ A.transpose = A)

def Goal.valid : Goal → Bool
  | .lower n A _ | .positive n A => validMatrix n A

noncomputable def squareNorm (x : Fin n → ℝ) : ℝ := ∑ i, (x i)^2

noncomputable def form (A : Mat n) (x : Fin n → ℝ) : ℝ :=
  ∑ i, ∑ j, (A i j : ℝ) * x i * x j

def Goal.holds : Goal → Prop
  | .lower n A a => ∀ x : Fin n → ℝ, (a : ℝ) * squareNorm x ≤ form A x
  | .positive n A => ∀ x : Fin n → ℝ, x ≠ 0 → 0 < form A x

theorem form_add (A B : Mat n) (x : Fin n → ℝ) :
    form (A + B) x = form A x + form B x := by
  simp [form, Matrix.add_apply, add_mul, Finset.sum_add_distrib]

private theorem squareNorm_pos {x : Fin n → ℝ} (hx : x ≠ 0) : 0 < squareNorm x := by
  have h : ∃ i, x i ≠ 0 := by
    by_contra! h
    exact hx (funext h)
  obtain ⟨i, hi⟩ := h
  exact Finset.sum_pos' (fun j _ => sq_nonneg (x j)) ⟨i, Finset.mem_univ _, sq_pos_of_ne_zero hi⟩

def addResult : Goal → Goal → Option Goal
  | .lower n A a, .lower m B b =>
      if h : n = m then
        some (.lower n (A + Matrix.of (fun i j => B (Fin.cast h i) (Fin.cast h j))) (a + b))
      else none
  | _, _ => none

def weakenResult (source : Goal) (b : ℚ) : Option Goal :=
  match source with
  | .lower n A a => if b ≤ a then some (.lower n A b) else none
  | .positive _ _ => none

def positiveResult : Goal → Option Goal
  | .lower n A a => if 0 < a then some (.positive n A) else none
  | .positive _ _ => none

def outputCheck (candidate : Option Goal) (claimed : Goal) : Bool :=
  decide (claimed.valid = true ∧ candidate = some claimed)

def boundOrZero : Goal → ℚ
  | .lower _ _ b => b
  | .positive _ _ => 0

theorem add_sound {p q out : Goal} (h : outputCheck (addResult p q) out = true)
    (hp : p.holds) (hq : q.holds) : out.holds := by
  have eq := (of_decide_eq_true h).2
  cases p with
  | positive => simp [addResult] at eq
  | lower n A a =>
    cases q with
    | positive => simp [addResult] at eq
    | lower m B b =>
      by_cases hn : n = m
      · subst m
        simp [addResult] at eq
        subst out
        intro x
        have hB : Matrix.of (fun i j => B i j) = B := Matrix.ext fun _ _ => rfl
        simpa [form_add, Rat.cast_add, add_mul, hB] using add_le_add (hp x) (hq x)
      · simp [addResult, hn] at eq

theorem weaken_sound {p out : Goal} {b : ℚ} (h : outputCheck (weakenResult p b) out = true)
    (hp : p.holds) : out.holds := by
  have eq := (of_decide_eq_true h).2
  cases p with
  | positive => simp [weakenResult] at eq
  | lower n A a =>
    by_cases hba : b ≤ a
    · simp [weakenResult, hba] at eq
      subst out
      intro x
      have hreal : (b : ℝ) ≤ a := by exact_mod_cast hba
      exact (mul_le_mul_of_nonneg_right hreal (Finset.sum_nonneg fun i _ => sq_nonneg (x i))).trans (hp x)
    · simp [weakenResult, hba] at eq

theorem positive_sound {p out : Goal} (h : outputCheck (positiveResult p) out = true)
    (hp : p.holds) : out.holds := by
  have eq := (of_decide_eq_true h).2
  cases p with
  | positive => simp [positiveResult] at eq
  | lower n A a =>
    by_cases ha : 0 < a
    · simp [positiveResult, ha] at eq
      subst out
      intro x hx
      have hreal : 0 < (a : ℝ) := by exact_mod_cast ha
      exact (mul_pos hreal (squareNorm_pos hx)).trans_le (hp x)
    · simp [positiveResult, ha] at eq

inductive Certificate where
  | assume (target : Goal)
  | closed (target : Goal)
  | add (target : Goal) (left right : Certificate)
  | weaken (target : Goal) (source : Certificate)
  | positive (target : Goal) (source : Certificate)

def Certificate.goal : Certificate → Goal
  | .assume g | .closed g | .add g _ _ | .weaken g _ | .positive g _ => g

def Certificate.dependencies : Certificate → Finset Goal
  | .assume g => {g}
  | .closed _ => ∅
  | .add _ p q => p.dependencies ∪ q.dependencies
  | .weaken _ p | .positive _ p => p.dependencies

/-- The closed verifier and allowlist are explicit inputs to this typed rule calculus. -/
def Certificate.check (allowed : Finset Goal) (closedReplay : Goal → Bool) : Certificate → Bool
  | .assume g => g.valid && decide (g ∈ allowed)
  | .closed g => g.valid && closedReplay g
  | .add g p q => (p.check allowed closedReplay && q.check allowed closedReplay) &&
      outputCheck (addResult p.goal q.goal) g
  | .weaken g p => p.check allowed closedReplay && outputCheck (weakenResult p.goal (boundOrZero g)) g
  | .positive g p => p.check allowed closedReplay && outputCheck (positiveResult p.goal) g

theorem checked_goal_valid {allowed : Finset Goal} {closedReplay : Goal → Bool}
    (t : Certificate) (checked : t.check allowed closedReplay = true) : t.goal.valid = true := by
  cases t with
  | assume _ | closed _ => exact (Bool.and_eq_true_iff.mp checked).1
  | add _ _ _ | weaken _ _ | positive _ _ =>
    exact (of_decide_eq_true (Bool.and_eq_true_iff.mp checked).2).1

/-- A successful certificate uses only allowlisted assumptions and its conclusion follows
from precisely its used assumptions and sound closed leaves. -/
theorem certificate_sound {allowed : Finset Goal} {closedReplay : Goal → Bool}
    (closed_sound : ∀ g, g.valid = true → closedReplay g = true → g.holds)
    (t : Certificate) (checked : t.check allowed closedReplay = true) :
    t.dependencies ⊆ allowed ∧
      ((∀ g ∈ t.dependencies, g.holds) → t.goal.holds) := by
  induction t with
  | assume g =>
    have ha := of_decide_eq_true (Bool.and_eq_true_iff.mp checked).2
    exact ⟨Finset.singleton_subset_iff.mpr ha, fun h => h g (Finset.mem_singleton_self _)⟩
  | closed g =>
    obtain ⟨hv, hc⟩ := Bool.and_eq_true_iff.mp checked
    exact ⟨Finset.empty_subset _, fun _ => closed_sound g hv hc⟩
  | add g p q ihp ihq =>
    obtain ⟨hpq, rule⟩ := Bool.and_eq_true_iff.mp checked
    obtain ⟨hp, hq⟩ := Bool.and_eq_true_iff.mp hpq
    obtain ⟨ap, sp⟩ := ihp hp
    obtain ⟨aq, sq⟩ := ihq hq
    exact ⟨Finset.union_subset ap aq, fun h => add_sound rule
      (sp fun k hk => h k (Finset.mem_union_left _ hk))
      (sq fun k hk => h k (Finset.mem_union_right _ hk))⟩
  | weaken g p ih =>
    obtain ⟨hp, rule⟩ := Bool.and_eq_true_iff.mp checked
    obtain ⟨ap, sp⟩ := ih hp
    exact ⟨ap, fun h => weaken_sound rule (sp h)⟩
  | positive g p ih =>
    obtain ⟨hp, rule⟩ := Bool.and_eq_true_iff.mp checked
    obtain ⟨ap, sp⟩ := ih hp
    exact ⟨ap, fun h => positive_sound rule (sp h)⟩

/-- The caller selects one exact consequent and an ordered, duplicate-free list of typed premises. -/
def checkSequent (antecedents : List Goal) (requested : Goal) (closedReplay : Goal → Bool)
    (t : Certificate) : Bool :=
  decide (antecedents.length ≤ 64 ∧ antecedents.Nodup ∧ antecedents.all Goal.valid = true ∧ requested = t.goal) &&
    t.check antecedents.toFinset closedReplay

theorem sequent_sound {antecedents : List Goal} {requested : Goal} {closedReplay : Goal → Bool}
    (closed_sound : ∀ g, g.valid = true → closedReplay g = true → g.holds)
    (t : Certificate) (checked : checkSequent antecedents requested closedReplay t = true) :
    requested.valid = true ∧ t.dependencies ⊆ antecedents.toFinset ∧
      ((∀ g ∈ t.dependencies, g.holds) → requested.holds) := by
  obtain ⟨header, proof⟩ := Bool.and_eq_true_iff.mp checked
  obtain ⟨_, _, _, rfl⟩ := of_decide_eq_true header
  exact ⟨checked_goal_valid t proof, certificate_sound closed_sound t proof⟩

end Encabulator.ConditionalSpectral
