import Optimize
namespace Stability
open Lean.Grind
attribute [local instance] Semiring.natCast Ring.intCast
set_option maxHeartbeats 1500000
variable {R : Type} [CommRing R] [LE R] [LT R] [Std.IsLinearOrder R]
  [Std.LawfulOrderLT R] [OrderedRing R]
def long (w : Nat) := spanK (w-1) (4*w)

theorem stability58 {f : Word → R} {w n : Nat} {x : Word} {d : R}
    (hw : 2≤w) (hp : period x n) (hf : Local w f)
    (hd : 0≤d)
    (tk : Test f (4*long w) (↑(4*long w)*d))
    (tj : Test f (4*base w) (↑(4*base w)*d)) :
    Near (H f x n) (↑n*f blank+↑(S x n)*β f) (58*↑n*↑w*d) := by
  have cost : 1*((4*long w)*(4*long w)+(4*base w)*(4*base w)) ≤ 4*w*(58*w) := by
    have u : 4*long w ≤ 14*w := by unfold long spanK; omega
    have v : 4*base w ≤ 6*w := by unfold base short; omega
    have e := Nat.add_le_add (Nat.mul_le_mul u u) (Nat.mul_le_mul v v)
    grind
  cases w with
  | zero => omega
  | succ r =>
    have b := budget_bound (by omega) hp hf (by omega)
      (by unfold long spanK;omega) (by unfold base short;omega) hd tk tj cost
    rw [Semiring.natCast_one,← Semiring.ofNat_eq_natCast 58,Semiring.one_mul,Semiring.one_mul] at b
    exact b

theorem one_length {f : Word → R} {p n : Nat} {x : Word} {d : R}
    (hw : 1≤p) (hp : period x n) (hf : Local (p+1) f)
    (test : Test f (8*p) (↑(8*p)*d)) :
    Near (H f x n) (↑n*f blank+↑(S x n)*β f) (128*↑n*↑p*d) := by
  have tk : Test f (4*(2*p)) (↑(4*(2*p))*d) := by rw [show 4*(2*p)=8*p by omega];exact test
  have q := reduce_bound hw hp hf (m:=p) (by omega) (by omega) tk tk
  apply Near.cancel (m:=p) (by omega)
  rw [center_H] at q
  have eq : (↑n:R)*(↑(4*(2*p))*(↑(4*(2*p))*d))+↑n*(↑(4*(2*p))*(↑(4*(2*p))*d)) =
      ↑p*(128*↑n*↑p*d) := by grind
  rw [eq] at q
  rw [show H f x n - (↑n*f blank+↑(S x n)*β f) =
    H f x n - ↑n*f blank-↑(S x n)*β f by grind]
  exact q
#print axioms local_global
#print axioms budget_bound
#print axioms stability58
#print axioms stability_opt
#print axioms one_length
end Stability
