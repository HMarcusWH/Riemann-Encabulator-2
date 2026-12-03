import Zeta23.OPICARound6.PrimeFactorPaths.StoppingAlgebra
import Mathlib.Data.Rat.Cast.Order

namespace Encabulator.PortableStopping
open Zeta23.OPICARound6.PrimeFactorPaths.StoppingAlgebra

inductive Tree where
  | leaf (cost : ℚ)
  | fork (cost : ℚ) (left right : Tree)

inductive Cover where
  | stop
  | both (left right : Cover)

inductive Path where
  | finish
  | left (tail : Path)
  | right (tail : Path)

def checkCover (limit : ℚ) : Tree → ℕ → Cover → Bool
  | .leaf c, _, .stop => decide (c ≤ limit)
  | .fork c _ _, 0, .stop => decide (c ≤ limit)
  | .fork _ l r, k, .both a b => checkCover limit l (k-1) a && checkCover limit r (k-1) b
  | _, _, _ => false

def checkPath (limit : ℚ) : Tree → ℕ → Path → Bool
  | .leaf c, _, .finish => decide (limit < c)
  | .fork c l _, k, .left a => decide (k ≠ 0 ∨ limit < c) && checkPath limit l (k-1) a
  | .fork c _ r, k, .right b => decide (k ≠ 0 ∨ limit < c) && checkPath limit r (k-1) b
  | _, _, _ => false

noncomputable def observe : Tree → Observations
  | .leaf v => .leaf (v : ℝ)
  | .fork v l r => .fork (v : ℝ) (observe l) (observe r)

theorem cover_sound (t : Tree) (limit : ℚ) (k : ℕ) (w : Cover)
    (h : checkCover limit t k w = true) :
    (observe t).canCover (limit : ℝ) k ∧ (observe t).value k ≤ (limit : ℝ) := by
  suffices cover : (observe t).canCover (limit : ℝ) k from
    ⟨cover, (Observations.value_le_iff_cover _ _ _).2 cover⟩
  induction t generalizing k w with
  | leaf v =>
    cases w with
    | stop =>
      have hv : v ≤ limit := of_decide_eq_true h
      change (v : ℝ) ≤ (limit : ℝ)
      exact_mod_cast hv
    | both a b => contradiction
  | fork v l r ihl ihr =>
    cases k with
    | zero =>
      cases w with
      | stop =>
        have hv : v ≤ limit := of_decide_eq_true h
        left
        exact_mod_cast hv
      | both a b =>
        obtain ⟨ha, hb⟩ := Bool.and_eq_true_iff.mp h
        exact Or.inr ⟨ihl 0 a ha, ihr 0 b hb⟩
    | succ k =>
      cases w with
      | stop => contradiction
      | both a b =>
        obtain ⟨ha, hb⟩ := Bool.and_eq_true_iff.mp h
        exact ⟨ihl k a ha, ihr k b hb⟩

theorem path_sound (t : Tree) (limit : ℚ) (k : ℕ) (w : Path)
    (h : checkPath limit t k w = true) :
    (observe t).hasHighPath (limit : ℝ) k ∧ (limit : ℝ) < (observe t).value k := by
  suffices path : (observe t).hasHighPath (limit : ℝ) k from
    ⟨path, (Observations.lt_value_iff_highPath _ _ _).2 path⟩
  induction t generalizing k w with
  | leaf v =>
    cases w with
    | finish =>
      have hv : limit < v := of_decide_eq_true h
      change (limit : ℝ) < (v : ℝ)
      exact_mod_cast hv
    | left | right => contradiction
  | fork v l r ihl ihr =>
    cases w with
    | finish => contradiction
    | left a =>
      obtain ⟨guard, tail⟩ := Bool.and_eq_true_iff.mp h
      cases k with
      | zero =>
        have hv : limit < v := by simpa using of_decide_eq_true guard
        exact ⟨by exact_mod_cast hv, Or.inl (ihl 0 a tail)⟩
      | succ k => exact Or.inl (ihl k a tail)
    | right b =>
      obtain ⟨guard, tail⟩ := Bool.and_eq_true_iff.mp h
      cases k with
      | zero =>
        have hv : limit < v := by simpa using of_decide_eq_true guard
        exact ⟨by exact_mod_cast hv, Or.inr (ihr 0 b tail)⟩
      | succ k => exact Or.inr (ihr k b tail)

end Encabulator.PortableStopping

#print axioms Encabulator.PortableStopping.cover_sound
#print axioms Encabulator.PortableStopping.path_sound
