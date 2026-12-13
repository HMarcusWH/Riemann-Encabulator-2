import Improved
namespace Stability
open Lean.Grind
attribute [local instance] Semiring.natCast Ring.intCast
set_option maxHeartbeats 1500000

def pair : Word := fun i => decide (2≤i%4)
theorem alt_period : period alt 2 := by
  intro i; unfold alt
  rw [Nat.add_mod_right]
theorem pair_period : period pair 4 := by
  intro i; unfold pair
  rw [Nat.add_mod_right]
theorem B_alt : B alt = shift alt 1 := by
  funext i
  unfold B gate alt shift
  have h : (i%2=0 ∧ (i+1)%2=1) ∨ (i%2=1 ∧ (i+1)%2=0) := by omega
  have e : (1+i)%2=(i+1)%2 := by omega
  rcases h with ⟨a,b⟩|⟨a,b⟩ <;> simp [e,a,b]
theorem B_pair : B pair = shift pair 2 := by
  funext i
  unfold B gate pair shift
  have h : (i%4=0 ∧ (i+1)%4=1 ∧ (i+2)%4=2) ∨
      (i%4=1 ∧ (i+1)%4=2 ∧ (i+2)%4=3) ∨ (i%4=2 ∧ (i+1)%4=3 ∧ (i+2)%4=0) ∨
      (i%4=3 ∧ (i+1)%4=0 ∧ (i+2)%4=1) := by omega
  have e : 2+i=i+2 := by omega
  rcases h with ⟨a,b,c⟩|⟨a,b,c⟩|⟨a,b,c⟩|⟨a,b,c⟩ <;> simp [e,a,b,c]

section
variable {R : Type} [CommRing R]
def mass (x : Word) : R := if x 0 then 1 else 0
def hist : Nat → Word → R
| 0, _ => 0
| t+1, x => mass x + hist t (B x)

theorem hist_local (t w : Nat) (hw : 2*t ≤ w+1) :
    Local w (hist (R:=R) t) := by
  induction t generalizing w with
  | zero => intro x y _; rfl
  | succ t ih =>
    intro x y h
    rw [hist,hist]
    have b : mass (R:=R) x=mass y := by unfold mass;rw [h 0 (by omega)]
    rw [b,ih (w-2) (by omega) (B x) (B y) (by
      intro i hi; unfold B; rw [h i (by omega),h (i+1) (by omega),h (i+2) (by omega)])]
theorem hist_tel (t : Nat) (x : Word) :
    hist (R:=R) t x + mass (evolve x t) = mass x + hist t (B x) := by
  induction t generalizing x with
  | zero => rw [hist,hist,evolve,Semiring.add_comm]
  | succ t ih =>
    have commute : ∀ k, evolve (B x) k = B (evolve x k) := by
      intro k
      induction k with
      | zero => rfl
      | succ k h => rw [evolve,evolve,h]
    rw [hist,hist,evolve,← commute,Semiring.add_assoc,ih]

theorem hist_H (t n : Nat) (x : Word) :
    H (hist (R:=R) (t+1)) x n = H mass x n + H (hist t) (B x) n := by
  unfold H
  rw [← sum_add]
  apply sum_eq
  intro i hi
  rfl

theorem hist_on_shift {x : Word} {j n : Nat} (hp : period x n) (he : B x=shift x j) (t : Nat) :
    H (hist (R:=R) t) x n=↑t*H mass x n := by
  induction t with
  | zero =>
    rw [Semiring.natCast_zero,Semiring.zero_mul]
    exact (sum_const n (0:R)).trans (Semiring.mul_zero _)
  | succ t ih =>
    rw [hist_H,he,Hshift _ hp,ih,Semiring.natCast_add,Semiring.natCast_one]
    grind

theorem hist_blank (t : Nat) : H (hist (R:=R) t) blank 1=0 := by
  rw [hist_on_shift (j:=0) (by intro i; rfl) (by funext i; rfl)]
  have e : H (mass (R:=R)) blank 1=0 := by
    change (0:R)+0=0
    exact Semiring.add_zero _
  rw [e,Semiring.mul_zero]
theorem hist_alt (t : Nat) : H (hist (R:=R) t) alt 2=↑t := by
  rw [hist_on_shift alt_period B_alt]
  have e : H (mass (R:=R)) alt 2=1 := by
    change (0:R)+0+1=1
    grind
  rw [e,Semiring.mul_one]
theorem hist_pair (t : Nat) : H (hist (R:=R) t) pair 4=2*↑t := by
  rw [hist_on_shift pair_period B_pair]
  have e : H (mass (R:=R)) pair 4=2 := by
    change (0:R)+0+0+1+1=2
    grind
  rw [e,CommSemiring.mul_comm]
end

variable {R : Type} [CommRing R] [LE R] [LT R] [Std.IsLinearOrder R]
  [Std.LawfulOrderLT R] [OrderedRing R]

theorem hist_defect (t n : Nat) (x : Word) :
    Near (H (hist (R:=R) t) x n) (H (hist t) (B x) n) ↑n := by
  have a : ∀ y, Near (hist (R:=R) t y) (hist t (B y)) 1 := by
    intro y
    have h := hist_tel (R:=R) t y
    unfold Near; unfold mass at h
    split at h <;> split at h <;> grind
  have e := Near.sum_bound n
    (x:=fun i => hist (R:=R) t (shift x i))
    (y:=fun i => hist t (shift (B x) i))
    (fun i => a (shift x i))
  rw [Semiring.mul_one] at e
  exact e

theorem obstruction (t : Nat) (u v d : R)
    (h : ∀ x n, 0<n → period x n →
      Near (H (hist t) x n) (↑n*u+↑(S x n)*v) (↑n*d)) : ↑t ≤ 8*d := by
  have x := h blank 1 (by decide) (by intro i;rfl)
  have y := h alt 2 (by decide) alt_period
  have z := h pair 4 (by decide) pair_period
  rw [hist_blank,show S blank 1=0 by rfl] at x
  rw [hist_alt,show S alt 2=1 by rfl] at y
  rw [hist_pair,show S pair 4=1 by rfl] at z
  unfold Near at x y z
  grind

theorem width_lower (w : Nat) :
    ∃ f : Word → R, Local w f ∧
    (∀ x n, Near (H f x n) (H f (B x) n) ↑n) ∧
    (∀ u v d : R, (∀ x n, 0<n → period x n →
      Near (H f x n) (↑n*u+↑(S x n)*v) (↑n*d)) → (↑((w+1)/2) : R) ≤ 8*d) := by
  exact ⟨hist ((w+1)/2),hist_local _ _ (by omega),fun x n => hist_defect _ n x,obstruction _⟩

#print axioms width_lower
end Stability
