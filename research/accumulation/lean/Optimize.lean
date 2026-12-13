import Improved
namespace Stability
open Lean.Grind
attribute [local instance] Semiring.natCast Ring.intCast
set_option maxHeartbeats 1500000

/-- Width w, border p = w−1, cut difference m. -/
def spanK (p m : Nat) := (3*p+m+1)/2
def Dopt (w : Nat) := (17*w+3)/4
def target (w : Nat) := spanK (w-1) (Dopt w)
def base (w : Nat) := short (w-1)

theorem opt_nat (w : Nat) (hw : 2≤w) :
    17 * ((4*target w)*(4*target w)+(4*base w)*(4*base w)) ≤ Dopt w * (985*w) := by
  have u : 2*(4*target w) ≤ 29*w := by unfold target spanK Dopt; omega
  have v : 2*(4*base w) ≤ 12*w := by unfold base short; omega
  have q : 17*w ≤ 4*Dopt w := by unfold Dopt; omega
  have d := Nat.mul_le_mul_left 17 (Nat.add_le_add (Nat.mul_le_mul u u) (Nat.mul_le_mul v v))
  have g := Nat.mul_le_mul_right (985*w) q
  have e : 17*((29*w)*(29*w)+(12*w)*(12*w))=17*w*(985*w) := by grind
  have h := Nat.le_trans d (e ▸ g : 17*((29*w)*(29*w)+(12*w)*(12*w)) ≤ _)
  apply Nat.le_of_mul_le_mul_left (c:=4) _ (by decide)
  grind

variable {R : Type} [CommRing R] [LE R] [LT R] [Std.IsLinearOrder R]
  [Std.LawfulOrderLT R] [OrderedRing R]

theorem Near.scale {a b d c : R} (h : Near a b d) (hc : 0≤c) : Near (c*a) (c*b) (c*d) := by
  unfold Near
  rw [← Semiring.left_distrib,← Semiring.left_distrib]
  exact ⟨OrderedRing.mul_le_mul_of_nonneg_left h.1 hc,
          OrderedRing.mul_le_mul_of_nonneg_left h.2 hc⟩

theorem budget_bound {f : Word → R} {r n m K J' t C : Nat} {x : Word} {d : R}
    (hr : 1≤r) (hp : period x n) (hf : Local (r+1) f)
    (hm : 0<m) (hK : 3*r+m≤2*K) (hJ : 3*r≤2*J') (hd : 0≤d)
    (tk : Test f (4*K) (↑(4*K)*d)) (tj : Test f (4*J') (↑(4*J')*d))
    (cost : t*((4*K)*(4*K)+(4*J')*(4*J')) ≤ m*(C*(r+1))) :
    Near (↑t*H f x n) (↑t*(↑n*f blank+↑(S x n)*β f)) (↑C*↑n*↑(r+1)*d) := by
  have q := (reduce_bound hr hp hf hK hJ tk tj).scale (show (0:R)≤↑t by grind)
  apply Near.cancel hm
  rw [center_H,Semiring.mul_zero] at q
  rw [show (↑m:R)*(↑t*H f x n-↑t*(↑n*f blank+↑(S x n)*β f)) =
    ↑t*(↑m*(H f x n - ↑n*f blank-↑(S x n)*β f)) by grind]
  apply q.widen
  have e := OrderedRing.mul_le_mul_of_nonneg_right (cast_le (R:=R) cost) hd
  have g := OrderedRing.mul_le_mul_of_nonneg_left e (show (0:R)≤↑n by grind)
  simp only [Semiring.natCast_add,Semiring.natCast_mul] at g ⊢
  grind

theorem stability_opt {f : Word → R} {w n : Nat} {x : Word} {d : R}
    (hw : 2≤w) (hp : period x n) (hf : Local w f)
    (hd : 0≤d)
    (tk : Test f (4*target w) (↑(4*target w)*d))
    (tj : Test f (4*base w) (↑(4*base w)*d)) :
    Near (17*H f x n) (17*(↑n*f blank+↑(S x n)*β f)) (985*↑n*↑w*d) := by
  cases w with
  | zero => omega
  | succ r =>
    have cost := opt_nat (r+1) hw
    have b := budget_bound (by omega) hp hf (by unfold Dopt;omega)
      (by unfold target spanK;omega) (by unfold base short;omega) hd tk tj cost
    rw [← Semiring.ofNat_eq_natCast 17,← Semiring.ofNat_eq_natCast 985] at b
    exact b
end Stability
