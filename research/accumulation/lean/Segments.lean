import CA
namespace Stability
open Lean.Grind
attribute [local instance] Semiring.natCast Ring.intCast
set_option maxHeartbeats 1500000

def Local {R : Type} (r : Nat) (f : Word → R) :=
  ∀ x y : Word, (∀ i, i<r → x i=y i) → f x=f y
theorem localW {r : Nat} (h : 2≤r) : Local r W := by
  intro x y e; unfold W; rw [e 0 (by omega),e 1 (by omega)]
def blank : Word := fun _ => false
def alt : Word := fun i => decide (i%2=1)
def clip (l : Nat) (x : Word) : Word := fun i => if i<l then x i else false
def pad (r l : Nat) (x : Word) : Word :=
  fun i => if i<r then false else clip l x (i-r)
def P {R : Type} [Semiring R] (f : Word → R) (r l : Nat) (x : Word) :=
  H f (pad r l x) (r+l)
def host (r l : Nat) (x : Word) (j z : Nat) : Word := fun i =>
  let u := i % (r+l+(r+j)+z)
  if u<r+l then pad r l x u else pad r j alt (u-(r+l))

theorem host_period (r l : Nat) (x : Word) (j z : Nat) :
    period (host r l x j z) (r+l+(r+j)+z) := by
  intro i; unfold host; rw [Nat.add_mod_right]

theorem once {m n : Nat} (h : m < n+n) : m % n= if m<n then m else m-n := by
  split
  · exact Nat.mod_eq_of_lt (by omega)
  · rw [Nat.mod_eq_sub_mod (by omega),Nat.mod_eq_of_lt (by omega)]

section
variable {R : Type} [Semiring R] {f : Word → R} {r : Nat} (hf : Local (r+1) f)
include hf in
theorem host_sum (l : Nat) (x : Word) (j z : Nat) :
   H f (host r l x j z) (r+l+(r+j)+z)
   = P f r l x + P f r j alt + (↑z : R)*f blank := by
  unfold H P
  rw [sum_cat,sum_cat,← sum_const]
  congr 1
  · congr 1
    · apply sum_eq; intro i hi; apply hf; intro k hk
      unfold shift host
      rw [Nat.mod_eq_of_lt (by omega)]; dsimp
      split
      · rfl
      · unfold pad clip; (repeat' split) <;> first | rfl | omega
    · apply sum_eq; intro i hi; apply hf; intro k hk
      unfold shift host
      rw [once (by omega)]; dsimp
      by_cases h : r+l+i+k<r+l+(r+j)+z
      · rw [ite_eq_left h,ite_eq_right (by omega),show r+l+i+k-(r+l)=i+k by omega]
      · rw [ite_eq_right h,ite_eq_left (by omega)]
        unfold pad clip; (repeat' split) <;> first | rfl | omega
  · apply sum_eq; intro i hi; apply hf; intro k hk
    unfold shift host blank
    rw [once (by omega)]; dsimp
    by_cases h : r+l+(r+j)+i+k<r+l+(r+j)+z
    · rw [ite_eq_left h,ite_eq_right (by omega)]
      unfold pad clip; (repeat' split) <;> first | rfl | omega
    · rw [ite_eq_right h,ite_eq_left (by omega)]
      unfold pad; rw [ite_eq_left (by omega)]

theorem split_H (f : Word → R) (x : Word) (n m : Nat) :
    H f x (n+m) = H f x n + H f (shift x n) m := by
  unfold H; rw [sum_cat]; simp only [shift_add]

include hf in
theorem P_eq {l : Nat} (hl : r≤l) (x : Word) :
    P f r l x = H f (pad r r x) r + H f (clip l x) l := by
  unfold P; rw [split_H]
  congr 1
  · apply sum_eq; intro i hi; apply hf; intro k hk
    unfold shift pad clip
    (repeat' split) <;> first | rfl | omega
  · have sh : shift (pad r l x) r = clip l x := by
      funext i; unfold shift pad; rw [ite_eq_right (by omega),show r+i-r=i by omega]
    rw [sh]

include hf in
theorem clip_plus {l : Nat} (hl : r≤l) (x : Word) (n : Nat) :
    H f (clip (n+l) x) (n+l) = H f x n + H f (clip l (shift x n)) l := by
  rw [split_H]
  congr 1
  · apply sum_eq; intro i hi; apply hf; intro k hk
    unfold shift clip; rw [ite_eq_left (by omega)]
  · have sh : shift (clip (n+l) x) n=clip l (shift x n) := by
      funext i; unfold shift clip; (repeat' split) <;> first | rfl | omega
    rw [sh]

include hf in
theorem P_extend {l : Nat} (hl : r≤l) {x : Word} {n : Nat} (hp : shift x n=x) :
    P f r (n+l) x = H f x n + P f r l x := by
  rw [P_eq hf (show r≤n+l by omega), P_eq hf hl,clip_plus hf hl,hp,
    ←Semiring.add_assoc,Semiring.add_comm (H f (pad r r x) r) _,Semiring.add_assoc]

theorem H_blank (f : Word → R) (l : Nat) :
    P f r l blank = (↑(r+l) : R) * f blank := by
  have e : pad r l blank = blank := by
    funext i; unfold pad clip blank; (repeat' split) <;> rfl
  unfold P H; rw [e]
  exact sum_const (r+l) (f blank)
theorem alt_even (n : Nat) : shift alt (2*n)=alt := by
  funext i; unfold shift alt; rw [show (2*n+i)%2=i%2 by omega]

theorem H_alt (f : Word → R) (k : Nat) :
    H f alt (2*k) = (↑k : R)*H f alt 2 := by
  induction k with
  | zero => rw [Semiring.natCast_zero,Semiring.zero_mul]; rfl
  | succ k ih =>
    rw [Nat.mul_succ,split_H,alt_even,ih,Semiring.natCast_add,Semiring.natCast_one,Semiring.right_distrib,Semiring.one_mul]
end
end Stability
