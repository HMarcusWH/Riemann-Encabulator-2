import Boardman

/-! Product differences for a dependent tower. The coordinate groups may vary
in rank and may have torsion. A section is stronger than pointwise existence. -/
namespace RE2.Boardman.Tower
universe u
variable {X : Nat → Type u} [∀ n, Group (X n)]

def lift (s : ∀ n, X n → X (n+1)) (y : ∀ n, X n) : ∀ n, X n
  | 0 => 0
  | n+1 => s n (lift s y n - y n)

theorem product_difference (f : ∀ n, X (n+1) → X n)
    (s : ∀ n, X n → X (n+1)) (right : ∀ n x, f n (s n x) = x)
    (y : ∀ n, X n) (n : Nat) :
    lift s y n - f n (lift s y (n+1)) = y n := by
  rw [lift, right, Group.swap]

theorem section_linear (s : ∀ n, X n → X (n+1))
    (linear : ∀ n x y, s n (x-y) = s n x - s n y)
    (y z : ∀ n, X n) (n : Nat) :
    lift s (fun i => y i - z i) n = lift s y n - lift s z n := by
  induction n with
  | zero => simp only [lift, Group.sub0]
  | succ n ih =>
      rw [lift, ih, Group.exch, linear]
      rfl

/-- Restricting the recursion to an eventual image needs a closed family
and genuine lifts into the next image. -/
theorem persistent_coordinates (s : ∀ n, X n → X (n+1))
    (P : ∀ n, X n → Prop) (closed : ∀ n, Closed (P n))
    (inside : ∀ n x, P n x → P (n+1) (s n x))
    (y : ∀ n, X n) (hy : ∀ n, P n (y n)) (n : Nat) :
    P n (lift s y n) := by
  induction n with
  | zero => exact (closed 0).1
  | succ n ih => exact inside n _ ((closed n).2 ih (hy n))

/-- The alternating right-hand side 1,0,1,0,... obstructs the product
difference for the integer doubling tower, despite full rational rank. -/
theorem doubling_obstruction :
    ¬ ∃ x : Nat → Int, ∀ n, x n - 2*x (n+1) = if n%2=0 then 1 else 0 := by
  rintro ⟨x,h⟩
  have step (j : Nat) : x (2*j) = 4*x (2*(j+1))+1 := by
    have a := h (2*j)
    have b := h (2*j+1)
    rw [ite_eq_left (by omega)] at a
    rw [ite_eq_right (by omega)] at b
    rw [show 2*(j+1)=2*j+1+1 by omega]
    omega
  have lower (k j : Nat) : k ≤ (3*x (2*j)+1).natAbs := by
    induction k generalizing j with
    | zero => exact Nat.zero_le _
    | succ k ih =>
        have := ih (j+1)
        have eq := step j
        omega
  have bad := lower ((3*x 0+1).natAbs+1) 0
  simp at bad
  omega

end RE2.Boardman.Tower
