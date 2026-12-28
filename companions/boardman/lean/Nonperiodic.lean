import Stabilization

/-! No periodicity or bound on the integral shear is used. -/
namespace RE2.Boardman.Shear

structure Pair where
  x : Int
  y : Int

instance : Group Pair where
  zero := ⟨0, 0⟩
  sub a b := ⟨a.x - b.x, a.y - b.y⟩
  diff a b := by
    cases a; cases b
    change Pair.mk _ _ = Pair.mk 0 0 ↔ _
    simp only [Pair.mk.injEq]
    omega
  sub0 a := by
    rcases a with ⟨x, y⟩
    change Pair.mk (x-0) (y-0) = _
    simp only [Pair.mk.injEq]
    omega
  swap a b := by
    rcases b with ⟨x, y⟩
    change Pair.mk (a.x-(a.x-x)) (a.y-(a.y-y)) = _
    simp only [Pair.mk.injEq]
    omega
  exch a b c d := by
    change Pair.mk ((a.x-b.x)-(c.x-d.x)) ((a.y-b.y)-(c.y-d.y)) =
      Pair.mk ((a.x-c.x)-(b.x-d.x)) ((a.y-c.y)-(b.y-d.y))
    simp only [Pair.mk.injEq]
    omega

def allPairs (_ : Nat) (_ : Pair) : Prop := True

variable (b : Nat → Int) (eps : Nat → Bool)

def action (n : Nat) (a : Pair) : Pair :=
  ⟨a.x + b n * a.y, if eps n then 2 * a.y else 0⟩

theorem linear (n : Nat) : Linear (action b eps n) := by
  constructor
  · change Pair.mk (0 + b n * 0) (if eps n then 2 * 0 else 0) = Pair.mk 0 0
    simp
  · intro a c
    change Pair.mk (a.x - c.x + b n * (a.y - c.y)) (if eps n then 2 * (a.y - c.y) else 0) =
      Pair.mk (a.x + b n * a.y - (c.x + b n * c.y))
        ((if eps n then 2 * a.y else 0) - (if eps n then 2 * c.y else 0))
    cases eps n <;> simp [Int.mul_sub] <;> omega

def SurjectiveDifference : Prop :=
  ∀ y : Nat → Pair, ∃ x : Nat → Pair, ∀ n, x n - action b eps n (x (n+1)) = y n

theorem ofML (ml : Tower.ML allPairs (action b eps)) : SurjectiveDifference b eps := by
  intro y
  obtain ⟨x, _, h⟩ := Tower.mlDifference allPairs (action b eps)
    (fun _ => ⟨trivial, fun _ _ => trivial⟩) (linear b eps)
    (fun _ _ _ => trivial) ml y (fun _ => trivial)
  exact ⟨x, h⟩

theorem horizontal (a : Pair) (h : a.y = 0) (k n : Nat) :
    Tower.Reach allPairs (action b eps) k n a := by
  induction k generalizing n with
  | zero => trivial
  | succ k ih =>
    refine ⟨a, ih (n+1), ?_⟩
    cases a
    simp_all [action]

theorem image (k n : Nat) (zero : eps (n+k) = false) (a : Pair) :
    Tower.Reach allPairs (action b eps) (k+1) n a ↔ a.y = 0 := by
  refine ⟨?_, fun h => horizontal b eps a h _ _⟩
  induction k generalizing n a with
  | zero =>
    rintro ⟨c, _, rfl⟩
    change eps n = false at zero
    simp [action, zero]
  | succ k ih =>
    rintro ⟨c, hc, rfl⟩
    rw [show n+(k+1) = n+1+k by omega] at zero
    simp [action, ih _ zero c hc]

def Cofinal : Prop := ∀ n, ∃ t, n ≤ t ∧ eps t = false

theorem stable (h : Cofinal eps) : Tower.ML allPairs (action b eps) := by
  intro n
  obtain ⟨t, ht, he⟩ := h n
  refine ⟨t-n+1, fun a ha r => horizontal b eps a ?_ r n⟩
  exact (image b eps (t-n) n (by rwa [Nat.add_sub_of_le ht]) a).mp ha

/-- Alternating obstruction, on the second coordinate only. -/
def rhs (N n : Nat) : Pair := ⟨0, if N ≤ n ∧ (n-N)%2 = 0 then 1 else 0⟩

def Tail (N : Nat) : Prop := ∀ n, N ≤ n → eps n = true

theorem alternating (N : Nat) (tail : Tail eps N) (x : Nat → Pair)
    (h : ∀ n, x n - action b eps n (x (n+1)) = rhs N n) (k : Nat) :
    3 * (x (N+2*k)).y + 1 = 4 * (3 * (x (N+2*(k+1))).y + 1) := by
  have eq (n : Nat) (ge : N ≤ n) :
      (x n).y - 2 * (x (n+1)).y = (rhs N n).y := by
    have e := congrArg Pair.y (h n)
    change (x n).y - (if eps n then 2 * (x (n+1)).y else 0) = _ at e
    rwa [tail n ge, ite_eq_left rfl] at e
  have even := eq (N+2*k) (by omega)
  have odd := eq (N+2*k+1) (by omega)
  simp only [rhs, ite_eq_left (show N ≤ N+2*k ∧ (N+2*k-N)%2 = 0 by omega)] at even
  simp only [rhs, ite_eq_right (show ¬ (N ≤ N+2*k+1 ∧ (N+2*k+1-N)%2 = 0) by omega)] at odd
  rw [show N+2*(k+1) = N+2*k+1+1 by omega]
  omega

theorem impossible (a : Nat → Int) (h : ∀ k, 3 * a k + 1 = 4 * (3 * a (k+1) + 1)) : False := by
  have large (j k : Nat) : j ≤ (3 * a k + 1).natAbs := by
    induction j generalizing k with
    | zero => exact Nat.zero_le _
    | succ j ih =>
      have := ih (k+1)
      have := h k
      omega
  have := large ((3 * a 0 + 1).natAbs + 1) 0
  omega

theorem obstruction (N : Nat) (tail : Tail eps N) :
    ¬ ∃ x : Nat → Pair, ∀ n, x n - action b eps n (x (n+1)) = rhs N n := by
  rintro ⟨x, h⟩
  exact impossible (fun k => (x (N+2*k)).y) (alternating b eps N tail x h)

theorem fails (N : Nat) (tail : Tail eps N) : ¬ SurjectiveDifference b eps :=
  fun h => obstruction b eps N tail (h (rhs N))

theorem classify : SurjectiveDifference b eps ↔ Cofinal eps := by
  refine ⟨fun h n => ?_, fun h => ofML b eps (stable b eps h)⟩
  apply Classical.byContradiction
  intro no
  apply fails b eps n _ h
  intro t ht
  cases e : eps t with
  | false => exact (no ⟨t,ht,e⟩).elim
  | true => rfl

/-- Constant rank alone fails, even for diag(1,2). -/
theorem doubling : ¬ Tower.ML allPairs (action (fun _ => 0) (fun _ => true)) :=
  fun ml => fails _ _ 0 (fun _ _ => rfl) (ofML _ _ ml)

noncomputable def squareEps (n : Nat) : Bool := by
  classical
  exact if ∃ m, m*m = n then false else true

theorem atSquare (m : Nat) : squareEps (m*m) = false := by
  unfold squareEps
  rw [ite_eq_left (show ∃ r, r*r = m*m from ⟨m, rfl⟩)]

theorem unboundedGaps (m n : Nat) (lo : m*m < n) (hi : n < (m+1)*(m+1)) :
    squareEps n = true := by
  unfold squareEps
  apply ite_eq_right
  rintro ⟨r, rfl⟩
  by_cases le : r ≤ m
  · have := Nat.mul_self_le_mul_self le
    omega
  · have := Nat.mul_self_le_mul_self (show m+1 ≤ r by omega)
    omega

/-- Least root with square ≥ n. The absolute source level is root² + 1. -/
def Ceiling (n r : Nat) : Prop := n ≤ r*r ∧ ∀ t, n ≤ t*t → r ≤ t

theorem ceiling (n : Nat) : ∃ r, Ceiling n r := by
  have aux (m : Nat) (le : n ≤ m*m) : ∃ r, Ceiling n r := by
    induction m with
    | zero => exact ⟨0, le, fun _ _ => Nat.zero_le _⟩
    | succ m ih =>
      by_cases ok : n ≤ m*m
      · exact ih ok
      · refine ⟨m+1, le, fun t ht => ?_⟩
        by_cases small : t ≤ m
        · exact (ok (Nat.le_trans ht (Nat.mul_self_le_mul_self small))).elim
        · omega
  exact aux (n+1) (Nat.le_trans (Nat.le_succ n) (Nat.le_mul_of_pos_right _ (by omega)))

theorem squareCutoff (n : Nat) :
    ∃ r, Ceiling n r ∧ ∀ a, Tower.Reach allPairs (action b squareEps) (r*r+1-n) n a ↔ a.y = 0 := by
  obtain ⟨r, hr⟩ := ceiling n
  have le := hr.1
  refine ⟨r, hr, fun a => ?_⟩
  rw [show r*r+1-n = r*r-n+1 by omega]
  exact image b squareEps _ _ (by rw [Nat.add_sub_of_le le, atSquare]) a

theorem squares : SurjectiveDifference b squareEps := by
  apply (classify b squareEps).mpr
  intro n
  obtain ⟨r, hr⟩ := ceiling n
  exact ⟨r*r, hr.1, atSquare r⟩

def finiteEps (zeros : List Nat) (n : Nat) : Bool := !(zeros.contains n)

theorem finalZero (zeros : List Nat) (N : Nat)
    (bound : zeros.all (fun n => decide (n < N)) = true) : Tail (finiteEps zeros) N := by
  intro n hn
  have ne : n ∉ zeros := by
    intro member
    have := of_decide_eq_true (List.all_eq_true.mp bound _ member)
    omega
  simp [finiteEps, ne]

end RE2.Boardman.Shear
