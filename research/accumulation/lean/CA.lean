import Init

namespace Stability
open Lean.Grind
attribute [local instance] Semiring.natCast Ring.intCast
set_option maxHeartbeats 1000000
abbrev Word := Nat → Bool
def shift {R : Type} (x : Nat → R) (i : Nat) := fun j => x (i+j)
def period {R : Type} (x : Nat → R) (n : Nat) := ∀ i, x (i+n)=x i
def sum {R : Type} [Semiring R] (f : Nat → R) : Nat → R
| 0 => 0
| n+1 => sum f n + f n
def H {R : Type} [Semiring R] (f : Word → R) (x : Word) (n : Nat) := sum (fun i => f (shift x i)) n
section
variable {R : Type} [Semiring R] (f g : Nat → R) (n m : Nat)
theorem sum_eq (h : ∀ i, i<n → f i=g i) : sum f n = sum g n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [sum,sum,ih (by intro i hi; exact h i (by omega)), h n (by omega)]
theorem sum_cat : sum f (n+m) = sum f n + sum (fun i => f (n+i)) m := by
  induction m with
  | zero => simp [sum,Semiring.add_zero]
  | succ m ih =>
    rw [Nat.add_succ,sum,ih,sum,Semiring.add_assoc]
theorem sum_add : sum (fun i => f i + g i) n = sum f n + sum g n := by
  induction n with
  | zero => simp [sum,Semiring.add_zero]
  | succ n ih =>
    rw [sum,ih,sum,sum]
    rw [Semiring.add_assoc,← Semiring.add_assoc (sum g n) (f n),Semiring.add_comm (sum g n) (f n),Semiring.add_assoc,← Semiring.add_assoc]
theorem sum_const (a : R) : sum (fun _ => a) n = (↑n : R)*a := by
  induction n with
  | zero => simp [sum,Semiring.natCast_zero,Semiring.zero_mul]
  | succ n ih =>
    rw [sum,ih,Semiring.natCast_add,Semiring.natCast_one,Semiring.right_distrib,Semiring.one_mul]
end
section
variable {R : Type} [CommRing R] (f : Nat → R) (n m : Nat)
theorem sum_period (h : period f n) :
    sum (fun i => f (m+i)) n = sum f n := by
  have he := sum_cat f m n
  rw [Nat.add_comm m n,sum_cat f n m] at he
  have hh : sum (fun i => f (n+i)) m = sum f m := by
    apply sum_eq; intro i _; rw [Nat.add_comm]; exact h i
  rw [hh] at he
  grind
end
theorem shift_add (x : Word) (i j : Nat) : shift (shift x i) j=shift x (i+j) := by
  funext k; simp [shift,Nat.add_assoc]
theorem periodic_shift {x : Word} {n : Nat} (h : period x n) (i : Nat) : shift x (i+n)=shift x i := by
  funext j; unfold shift; rw [show i+n+j=i+j+n by omega,h]
theorem Hshift {R : Type} [CommRing R] (f : Word → R) {x : Word} {n : Nat}
    (h : period x n) (m : Nat) : H f (shift x m) n = H f x n := by
  unfold H; simp only [shift_add]
  apply sum_period (fun i => f (shift x i))
  intro j; exact congrArg f (periodic_shift h j)

def gate (l c r : Bool) := !l && (c || r)
def B (x : Word) : Word := fun i => gate (x i) (x (i+1)) (x (i+2))
def W (x : Word) : Nat := if x 0 && !x 1 then 1 else 0
def S (x : Word) (n : Nat) := H W x n
def bit (a : Bool) : Nat := if a then 1 else 0
def D (x : Word) (i : Nat) := x i == x (i+1)
def clean (x : Word) := ∀ i, (x i && x (i+1) && x (i+2)) = false
def T (a b c : Bool) := a && !b || b && c

theorem local_gate (a b c d : Bool) :
    bit (gate a b c && !(gate b c d)) + bit a = bit (a && !b) + bit b := by
  revert a b c d; decide
theorem runsB (x : Word) (n : Nat) : S (B x) n + bit (x 0) = S x n + bit (x n) := by
  induction n with
  | zero => rfl
  | succ n ih =>
    have hl : W (shift (B x) n)+bit (x n) = W (shift x n)+bit (x (n+1)) :=
      local_gate (x n) (x (n+1)) (x (n+2)) (x (n+3))
    unfold S H at *
    rw [sum,sum]; omega

theorem S_B {n : Nat} {x : Word} (h : period x n) : S (B x) n = S x n := by
  have e := runsB x n
  have p : x n=x 0 := by simpa using h 0
  rw [p] at e; omega

theorem per_B {n : Nat} {x : Word} (h : period x n) : period (B x) n := by
  intro i; unfold B
  rw [h i,show i+n+1=i+1+n by omega,h,show i+n+2=i+2+n by omega,h]
theorem clean_B (x : Word) : clean (B x) := by
  have e : ∀ a b c d e : Bool, (gate a b c && gate b c d && gate c d e) = false := by decide
  intro i; exact e (x i) (x (i+1)) (x (i+2)) (x (i+3)) (x (i+4))
theorem traffic {x : Word} (h : clean x) (i : Nat) :
    D (B x) i = T (D x i) (D x (i+1)) (D x (i+2)) := by
  have e : ∀ a b c d : Bool, (a && b && c) = false → (b && c && d) = false →
    (gate a b c == gate b c d) = T (a == b) (b == c) (c == d) := by decide
  exact e (x i) (x (i+1)) (x (i+2)) (x (i+3)) (h i) (h (i+1))
end Stability
