import Comparison
import Counts
namespace Stability
open Lean.Grind
attribute [local instance] Semiring.natCast Ring.intCast
set_option maxHeartbeats 1500000

section
variable {R : Type} [CommRing R]
def β (f : Word → R) := H f alt 2 - 2*f blank
def center (f : Word → R) (x : Word) := f x - f blank - ↑(W x) * β f

theorem center_blank (f : Word → R) : center f blank = 0 := by
  have hw : W blank = 0 := rfl
  rw [center,hw,Semiring.natCast_zero]; grind

theorem center_H (f : Word → R) (n : Nat) (x : Word) :
    H (center f) x n = H f x n - ↑n*f blank - ↑(S x n) * β f := by
  induction n with
  | zero =>
    unfold S H
    simp only [sum,Semiring.natCast_zero];grind
  | succ n ih =>
    unfold S H at *
    rw [sum,sum,sum,center,Semiring.natCast_add,Semiring.natCast_add,ih]
    grind

theorem center_alt (f : Word → R) : H (center f) alt 2 = 0 := by
  have hs : S alt 2 = 1 := rfl
  rw [center_H,hs,β,Semiring.natCast_one]
  grind

theorem center_local {f : Word → R} {r : Nat} (hr : 2≤r) (hf : Local r f) :
    Local r (center f) := by
  intro x y e; unfold center
  rw [hf x y e,localW hr x y e]
end

variable {R : Type} [CommRing R] [LE R] [LT R] [Std.IsLinearOrder R]
  [Std.LawfulOrderLT R] [OrderedRing R]
theorem center_test {f : Word → R} {n : Nat} {d : R} (h : Test f n d) : Test (center f) n d := by
  intro x p k
  apply (h x p k).diff
  rw [center_H,center_H,S_B p]
  grind

theorem compare4 {f : Word → R} {d : R} {K : Nat} (hK : 0<K) (test : Test f (4*K) d)
    {x y : Word} (hp : period x (4*K)) (hk : 4*S x (4*K)=4*K)
    (gp : period y (4*K)) (gk : 4*S y (4*K)=4*K) :
    Near (H f x (4*K)) (H f y (4*K)) ((↑(4*K) : R)*d) := by
  rw [show 4*K=2*(2*K-1+1) by omega] at *
  exact compare test hp hk gp gk

omit [LE R] [LT R] [Std.IsLinearOrder R] [Std.LawfulOrderLT R] [OrderedRing R] in
theorem zero_sum {f : Word → R} {r l K : Nat} {x : Word}
    (hf : Local (r+1) f) (hz : f blank=0) (ha : H f alt 2=0)
    (hKK : P W r l x≤K) (hJ : r≤J K (P W r l x)) (hcap : 2*r+l ≤ 2*K) :
    H f (host r l x (J K (P W r l x)) (Z r l K (P W r l x))) (4*K) =
    P f r l x + P f r (2*K) alt := by
  have e : P f r (2*K) alt = P f r (J K (P W r l x)) alt := by
    rw [show 2*K=2*(P W r l x)+J K (P W r l x) by unfold J;omega,
        P_extend hf hJ (alt_even _),H_alt,ha]
    grind
  have hl : 4*K=r+l+(r+J K (P W r l x))+ Z r l K (P W r l x) := by unfold J Z; omega
  rw [hl,host_sum hf,hz,e]
  grind

/-- Dispersion of the sums in a single critical sector. -/
def Diameter (f : Word → R) (N : Nat) (d : R) :=
  ∀ x y : Word, period x N → 4*S x N=N → period y N → 4*S y N=N →
     Near (H f x N) (H f y N) d

theorem centering {f : Word → R} {N : Nat} {d : R} (diam : Diameter f N d) :
    Diameter (center f) N d := by
  intro x y p a q b
  apply (diam x y p a q b).diff
  have hs : S x N=S y N := by omega
  rw [center_H,center_H,hs]; grind

theorem rule14_diameter {f : Word → R} {K : Nat} {d : R} (hk : 0<K)
    (test : Test f (4*K) d) : Diameter f (4*K) (↑(4*K)*d) := by
  intro x y p a q b; exact compare4 hk test p a q b

theorem padded_bound {f : Word → R} {r l K : Nat} {d : R}
    (hr : 1≤r) (cap : 2*r+l ≤ 2*K)
    (hf : Local (r+1) f) (hz : f blank=0) (ha : H f alt 2=0) (test : Diameter f (4*K) d)
    (x : Word) :
    Near (P f r l x) 0 d := by
  have bound (y : Word) : P W r l y≤K ∧ r≤J K (P W r l y) := by
    have g := run_bound (clip l y) l
    have b : bit (clip l y 0)≤1 := by unfold bit; split <;> omega
    rw [P_W]; unfold J; omega
  obtain ⟨a,b⟩ := bound x
  obtain ⟨c,e⟩ := bound blank
  have w := critical (x:=x) hr rfl a (by omega)
  have v := critical (x:=blank) hr rfl c (by omega)
  apply (test _ _ w.1 w.2 v.1 v.2).diff
  rw [zero_sum hf hz ha a b cap,zero_sum hf hz ha c e cap,H_blank,hz]
  grind
#print axioms padded_bound
end Stability
