/-!
Strong convergence for unrolled exact couples, in the element formulation of
Boardman §§1, 5 and 8.  Groups at different levels live in ambient groups.
One can always take the product of the levels and use coordinate inclusions.
No finiteness, common stabilization bound or decomposition is required.

We use subtraction throughout. A quotient is specified by its representatives
and the relation that their difference belongs to a given subgroup.
-/
namespace RE2.Boardman
universe u v w

/-- Subtractive laws of an abelian group, needed for the diagram chases. -/
class Group (X : Type u) extends Zero X, Sub X where
  diff : ∀ a b : X, a - b = 0 ↔ a = b
  sub0 : ∀ a : X, a - 0 = a
  swap : ∀ a b : X, a - (a - b) = b
  exch : ∀ a b c d : X, (a - b) - (c - d) = (a - c) - (b - d)

variable {X : Type u} {Y : Type v} {T : Type w} [Group X] [Group Y] [Group T]

def Closed (P : X → Prop) : Prop :=
  P 0 ∧ ∀ {a b}, P a → P b → P (a - b)

def Linear (f : X → Y) : Prop :=
  f 0 = 0 ∧ ∀ a b, f (a - b) = f a - f b

theorem equalDiff {x y a b : X} (h : x - y = a - b) : x - a = y - b := by
  apply (Group.diff _ _).mp
  rw [Group.exch, (Group.diff _ _).mpr h]

/-- Every cycle, image, kernel and filtration below is attached to these maps.
The connecting homomorphism k carries the usual total-degree shift. -/
structure Couple (X : Type u) (Y : Type v) [Group X] [Group Y] where
  A : Int → X → Prop
  E : Int → Y → Prop
  i : Int → Int → X → X
  j : Int → X → Y
  k : Int → Y → X
  groupA : ∀ s, Closed (A s)
  groupE : ∀ s, Closed (E s)
  li : ∀ s t, Linear (i s t)
  lj : ∀ s, Linear (j s)
  lk : ∀ s, Linear (k s)
  mapI : ∀ {s t x}, s ≤ t → A t x → A s (i s t x)
  mapJ : ∀ {s x}, A s x → E s (j s x)
  mapK : ∀ {s x}, E s x → A (s+1) (k s x)
  idI : ∀ {s x}, A s x → i s s x = x
  comp : ∀ {s t u x}, s ≤ t → t ≤ u → A u x → i s t (i t u x) = i s u x
  kerJ : ∀ {s x}, A s x → (j s x = 0 ↔ ∃ z, A (s+1) z ∧ i s (s+1) z = x)
  kerK : ∀ {s y}, E s y → (k s y = 0 ↔ ∃ x, A s x ∧ j s x = y)
  kerI : ∀ {s z}, A (s+1) z → (i s (s+1) z = 0 ↔ ∃ y, E s y ∧ k s y = z)

namespace Couple
variable (C : Couple X Y)

def Im (s : Int) (r : Nat) (x : X) : Prop :=
  ∃ a, C.A (s+r) a ∧ C.i s (s+r) a = x

def Q (s : Int) (x : X) : Prop := ∀ r, C.Im s r x

def K (s : Int) (x : X) : Prop := ∃ t, t ≤ s ∧ C.i t s x = 0

def Cycles (s : Int) (r : Nat) (z : Y) : Prop :=
  C.E s z ∧ C.Im (s+1) r (C.k s z)

def Permanent (s : Int) (z : Y) : Prop := C.E s z ∧ C.Q (s+1) (C.k s z)

def Boundary (s : Int) (z : Y) : Prop :=
  ∃ a, C.A s a ∧ C.K s a ∧ C.j s a = z

def Double (s : Int) (r : Nat) (x : X) : Prop := C.Im s r x ∧ C.K s x

/-- Surjectivity of product difference for the inverse sequence of subgroups. -/
def RZero {G : Type u} [Group G] (P : Nat → G → Prop) : Prop :=
  ∀ y : Nat → G, (∀ n, P n (y n)) →
    ∃ b : Nat → G, (∀ n, P n (b n)) ∧ ∀ n, b n - b (n+1) = y n

/-- Boardman Z_{r+1} and §5's RE obstruction. -/
def REZero : Prop := ∀ s, RZero (C.Cycles s)

/-- Equation (8.7), expanding the colimit of the product-difference cokernels.
Each sequence may become a coboundary at a different earlier level. -/
def WZero : Prop :=
  ∀ s (y : Nat → X), (∀ n, C.Double s n (y n)) →
    ∃ t, t ≤ s ∧ ∃ b : Nat → X, (∀ n, C.Double t n (b n)) ∧
      ∀ n, b n - b (n+1) = C.i t s (y n)

/-- Coherent threads on the cofinal tail starting at s. -/
def Thread (s : Int) (x : Nat → X) : Prop :=
  (∀ n : Nat, C.A (s+n) (x n)) ∧
  ∀ n : Nat, C.i (s+n) (s+(n+1 : Nat)) (x (n+1)) = x n

def LimZero : Prop :=
  ∀ s (x : Nat → X), C.Thread s x → x 0 = 0

def RLimZero : Prop :=
  ∀ s (y : Nat → X), (∀ n : Nat, C.A (s+n) (y n)) →
    ∃ b : Nat → X, (∀ n : Nat, C.A (s+n) (b n)) ∧
      ∀ n : Nat, b n - C.i (s+n) (s+(n+1 : Nat)) (b (n+1)) = y n

def ColimZero : Prop := ∀ s x, C.A s x → C.K s x

theorem imMem {s r x} (h : C.Im s r x) : C.A s x := by
  obtain ⟨a, ha, rfl⟩ := h
  exact C.mapI (by omega) ha

theorem imDrop {s n r x} (e : n ≤ r) (h : C.Im s r x) : C.Im s n x := by
  obtain ⟨a, ha, rfl⟩ := h
  exact ⟨_, C.mapI (by omega : s+n ≤ s+r) ha, C.comp (by omega) (by omega) ha⟩

theorem imSub {s n x y} (h : C.Im s n x) (g : C.Im s n y) : C.Im s n (x-y) := by
  obtain ⟨a, ha, rfl⟩ := h
  obtain ⟨b, hb, rfl⟩ := g
  exact ⟨a-b, (C.groupA _).2 ha hb, (C.li _ _).2 _ _⟩

theorem imDown {s t n x} (e : t ≤ s) (h : C.Im s n x) : C.Im t n (C.i t s x) := by
  obtain ⟨a, ha, rfl⟩ := h
  rw [C.comp e (by omega) ha]
  exact ⟨_, C.mapI (by omega : t+n ≤ s+n) ha, C.comp (by omega) (by omega) ha⟩

theorem qMem {s x} (h : C.Q s x) : C.A s x := C.imMem (h 0)

theorem threadQ {s x} (h : C.Thread s x) : C.Q s (x 0) := by
  intro r
  refine ⟨x r, h.1 r, ?_⟩
  induction r with
  | zero =>
    have hx := h.1 0
    simp only [Int.natCast_zero, Int.add_zero] at hx ⊢
    exact C.idI hx
  | succ r ih =>
    rw [← C.comp (show s ≤ s+r by omega) (by omega) (h.1 (r+1)), h.2, ih]


/-- Under RE=0 every infinitely liftable element has an infinitely liftable
preimage. The corrections are in the actual k-images of the cycle tower. -/
theorem liftQ (re : C.REZero) {s x} (h : C.Q s x) :
    ∃ a, C.Q (s+1) a ∧ C.i s (s+1) a = x := by
  have lift (r : Nat) : ∃ a, C.Im (s+1) r a ∧ C.i s (s+1) a = x := by
    have hr := h (r+1)
    unfold Im at hr
    rw [show s + ((r+1 : Nat) : Int) = s+1+r by omega] at hr
    obtain ⟨y, hy, e⟩ := hr
    exact ⟨_, ⟨y, hy, rfl⟩, (C.comp (by omega) (by omega) hy).trans e⟩
  let a := fun n => Classical.choose (lift n)
  have ha (n : Nat) : C.Im (s+1) n (a n) ∧ C.i s (s+1) (a n) = x :=
    Classical.choose_spec (lift n)
  have delta (n : Nat) :
      ∃ z, C.Cycles s n z ∧ C.k s z = a n - a (n+1) := by
    have him := C.imSub (ha n).1 (C.imDrop (Nat.le_succ n) (ha (n+1)).1)
    obtain ⟨z, hz, eq⟩ := (C.kerI (s := s) (C.imMem him)).mp (by
      rw [(C.li _ _).2, (ha n).2, (ha (n+1)).2, (Group.diff _ _).mpr rfl])
    exact ⟨z, ⟨hz, eq.symm ▸ him⟩, eq⟩
  let z := fun n => Classical.choose (delta n)
  have hz (n : Nat) : C.Cycles s n (z n) ∧ C.k s (z n) = a n - a (n+1) :=
    Classical.choose_spec (delta n)
  obtain ⟨b, hb, db⟩ := re s z (fun n => (hz n).1)
  have fixed (n : Nat) : a n - C.k s (b n) = a 0 - C.k s (b 0) := by
    induction n with
    | zero => rfl
    | succ n ih =>
      apply Eq.trans _ ih
      symm
      apply equalDiff
      rw [← (C.lk _).2, db, (hz n).2]
  refine ⟨a 0 - C.k s (b 0), fun n => ?_, ?_⟩
  · rw [← fixed n]
    exact C.imSub (ha n).1 (hb n).2
  · have ker := (C.kerI (s := s) (C.mapK (hb 0).1)).mpr ⟨_, (hb 0).1, rfl⟩
    rw [(C.li _ _).2, (ha 0).2, ker, Group.sub0]

theorem threadOfQ (re : C.REZero) {s x} (h : C.Q s x) :
    ∃ a, C.Thread s a ∧ a 0 = x := by
  let P (n : Nat) := {y // C.Q (s+n) y}
  have step (n : Nat) (y : P n) :
      ∃ z : P (n+1), C.i (s+n) (s+(n+1 : Nat)) z.val = y.val := by
    obtain ⟨b, hb, ib⟩ := C.liftQ re y.property
    have e : s + ((n+1 : Nat) : Int) = s+n+1 := by omega
    exact ⟨⟨b, by rw [e]; exact hb⟩, by simpa only [Int.natCast_add, Int.natCast_one, Int.add_assoc] using ib⟩
  let a : ∀ n, P n := Nat.rec (motive := P) ⟨x, by simpa using h⟩
    (fun n y => Classical.choose (step n y))
  exact ⟨fun n => (a n).val,
    ⟨fun n => C.qMem (a n).property, fun n => Classical.choose_spec (step n (a n))⟩, rfl⟩

theorem qZero (re : C.REZero) (lim : C.LimZero) {s x} (h : C.Q s x) : x = 0 := by
  obtain ⟨a, ha, rfl⟩ := C.threadOfQ re h
  exact lim s a ha

/-- Exact element presentation of the directed colimit. -/
structure Colimit (T : Type w) [Group T] where
  η : Int → X → T
  linear : ∀ s, Linear (η s)
  commute : ∀ {s t x}, s ≤ t → C.A t x → η s (C.i s t x) = η t x
  exhaustive : ∀ g, ∃ s a, C.A s a ∧ η s a = g
  kernel : ∀ {s x}, C.A s x → (η s x = 0 ↔ C.K s x)

/-- A limit represented by its compatible threads on every cofinal tail. -/
structure Limit (T : Type w) [Group T] where
  π : Int → T → X
  linear : ∀ s, Linear (π s)
  member : ∀ s x, C.A s (π s x)
  commute : ∀ {s t}, s ≤ t → ∀ x, C.i s t (π t x) = π s x
  unique : ∀ x, (∀ s, π s x = 0) → x = 0
  lift : ∀ s a, C.Thread s a → ∃ x, ∀ n : Nat, π (s+n) x = a n

def Colimit.F (G : C.Colimit T) (s : Int) (g : T) : Prop :=
  ∃ x, C.A s x ∧ G.η s x = g

def Limit.F (G : C.Limit T) (s : Int) (g : T) : Prop := G.π s g = 0

def Exhausts (F : Int → T → Prop) : Prop := ∀ g, ∃ s, F s g

def Hausdorff (F : Int → T → Prop) : Prop := ∀ g, (∀ s, F s g) → g = 0

/-- Representatives of a compatible family in T/F^n admit a common lift.
The nonnegative levels are cofinal. Hausdorffness gives uniqueness. -/
def Complete (F : Int → T → Prop) : Prop :=
  ∀ x : Nat → T, (∀ n : Nat, F n (x n - x (n+1))) → ∃ b, ∀ n : Nat, F n (x n - b)


/-- A common additive presentation of the two quotients. The projections
are onto the groups of representatives, and have identical relations.
This specifies the induced isomorphism without any choice of bases. -/
structure Comparison (F : Int → T → Prop) (s : Int) where
  rel : T → Y → Prop
  sub : ∀ {x y a b}, rel x a → rel y b → rel (x-y) (a-b)
  left : ∀ x, F s x ↔ ∃ z, rel x z
  right : ∀ z, C.Permanent s z ↔ ∃ x, rel x z
  null : ∀ {x a}, rel x a → (F (s+1) x ↔ C.Boundary s a)

theorem Comparison.congruent {F : Int → T → Prop} {s : Int} (H : C.Comparison F s)
    {x y a b} (h : H.rel x a) (g : H.rel y b) :
    F (s+1) (x-y) ↔ C.Boundary s (a-b) :=
  H.null (H.sub h g)

structure Strong (F : Int → T → Prop) : Prop where
  closed : ∀ s, Closed (F s)
  decreasing : ∀ {s t x}, s ≤ t → F t x → F s x
  exhaustive : Exhausts F
  separated : Hausdorff F
  complete : Complete F
  graded : ∀ s, Nonempty (C.Comparison F s)

theorem kerPermanent {s z} (hz : C.E s z) (hk : C.k s z = 0) : C.Permanent s z :=
  ⟨hz, fun _ => ⟨0, (C.groupA _).1, ((C.li _ _).1).trans hk.symm⟩⟩

theorem colimGraded (G : C.Colimit T) (re : C.REZero) (lim : C.LimZero) (s : Int) :
    Nonempty (C.Comparison (G.F C) s) := by
  refine ⟨⟨fun x z => ∃ a, C.A s a ∧ G.η s a = x ∧ C.j s a = z, ?_, ?_, ?_, ?_⟩⟩
  · rintro _ _ _ _ ⟨a, ha, rfl, rfl⟩ ⟨b, hb, rfl, rfl⟩
    exact ⟨a-b, (C.groupA _).2 ha hb, (G.linear _).2 _ _, (C.lj _).2 _ _⟩
  · intro x
    constructor
    · rintro ⟨a, ha, rfl⟩
      exact ⟨_, a, ha, rfl, rfl⟩
    · rintro ⟨_, a, ha, e, _⟩
      exact ⟨a, ha, e⟩
  · intro z
    constructor
    · rintro ⟨he, hq⟩
      obtain ⟨a, ha, e⟩ := (C.kerK he).mp (C.qZero re lim hq)
      exact ⟨_, a, ha, rfl, e⟩
    · rintro ⟨_, a, ha, _, rfl⟩
      exact C.kerPermanent (C.mapJ ha) ((C.kerK (C.mapJ ha)).mpr ⟨a, ha, rfl⟩)
  · rintro _ _ ⟨a, ha, rfl, rfl⟩
    constructor
    · rintro ⟨b, hb, e⟩
      have hi := C.mapI (show s ≤ s+1 by omega) hb
      have hd := (C.groupA s).2 ha hi
      have hj := (C.kerJ hi).mpr ⟨_, hb, rfl⟩
      refine ⟨_, hd, (G.kernel hd).mp ?_, ?_⟩
      · rw [(G.linear _).2, G.commute (by omega) hb, e, (Group.diff _ _).mpr rfl]
      · rw [(C.lj _).2, hj, Group.sub0]
    · rintro ⟨b, hb, hk, e⟩
      have hd := (C.groupA s).2 ha hb
      obtain ⟨x, hx, ex⟩ := (C.kerJ hd).mp (by
        rw [(C.lj _).2, e, (Group.diff _ _).mpr rfl])
      refine ⟨x, hx, ?_⟩
      rw [← G.commute (show s ≤ s+1 by omega) hx, ex, (G.linear _).2,
          (G.kernel hb).mpr hk, Group.sub0]

theorem colimComplete (G : C.Colimit T) (ra : C.RLimZero) :
    Complete (G.F C) := by
  intro x hx
  let a := fun n => Classical.choose (hx n)
  have ha (n : Nat) : C.A n (a n) ∧ G.η n (a n) = x n - x (n+1) :=
    Classical.choose_spec (hx n)
  obtain ⟨b, hb, db⟩ := ra 0 a (by simpa using fun n => (ha n).1)
  simp only [Int.zero_add] at hb db
  refine ⟨x 0 - G.η 0 (b 0), fun n => ⟨_, hb n, ?_⟩⟩
  have fixed (k : Nat) : x k - G.η k (b k) = x 0 - G.η 0 (b 0) := by
    induction k with
    | zero => rfl
    | succ k ih =>
      apply Eq.trans _ ih
      symm
      apply equalDiff
      rw [← G.commute (show (k : Int) ≤ ↑(k+1 : Nat) by omega) (hb (k+1)),
          ← (G.linear _).2, db k, (ha k).2]
  rw [← fixed n, Group.swap]

/-- W kills the remaining separation defect. Form a sequence of differences
inside K∞ ∩ Im^r, then pass to a common *earlier* level before correcting. -/
theorem colimSeparated (G : C.Colimit T) (lim : C.LimZero) (re : C.REZero)
    (w : C.WZero) : Hausdorff (G.F C) := by
  intro x hx
  have lift (n : Nat) : ∃ a, C.Im 0 n a ∧ G.η 0 a = x := by
    obtain ⟨b, hb, e⟩ := hx (0+n)
    exact ⟨_, ⟨b, hb, rfl⟩, (G.commute (by omega) hb).trans e⟩
  let a := fun n => Classical.choose (lift n)
  have ha (n : Nat) : C.Im 0 n (a n) ∧ G.η 0 (a n) = x :=
    Classical.choose_spec (lift n)
  have hd (n : Nat) : C.Double 0 n (a n - a (n+1)) := by
    have him := C.imSub (ha n).1 (C.imDrop (Nat.le_succ n) (ha (n+1)).1)
    refine ⟨him, (G.kernel (C.imMem him)).mp ?_⟩
    rw [(G.linear _).2, (ha n).2, (ha (n+1)).2, (Group.diff _ _).mpr rfl]
  obtain ⟨t, ht, b, hb, db⟩ := w 0 _ hd
  have fixed (n : Nat) : C.i t 0 (a n) - b n = C.i t 0 (a 0) - b 0 := by
    induction n with
    | zero => rfl
    | succ n ih =>
      apply Eq.trans _ ih
      symm
      apply equalDiff
      rw [db, (C.li _ _).2]
  have hq : C.Q t (C.i t 0 (a 0) - b 0) := by
    intro n
    rw [← fixed n]
    exact C.imSub (C.imDown ht (ha n).1) (hb n).1
  have eq := (Group.diff _ _).mp (C.qZero re lim hq)
  rw [← (ha 0).2, ← G.commute ht (C.imMem (ha 0).1), eq]
  exact (G.kernel (C.imMem (hb 0).1)).mpr (hb 0).2


/-- Theorem 8.2, colimit direction. -/
theorem wholeColimit (G : C.Colimit T) (lim : C.LimZero) (ra : C.RLimZero)
    (re : C.REZero) (w : C.WZero) : C.Strong (G.F C) := by
  refine ⟨?_, ?_, G.exhaustive, C.colimSeparated G lim re w, C.colimComplete G ra,
    C.colimGraded G re lim⟩
  · intro s
    refine ⟨⟨0, (C.groupA s).1, (G.linear s).1⟩, ?_⟩
    rintro _ _ ⟨a, ha, rfl⟩ ⟨b, hb, rfl⟩
    exact ⟨a-b, (C.groupA s).2 ha hb, (G.linear s).2 _ _⟩
  · rintro s t _ h ⟨a, ha, rfl⟩
    exact ⟨_, C.mapI h ha, G.commute h ha⟩

theorem limitQ (G : C.Limit T) (s : Int) (x : T) : C.Q s (G.π s x) :=
  fun _ => ⟨_, G.member _ _, G.commute (by omega) x⟩

theorem limitGraded (G : C.Limit T) (re : C.REZero) (col : C.ColimZero) (s : Int) :
    Nonempty (C.Comparison (G.F C) s) := by
  refine ⟨⟨fun x z => G.π s x = 0 ∧ C.E s z ∧ C.k s z = G.π (s+1) x, ?_, ?_, ?_, ?_⟩⟩
  · rintro x y a b ⟨hx, ha, ea⟩ ⟨hy, hb, eb⟩
    refine ⟨?_, (C.groupE s).2 ha hb, ?_⟩
    · rw [(G.linear _).2, hx, hy, Group.sub0]
    · rw [(C.lk _).2, ea, eb, (G.linear _).2]
  · intro x
    constructor
    · intro h
      obtain ⟨z, hz, e⟩ := (C.kerI (s := s) (G.member (s+1) x)).mp
        ((G.commute (by omega) x).trans h)
      exact ⟨z, h, hz, e⟩
    · rintro ⟨_, h, _⟩
      exact h
  · intro z
    constructor
    · rintro ⟨hz, hq⟩
      obtain ⟨a, ha, e⟩ := C.threadOfQ re hq
      obtain ⟨x, ex⟩ := G.lift _ a ha
      have ek : G.π (s+1) x = C.k s z := by simpa using (ex 0).trans e
      refine ⟨x, ?_, hz, ek.symm⟩
      rw [← G.commute (show s ≤ s+1 by omega), ek]
      exact (C.kerI (s := s) (C.mapK hz)).mpr ⟨z, hz, rfl⟩
    · rintro ⟨x, _, hz, e⟩
      exact ⟨hz, e.symm ▸ C.limitQ G (s+1) x⟩
  · rintro x z ⟨_, hz, e⟩
    change G.π (s+1) x = 0 ↔ _
    rw [← e, C.kerK hz]
    constructor
    · rintro ⟨a, ha, ea⟩
      exact ⟨a, ha, col _ _ ha, ea⟩
    · rintro ⟨a, ha, _, ea⟩
      exact ⟨a, ha, ea⟩

theorem limitComplete (G : C.Limit T) : Complete (G.F C) := by
  intro x hx
  let a := fun n : Nat => G.π n (x n)
  have th : C.Thread 0 a := by
    constructor
    · intro n
      simp only [Int.zero_add]
      exact G.member n (x n)
    · intro n
      have hd : G.π n (x n - x (n+1)) = 0 := hx n
      rw [(G.linear _).2, Group.diff] at hd
      simp only [a, Int.zero_add]
      exact (G.commute (by omega) _).trans hd.symm
  obtain ⟨b, hb⟩ := G.lift 0 a th
  refine ⟨b, fun n => ?_⟩
  change G.π n (x n - b) = 0
  rw [(G.linear _).2, Group.diff]
  simpa only [a, Int.zero_add] using (hb n).symm

/-- Limit direction of Theorem 8.2. RE alone suffices here for strong
convergence. The theorem does not assert the additional vanishing RA=0. -/
theorem wholeLimit (G : C.Limit T) (col : C.ColimZero) (re : C.REZero) :
    C.Strong (G.F C) := by
  refine ⟨?_, ?_, ?_, G.unique, C.limitComplete G, C.limitGraded G re col⟩
  · intro s
    refine ⟨(G.linear _).1, ?_⟩
    intro x y hx hy
    change G.π s (x-y) = 0
    rw [(G.linear _).2, Group.diff]
    exact Eq.trans hx (Eq.symm hy)
  · intro s t x h e
    change G.π t x = 0 at e
    change G.π s x = 0
    rw [← G.commute h, e, (C.li _ _).1]
  · intro x
    obtain ⟨s, hs, e⟩ := col 0 _ (G.member 0 x)
    exact ⟨s, (G.commute hs x).symm.trans e⟩


end Couple

namespace Tower

variable (P : Nat → X → Prop) (f : Nat → X → X)

/-- Image from k steps later, on the given subgroups P. -/
def Reach : Nat → Nat → X → Prop
  | 0, n, x => P n x
  | k+1, n, x => ∃ y, Reach k (n+1) y ∧ f n y = x

def ML : Prop := ∀ n, ∃ N, ∀ x, Reach P f N n x → ∀ r, Reach P f r n x

def Morphism : Prop := ∀ (n : Nat) x, P (n+1) x → P n (f n x)

omit [Group X] in
theorem drop (h : Morphism P f) (n k r : Nat) (e : k ≤ r) (x : X)
    (hx : Reach P f r n x) : Reach P f k n x := by
  induction r generalizing n x k with
  | zero =>
    have : k = 0 := by omega
    exact this.symm ▸ hx
  | succ r ih =>
    obtain ⟨y, hy, rfl⟩ := hx
    cases k with
    | zero => exact h n y (ih (n+1) 0 (by omega) y hy)
    | succ k => exact ⟨y, ih (n+1) k (by omega) y hy, rfl⟩

theorem point (h0 : ∀ n, P n 0) (k n : Nat) : ∃ x, Reach P f k n x := by
  induction k generalizing n with
  | zero => exact ⟨0, h0 n⟩
  | succ k ih =>
    obtain ⟨x, hx⟩ := ih (n+1)
    exact ⟨_, x, hx, rfl⟩

theorem thread (h0 : ∀ n, P n 0) (h : ML P f) :
    ∃ b : Nat → X, (∀ n, P n (b n)) ∧ ∀ n, f n (b (n+1)) = b n := by
  let Good (n : Nat) := {x // ∀ r, Reach P f r n x}
  have start : Nonempty (Good 0) := by
    obtain ⟨N, stable⟩ := h 0
    obtain ⟨x, hx⟩ := point P f h0 N 0
    exact ⟨⟨x, stable _ hx⟩⟩
  have step (n : Nat) (x : Good n) : ∃ y : Good (n+1), f n y.val = x.val := by
    obtain ⟨N, stable⟩ := h (n+1)
    obtain ⟨y, hy, e⟩ := x.property (N+1)
    exact ⟨⟨y, stable _ hy⟩, e⟩
  let b : ∀ n, Good n := Nat.rec (motive := Good) (Classical.choice start)
    (fun n x => Classical.choose (step n x))
  exact ⟨fun n => (b n).val, fun n => (b n).property 0,
    fun n => Classical.choose_spec (step n (b n))⟩

theorem difference (cl : ∀ n, Closed (P n)) (g h : Nat → X → X)
    (compat : ∀ n x y, f n x - g n y = h n (x-y))
    (k n : Nat) {x y : X} (hx : Reach P f k n x) (hy : Reach P g k n y) :
    Reach P h k n (x-y) := by
  induction k generalizing n x y with
  | zero => exact (cl n).2 hx hy
  | succ k ih =>
    obtain ⟨a, ha, rfl⟩ := hx
    obtain ⟨b, hb, rfl⟩ := hy
    exact ⟨_, ih (n+1) ha hb, (compat _ _ _).symm⟩

/-- Countable Mittag–Leffler implies surjectivity of product difference.
At each level the affine images are cosets of the linear ones. -/
theorem mlDifference (cl : ∀ n, Closed (P n)) (lin : ∀ n, Linear (f n))
    (mor : Morphism P f) (ml : ML P f) (y : Nat → X) (hy : ∀ n, P n (y n)) :
    ∃ b : Nat → X, (∀ n, P n (b n)) ∧ ∀ n, b n - f n (b (n+1)) = y n := by
  let g := fun n x => y n - (0 - f n x)
  have aff (n : Nat) (a b : X) : g n a - g n b = f n (a-b) := by
    dsimp [g]
    rw [Group.exch, (Group.diff _ _).mpr rfl, Group.exch, (Group.diff _ _).mpr rfl,
        Group.swap, (lin n).2]
  have sub (n : Nat) (a b : X) : g n a - f n b = g n (a-b) := by
    have e := aff n a (a-b)
    rw [Group.swap] at e
    rw [← e, Group.swap]
  have gm : Morphism P g :=
    fun n x h => (cl n).2 (hy n) ((cl n).2 (cl n).1 (mor n x h))
  have gml : ML P g := by
    intro n
    obtain ⟨N, stable⟩ := ml n
    refine ⟨N, fun x hx r => ?_⟩
    by_cases hr : r ≤ N
    · exact drop P g gm n r N hr x hx
    obtain ⟨a, ha⟩ := point P g (fun i => (cl i).1) r n
    have d := difference P g cl g f aff N n (drop P g gm n N r (by omega) a ha) hx
    have b := difference P g cl f g sub r n ha (stable _ d r)
    rwa [Group.swap] at b
  obtain ⟨b, hb, step⟩ := thread P g (fun n => (cl n).1) gml
  refine ⟨b, hb, fun n => ?_⟩
  rw [← step n, sub, (Group.diff _ _).mpr rfl]
  dsimp [g]
  rw [(lin n).1, Group.sub0, Group.sub0]

end Tower


theorem constantTail (P : Nat → X → Prop) (cl : ∀ n, Closed (P n))
    (desc : ∀ n x, P (n+1) x → P n x) (N : Nat)
    (tail : ∀ n, N ≤ n → ∀ x, P n x → P (n+1) x) : Couple.RZero P := by
  have eq (k n : Nat) (x : X) : Tower.Reach P (fun _ z => z) k n x ↔ P (n+k) x := by
    induction k generalizing n x with
    | zero => rfl
    | succ k ih =>
      rw [Tower.Reach, show n+k.succ = (n+1)+k by omega]
      constructor
      · rintro ⟨z, hz, rfl⟩
        exact (ih _ _).mp hz
      · intro h
        exact ⟨x, (ih _ _).mpr h, rfl⟩
  apply Tower.mlDifference P (fun _ z => z) cl (fun _ => ⟨rfl, fun _ _ => rfl⟩) desc
  intro n
  refine ⟨N, fun x hx r => ?_⟩
  by_cases hr : r ≤ N
  · exact Tower.drop P (fun _ z => z) desc n r N hr x hx
  apply (eq r n x).mpr
  have h (k : Nat) : P (n+N+k) x := by
    induction k with
    | zero => exact (eq N n x).mp hx
    | succ k ih => exact tail (n+N+k) (by omega) _ ih
  simpa only [show n+N+(r-N) = n+r by omega] using h (r-N)

namespace Couple
variable (C : Couple X Y)

theorem doubleDown {s t r x} (e : t ≤ s) (h : C.Double s r x) :
    C.Double t r (C.i t s x) := by
  refine ⟨C.imDown e h.1, ?_⟩
  obtain ⟨u, hu, eu⟩ := h.2
  have hx := C.imMem h.1
  refine ⟨min t u, by omega, ?_⟩
  rw [C.comp (by omega) e hx, ← C.comp (Int.min_le_right t u) hu hx, eu, (C.li _ _).1]

theorem doubleClosed (s : Int) (r : Nat) : Closed (C.Double s r) := by
  constructor
  · exact ⟨⟨0, (C.groupA _).1, (C.li _ _).1⟩, s, by omega, (C.li _ _).1⟩
  · rintro x y ⟨hx, u, hu, eu⟩ ⟨hy, v, hv, ev⟩
    refine ⟨C.imSub hx hy, min u v, by omega, ?_⟩
    rw [(C.li _ _).2, ← C.comp (Int.min_le_left u v) hu (C.imMem hx),
        ← C.comp (Int.min_le_right u v) hv (C.imMem hy), eu, ev, (C.li _ _).1,
        (C.li _ _).1, Group.sub0]

/-- d_{u-t} from t to u is zero.  The lift x represents a differential
whose value j x belongs to the page boundaries j ker(i : A^u → A^(t+1)). -/
def DZero (t u : Int) : Prop :=
  ∀ z x, C.E t z → C.A u x → C.k t z = C.i (t+1) u x →
    ∃ b, C.A u b ∧ C.i (t+1) u b = 0 ∧ C.j u b = C.j u x

def Crossing : Prop := ∃ l h : Int, l < h ∧ ∀ t u, t ≤ l → h ≤ u → C.DZero t u

/-- Each application of the crossing hypothesis moves the kernel one
column while increasing the image depth of the complementary summand. -/
theorem crossingLift {s u : Int} (hs : s ≤ u)
    (cross : ∀ t, t < s → C.DZero t u) (n : Nat) (x : X)
    (hx : C.A u x) (kill : C.i (s-n) u x = 0) :
    ∃ a, C.A (u+1) a ∧ C.i s (u+1) a = C.i s u x := by
  induction n generalizing x with
  | zero =>
    simp only [Int.natCast_zero, Int.sub_zero] at kill
    exact ⟨0, (C.groupA _).1, ((C.li _ _).1).trans kill.symm⟩
  | succ n ih =>
    let t : Int := s - (n+1 : Nat)
    have ht : t+1 ≤ u := by dsimp [t]; omega
    obtain ⟨z, hz, ez⟩ := (C.kerI (s := t) (C.mapI ht hx)).mp
      ((C.comp (by omega) ht hx).trans kill)
    obtain ⟨b, hb, eb, jb⟩ := cross t (by dsimp [t]; omega) z x hz hx ez
    rw [show t+1 = s-n by dsimp [t]; omega] at eb
    obtain ⟨a, ha, ea⟩ := ih b hb eb
    obtain ⟨d, hd, ed⟩ := (C.kerJ ((C.groupA u).2 hx hb)).mp (by
      rw [(C.lj _).2, jb, (Group.diff _ _).mpr rfl])
    refine ⟨d - (0-a), (C.groupA _).2 hd ((C.groupA _).2 (C.groupA _).1 ha), ?_⟩
    rw [(C.li _ _).2, (C.li _ _).2, (C.li _ _).1, ea,
        ← C.comp hs (show u ≤ u+1 by omega) hd, ed, (C.li _ _).2,
        Group.exch, (Group.diff _ _).mpr rfl, Group.sub0, Group.sub0]

theorem crossingW (h : C.Crossing) : C.WZero := by
  obtain ⟨l, u, _, d⟩ := h
  intro s y hy
  let t := min l s
  have ht : t ≤ s := Int.min_le_right _ _
  have van : RZero (C.Double t) := by
    refine constantTail _ (C.doubleClosed t)
      (fun n _ h => ⟨C.imDrop (Nat.le_succ n) h.1, h.2⟩) (u-t).toNat ?_
    rintro n hn _ ⟨⟨x, hx, rfl⟩, k, hk, ek⟩
    rw [C.comp hk (by omega) hx] at ek
    have e : C.i (t - ((t-k).toNat : Int)) (t+n) x = 0 := by
      rwa [show t - ((t-k).toNat : Int) = k by omega]
    obtain ⟨a, ha, ea⟩ := C.crossingLift (show t ≤ t+n by omega)
      (fun b hb => d b (t+n) (by dsimp [t] at *; omega) (by omega)) _ x hx e
    refine ⟨?_, k, hk, (C.comp hk (by omega) hx).trans ek⟩
    unfold Im
    rw [show t + ((n+1 : Nat) : Int) = t+n+1 by omega]
    exact ⟨a, ha, ea⟩
  exact ⟨t, ht, van (fun n => C.i t s (y n)) (fun n => C.doubleDown ht (hy n))⟩


inductive Target (T : Type w) [Group T]
  | colimit (G : C.Colimit T)
  | limit (G : C.Limit T)

def Conditional : C.Target T → Prop
  | .colimit _ => C.LimZero ∧ C.RLimZero
  | .limit _ => C.ColimZero

def Filtration : C.Target T → Int → T → Prop
  | .colimit G => G.F C
  | .limit G => G.F C

/-- Theorem 8.2, both target directions. -/
theorem boardman_strong_convergence (target : C.Target T) (cond : C.Conditional target)
    (re : C.REZero) (w : C.WZero) : C.Strong (C.Filtration target) := by
  cases target with
  | colimit G => exact C.wholeColimit G cond.1 cond.2 re w
  | limit G => exact C.wholeLimit G cond re

theorem crossingStrong (target : C.Target T) (cond : C.Conditional target)
    (re : C.REZero) (cross : C.Crossing) : C.Strong (C.Filtration target) :=
  C.boardman_strong_convergence target cond re (C.crossingW cross)

def Entering : Prop := ∃ L : Int, ∀ s, s < L → ∀ z, C.E s z → z = 0

def Exiting : Prop := ∃ H : Int, ∀ s, H ≤ s → ∀ z, C.E s z → z = 0

theorem enteringCrossing (h : C.Entering) : C.Crossing := by
  obtain ⟨L, e⟩ := h
  refine ⟨L-1, L, by omega, ?_⟩
  intro t u ht _ z x hz hx eq
  refine ⟨x, hx, ?_, rfl⟩
  rw [← eq, e t (by omega) z hz, (C.lk _).1]

/-- Theorem 7.1. -/
theorem enteringStrong (target : C.Target T) (cond : C.Conditional target)
    (h : C.Entering) (re : C.REZero) : C.Strong (C.Filtration target) :=
  C.crossingStrong target cond re (C.enteringCrossing h)

theorem exitingCrossing (h : C.Exiting) : C.Crossing := by
  obtain ⟨H, e⟩ := h
  refine ⟨H-1, H, by omega, ?_⟩
  intro t u _ hu z x _ hx _
  refine ⟨0, (C.groupA _).1, (C.li _ _).1, ?_⟩
  rw [(C.lj _).1, e u hu _ (C.mapJ hx)]

theorem cyclesClosed (s : Int) (n : Nat) : Closed (C.Cycles s n) := by
  constructor
  · exact ⟨(C.groupE _).1, 0, (C.groupA _).1, ((C.li _ _).1).trans (C.lk _).1.symm⟩
  · intro x y hx hy
    refine ⟨(C.groupE _).2 hx.1 hy.1, ?_⟩
    rw [(C.lk _).2]
    exact C.imSub hx.2 hy.2

theorem exitingRE (h : C.Exiting) : C.REZero := by
  obtain ⟨H, e⟩ := h
  intro s
  refine constantTail _ (C.cyclesClosed s)
    (fun n _ h => ⟨h.1, C.imDrop (Nat.le_succ n) h.2⟩) (H-(s+1)).toNat ?_
  rintro n hn z ⟨hz, x, hx, eq⟩
  obtain ⟨y, hy, ey⟩ := (C.kerJ hx).mp (e _ (by omega) _ (C.mapJ hx))
  refine ⟨hz, ?_⟩
  unfold Im
  rw [show s + 1 + ((n+1 : Nat) : Int) = s+1+n+1 by omega]
  exact ⟨y, hy, by rw [← C.comp (show s+1 ≤ s+1+n by omega) (by omega) hy, ey, eq]⟩

theorem exitingRA (h : C.Exiting) : C.RLimZero := by
  obtain ⟨H, e⟩ := h
  intro s
  let P := fun n : Nat => C.A (s+n)
  let f := fun n : Nat => C.i (s+n) (s+(n+1 : Nat))
  have mor : Tower.Morphism P f := fun _ _ h => C.mapI (by omega) h
  have grow (k n : Nat) (a : X) (ge : H ≤ s+n+k) (ha : Tower.Reach P f k n a) :
      Tower.Reach P f (k+1) n a := by
    induction k generalizing n a with
    | zero =>
      change C.A (s+n) a at ha
      obtain ⟨y, hy, ey⟩ := (C.kerJ ha).mp (e _ (by omega) _ (C.mapJ ha))
      refine ⟨y, ?_, ?_⟩
      · change C.A (s + ((n+1 : Nat) : Int)) y
        rwa [show s + ((n+1 : Nat) : Int) = s+n+1 by omega]
      · unfold f
        rwa [show s + ((n+1 : Nat) : Int) = s+n+1 by omega]
    | succ k ih =>
      obtain ⟨b, hb, rfl⟩ := ha
      exact ⟨b, ih (n+1) b (by omega) hb, rfl⟩
  refine Tower.mlDifference P f (fun _ => C.groupA _) (fun _ => C.li _ _) mor ?_
  intro n
  let N := (H-s).toNat
  refine ⟨N, fun x hx r => ?_⟩
  by_cases hr : r ≤ N
  · exact Tower.drop P f mor n r N hr x hx
  have high (k : Nat) : Tower.Reach P f (N+k) n x := by
    induction k with
    | zero => exact hx
    | succ k ih => exact grow (N+k) n x (by dsimp [N]; omega) ih
  simpa only [show N+(r-N) = r by omega] using high (r-N)

/-- Theorem 6.1(a). -/
theorem exitingColimit (G : C.Colimit T) (h : C.Exiting) (lim : C.LimZero) :
    C.Strong (G.F C) :=
  C.wholeColimit G lim (C.exitingRA h) (C.exitingRE h) (C.crossingW (C.exitingCrossing h))

/-- Theorem 6.1(b). -/
theorem exitingLimit (G : C.Limit T) (h : C.Exiting) (col : C.ColimZero) :
    C.Strong (G.F C) := C.wholeLimit G col (C.exitingRE h)


/-- Checked logical gate. It cannot consume a certificate about another
couple, support orientation, or target, and stores each premise separately. -/
inductive Certificate (target : C.Target T) : Type
  | viaWhole (cond : C.Conditional target) (re : C.REZero) (w : C.WZero)
  | viaCrossing (cond : C.Conditional target) (re : C.REZero) (cross : C.Crossing)
  | viaEntering (cond : C.Conditional target) (enter : C.Entering) (re : C.REZero)
  | viaExiting (cond : C.Conditional target) (exit : C.Exiting)

theorem certificateSound {target : C.Target T} (proof : C.Certificate target) :
    C.Strong (C.Filtration target) := by
  cases proof with
  | viaWhole cond re w => exact C.boardman_strong_convergence target cond re w
  | viaCrossing cond re cross => exact C.crossingStrong target cond re cross
  | viaEntering cond enter re => exact C.enteringStrong target cond enter re
  | viaExiting cond exit => exact C.crossingStrong target cond (C.exitingRE exit) (C.exitingCrossing exit)

end Couple

namespace Bars

instance : Group (Nat → X) where
  zero := fun _ => 0
  sub x y := fun n => x n - y n
  diff a b := by
    constructor
    · intro h
      exact funext fun n => (Group.diff _ _).mp (congrFun h n)
    · rintro rfl
      exact funext fun n => (Group.diff (a n) (a n)).mpr rfl
  swap a b := funext fun n => Group.swap (a n) (b n)
  sub0 a := funext fun n => Group.sub0 (a n)
  exch a b c d := funext fun n => Group.exch (a n) (b n) (c n) (d n)

def Sum (P : Nat → Prop) (x : Nat → X) : Prop :=
  (∃ N, ∀ n, N ≤ n → x n = 0) ∧ ∀ n, x n ≠ 0 → P n

noncomputable def keep (P : Nat → Prop) (x : Nat → X) (n : Nat) : X :=
  @ite X (P n) (Classical.propDecidable _) (x n) 0

theorem atPoint (P : Nat → Prop) (x : Nat → X) (n : Nat) (h : x n ≠ 0) :
    keep P x n ≠ 0 ↔ P n := by
  classical
  by_cases e : P n <;> simp [keep, e, h]

theorem kept {P : Nat → Prop} {x : Nat → X} (h : Sum P x) : keep P x = x := by
  classical
  funext n
  by_cases e : x n = 0
  · simp [keep, e]
  · simp [keep, h.2 n e]

theorem groupSum (P : Nat → Prop) : Closed (Sum (X := X) P) := by
  constructor
  · exact ⟨⟨0, fun _ _ => rfl⟩, fun _ h => False.elim (h rfl)⟩
  · rintro x y ⟨⟨a, ha⟩, hx⟩ ⟨⟨b, hb⟩, hy⟩
    constructor
    · refine ⟨max a b, fun n hn => (Group.diff (x n) (y n)).mpr ?_⟩
      exact (ha n (by omega)).trans (hb n (by omega)).symm
    · intro n ne
      by_cases e : x n = 0
      · exact hy n (fun eq => ne ((Group.diff (x n) (y n)).mpr (e.trans eq.symm)))
      exact hx n e

theorem mapKeep {P : Nat → Prop} {x : Nat → X} (h : Sum P x) (Q : Nat → Prop) :
    Sum Q (keep Q x) := by
  classical
  obtain ⟨⟨N, hN⟩, _⟩ := h
  refine ⟨⟨N, fun n hn => ?_⟩, fun n hn => ?_⟩
  · simp [keep, hN n hn]
  · by_cases e : Q n
    · exact e
    · exact False.elim (hn (by simp [keep, e]))

theorem linearKeep (P : Nat → Prop) : Linear (keep (X := X) P) := by
  classical
  constructor
  · funext n
    change keep P (fun _ => (0:X)) n = 0
    simp [keep]
  · intro a b
    funext n
    change keep P (fun m => a m - b m) n = keep P a n - keep P b n
    by_cases h : P n <;> simp [keep, h, Group.sub0]

theorem maskExact {P : Nat → Prop} (Q R : Nat → Prop) (h : ∀ n, P n → (¬ Q n ↔ R n))
    {x : Nat → X} (hx : Sum P x) :
    keep Q x = 0 ↔ ∃ z, Sum R z ∧ keep P z = x := by
  classical
  constructor
  · intro e
    refine ⟨x, ⟨hx.1, fun n ne => ?_⟩, kept hx⟩
    exact (h n (hx.2 n ne)).mp (fun q => (atPoint Q x n ne).mpr q (congrFun e n))
  · rintro ⟨z, hz, rfl⟩
    funext n
    change keep Q (keep P z) n = (0:X)
    by_cases ne : z n = 0
    · simp [keep, ne]
    by_cases hp : P n
    · simp [keep, (h n hp).mpr (hz.2 n ne)]
    · simp [keep, hp]

structure Family where
  alive : Int → Nat → Prop
  convex : ∀ {s t u n}, s ≤ t → t ≤ u → alive s n → alive u n → alive t n

variable (B : Family)

def Edge (s : Int) (n : Nat) : Prop := ¬ (B.alive s n ↔ B.alive (s+1) n)

/-- At each edge exactly one of three adjacent terms is absent, or all are.
Summands at both levels use the identity. Birth and death use k and j. -/
noncomputable def couple (X : Type u) [Group X] : Couple (Nat → X) (Nat → X) where
  A := fun s => Sum (B.alive s)
  E := fun s => Sum (Edge B s)
  i := fun s _ => keep (B.alive s)
  j := fun s => keep (Edge B s)
  k := fun s => keep (B.alive (s+1))
  groupA := fun _ => groupSum _
  groupE := fun _ => groupSum _
  li := fun _ _ => linearKeep _
  lj := fun _ => linearKeep _
  lk := fun _ => linearKeep _
  mapI := fun _ h => mapKeep h _
  mapJ := fun h => mapKeep h _
  mapK := fun h => mapKeep h _
  idI := fun h => kept h
  comp := by
    classical
    intro s t u x st tu hx
    funext n
    by_cases e : x n = 0
    · simp [keep, e]
    by_cases h : B.alive s n
    · simp [keep, B.convex st tu h (hx.2 n e)]
    · simp [keep, h]
  kerJ := fun h => maskExact _ _ (by intro n hn; simp [Edge, hn]) h
  kerK := fun h => maskExact _ _ (by intro n hn; unfold Edge at hn; grind) h
  kerI := fun h => maskExact _ _ (by intro n hn; simp [Edge, hn]) h


theorem image_iff (s : Int) (r : Nat) (x : Nat → X) :
    (couple B X).Im s r x ↔ Sum (B.alive s) x ∧ Sum (B.alive (s+r)) x := by
  classical
  constructor
  · intro h
    refine ⟨(couple B X).imMem h, ?_⟩
    obtain ⟨y, hy, rfl⟩ := h
    change Sum (B.alive (s+r)) (keep (B.alive s) y)
    refine ⟨(mapKeep (P := B.alive (s+r)) hy _).1, fun n ne => hy.2 n ?_⟩
    intro e
    exact ne (by simp [keep,e])
  · rintro ⟨a,b⟩
    exact ⟨x,b,kept a⟩

theorem kernel_iff (s : Int) (x : Nat → X) (hx : Sum (B.alive s) x) :
    (couple B X).K s x ↔ ∀ n, x n ≠ 0 → ∃ t, t ≤ s ∧ ¬ B.alive t n := by
  classical
  constructor
  · rintro ⟨t, h, e⟩ n ne
    exact ⟨t, h, fun h' => (atPoint _ x n ne).mpr h' (congrFun e n)⟩
  intro dies
  have common (M : Nat) :
      ∃ t, t ≤ s ∧ ∀ n, n < M → x n ≠ 0 → ¬ B.alive t n := by
    induction M with
    | zero => exact ⟨s, by omega, by intro n h; omega⟩
    | succ k ih =>
      obtain ⟨t, ht, h⟩ := ih
      by_cases e : x k = 0
      · exact ⟨t, ht, fun n hn ne => h n (by have : n ≠ k := fun eq => ne (eq ▸ e); omega) ne⟩
      obtain ⟨u, hu, g⟩ := dies k e
      refine ⟨min t u, by omega, fun n hn ne a => ?_⟩
      by_cases q : n = k
      · subst n
        exact g (B.convex (by omega) hu a (hx.2 k ne))
      · exact h n (by omega) ne (B.convex (by omega) ht a (hx.2 n ne))
  obtain ⟨M, hM⟩ := hx.1
  obtain ⟨t, ht, h⟩ := common M
  refine ⟨t,ht,?_⟩
  funext n
  change keep (B.alive t) x n = 0
  by_cases ne : x n = 0
  · simp [keep,ne]
  · have hn : n < M := Nat.lt_of_not_ge (fun ge => ne (hM n ge))
    simp [keep,h n hn ne]

/-- Endpoints may vary with the summand. Missing endpoints give rays and lines. -/
def intervals (L R : Nat → Option Int) : Family where
  alive s n := (∀ l, L n = some l → l ≤ s) ∧ (∀ r, R n = some r → s ≤ r)
  convex := by
    intro s t u n st tu a b
    exact ⟨fun l hl => Int.le_trans (a.1 l hl) st, fun r hr => Int.le_trans tu (b.2 r hr)⟩

theorem double_iff (L R : Nat → Option Int) (s : Int) (r : Nat) (x : Nat → X) :
    (couple (intervals L R) X).Double s r x ↔
      Sum (fun n => (∃ l, L n = some l ∧ l ≤ s) ∧ (∀ u, R n = some u → s+r ≤ u)) x := by
  unfold Couple.Double
  rw [image_iff]
  constructor
  · rintro ⟨⟨a,b⟩, k⟩
    refine ⟨a.1, fun n ne => ⟨?_, (b.2 n ne).2⟩⟩
    obtain ⟨t, ht, h⟩ := (kernel_iff _ _ _ a).mp k n ne
    cases e : L n with
    | some l => exact ⟨l,rfl,(a.2 n ne).1 l e⟩
    | none =>
      exact False.elim (h ⟨fun l hl => by simp [e] at hl,
                            fun u hu => Int.le_trans ht ((a.2 n ne).2 u hu)⟩)
  · intro h
    have mem (t : Int) (st : s ≤ t) (tu : t ≤ s+r) :
        Sum ((intervals L R).alive t) x := by
      refine ⟨h.1, fun n ne => ?_⟩
      obtain ⟨⟨l, el, hl⟩, g⟩ := h.2 n ne
      exact ⟨fun m em => by rw [el] at em; cases em; omega,
             fun u hu => Int.le_trans tu (g u hu)⟩
    have a := mem s (by omega) (by omega)
    refine ⟨⟨a, mem (s+r) (by omega) (by omega)⟩, (kernel_iff _ _ _ a).mpr ?_⟩
    intro n ne
    obtain ⟨l, el, hl⟩ := (h.2 n ne).1
    exact ⟨l-1, by omega, fun ha => by have := ha.1 l el; omega⟩


/-- The diagonal sequence of a family of arbitrarily long crossing bars
survives every outer transition. Each coordinate has finite lifetime. -/
theorem symmetric_nonzero (a : X) (ne : a ≠ 0) :
    ¬ (couple (intervals (fun n => some (-(n:Int))) (fun n => some n)) X).WZero := by
  classical
  let L : Nat → Option Int := fun n => some (-(n:Int))
  let R : Nat → Option Int := fun n => some n
  let y (r n : Nat) := if n = r then a else 0
  intro w
  have hy : ∀ r, (couple (intervals L R) X).Double 0 r (y r) := by
    intro r
    rw [double_iff]
    refine ⟨⟨r+1, fun n hn => by simp [y, show n ≠ r by omega]⟩, ?_⟩
    intro n e
    have eq : n = r := by
      by_cases h : n = r
      · exact h
      · exact False.elim (e (by simp [y, h]))
    subst n
    exact ⟨⟨-(r:Int),rfl,by omega⟩, fun u hu => by dsimp [R] at hu; cases hu; omega⟩
  obtain ⟨t, ht, b, hb, eq⟩ := w 0 y hy
  have hb' n := (double_iff L R t n (b n)).mp (hb n)
  obtain ⟨N, hN⟩ := (hb' 0).1
  let k := N + (-t).toNat
  have alive : (intervals L R).alive t k :=
    ⟨fun l hl => by dsimp [L] at hl; cases hl; dsimp [k]; omega,
     fun r hr => by dsimp [R] at hr; cases hr; omega⟩
  have point (r : Nat) : b r k - b (r+1) k = y r k := by
    have e := congrFun (eq r) k
    change b r k - b (r+1) k = keep ((intervals L R).alive t) (y r) k at e
    simpa [keep, alive] using e
  have same (r : Nat) (h : k ≠ r) : b r k = b (r+1) k :=
    (Group.diff _ _).mp (by rw [point]; simp [y, h])
  have before (r : Nat) (h : r ≤ k) : b r k = 0 := by
    induction r with
    | zero => exact hN _ (by dsimp [k]; omega)
    | succ i ih => rw [← same i (by omega)]; exact ih (by omega)
  have after (j : Nat) : b (k+1+j) k = b (k+1) k := by
    induction j with
    | zero => rfl
    | succ j ih => exact (same (k+1+j) (by omega)).symm.trans ih
  have vanish : b (k+1) k = 0 := by
    rw [← after (-t).toNat]
    by_cases h : b (k+1+(-t).toNat) k = 0
    · exact h
    · have := ((hb' _).2 k h).2 (k:Int) rfl
      omega
  have p := point k
  rw [before k (by omega), vanish, Group.sub0] at p
  exact ne (by simpa [y] using p.symm)

end Bars

/-- A recurrence has a globally valid update on its rolling window. The
update may depend on the index but must preserve zero. -/
def Recurs {V : Type u} [Zero V] (d : Nat) (f : Nat → V) : Prop :=
  ∃ step : Nat → (Fin d → V) → V, (∀ n, step n (fun _ => 0) = 0) ∧
    ∀ n, f (n+d) = step n (fun i => f (n+i.val))

theorem recurrence_zero {V : Type u} [Zero V] {d : Nat} {f : Nat → V}
    (h : Recurs d f) (base : ∀ i, i < d → f i = 0) (n : Nat) : f n = 0 := by
  obtain ⟨step, zero, eq⟩ := h
  induction n using Nat.strongRecOn with
  | ind n ih =>
    by_cases hn : n < d
    · exact base n hn
    · have w : (fun i : Fin d => f (n-d+i.val)) = fun _ => 0 :=
        funext fun i => ih _ (by have := i.isLt; omega)
      exact (congrArg f (show n = n-d+d by omega)).trans
        ((eq (n-d)).trans ((congrArg (step (n-d)) w).trans (zero _)))

theorem recurrence_rectangle {V : Type u} [Zero V] {d e : Nat} {D : Nat → Nat → V}
    (rows : ∀ u, Recurs e (D u)) (cols : ∀ v, Recurs d (fun u => D u v))
    (base : ∀ u v, u < d → v < e → D u v = 0) (u v : Nat) : D u v = 0 :=
  recurrence_zero (cols v) (fun i hi =>
    recurrence_zero (rows i) (fun j hj => base i j hi hj) v) u

namespace Couple
variable (C : Couple X Y)

/-- The bridge to actual differentials is a separate, global obligation. -/
theorem recurrence_crossing_exclusion {V : Type u} [Zero V] {d e : Nat} {D : Nat → Nat → V}
    {l h : Int} (gap : l < h)
    (bridge : ∀ u v : Nat, D u v = 0 → C.DZero (l-u) (h+v))
    (rows : ∀ u, Recurs e (D u)) (cols : ∀ v, Recurs d (fun u => D u v))
    (base : ∀ u v, u < d → v < e → D u v = 0) : C.WZero := by
  apply C.crossingW
  refine ⟨l,h,gap, fun t s ht hs => ?_⟩
  have z := bridge (l-t).toNat (s-h).toNat (recurrence_rectangle rows cols base _ _)
  rwa [show l-((l-t).toNat : Int) = t by omega, show h+((s-h).toNat : Int) = s by omega] at z

theorem gain_exclusion (gain cap low : Nat → Int)
    (upper : ∀ n, gain n ≤ cap n)
    (lower : ¬ C.WZero → ∃ N, ∀ n, N ≤ n → low n ≤ gain n)
    (separate : ∃ N, ∀ n, N ≤ n → cap n < low n) : C.WZero := by
  apply Classical.byContradiction
  intro w
  obtain ⟨N, hn⟩ := lower w
  obtain ⟨M, hm⟩ := separate
  have := hn (N+M) (by omega)
  have := hm (N+M) (by omega)
  have := upper (N+M)
  omega

/-- A chain of nonzero page differentials running from successively
earlier to successively later columns. The length counts differentials,
not entries in a choice of basis or the width of a sampled window. -/
def Nested : Nat → Int → Int → Prop
  | 0, _, _ => True
  | n+1, l, h => ∃ t u, t ≤ l ∧ h ≤ u ∧ ¬ C.DZero t u ∧ Nested n (t-1) (u+1)

/-- A nonzero whole-plane obstruction forces arbitrarily many strictly
nested crossings beyond every pair of cutoffs. The converse is not used. -/
theorem nested_of_nonzero (w : ¬ C.WZero) (n : Nat) (l h : Int) (gap : l < h) :
    C.Nested n l h := by
  induction n generalizing l h with
  | zero => trivial
  | succ n ih =>
    have step : ∃ t u, t ≤ l ∧ h ≤ u ∧ ¬ C.DZero t u := by
      apply Classical.byContradiction
      intro absent
      apply w
      exact C.crossingW ⟨l, h, gap, fun t u ht hu =>
        Classical.byContradiction (fun d => absent ⟨t, u, ht, hu, d⟩)⟩
    obtain ⟨t,u,ht,hu,d⟩ := step
    exact ⟨t,u,ht,hu,d,ih (t-1) (u+1) (by omega)⟩

/-- A global bound on chain length supplies an actual gain exclusion.
Here the gain at n counts n crossings if that length is attainable. -/
theorem nested_gain_exclusion {l h : Int} (gap : l < h) (bound : Nat)
    (cap : ∀ n, C.Nested n l h → n ≤ bound) : C.WZero := by
  classical
  apply C.gain_exclusion (fun n => if C.Nested n l h then (n:Int) else 0)
    (fun _ => (bound:Int)) (fun n => (n:Int))
  · intro n
    split
    · rename_i hn
      have := cap n hn
      omega
    · omega
  · intro w
    exact ⟨0,fun n _ => by simp [C.nested_of_nonzero w n l h gap]⟩
  · exact ⟨bound+1,fun n _ => by omega⟩

/-- If every possible crossing touches one of two finite strips of
width d and e, each step spends one column on both axes. -/
theorem nested_strip_cap {l h : Int} (d e : Nat)
    (van : ∀ t u, t ≤ l-d → h+e ≤ u → C.DZero t u)
    (n : Nat) (chain : C.Nested n l h) : n ≤ max d e := by
  induction n generalizing l h d e with
  | zero => omega
  | succ n ih =>
    obtain ⟨t,u,ht,hu,active,tail⟩ := chain
    have pos : 0 < max d e := by
      apply Classical.byContradiction
      intro no
      exact active (van t u (by omega) (by omega))
    have cap := ih (l := t-1) (h := u+1) (d-1) (e-1)
      (fun a b ha hb => van a b (by omega) (by omega)) tail
    omega

/-- The recurrence bridge is needed for all indices, even when only
a finite rectangle of initial values is involved. -/
theorem recurrence_nested_bound {V : Type u} [Zero V] {d e : Nat} {D : Nat → Nat → V}
    {l h : Int} (bridge : ∀ u v : Nat, D u v = 0 → C.DZero (l-u) (h+v))
    (rows : ∀ u, Recurs e (D u)) (cols : ∀ v, Recurs d (fun u => D u v))
    (base : ∀ u v, u < d → v < e → D u v = 0)
    (n : Nat) (chain : C.Nested n (l+d) (h-e)) : n ≤ max d e := by
  apply C.nested_strip_cap d e _ n chain
  intro t s ht hs
  have z := bridge (l-t).toNat (s-h).toNat (recurrence_rectangle rows cols base _ _)
  rwa [show l-((l-t).toNat : Int) = t by omega, show h+((s-h).toNat : Int) = s by omega] at z


/-- Composition of recurrence, quantitative obstruction exclusion, and
the whole-plane theorem. A cycle proof remains necessary for this route. -/
theorem recurrence_gain_strong {V : Type u} [Zero V] {d e : Nat} {D : Nat → Nat → V}
    {l h : Int} (gap : l+d < h-e)
    (bridge : ∀ u v : Nat, D u v = 0 → C.DZero (l-u) (h+v))
    (rows : ∀ u, Recurs e (D u)) (cols : ∀ v, Recurs d (fun u => D u v))
    (base : ∀ u v, u < d → v < e → D u v = 0)
    (target : C.Target T) (cond : C.Conditional target) (re : C.REZero) :
    C.Strong (C.Filtration target) :=
  C.boardman_strong_convergence target cond re
    (C.nested_gain_exclusion gap (max d e) (C.recurrence_nested_bound bridge rows cols base))


end Couple
end RE2.Boardman
