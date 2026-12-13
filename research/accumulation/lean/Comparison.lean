import Relax
namespace Stability
open Lean.Grind
attribute [local instance] Semiring.natCast Ring.intCast
set_option maxHeartbeats 1500000
variable {R : Type} [CommRing R] [LE R] [LT R] [Std.IsLinearOrder R]
  [Std.LawfulOrderLT R] [OrderedRing R]

def Near (a b d : R) := a ≤ b+d ∧ b ≤ a+d

theorem Near.refl (a : R) : Near a a 0 := by unfold Near; grind
omit [LT R] [Std.IsLinearOrder R] [Std.LawfulOrderLT R] [OrderedRing R] in
theorem Near.symm {a b d : R} (h : Near a b d) : Near b a d := ⟨h.2,h.1⟩
theorem Near.trans {a b c d e : R} (h : Near a b d) (k : Near b c e) : Near a c (d+e) := by
  unfold Near at *; grind
theorem Near.plus {a b d c f e : R} (h : Near a b d) (k : Near c f e) :
    Near (a+c) (b+f) (d+e) := by unfold Near at *; grind
theorem Near.minus {a b d c f e : R} (h : Near a b d) (k : Near c f e) :
    Near (a-c) (b-f) (d+e) := by unfold Near at *; grind
theorem Near.diff {a b c f d : R} (h : Near a b d) (k : a-b=c-f) : Near c f d := by
  unfold Near at *; grind
theorem Near.sum_bound {x y : Nat → R} {d : R} (n : Nat) (h : ∀ i, Near (x i) (y i) d) :
    Near (sum x n) (sum y n) (↑n*d) := by
  induction n with
  | zero =>
    rw [sum,sum,Semiring.natCast_zero,Semiring.zero_mul]
    exact Near.refl _
  | succ n ih =>
    rw [sum,sum,Semiring.natCast_add,Semiring.natCast_one,Semiring.right_distrib,Semiring.one_mul]
    exact ih.plus (h n)

theorem evolve_period {x : Word} {n : Nat} (hp : period x n) (t : Nat) : period (evolve x t) n := by
  induction t with
  | zero => exact hp
  | succ t ih => exact per_B ih

theorem evolve_runs {x : Word} {n : Nat} (hp : period x n) (t : Nat) : S (evolve x t) n = S x n := by
  induction t with
  | zero => rfl
  | succ t ih => rw [evolve,S_B (evolve_period hp t),ih]

def Test (f : Word → R) (n : Nat) (d : R) :=
  ∀ x : Word, period x n → 4*S x n=n → Near (H f x n) (H f (B x) n) d

theorem step_cost {x : Word} {n : Nat} {d : R} {f : Word → R} (hp : period x n)
    (hk : 4*S x n=n) (test : Test f n d) (t : Nat) :
    Near (H f x n) (H f (evolve (B x) t) n) ((↑t+1)*d) := by
  induction t with
  | zero =>
    rw [Semiring.natCast_zero,Semiring.add_comm,Semiring.add_zero,Semiring.one_mul]
    exact test x hp hk
  | succ t ih =>
    have cost := test (evolve (B x) t) (evolve_period (per_B hp) t)
      (by rw [evolve_runs (per_B hp),S_B hp,hk])
    rw [evolve,Semiring.natCast_add,Semiring.natCast_one,Semiring.right_distrib,Semiring.one_mul]
    exact ih.trans cost

theorem compare {f : Word → R} {d : R} {t : Nat} (test : Test f (2*(t+1)) d)
    {x y : Word} (hp : period x (2*(t+1))) (hk : 4*S x (2*(t+1))=2*(t+1))
    (gp : period y (2*(t+1))) (gk : 4*S y (2*(t+1))=2*(t+1)) :
    Near (H f x (2*(t+1))) (H f y (2*(t+1))) ((↑(2*(t+1)) : R)*d) := by
  obtain ⟨j,hj⟩ := phase (relax hp hk) (relax gp gk)
  have h := step_cost hp hk test t
  have g := step_cost gp gk test t
  rw [← hj,Hshift f (evolve_period (per_B hp) t)] at g
  have eq : ((↑(2*(t+1)) : R)*d) = ((↑t+1)*d)+((↑t+1)*d) := by grind
  rw [eq]
  exact h.trans g.symm

theorem compare8 {f : Word → R} {d : R} {r : Nat} (hr : 2 ≤ r) (test : Test f (8*r) d)
    {x y : Word} (hp : period x (8*r)) (hk : 4*S x (8*r)=8*r)
    (gp : period y (8*r)) (gk : 4*S y (8*r)=8*r) :
    Near (H f x (8*r)) (H f y (8*r)) ((↑(8*r) : R)*d) := by
  rw [show 8*r=2*(4*r-1+1) by omega] at *
  exact compare test hp hk gp gk
#print axioms compare8
end Stability
