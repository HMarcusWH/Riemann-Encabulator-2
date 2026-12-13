import Reduction
namespace Stability
open Lean.Grind
attribute [local instance] Semiring.natCast Ring.intCast
set_option maxHeartbeats 1500000

section
variable {R : Type} [CommRing R] {x : Word} {n : Nat}
theorem rotate_sum (hp : period x n) (F : Word → R) (m : Nat) :
    sum (fun i => F (shift x (i+m))) n = sum (fun i => F (shift x i)) n := by
  have a := Hshift F hp m
  unfold H at a; simp only [shift_add] at a
  rw [← a]
  apply sum_eq
  intro i _; rw [Nat.add_comm i m]

theorem double_sum (hp : period x n) (f : Word → R) (m : Nat) :
    sum (fun i => H f (shift x i) m) n = (↑m : R)*H f x n := by
  induction m with
  | zero =>
    unfold H
    simp only [sum,sum_const,Semiring.natCast_zero,Semiring.zero_mul,Semiring.mul_zero]
  | succ m ih =>
    unfold H at *
    simp only [sum,shift_add] at *
    rw [sum_add,ih,rotate_sum hp f m,Semiring.natCast_add,Semiring.natCast_one,
        Semiring.right_distrib,Semiring.one_mul]

theorem cuts {f : Word → R} {l r : Nat} (hp : period x n) (hf : Local (r+1) f) (hl : r≤l) (m : Nat) :
    sum (fun i => P f r (m+l) (shift x i)) n -
    sum (fun i => P f r l (shift x i)) n = (↑m:R)*H f x n := by
  simp only [P_eq hf (show r≤m+l by omega),P_eq hf hl,clip_plus hf hl,shift_add]
  have e := rotate_sum hp (fun u => H f (clip l u) l) m
  rw [sum_add,sum_add,sum_add,double_sum hp,e]
  grind
end

variable {R : Type} [CommRing R] [LE R] [LT R] [Std.IsLinearOrder R]
  [Std.LawfulOrderLT R] [OrderedRing R]

/-- Any two critical concentration estimates lift to a global bound. -/
theorem local_global {f : Word → R} {r n m K J' : Nat} {x : Word} {u v : R}
    (hr : 1≤r) (hp : period x n) (hf : Local (r+1) f)
    (hK : 3*r+m≤2*K) (hJ : 3*r≤2*J')
    (tk : Diameter f (4*K) u) (tj : Diameter f (4*J') v) :
    Near ((↑m:R)*H (center f) x n) 0 (↑n*u+↑n*v) := by
  have hc := center_local (by omega) hf
  have hz := center_blank f
  have ha := center_alt f
  have a := Near.sum_bound n (x:=fun i => P (center f) r (m+r) (shift x i)) (y:=fun _ => (0:R))
    (fun i => padded_bound hr (by omega) hc hz ha (centering tk) (shift x i))
  have b := Near.sum_bound n (x:=fun i => P (center f) r r (shift x i)) (y:=fun _ => (0:R))
    (fun i => padded_bound hr (by omega) hc hz ha (centering tj) (shift x i))
  apply (a.minus b).diff
  rw [cuts hp hc (Nat.le_refl r) m]
  grind

theorem reduce_bound {f : Word → R} {r n m K J' : Nat} {x : Word} {d : R}
    (hr : 1≤r) (hp : period x n) (hf : Local (r+1) f)
    (hK : 3*r+m≤2*K) (hJ : 3*r≤2*J')
    (tk : Test f (4*K) (↑(4*K)*d)) (tj : Test f (4*J') (↑(4*J')*d)) :
    Near ((↑m:R)*H (center f) x n) 0
      (↑n*((↑(4*K):R)*(↑(4*K)*d))+↑n*((↑(4*J'):R)*(↑(4*J')*d))) := by
  exact local_global hr hp hf hK hJ (rule14_diameter (by omega) tk) (rule14_diameter (by omega) tj)

theorem Near.cancel {m : Nat} {a b d : R} (hm : 0<m)
    (h : Near ((↑m:R)*(a-b)) 0 ((↑m:R)*d)) : Near a b d := by
  have pos : (0:R)< ↑m := by
    cases m with
    | zero => omega
    | succ m => rw [Semiring.natCast_add,Semiring.natCast_one]; grind
  unfold Near at *
  constructor
  · apply Classical.byContradiction; intro q
    have e := OrderedRing.mul_lt_mul_of_pos_left (show b+d<a by grind) pos
    rw [Semiring.left_distrib] at e
    have eq : (↑m:R)*(a-b) = ↑m*a - ↑m*b := by grind
    rw [eq] at h
    grind
  · apply Classical.byContradiction; intro q
    have e := OrderedRing.mul_lt_mul_of_pos_left (show a+d<b by grind) pos
    rw [Semiring.left_distrib] at e
    have eq : (↑m:R)*(a-b) = ↑m*a - ↑m*b := by grind
    rw [eq] at h
    grind

/-- A single critical length suffices. No nonnegativity assumption on the
    claimed error is necessary here. The test itself forces it. -/
theorem stability128 {f : Word → R} {r n : Nat} {x : Word} {d : R}
    (hr : 2≤r) (hp : period x n) (hf : Local r f)
    (test : Test f (8*r) (↑(8*r)*d)) :
    Near (H f x n) (↑n*f blank+↑(S x n)*β f) (128*↑n*↑r*d) := by
  have tk : Test f (4*(2*r)) (↑(4*(2*r))*d) := by rw [show 4*(2*r)=8*r by omega];exact test
  have hf1 : Local (r+1) f := by
    intro u v h; apply hf; intro j hj; exact h j (by omega)
  have q := reduce_bound (by omega) hp hf1 (m:=r) (by omega) (by omega) tk tk
  apply Near.cancel (m:=r) (by omega)
  rw [center_H] at q
  have eq : (↑n:R)*(↑(4*(2*r))*(↑(4*(2*r))*d))+↑n*(↑(4*(2*r))*(↑(4*(2*r))*d)) =
      ↑r*(128*↑n*↑r*d) := by grind
  rw [eq] at q
  rw [show H f x n - (↑n*f blank+↑(S x n)*β f) =
    H f x n - ↑n*f blank-↑(S x n)*β f by grind]
  exact q
#print axioms stability128
end Stability
