import Bounds
namespace Stability
open Lean.Grind
attribute [local instance] Semiring.natCast Ring.intCast
set_option maxHeartbeats 1500000
def short (r : Nat) : Nat := (3*r+1)/2

theorem arithmetic {r : Nat} (hr : 1≤r) :
    (4*(2*r))*(4*(2*r)) + (4*short r)*(4*short r) ≤ r*(100*(r+1)) := by
  have hk : 4*short r ≤ 6*r+2 := by unfold short;omega
  have step := Nat.add_le_add_left (Nat.mul_le_mul hk hk) ((4*(2*r))*(4*(2*r)))
  have eq : (4*(2*r))*(4*(2*r)) + (6*r+2)*(6*r+2) + 76*r = r*(100*(r+1))+4 := by grind
  omega

variable {R : Type} [CommRing R] [LE R] [LT R] [Std.IsLinearOrder R]
  [Std.LawfulOrderLT R] [OrderedRing R]

theorem Near.widen {a b d e : R} (h : Near a b d) (he : d≤e) : Near a b e := by
  unfold Near at *; grind

theorem cast_le {m n : Nat} (h : m≤n) : (↑m:R)≤↑n := by
  obtain ⟨q,rfl⟩ := Nat.exists_eq_add_of_le h
  rw [Semiring.natCast_add]; grind

theorem improved {f : Word → R} {r n : Nat} {x : Word} {d : R}
    (hr : 1≤r) (hp : period x n) (hf : Local (r+1) f)
    (hd : 0≤d)
    (tk : Test f (8*r) (↑(8*r)*d))
    (tj : Test f (4*short r) (↑(4*short r)*d)) :
    Near (H f x n) (↑n*f blank+↑(S x n)*β f) (100*↑n*↑(r+1)*d) := by
  have tk' : Test f (4*(2*r)) (↑(4*(2*r))*d) := by rw [show 4*(2*r)=8*r by omega];exact tk
  have q := reduce_bound hr hp hf (m:=r) (by omega) (by unfold short;omega) tk' tj
  apply Near.cancel (m:=r) (by omega)
  rw [center_H] at q
  rw [show H f x n - (↑n*f blank+↑(S x n)*β f) =
    H f x n - ↑n*f blank-↑(S x n)*β f by grind]
  apply q.widen
  have e := OrderedRing.mul_le_mul_of_nonneg_right (cast_le (R:=R) (arithmetic hr)) hd
  have g := OrderedRing.mul_le_mul_of_nonneg_left e (show (0:R)≤↑n by grind)
  simp only [Semiring.natCast_add,Semiring.natCast_mul] at g ⊢
  grind

theorem stability100 {f : Word → R} {w n : Nat} {x : Word} {d : R}
    (hw : 2≤w) (hp : period x n) (hf : Local w f)
    (hd : 0≤d)
    (tk : Test f (8*(w-1)) (↑(8*(w-1))*d))
    (tj : Test f (4*short (w-1)) (↑(4*short (w-1))*d)) :
    Near (H f x n) (↑n*f blank+↑(S x n)*β f) (100*↑n*↑w*d) := by
  cases w with
  | zero => omega
  | succ r => exact improved (by omega) hp hf hd tk tj

theorem original {f : Word → R} {w n : Nat} {x : Word} {d : R}
    (hw : 2≤w) (hp : period x n) (hf : Local w f)
    (hd : 0≤d)
    (test : ∀ q, 1≤q → q≤36*w → Test f q (↑q*d)) :
    Near (H f x n) (↑n*f blank+↑(S x n)*β f) (1950*↑n*↑w*d) := by
  apply (stability128 hw hp hf (test (8*w) (by omega) (by omega))).widen
  have a := OrderedRing.mul_le_mul_of_nonneg_right (show (128:R)≤1950 by grind) (show (0:R)≤↑n by grind)
  have b := OrderedRing.mul_le_mul_of_nonneg_right a (show (0:R)≤↑w by grind)
  exact OrderedRing.mul_le_mul_of_nonneg_right b hd
#print axioms stability100
#print axioms original
end Stability
