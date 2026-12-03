import Mathlib.Data.Rat.Cast.Order
import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Ring

namespace Encabulator.PortableSOS

abbrev Coeffs := List ℚ

def add : Coeffs → Coeffs → Coeffs
  | [], bs => bs
  | as, [] => as
  | a :: as, b :: bs => (a+b) :: add as bs

def mul : Coeffs → Coeffs → Coeffs
  | [], _ => []
  | a :: as, bs => add (bs.map (a * ·)) (0 :: mul as bs)

def sumSquares : List Coeffs → Coeffs
  | [] => []
  | a :: as => add (mul a a) (sumSquares as)

/-- Coefficients in ascending degree. Permit zeros past the end of either list. -/
def same : Coeffs → Coeffs → Bool
  | [], bs => bs.all (fun b => decide (b = 0))
  | a :: as, [] => (a :: as).all (fun b => decide (b = 0))
  | a :: as, b :: bs => decide (a = b) && same as bs

def check (target : Coeffs) (squares : List Coeffs) : Bool := same target (sumSquares squares)

noncomputable def eval (x : ℝ) : Coeffs → ℝ
  | [] => 0
  | a :: as => (a : ℝ) + x * eval x as

private theorem eval_zeroes (x : ℝ) (as : Coeffs) (h : as.all (fun b => decide (b = 0)) = true) :
    eval x as = 0 := by
  induction as with
  | nil => rfl
  | cons a as ih =>
    obtain ⟨ha, tail⟩ := Bool.and_eq_true_iff.mp h
    have ha' : a = 0 := of_decide_eq_true ha
    simp [eval, ha', ih tail]

private theorem eval_same (x : ℝ) (as bs : Coeffs) (h : same as bs = true) :
    eval x as = eval x bs := by
  induction as generalizing bs with
  | nil => exact (eval_zeroes _ _ h).symm
  | cons a as ih =>
    cases bs with
    | nil => exact eval_zeroes _ _ h
    | cons b bs =>
      obtain ⟨ab, rest⟩ := Bool.and_eq_true_iff.mp h
      have heq : a = b := of_decide_eq_true ab
      simp [eval, heq, ih bs rest]

private theorem eval_add (x : ℝ) (as bs : Coeffs) : eval x (add as bs) = eval x as + eval x bs := by
  induction as generalizing bs with
  | nil => simp [add, eval]
  | cons a as ih =>
    cases bs with
    | nil => simp [add, eval]
    | cons b bs => simp [add, eval, ih]; ring

private theorem eval_scale (x : ℝ) (a : ℚ) (bs : Coeffs) :
    eval x (bs.map (a * ·)) = (a : ℝ) * eval x bs := by
  induction bs with
  | nil => simp [eval]
  | cons b bs ih => simp [eval, ih]; ring

private theorem eval_mul (x : ℝ) (as bs : Coeffs) : eval x (mul as bs) = eval x as * eval x bs := by
  induction as with
  | nil => simp [mul, eval]
  | cons a as ih => simp [mul, eval, eval_add, eval_scale, ih]; ring

private theorem sum_nonneg (x : ℝ) (as : List Coeffs) : 0 ≤ eval x (sumSquares as) := by
  induction as with
  | nil => simp [sumSquares, eval]
  | cons a as ih =>
    rw [sumSquares, eval_add, eval_mul]
    exact add_nonneg (mul_self_nonneg _) ih

theorem check_sound (target : Coeffs) (squares : List Coeffs) (h : check target squares = true) :
    ∀ x : ℝ, 0 ≤ eval x target := by
  intro x
  rw [eval_same x target (sumSquares squares) h]
  exact sum_nonneg x squares

end Encabulator.PortableSOS

#print axioms Encabulator.PortableSOS.check_sound
