/-!
Finite filtration and tower facts for the solver. Uses only Lean core.

Here q n is the map from a specified target to its quotient at level n.
Eventual bijectivity holds for the bounded filtration once F^n = 0.
The page-to-graded identification is an independent input to convergence.
These results do not assert either general Boardman criterion.
-/
namespace RE2.FilteredTowers

universe u v
variable {G : Type u} {Q : Nat → Type v}

def Compatible (t : ∀ n, Q (n + 1) → Q n) (y : ∀ n, Q n) : Prop :=
  ∀ n, t n (y (n + 1)) = y n

def Separated (q : ∀ n, G → Q n) : Prop :=
  ∀ x y, (∀ n, q n x = q n y) → x = y

def Complete (q : ∀ n, G → Q n) (t : ∀ n, Q (n + 1) → Q n) : Prop :=
  ∀ y, Compatible t y → ∃ x, ∀ n, q n x = y n

/-- Boundedness gives both separatedness and completeness. The argument
uses a single terminal section and compatibility, not a dimension count. -/
theorem terminalQuotients (q : ∀ n, G → Q n)
    (t : ∀ n, Q (n + 1) → Q n) (N : Nat)
    (commute : ∀ n x, t n (q (n+1) x) = q n x)
    (injective : ∀ n, N ≤ n → ∀ x y, q n x = q n y → x = y)
    (onto : ∀ n, N ≤ n → ∀ y, ∃ x, q n x = y) :
    Separated q ∧ Complete q t := by
  constructor
  · intro x y heq
    exact injective N (Nat.le_refl _) x y (heq N)
  · intro y hy
    obtain ⟨x, hx⟩ := onto N (Nat.le_refl _) (y N)
    have upper (k : Nat) : q (N+k) x = y (N+k) := by
      induction k with
      | zero => exact hx
      | succ k ih =>
        obtain ⟨z, hz⟩ := onto (N+k+1) (by omega) (y (N+k+1))
        have h : q (N+k) z = q (N+k) x := by
          rw [← commute (N+k) z, hz, hy (N+k), ih]
        have e := injective (N+k) (by omega) z x h
        rw [e] at hz
        exact hz
    have lower (k n : Nat) (he : n+k = N) : q n x = y n := by
      induction k generalizing n with
      | zero =>
        have h : n = N := by omega
        exact h.symm ▸ hx
      | succ k ih =>
        rw [← commute n x, ih (n+1) (by omega), hy n]
    refine ⟨x, ?_⟩
    intro n
    by_cases h : n ≤ N
    · exact lower (N-n) n (by omega)
    · have h' := upper (n-N)
      rw [show N+(n-N) = n by omega] at h'
      exact h'

/-- The comparison with the associated graded must already be established. -/
theorem boundedStrong (Weak : Prop) (weak : Weak) (q : ∀ n, G → Q n)
    (t : ∀ n, Q (n + 1) → Q n) (N : Nat)
    (commute : ∀ n x, t n (q (n+1) x) = q n x)
    (injective : ∀ n, N ≤ n → ∀ x y, q n x = q n y → x = y)
    (onto : ∀ n, N ≤ n → ∀ y, ∃ x, q n x = y) :
    Weak ∧ Separated q ∧ Complete q t :=
  ⟨weak, terminalQuotients q t N commute injective onto⟩

/-- A split surjective tower has surjective product difference. For abelian
towers this gives vanishing of the countable derived-limit cokernel. -/
theorem productDifference (t : ∀ n, Q (n + 1) → Q n)
    (sub : ∀ n, Q n → Q n → Q n)
    (sectionMap : ∀ n, Q n → Q (n+1))
    (right : ∀ n x, t n (sectionMap n x) = x)
    (cancel : ∀ n x y, sub n x (sub n x y) = y)
    (initial : Q 0) (target : ∀ n, Q n) :
    ∃ x : ∀ n, Q n, ∀ n, sub n (x n) (t n (x (n+1))) = target n := by
  let x : ∀ n, Q n := Nat.rec (motive := Q) initial
    (fun n v => sectionMap n (sub n v (target n)))
  refine ⟨x, ?_⟩
  intro n
  change sub n (x n) (t n (sectionMap n (sub n (x n) (target n)))) = target n
  rw [right, cancel]

/-- Every finite prefix of the all-ones sequence has finite support. -/
theorem prefixLifts (k : Nat) :
    ∃ x : Nat → Int, (∀ i, k ≤ i → x i = 0) ∧ (∀ i, i < k → x i = 1) := by
  exact ⟨fun i => if i < k then 1 else 0,
    fun i hi => ite_eq_right (by omega), fun i hi => ite_eq_left hi⟩

/-- No single finitely supported lift realizes the compatible family. -/
theorem sumIncomplete :
    ¬ ∃ x : Nat → Int, (∃ k, ∀ i, k ≤ i → x i = 0) ∧
        (∀ k i, i < k → x i = 1) := by
  rintro ⟨x, ⟨k,hk⟩, h⟩
  have a := hk k (Nat.le_refl _)
  have b := h (k+1) k (by omega)
  omega

/-- The product realizes every compatible family of prefixes. -/
theorem productComplete (p : Nat → Nat → Int)
    (agree : ∀ n m i, i < n → i < m → p n i = p m i) :
    ∃ x : Nat → Int, ∀ n i, i < n → x i = p n i := by
  exact ⟨fun i => p (i+1) i, fun n i hi => agree (i+1) n i (by omega) hi⟩

private theorem descent (x : Nat → Int) (h : ∀ n, x n = 4*x (n+1))
    (b : Nat) (n : Nat) (bound : (x n).natAbs < b) : x n = 0 := by
  induction b generalizing n with
  | zero => omega
  | succ b ih =>
    have e := h n
    by_cases hz : x n = 0
    · exact hz
    · have hh := ih (n+1) (by omega)
      omega

/-- The tower Z ←2 Z ←2 ... fails the product-difference test.
The obstruction is represented by 1,0,1,0,... . -/
theorem doublingObstruction :
    ¬ ∃ x : Nat → Int, (∀ n, x (2*n) - 2*x (2*n+1) = 1) ∧
        (∀ n, x (2*n+1) - 2*x (2*n+2) = 0) := by
  rintro ⟨x, h, k⟩
  let y (n : Nat) := 3*x (2*n) + 1
  have step (n : Nat) : y n = 4*y (n+1) := by
    unfold y
    rw [show 2*(n+1)=2*n+2 by omega]
    have a := h n
    have b := k n
    omega
  have bad := descent y step ((y 0).natAbs+1) 0 (by omega)
  unfold y at bad
  omega

/-- Direct sums of translated blocks have at most one block contributing
in a given total degree, for either integer or natural indexing. -/
theorem uniqueBlock (lo hi step x i j : Int)
    (width : hi-lo < step) (li : lo+i*step ≤ x) (hi' : x ≤ hi+i*step)
    (lj : lo+j*step ≤ x) (hj : x ≤ hi+j*step) : i = j := by
  have positive : 0 ≤ step := by omega
  have rule (a b : Int) (hlt : a < b) : a*step + step ≤ b*step := by
    have e : a+1 ≤ b := by omega
    simpa [Int.add_mul] using Int.mul_le_mul_of_nonneg_right e positive
  by_cases e : i < j
  · have := rule i j e
    omega
  · by_cases f : j < i
    · have := rule j i f
      omega
    · omega

#print axioms terminalQuotients
#print axioms boundedStrong
#print axioms productDifference
#print axioms prefixLifts
#print axioms sumIncomplete
#print axioms productComplete
#print axioms doublingObstruction
#print axioms uniqueBlock
end RE2.FilteredTowers


namespace RE2.FilteredTowers

universe u

/-- Data extracted degreewise from a finite filtered complex. The finite
replay supplies the lifts and checks the comparison on each graded piece.
The endpoint hypothesis means that F^p vanishes above a prescribed bound. -/
structure Slice where
  target : Type u
  quot : Int → Type u
  q : (p : Int) → target → quot p
  restrict : (p : Int) → quot (p+1) → quot p
  commute : ∀ p x, restrict p (q (p+1) x) = q p x
  floor : Int
  top : Int
  exhaustive : ∀ p, p ≤ floor → ∀ x y, q p x = q p y
  inj : ∀ p, top ≤ p → ∀ x y, q p x = q p y → x = y
  onto : ∀ p, top ≤ p → ∀ y, ∃ x, q p x = y
  stable : Int → Type u
  grade : Int → Type u
  compare : (p : Int) → stable p → grade p
  back : (p : Int) → grade p → stable p
  left : ∀ p x, back p (compare p x) = x
  right : ∀ p x, compare p (back p x) = x

/-- A direct verification of strong convergence, for an arbitrary integral
translation of a finite filtration. Natural levels form a cofinal tail.
The conclusions include exhaustiveness, both graded comparison identities,
separatedness and completeness at the same target. -/
def StrongAt (s : Slice.{u}) (shift : Int) : Prop :=
  (∃ start : Int, ∀ p, p ≤ start → ∀ x y, s.q (p-shift) x = s.q (p-shift) y) ∧
  (∀ p : Int, ∀ x, s.back (p-shift) (s.compare (p-shift) x) = x) ∧
  (∀ p : Int, ∀ y, s.compare (p-shift) (s.back (p-shift) y) = y) ∧
  Separated (Q := fun n => s.quot ((n : Int)-shift)) (fun n => s.q ((n : Int)-shift)) ∧
  Complete (Q := fun n => s.quot ((n : Int)-shift)) (fun n => s.q ((n : Int)-shift))
    (fun n => fun y => s.restrict ((n : Int)-shift)
      (cast (congrArg s.quot (show ((↑(n+1) : Int)-shift) = n-shift+1 by omega)) y))

theorem shiftedStrong (s : Slice.{u}) (shift : Int) : StrongAt s shift := by
  refine ⟨⟨s.floor+shift, fun p hp => s.exhaustive _ (by omega)⟩,
          (fun p => s.left _), (fun p => s.right _), ?_⟩
  apply terminalQuotients _ _ (s.top+shift).toNat
  · intro n x
    have e : ((↑(n+1) : Int)-shift) = n-shift+1 := by omega
    have move (p q : Int) (h : p=q) :
        cast (congrArg s.quot h) (s.q p x) = s.q q x := by
      cases h
      rfl
    exact (congrArg (s.restrict ((n : Int)-shift)) (move _ _ e)).trans (s.commute _ x)
  · intro n hn
    exact s.inj _ (by omega)
  · intro n hn
    exact s.onto _ (by omega)

/-- A family with disjoint degree blocks. The allowed set can be all
integers, all nonnegative integers, or any subset. There is no global bound
on the filtration levels. In each degree there is either no component or a
unique strongly converging component. -/
theorem translatedStrong (s : Int → Slice.{u}) (lo hi step : Int)
    (allowed : Int → Prop) (width : hi-lo < step) (x : Int) :
    (∀ i, allowed i → ¬ (lo+i*step ≤ x ∧ x ≤ hi+i*step)) ∨
    (∃ i, allowed i ∧ (lo+i*step ≤ x ∧ x ≤ hi+i*step) ∧
      (∀ j, allowed j → lo+j*step ≤ x → x ≤ hi+j*step → i = j) ∧
      StrongAt (s (x-i*step)) (i*step)) := by
  by_cases occurrence : ∃ i, allowed i ∧ (lo+i*step ≤ x ∧ x ≤ hi+i*step)
  · obtain ⟨i, ha, h, k⟩ := occurrence
    exact Or.inr ⟨i,ha,⟨h,k⟩,
      (fun j _ a b => uniqueBlock lo hi step x i j width h k a b),shiftedStrong _ _⟩
  · exact Or.inl (fun i a b => occurrence ⟨i,a,b⟩)

#print axioms shiftedStrong
#print axioms translatedStrong
end RE2.FilteredTowers


namespace RE2.FilteredTowers

universe u

/-- Countable abelian towers with a split tail. A finite initial segment
requires no splitting: after solving the tail, extend the solution backwards.
Apply to the page-cycle tower from a fixed page on, where the maps become
identities, or to the separate tower of cohomology groups of the filtration,
which is eventually zero in each degree of the translated family. -/
theorem eventualDifference (N : Nat) (Q : Nat → Type u)
    (t : ∀ n, Q (n + 1) → Q n)
    (zero : ∀ n, Q n)
    (sub add : ∀ n, Q n → Q n → Q n)
    (cancel : ∀ n x y, sub n x (sub n x y) = y)
    (undo : ∀ n x y, sub n (add n x y) y = x)
    (sectionMap : ∀ n, N ≤ n → Q n → Q (n+1))
    (right : ∀ n h x, t n (sectionMap n h x) = x)
    (target : ∀ n, Q n) :
    ∃ x : ∀ n, Q n, ∀ n, sub n (x n) (t n (x (n+1))) = target n := by
  induction N generalizing Q with
  | zero =>
    exact productDifference t sub (fun n => sectionMap n (Nat.zero_le _))
      (fun n => right n _) cancel (zero 0) target
  | succ N ih =>
    obtain ⟨y, hy⟩ := ih (fun n => Q (n+1)) (fun n => t (n+1))
      (fun n => zero (n+1)) (fun n => sub (n+1)) (fun n => add (n+1))
      (fun n => cancel (n+1)) (fun n => undo (n+1))
      (fun n h => sectionMap (n+1) (Nat.succ_le_succ h))
      (fun n h => right (n+1) (Nat.succ_le_succ h))
      (fun n => target (n+1))
    let x : ∀ n, Q n
      | 0 => add 0 (target 0) (t 0 (y 0))
      | n+1 => y n
    refine ⟨x, ?_⟩
    intro n
    cases n with
    | zero => exact undo 0 _ _
    | succ k => exact hy k

/-- An eventually trivial inverse system has only its zero compatible family. -/
theorem eventualZero (N : Nat) (Q : Nat → Type u)
    (t : ∀ n, Q (n+1) → Q n)
    (zero : ∀ n, Q n)
    (commute : ∀ n, t n (zero (n+1)) = zero n)
    (vanish : ∀ n, N ≤ n → ∀ x : Q n, x = zero n)
    (y : ∀ n, Q n) (hy : Compatible t y) : ∀ n, y n = zero n := by
  have lower (k n : Nat) (he : N ≤ n+k) : y n = zero n := by
    induction k generalizing n with
    | zero => exact vanish n he (y n)
    | succ k ih =>
      rw [← hy n, ih (n+1) (by omega), commute]
  exact fun n => lower N n (by omega)

/-- On a nontrivial group the constant filtration with every level equal
to the whole group fails separatedness, even though its pages stabilize. -/
theorem constantUnseparated :
    ¬ Separated (Q := fun _ => Unit) (G := Int) (fun _ _ => ()) := by
  intro separated
  have h := separated 0 1 (fun _ => rfl)
  omega

#print axioms eventualDifference
#print axioms eventualZero
#print axioms constantUnseparated
end RE2.FilteredTowers
