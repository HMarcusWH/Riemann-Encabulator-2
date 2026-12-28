import Boardman

/-! Locally finite strict dependence. The preceding coordinates need not
have constant rank, be torsion-free, or admit any period. -/
namespace RE2.Compression.VariableLag
open RE2.Boardman
universe u

abbrev Prefix (X : Nat → Type u) (n : Nat) := ∀ j, j < n → X j

structure Pivot (X : Nat → Type u) [∀ n, Group (X n)] where
  diag : ∀ i, X i → X i
  inv : ∀ i, X i → X i
  left : ∀ i x, inv i (diag i x) = x
  right : ∀ i y, diag i (inv i y) = y
  linear : ∀ i, Linear (diag i)
  lag : ∀ i, Prefix X i → X i
  sub : ∀ i (x y : Prefix X i), lag i (fun j h => x j h - y j h) = lag i x - lag i y

variable {X : Nat → Type u} [∀ n, Group (X n)] (A : Pivot X)

def apply (x : ∀ n, X n) (n : Nat) := A.diag n (x n) - A.lag n (fun j _ => x j)

def solve (y : ∀ n, X n) (n : Nat) : X n :=
  A.inv n (y n - (0 - A.lag n (fun j _ => solve y j)))
termination_by n
decreasing_by assumption

theorem right (y : ∀ n, X n) : apply A (solve A y) = y := by
  funext n
  unfold apply
  rw [solve, A.right]
  have h (z x : X n) : (z - (0 - x)) - x = z := by
    have e := Group.exch z (0 - x) 0 (0 - x)
    rw [Group.sub0, Group.swap, (Group.diff _ _).mpr rfl, Group.sub0] at e
    exact e
  exact h _ _

theorem left (x : ∀ n, X n) : solve A (apply A x) = x := by
  funext n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    rw [solve]
    have e : (fun j (_ : j < n) => solve A (apply A x) j) = (fun j _ => x j) :=
      funext fun j => funext fun h => ih j h
    rw [e]
    unfold apply
    rw [Group.exch, Group.sub0, Group.diff _ _ |>.mpr rfl, Group.sub0, A.left]

theorem sub (x y : ∀ n, X n) :
    solve A (fun n => x n - y n) = fun n => solve A x n - solve A y n := by
  have map : apply A (fun n => solve A x n - solve A y n) = (fun n => x n - y n) := by
    funext n
    unfold apply
    rw [(A.linear n).2, A.sub, Group.exch]
    change apply A (solve A x) n - apply A (solve A y) n = _
    rw [right,right]
  exact (congrArg (solve A) map).symm.trans (left A _)

theorem coherent (x y : ∀ n, X n) (k : Nat) (h : ∀ i, i < k → x i = y i) :
    ∀ i, i < k → solve A x i = solve A y i := by
  intro i
  induction i using Nat.strongRecOn with
  | ind i ih =>
    intro hi
    rw [solve,solve, h i hi]
    have e : (fun j (_ : j < i) => solve A x j) = (fun j _ => solve A y j) :=
      funext fun j => funext fun hj => ih j hj (Nat.lt_trans hj hi)
    rw [e]

end RE2.Compression.VariableLag
