import Segments
namespace Stability
open Lean.Grind
set_option maxHeartbeats 1500000

theorem edge_bound (a b : Bool) : 2 * bit (a && !b) + bit b ≤ 1 + bit a := by
  revert a b; decide

theorem run_bound (x : Word) (l : Nat) :
    2 * H W x l + bit (x l) ≤ l + bit (x 0) := by
  induction l with
  | zero => unfold H; rw [sum]; omega
  | succ l ih =>
    have h : 2 * W (shift x l) + bit (x (l+1)) ≤ 1 + bit (x l) := edge_bound _ _
    unfold H at *
    rw [sum]; omega

theorem P_W (r l : Nat) (x : Word) :
    P W r l x = H W (clip l x) l := by
  have e : H W (pad r l x) r = 0 := by
    have hh : H W (pad r l x) r = sum (fun _ => 0) r := by
      apply sum_eq; intro i hi
      unfold W shift pad
      rw [Nat.add_zero,ite_eq_left hi]
      rfl
    rw [hh,sum_const]
    exact Nat.mul_zero _
  have sh : shift (pad r l x) r = clip l x := by
    funext i; unfold shift pad; rw [ite_eq_right (by omega),show r+i-r=i by omega]
  rw [P,split_H,e,sh,Nat.zero_add]

theorem P_W_bound {l r : Nat} (x : Word) (hl : l≤2*r) :
    P W r l x ≤ r := by
  rw [P_W]
  have e := run_bound (clip l x) l
  have b : bit (clip l x 0) ≤ 1 := by unfold bit; split <;> omega
  omega

theorem P_W_alt (r k : Nat) : P W r (2*k) alt = k := by
  rw [P_W]
  have eq : H W (clip (2*k) alt) (2*k) = H W alt (2*k) := by
    apply sum_eq
    intro i hi
    have h : ∀ j, j≤2*k → clip (2*k) alt j=alt j := by
      intro j hj
      unfold clip
      split
      · rfl
      · have e : j=2*k := by omega
        rw [e]; unfold alt
        simp [show 2*k%2=0 by omega]
    unfold W shift
    rw [h _ (by omega),h _ (by omega)]
  rw [eq,H_alt]
  change k*1=k
  omega

theorem P_W_blank (r l : Nat) : P W r l blank=0 := by
  rw [H_blank]
  exact Nat.mul_zero _

/-- j sites in the alternating interval. z additional zero sites. -/
def J (K k : Nat) := 2*(K-k)
def Z (r l K k : Nat) := 2*K+2*k-r-r-l

-- Extra zeros needed beyond both r-zero separators: 2K+2k−2r−l.
theorem critical {r l K k : Nat} {x : Word} (hr : 1≤r)
    (hk : P W r l x=k) (hkk : k≤K) (hcap : 2*r+l ≤ 2*K+2*k) :
    period (host r l x (J K k) (Z r l K k)) (4*K) ∧
    4*S (host r l x (J K k) (Z r l K k)) (4*K)=4*K := by
  have hz : r+l+(r+J K k)+Z r l K k=4*K := by unfold J Z; omega
  constructor
  · rw [← hz];exact host_period _ _ _ _ _
  · unfold S
    rw [← hz,host_sum (localW (r:=r+1) (by omega)),hk,J,P_W_alt]
    have w : W blank=0 := rfl
    rw [w,Nat.mul_zero]; unfold Z; omega
#print axioms critical
end Stability
