import FilteredContraction
import Stabilization

/-!
All-index adapters.  r = 0 denotes the first page.  A differential goes
from (m,s) to (m+1,s+1+r).  The relation d is on representatives, so no
choice of integral sections of quotient groups is implicit.
-/
namespace RE2.Boardman
universe u v w
variable {X : Type u} {Y : Type v} {T : Type w} [Group X] [Group Y] [Group T]

/-- A direct page presentation must give the transitions, including the
quotient by incoming boundaries. It does not specify a convergence target. -/
structure Pages (Y : Type v) [Group Y] where
  Z : Int → Int → Nat → Y → Prop
  B : Int → Int → Nat → Y → Prop
  d : Int → Int → Nat → Y → Y → Prop
  cycles : ∀ m s r, Closed (Z m s r)
  boundaries : ∀ m s r, Closed (B m s r)
  valid : ∀ {m s r x}, B m s r x → Z m s r x
  grow : ∀ {m s r x}, B m s r x → B m s (r+1) x
  domain : ∀ m s r x, Z m s r x ↔ ∃ y, d m s r x y
  range : ∀ {m s r x y}, d m s r x y → Z (m+1) (s+1+r) r y
  sub : ∀ {m s r x y a b}, d m s r x y → d m s r a b → d m s r (x-a) (y-b)
  descend : ∀ {m s r x y}, d m s r x y → B m s r x → B (m+1) (s+1+r) r y
  kernel : ∀ m s r x, Z m s (r+1) x ↔ ∃ y, d m s r x y ∧ B (m+1) (s+1+r) r y
  image : ∀ m s r y, B m s (r+1) y ↔ ∃ x, d (m-1) (s-1-r) r x y

namespace Pages
variable (P : Pages Y)

/-- Single valued as a map on actual subquotients. -/
theorem congruent {m s r x y a b} (h : P.d m s r x y) (g : P.d m s r a b)
    (e : P.B m s r (x-a)) : P.B (m+1) (s+1+r) r (y-b) :=
  P.descend (P.sub h g) e

theorem cyclesDrop {m s r x} (h : P.Z m s (r+1) x) : P.Z m s r x := by
  obtain ⟨y, hy, _⟩ := (P.kernel _ _ _ _).mp h
  exact (P.domain _ _ _ _).mpr ⟨y, hy⟩

/-- The page differential squares to zero in the quotient. -/
theorem squareZero {m s r x y z} (h : P.d m s r x y)
    (g : P.d (m+1) (s+1+r) r y z) : P.B (m+1+1) (s+1+r+1+r) r z := by
  have incoming : P.B (m+1) (s+1+r) (r+1) y := by
    apply (P.image _ _ _ _).mpr
    rw [show m+1-1 = m by omega, show s+1+r-1-r = s by omega]
    exact ⟨x, h⟩
  obtain ⟨w, hw, bw⟩ := (P.kernel _ _ _ _).mp (P.valid incoming)
  have eq := P.congruent g hw (by rw [(Group.diff _ _).mpr rfl]; exact (P.boundaries _ _ _).1)
  have b := P.boundaries (m+1+1) (s+1+r+1+r) r
  have hz := b.2 eq (b.2 b.1 bw)
  rwa [Group.exch, (Group.diff w w).mpr rfl, Group.sub0, Group.sub0] at hz

structure Comparison (m : Int) (F : Int → T → Prop) (s : Int) where
  rel : T → Y → Prop
  sub : ∀ {x y a b}, rel x a → rel y b → rel (x-y) (a-b)
  left : ∀ x, F s x ↔ ∃ z, rel x z
  right : ∀ z, (∀ r, P.Z m s r z) ↔ ∃ x, rel x z
  null : ∀ {x a}, rel x a → (F (s+1) x ↔ ∃ r, P.B m s r a)

theorem Comparison.congruent {m F s} (H : P.Comparison (T := T) m F s)
    {x y a b} (h : H.rel x a) (g : H.rel y b) :
    F (s+1) (x-y) ↔ ∃ r, P.B m s r (a-b) :=
  H.null (H.sub h g)

structure Strong (m : Int) (F : Int → T → Prop) : Prop where
  closed : ∀ s, Closed (F s)
  decreasing : ∀ {s t x}, s ≤ t → F t x → F s x
  exhaustive : Couple.Exhausts F
  separated : Couple.Hausdorff F
  complete : Couple.Complete F
  graded : ∀ s, Nonempty (P.Comparison m F s)

end Pages

namespace Couple
variable (C : Couple X Y)

/-- Exactness is required in the indicated degrees. In particular a lift
along k comes from the previous degree, never from the same degree. -/
structure Grading where
  A : Int → Int → X → Prop
  E : Int → Int → Y → Prop
  subA : ∀ {m s x}, A m s x → C.A s x
  subE : ∀ {m s y}, E m s y → C.E s y
  groupA : ∀ m s, Closed (A m s)
  groupE : ∀ m s, Closed (E m s)
  mapI : ∀ {m s t x}, s ≤ t → A m t x → A m s (C.i s t x)
  mapJ : ∀ {m s x}, A m s x → E m s (C.j s x)
  mapK : ∀ {m s y}, E m s y → A (m+1) (s+1) (C.k s y)
  kerJ : ∀ {m s x}, A m s x → C.j s x = 0 → ∃ z, A m (s+1) z ∧ C.i s (s+1) z = x
  kerK : ∀ {m s y}, E m s y → C.k s y = 0 → ∃ x, A m s x ∧ C.j s x = y
  kerI : ∀ {m s z}, A m (s+1) z → C.i s (s+1) z = 0 → ∃ y, E (m-1) s y ∧ C.k s y = z

/-- Used only to compare the ungraded and page-based definitions. -/
def total : C.Grading where
  A _ := C.A
  E _ := C.E
  subA := fun h => h
  subE := fun h => h
  groupA _ := C.groupA
  groupE _ := C.groupE
  mapI := C.mapI
  mapJ := C.mapJ
  mapK := C.mapK
  kerJ := fun h => (C.kerJ h).mp
  kerK := fun h => (C.kerK h).mp
  kerI := fun h => (C.kerI h).mp

namespace Grading
variable {C} (G : C.Grading)

def Z (m s : Int) (r : Nat) (z : Y) : Prop :=
  G.E m s z ∧ ∃ a, G.A (m+1) (s+1+r) a ∧ C.i (s+1) (s+1+r) a = C.k s z

def B (m s : Int) (r : Nat) (z : Y) : Prop :=
  ∃ a, G.A m s a ∧ C.i (s-r) s a = 0 ∧ C.j s a = z

def d (m s : Int) (r : Nat) (z y : Y) : Prop :=
  G.E m s z ∧ ∃ a, G.A (m+1) (s+1+r) a ∧ C.i (s+1) (s+1+r) a = C.k s z ∧ C.j (s+1+r) a = y

theorem imageCycle {m s a} (ha : G.A m s a) (r : Nat) : G.Z m s r (C.j s a) := by
  have e := (C.kerK (C.mapJ (G.subA ha))).mpr ⟨a, G.subA ha, rfl⟩
  exact ⟨G.mapJ ha, 0, (G.groupA _ _).1, ((C.li _ _).1.trans e.symm)⟩

theorem kernel (m s : Int) (r : Nat) (z : Y) :
    G.Z m s (r+1) z ↔ ∃ y, G.d m s r z y ∧ G.B (m+1) (s+1+r) r y := by
  let t := s+1+r
  unfold Z
  rw [show s + 1 + ((r+1 : Nat) : Int) = t+1 by dsimp [t]; omega]
  constructor
  · rintro ⟨hz, a, ha, e⟩
    have le : s+1 ≤ t := by dsimp [t]; omega
    have hb := G.mapI (show t ≤ t+1 by omega) ha
    have null := (C.kerJ (G.subA hb)).mpr ⟨a, G.subA ha, rfl⟩
    exact ⟨0, ⟨hz, _, hb, (C.comp le (by omega) (G.subA ha)).trans e, null⟩,
      0, (G.groupA _ _).1, (C.li _ _).1, (C.lj _).1⟩
  · rintro ⟨_, ⟨hz, a, ha, e, rfl⟩, b, hb, kill, eq⟩
    rw [show s+1+r-r = s+1 by omega] at kill
    obtain ⟨c, hc, ec⟩ := G.kerJ ((G.groupA _ _).2 ha hb)
      (by rw [(C.lj _).2, eq, (Group.diff _ _).mpr rfl])
    refine ⟨hz, c, hc, ?_⟩
    rw [← C.comp (show s+1 ≤ s+1+r by omega) (by omega) (G.subA hc),
        ec, (C.li _ _).2, e, kill, Group.sub0]

theorem image (m s : Int) (r : Nat) (y : Y) :
    G.B m s (r+1) y ↔ ∃ x, G.d (m-1) (s-1-r) r x y := by
  let t := s-1-r
  unfold B d
  rw [show s-((r+1 : Nat) : Int) = t by dsimp [t]; omega, show m-1+1 = m by omega,
      show s-1-r+1+r = s by omega]
  have le : t+1 ≤ s := by dsimp [t]; omega
  constructor
  · rintro ⟨a, ha, e, rfl⟩
    obtain ⟨z, hz, eq⟩ := G.kerI (G.mapI le ha) (by rw [C.comp (by omega) le (G.subA ha), e])
    exact ⟨z, hz, a, ha, eq.symm, rfl⟩
  · rintro ⟨z, hz, a, ha, e, rfl⟩
    refine ⟨a, ha, ?_, rfl⟩
    rw [← C.comp (show t ≤ t+1 by omega) le (G.subA ha)]
    exact (C.kerI (C.mapI le (G.subA ha))).mpr ⟨z, G.subE hz, e.symm⟩

def pages : Pages Y where
  Z := G.Z
  B := G.B
  d := G.d
  cycles m s r := by
    refine ⟨⟨(G.groupE _ _).1, 0, (G.groupA _ _).1, ((C.li _ _).1).trans (C.lk _).1.symm⟩, ?_⟩
    rintro z w ⟨hz, a, ha, ea⟩ ⟨hw, b, hb, eb⟩
    refine ⟨(G.groupE _ _).2 hz hw, a-b, (G.groupA _ _).2 ha hb, ?_⟩
    rw [(C.li _ _).2, ea, eb, (C.lk _).2]
  boundaries m s r := by
    refine ⟨⟨0, (G.groupA _ _).1, (C.li _ _).1, (C.lj _).1⟩, ?_⟩
    rintro _ _ ⟨a, ha, ea, rfl⟩ ⟨b, hb, eb, rfl⟩
    refine ⟨a-b, (G.groupA _ _).2 ha hb, ?_, (C.lj _).2 _ _⟩
    rw [(C.li _ _).2, ea, eb, Group.sub0]
  valid := by
    rintro _ _ _ _ ⟨a, ha, _, rfl⟩
    exact G.imageCycle ha _
  grow := by
    rintro _ s r _ ⟨a, ha, e, rfl⟩
    refine ⟨a, ha, ?_, rfl⟩
    rw [← C.comp (show s-((r+1 : Nat) : Int) ≤ s-r by omega) (by omega) (G.subA ha),
        e, (C.li _ _).1]
  domain := by
    intro m s r x
    constructor
    · rintro ⟨h, a, ha, e⟩
      exact ⟨_, h, a, ha, e, rfl⟩
    · rintro ⟨_, h, a, ha, e, _⟩
      exact ⟨h, a, ha, e⟩
  range := by
    rintro _ _ _ _ _ ⟨_, a, ha, _, rfl⟩
    exact G.imageCycle ha _
  sub := by
    rintro _ _ _ _ _ _ _ ⟨hx, a, ha, ea, rfl⟩ ⟨hy, b, hb, eb, rfl⟩
    refine ⟨(G.groupE _ _).2 hx hy, a-b, (G.groupA _ _).2 ha hb, ?_, (C.lj _).2 _ _⟩
    rw [(C.li _ _).2, ea, eb, (C.lk _).2]
  descend := by
    rintro _ s r _ _ ⟨hx, a, ha, ea, rfl⟩ ⟨b, hb, _, eb⟩
    refine ⟨a, ha, ?_, rfl⟩
    rw [show s+1+r-r = s+1 by omega, ea]
    exact (C.kerK (G.subE hx)).mpr ⟨b, G.subA hb, eb⟩
  kernel := G.kernel
  image := G.image

end Grading

theorem permanent_pages (m s : Int) (z : Y) :
    C.Permanent s z ↔ ∀ r, C.total.pages.Z m s r z :=
  ⟨fun h r => ⟨h.1, h.2 r⟩, fun h => ⟨(h 0).1, fun r => (h r).2⟩⟩

theorem boundary_pages (m s : Int) (z : Y) :
    C.Boundary s z ↔ ∃ r, C.total.pages.B m s r z := by
  constructor
  · rintro ⟨a, ha, ⟨t, h, e⟩, rfl⟩
    refine ⟨(s-t).toNat, a, ha, ?_, rfl⟩
    rwa [show s-((s-t).toNat : Int) = t by omega]
  · rintro ⟨r, a, ha, e, rfl⟩
    exact ⟨a, ha, ⟨s-r, by omega, e⟩, rfl⟩

theorem strong_pages (m : Int) (F : Int → T → Prop) :
    C.Strong F ↔ C.total.pages.Strong m F := by
  constructor
  · intro h
    refine ⟨h.closed, h.decreasing, h.exhaustive, h.separated, h.complete, fun s => ?_⟩
    obtain ⟨f⟩ := h.graded s
    exact ⟨⟨f.rel, f.sub, f.left, fun z => (C.permanent_pages m s z).symm.trans (f.right z),
      fun e => (f.null e).trans (C.boundary_pages m s _)⟩⟩
  · intro h
    refine ⟨h.closed, h.decreasing, h.exhaustive, h.separated, h.complete, fun s => ?_⟩
    obtain ⟨f⟩ := h.graded s
    exact ⟨⟨f.rel, f.sub, f.left, fun z => (C.permanent_pages m s z).trans (f.right z),
      fun e => (f.null e).trans (C.boundary_pages m s _).symm⟩⟩

end Couple

namespace Pages
variable (P : Pages Y) (degree : Nat → Int)

/-- Countable product with possibly different degree shifts in each factor. -/
def product : Pages (Nat → Y) where
  Z m s r z := ∀ n, P.Z (m+degree n) s r (z n)
  B m s r z := ∀ n, P.B (m+degree n) s r (z n)
  d m s r x y := ∀ n, P.d (m+degree n) s r (x n) (y n)
  cycles _ _ _ := ⟨fun _ => (P.cycles _ _ _).1, fun a b n => (P.cycles _ _ _).2 (a n) (b n)⟩
  boundaries _ _ _ := ⟨fun _ => (P.boundaries _ _ _).1, fun a b n => (P.boundaries _ _ _).2 (a n) (b n)⟩
  valid := fun h n => P.valid (h n)
  grow := fun h n => P.grow (h n)
  domain _ _ _ _ := by
    constructor
    · intro h
      exact Classical.skolem.mp (fun n => (P.domain _ _ _ _).mp (h n))
    · rintro ⟨y, hy⟩ n
      exact (P.domain _ _ _ _).mpr ⟨y n, hy n⟩
  range := by
    intro m s r x y h n
    rw [show m+1+degree n = m+degree n+1 by omega]
    exact P.range (h n)
  sub := fun h f n => P.sub (h n) (f n)
  descend := by
    intro m s r x y h b n
    rw [show m+1+degree n = m+degree n+1 by omega]
    exact P.descend (h n) (b n)
  kernel m s r x := by
    constructor
    · intro h
      have hh := fun n => (P.kernel _ _ _ _).mp (h n)
      obtain ⟨y, hy⟩ := Classical.skolem.mp hh
      refine ⟨y, fun n => (hy n).1, fun n => ?_⟩
      rw [show m+1+degree n = m+degree n+1 by omega]
      exact (hy n).2
    · rintro ⟨y, hy, b⟩ n
      refine (P.kernel _ _ _ _).mpr ⟨_, hy n, ?_⟩
      rw [show m+degree n+1 = m+1+degree n by omega]
      exact b n
  image m s r y := by
    constructor
    · intro h
      obtain ⟨x, hx⟩ := Classical.skolem.mp (fun n => (P.image _ _ _ _).mp (h n))
      refine ⟨x, fun n => ?_⟩
      rw [show m-1+degree n = m+degree n-1 by omega]
      exact hx n
    · rintro ⟨x, h⟩ n
      apply (P.image _ _ _ _).mpr
      rw [show m+degree n-1 = m-1+degree n by omega]
      exact ⟨x n, h n⟩

/-- Exhaustion and the common stage for the boundary relation are genuine
extra premises. Coordinatewise stabilization alone supplies neither. -/
theorem assemble (m : Int) (F : Nat → Int → T → Prop)
    (strong : ∀ n, P.Strong (m+degree n) (F n))
    (ex : Couple.Exhausts (fun s (x : Nat → T) => ∀ n, F n s (x n)))
    (joint : ∀ s (a : Nat → Y), (∀ n, ∃ r, P.B (m+degree n) s r (a n)) →
      ∃ r, ∀ n, P.B (m+degree n) s r (a n)) :
    (P.product degree).Strong m (fun s (x : Nat → T) => ∀ n, F n s (x n)) := by
  refine ⟨fun s => ⟨fun n => ((strong n).closed s).1,
    fun a b n => ((strong n).closed s).2 (a n) (b n)⟩,
    fun e h n => (strong n).decreasing e (h n), ex, ?_, ?_, ?_⟩
  · intro x hx
    exact funext fun n => (strong n).separated (x n) (fun s => hx s n)
  · intro x hx
    obtain ⟨y, h⟩ := Classical.skolem.mp (fun n =>
      (strong n).complete (fun k => x k n) (fun k => hx k n))
    exact ⟨y, fun k n => h n k⟩
  · intro s
    let H := fun n => Classical.choice ((strong n).graded s)
    refine ⟨⟨fun x y => ∀ n, (H n).rel (x n) (y n),
      fun a b n => (H n).sub (a n) (b n), ?_, ?_, ?_⟩⟩
    · intro x
      exact ⟨fun h => Classical.skolem.mp (fun n => ((H n).left _).mp (h n)),
        fun ⟨y, h⟩ n => ((H n).left _).mpr ⟨_, h n⟩⟩
    · intro y
      exact ⟨fun h => Classical.skolem.mp (fun n => ((H n).right _).mp (fun r => h r n)),
        fun ⟨x, h⟩ r n => ((H n).right _).mpr ⟨_, h n⟩ r⟩
    · intro x y h
      exact ⟨fun hx => joint s y (fun n => ((H n).null (h n)).mp (hx n)),
        fun ⟨r, hr⟩ n => ((H n).null (h n)).mpr ⟨r, hr n⟩⟩

end Pages
end RE2.Boardman

namespace RE2.Compression.FilteredComplex
open RE2.Boardman RE2.Compression.Slots
universe u
variable {X : Type u} [Group X] (C : FilteredComplex X)

/-- Orthogonal, jointly faithful cochain projections. The differential,
filtration and assembly come from C. The connecting homomorphism sends the
class of x to the class of d x with the convention of FilteredComplex. -/
structure Projections where
  p : Int → X → X
  linear : ∀ m, Linear (p m)
  filtered : ∀ {s x}, (C.F s).mem x → ∀ m, (C.F s).mem (p m x)
  shift : ∀ m x, p (m+1) (C.d x) = C.d (p m x)
  fixed : ∀ m x, p m (p m x) = p m x
  orthogonal : ∀ m k x, m ≠ k → p m (p k x) = 0
  faithful : ∀ x, (∀ m, p m x = 0) → x = 0

namespace Projections
variable {C} (P : C.Projections)

def A (m s : Int) (z : Slots C.B) : Prop :=
  ∃ x, P.p m x = x ∧ (C.F s).mem x ∧ C.d x = 0 ∧ put C.B s x = z

def E (m s : Int) (z : Slots C.G) : Prop :=
  ∃ x, P.p m x = x ∧ (C.F s).mem x ∧ (C.F (s+1)).mem (C.d x) ∧ put C.G s x = z

theorem lower (m : Int) (x : X) : C.d (P.p (m-1) x) = P.p m (C.d x) := by
  rw [← P.shift, show m-1+1 = m by omega]

/-- Every graded lift is constructed on representatives. -/
def grading : C.couple.Grading where
  A := P.A
  E := P.E
  subA := by
    rintro _ _ _ ⟨x, _, h⟩
    exact ⟨x, h⟩
  subE := by
    rintro _ _ _ ⟨x, _, h⟩
    exact ⟨x, h⟩
  groupA m s := by
    refine ⟨⟨0, (P.linear _).1, (C.F _).closed.1, C.linear.1, (put_linear _ _).1⟩, ?_⟩
    rintro _ _ ⟨x, px, hx, dx, rfl⟩ ⟨y, py, hy, dy, rfl⟩
    refine ⟨x-y, ?_, (C.F _).closed.2 hx hy, ?_, (put_linear _ _).2 _ _⟩
    · rw [(P.linear _).2, px, py]
    · rw [C.linear.2, dx, dy, Group.sub0]
  groupE m s := by
    refine ⟨⟨0, (P.linear _).1, (C.F _).closed.1, ?_, (put_linear _ _).1⟩, ?_⟩
    · rw [C.linear.1]
      exact (C.F _).closed.1
    rintro _ _ ⟨x, px, hx, dx, rfl⟩ ⟨y, py, hy, dy, rfl⟩
    refine ⟨x-y, ?_, (C.F _).closed.2 hx hy, ?_, (put_linear _ _).2 _ _⟩
    · rw [(P.linear _).2, px, py]
    · rw [C.linear.2]; exact (C.F _).closed.2 dx dy
  mapI := by
    rintro _ _ _ _ e ⟨x, p, h, dx, rfl⟩
    exact ⟨x, p, C.mono e h, dx, (C.inc_put e x).symm⟩
  mapJ := by
    rintro _ s _ ⟨x, p, h, dx, rfl⟩
    refine ⟨x, p, h, ?_, (C.gr_put s x).symm⟩
    rw [dx]
    exact (C.F _).closed.1
  mapK := by
    rintro _ s _ ⟨x, p, _, dx, rfl⟩
    exact ⟨C.d x, by rw [P.shift, p], dx, C.square x, (C.conn_put s x).symm⟩
  kerJ := by
    rintro m s _ ⟨x, p, _, dx, rfl⟩
    change C.gr s _ = 0 → ∃ w, _ ∧ C.inc s (s+1) w = _
    rw [C.gr_put, put_zero]
    rintro ⟨_, y, ⟨v, hv, rfl⟩, hy, e⟩
    have eq : x - C.d v = 0 - y := equalDiff ((Group.sub0 _).trans e.symm)
    let z := P.p m (x - C.d v)
    refine ⟨put C.B (s+1) z, ⟨z, P.fixed _ _, P.filtered ?_ _, ?_, rfl⟩, ?_⟩
    · rw [eq]; exact (C.F _).closed.2 (C.F _).closed.1 hy
    · unfold z
      rw [← P.shift, C.linear.2, dx, C.square, Group.sub0, (P.linear _).1]
    · rw [C.inc_put (by omega)]
      symm
      unfold z
      rw [put_eq, (P.linear _).2, p, Group.swap]
      exact ⟨P.p (m-1) v, P.filtered hv _, P.lower m v⟩
  kerK := by
    rintro m s _ ⟨x, p, h, _, rfl⟩
    change C.conn s _ = 0 → ∃ w, _ ∧ C.gr s w = _
    rw [C.conn_put, put_zero]
    rintro ⟨y, hy, e⟩
    let z := x - P.p m y
    refine ⟨put C.B s z, ⟨z, ?_, (C.F _).closed.2 h (C.mono (by omega) (P.filtered hy m)), ?_, rfl⟩, ?_⟩
    · unfold z; rw [(P.linear _).2, p, P.fixed]
    · unfold z; rw [C.linear.2, ← P.shift, e, P.shift, p, (Group.diff _ _).mpr rfl]
    · rw [C.gr_put]
      symm
      unfold z
      rw [put_eq, Group.swap]
      exact ⟨0, 0-P.p m y, (C.B _).closed.1,
        (C.F _).closed.2 (C.F _).closed.1 (P.filtered hy m), Group.swap _ _⟩
  kerI := by
    rintro m s _ ⟨x, p, h, _, rfl⟩
    change C.inc s (s+1) _ = 0 → ∃ w, _ ∧ C.conn s w = _
    rw [C.inc_put (by omega), put_zero]
    rintro ⟨y, hy, e⟩
    have dy : C.d (P.p (m-1) y) = x := by rw [P.lower, e, p]
    exact ⟨_, ⟨_, P.fixed (m-1) y, P.filtered hy _, by rw [dy]; exact h, rfl⟩,
      by rw [C.conn_put, dy]⟩

end Projections
end RE2.Compression.FilteredComplex
