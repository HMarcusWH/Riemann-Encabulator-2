import ObstructionIso

/-!
Filtered contraction induces an isomorphism of exact couples.

Work on total differential groups, with decreasing integer filtrations.
A graded cochain complex may use its total group with the given differential.
The filtration level is kept separately from the cochain degree. In the
connecting map we apply the actual differential, including its degree shift.
No choice of splittings on homology, boundedness or common last page is needed.
-/
namespace RE2.Compression
open RE2.Boardman RE2.Boardman.QuotientLayers
universe u v
variable {X : Type u} {Y : Type v} [Group X] [Group Y]

structure FilteredComplex (X : Type u) [Group X] where
  d : X → X
  F : Int → Subgroup X
  linear : Linear d
  square : ∀ x, d (d x) = 0
  mono : ∀ {s t x}, s ≤ t → (F t).mem x → (F s).mem x
  filtered : ∀ {s x}, (F s).mem x → (F s).mem (d x)

structure ChainMap (C : FilteredComplex X) (D : FilteredComplex Y) where
  f : X → Y
  linear : Linear f
  filtered : ∀ {s x}, (C.F s).mem x → (D.F s).mem (f x)
  chain : ∀ x, f (C.d x) = D.d (f x)

structure FilteredContraction (C : FilteredComplex X) (D : FilteredComplex Y) where
  p : ChainMap C D
  i : ChainMap D C
  h : X → X
  linear : Linear h
  filtered : ∀ {s x}, (C.F s).mem x → (C.F s).mem (h x)
  split : ∀ y, p.f (i.f y) = y
  homotopy : ∀ x, x - i.f (p.f x) = C.d (h x) - (0 - h (C.d x))

/-- Ambient group for Boardman's unrolled couple. Only one coordinate is
occupied by each level. The quotient subgroup may change with the level. -/
structure Slots (P : Int → Subgroup X) where
  val : ∀ s, (P s).Mod

namespace Slots
variable {P : Int → Subgroup X} {Q : Int → Subgroup Y}

theorem ext {x y : Slots P} (h : ∀ s, x.val s = y.val s) : x = y := by
  cases x
  cases y
  exact congrArg Slots.mk (funext h)

instance : Group (Slots P) where
  zero := ⟨fun _ => 0⟩
  sub x y := ⟨fun s => x.val s - y.val s⟩
  diff x y := by
    constructor
    · intro h
      exact ext (fun s => (Group.diff _ _).mp (congrArg (fun z : Slots P => z.val s) h))
    · rintro rfl
      exact ext (fun s => (Group.diff (x.val s) _).mpr rfl)
  sub0 x := ext (fun s => Group.sub0 (x.val s))
  swap x y := ext (fun s => Group.swap (x.val s) (y.val s))
  exch x y z w := ext (fun s => Group.exch (x.val s) (y.val s) (z.val s) (w.val s))

def put (P : Int → Subgroup X) (s : Int) (x : X) : Slots P :=
  ⟨fun n => if n = s then (P n).cls x else 0⟩

theorem put_linear (P : Int → Subgroup X) (s : Int) : Linear (put P s) := by
  refine ⟨ext (fun n => ?_), fun x y => ext (fun n => ?_)⟩
  · change (if n = s then (P n).cls 0 else 0) = 0
    rw [(P n).cls_linear.1, ite_self]
  · change (if n = s then (P n).cls (x-y) else 0) =
      (if n = s then (P n).cls x else 0) - (if n = s then (P n).cls y else 0)
    by_cases h : n = s
    · rw [ite_eq_left h, ite_eq_left h, ite_eq_left h, (P n).cls_linear.2]
    · rw [ite_eq_right h, ite_eq_right h, ite_eq_right h, Group.sub0]

theorem put_zero (P : Int → Subgroup X) (s : Int) (x : X) :
    put P s x = 0 ↔ (P s).mem x := by
  rw [← (P s).cls_zero]
  constructor
  · intro h
    have e := congrArg (fun z : Slots P => z.val s) h
    change (if s = s then (P s).cls x else 0) = 0 at e
    rwa [ite_eq_left rfl] at e
  · intro h
    apply ext
    intro n
    change (if n = s then (P n).cls x else 0) = 0
    by_cases e : n = s
    · subst n
      rwa [ite_eq_left rfl]
    · rw [ite_eq_right e]

theorem put_eq (P : Int → Subgroup X) (s : Int) (x y : X) :
    put P s x = put P s y ↔ (P s).mem (x-y) := by
  rw [← Group.diff, ← (put_linear P s).2, put_zero]

/-- Lift f from the source quotient in one slot to the receiving slot. -/
def move (P : Int → Subgroup X) (Q : Int → Subgroup Y) (s t : Int)
    (f : X → Y) (hf : Linear f) (h : ∀ x, (P s).mem x → (Q t).mem (f x))
    (z : Slots P) : Slots Q :=
  Quotient.lift (fun x => put Q t (f x)) (by
    intro x y he
    apply (put_eq _ _ _ _).mpr
    rw [← hf.2]
    exact h _ he) (z.val s)

theorem move_put (P : Int → Subgroup X) (Q : Int → Subgroup Y) (s t : Int)
    (f : X → Y) (hf : Linear f) (h : ∀ x, (P s).mem x → (Q t).mem (f x)) (x : X) :
    move P Q s t f hf h (put P s x) = put Q t (f x) := by
  unfold move put
  dsimp only
  rw [ite_eq_left rfl]
  rfl

theorem move_linear (P : Int → Subgroup X) (Q : Int → Subgroup Y) (s t : Int)
    (f : X → Y) (hf : Linear f) (h : ∀ x, (P s).mem x → (Q t).mem (f x)) :
    Linear (move P Q s t f hf h) := by
  refine ⟨(congrArg (put Q t) hf.1).trans (put_linear Q t).1, ?_⟩
  intro a b
  unfold move
  change Quotient.lift _ _ (a.val s - b.val s) = _
  generalize a.val s = x
  generalize b.val s = y
  refine Quotient.inductionOn₂ x y ?_
  intro u v
  exact (congrArg (put Q t) (hf.2 u v)).trans ((put_linear Q t).2 _ _)

end Slots

namespace FilteredComplex
open Slots
variable (C : FilteredComplex X)

/-- Boundaries in F^s. -/
def B (s : Int) : Subgroup X := (C.F s).map C.d C.linear

/-- Graded boundaries on representatives in F^s. -/
def G (s : Int) : Subgroup X := (C.B s).join (C.F (s+1))

/-- The actual image of the cycles in F^s modulo d(F^s). -/
def A (s : Int) (z : Slots C.B) : Prop :=
  ∃ x, (C.F s).mem x ∧ C.d x = 0 ∧ put C.B s x = z

/-- Homology of F^s/F^(s+1), retaining the representative and d x. -/
def E (s : Int) (z : Slots C.G) : Prop :=
  ∃ x, (C.F s).mem x ∧ (C.F (s+1)).mem (C.d x) ∧ put C.G s x = z

theorem groupA (s : Int) : Closed (C.A s) := by
  refine ⟨⟨0,(C.F s).closed.1,C.linear.1,(put_linear _ _).1⟩, ?_⟩
  rintro _ _ ⟨x,hx,dx,rfl⟩ ⟨y,hy,dy,rfl⟩
  refine ⟨x-y,(C.F s).closed.2 hx hy,?_,(put_linear _ _).2 _ _⟩
  rw [C.linear.2, dx, dy, Group.sub0]

theorem groupE (s : Int) : Closed (C.E s) := by
  have zero : (C.F (s+1)).mem (C.d 0) := by rw [C.linear.1]; exact (C.F _).closed.1
  refine ⟨⟨0,(C.F s).closed.1,zero,(put_linear _ _).1⟩, ?_⟩
  rintro _ _ ⟨x,hx,dx,rfl⟩ ⟨y,hy,dy,rfl⟩
  refine ⟨x-y,(C.F s).closed.2 hx hy,?_,(put_linear _ _).2 _ _⟩
  rw [C.linear.2]
  exact (C.F _).closed.2 dx dy

theorem B_mono {s t : Int} (e : s ≤ t) : ∀ x, (C.B t).mem x → (C.B s).mem x := by
  rintro _ ⟨x,hx,rfl⟩
  exact ⟨x,C.mono e hx,rfl⟩

theorem B_G (s : Int) : ∀ x, (C.B s).mem x → (C.G s).mem x :=
  fun x hx => ⟨x,0,hx,(C.F _).closed.1,Group.sub0 _⟩

theorem G_B (s : Int) : ∀ x, (C.G s).mem x → (C.B (s+1)).mem (C.d x) := by
  rintro _ ⟨_,y,⟨a,_,rfl⟩,hy,rfl⟩
  refine ⟨0-y,(C.F _).closed.2 (C.F _).closed.1 hy,?_⟩
  rw [C.linear.2,C.linear.1,C.linear.2,C.square]

private theorem id_linear : Linear (fun x : X => x) := ⟨rfl,fun _ _ => rfl⟩

def inc (s t : Int) : Slots C.B → Slots C.B :=
  if e : s ≤ t then move C.B C.B t s (fun x => x) id_linear (C.B_mono e) else fun _ => 0

def gr (s : Int) : Slots C.B → Slots C.G :=
  move C.B C.G s s (fun x => x) id_linear (C.B_G s)

def conn (s : Int) : Slots C.G → Slots C.B :=
  move C.G C.B s (s+1) C.d C.linear (C.G_B s)

theorem inc_linear (s t : Int) : Linear (C.inc s t) := by
  unfold inc
  split
  · exact move_linear _ _ _ _ _ _ _
  · exact ⟨rfl,fun _ _ => (Group.sub0 _).symm⟩

theorem inc_put {s t : Int} (e : s ≤ t) (x : X) :
    C.inc s t (put C.B t x) = put C.B s x := by
  unfold inc
  rw [dite_eq_left e]
  exact move_put _ _ _ _ _ _ _ _

theorem gr_put (s : Int) (x : X) :
    C.gr s (put C.B s x) = put C.G s x :=
  move_put _ _ _ _ _ _ _ _

theorem conn_put (s : Int) (x : X) :
    C.conn s (put C.G s x) = put C.B (s+1) (C.d x) :=
  move_put _ _ _ _ _ _ _ _

theorem ker_gr {s : Int} {z : Slots C.B} (hz : C.A s z) :
    C.gr s z = 0 ↔ ∃ w, C.A (s+1) w ∧ C.inc s (s+1) w = z := by
  constructor
  · obtain ⟨x,hx,dx,rfl⟩ := hz
    rw [C.gr_put, put_zero]
    rintro ⟨_,y,⟨v,has,rfl⟩,hy,e⟩
    have eq : x - C.d v = 0 - y := equalDiff ((Group.sub0 _).trans e.symm)
    refine ⟨put C.B (s+1) (x - C.d v),⟨_,?_,?_,rfl⟩,?_⟩
    · rw [eq]
      exact (C.F _).closed.2 (C.F _).closed.1 hy
    · rw [C.linear.2, dx, C.square, Group.sub0]
    · rw [C.inc_put (by omega)]
      symm
      rw [put_eq, Group.swap]
      exact ⟨v,has,rfl⟩
  · rintro ⟨_,⟨x,hx,_,rfl⟩,rfl⟩
    rw [C.inc_put (by omega), C.gr_put, put_zero]
    exact ⟨0,0-x,(C.B _).closed.1,(C.F _).closed.2 (C.F _).closed.1 hx,Group.swap _ _⟩

theorem ker_conn {s : Int} {z : Slots C.G} (hz : C.E s z) :
    C.conn s z = 0 ↔ ∃ w, C.A s w ∧ C.gr s w = z := by
  constructor
  · obtain ⟨x,hx,_,rfl⟩ := hz
    rw [C.conn_put, put_zero]
    rintro ⟨y,hy,e⟩
    refine ⟨put C.B s (x-y),⟨_,(C.F s).closed.2 hx (C.mono (by omega) hy),?_,rfl⟩,?_⟩
    · rw [C.linear.2, e, (Group.diff _ _).mpr rfl]
    · rw [C.gr_put]
      symm
      rw [put_eq, Group.swap]
      exact ⟨0,0-y,(C.B _).closed.1,(C.F _).closed.2 (C.F _).closed.1 hy,Group.swap _ _⟩
  · rintro ⟨_,⟨x,_,dx,rfl⟩,rfl⟩
    rw [C.gr_put, C.conn_put, dx, (put_linear _ _).1]

theorem ker_inc {s : Int} {z : Slots C.B} (hz : C.A (s+1) z) :
    C.inc s (s+1) z = 0 ↔ ∃ w, C.E s w ∧ C.conn s w = z := by
  constructor
  · obtain ⟨x,hx,_,rfl⟩ := hz
    rw [C.inc_put (by omega), put_zero]
    rintro ⟨y,hy,rfl⟩
    exact ⟨_,⟨y,hy,hx,rfl⟩,C.conn_put _ _⟩
  · rintro ⟨_,⟨x,hx,_,rfl⟩,rfl⟩
    rw [C.conn_put, C.inc_put (by omega), put_zero]
    exact ⟨x,hx,rfl⟩

/-- Long exact sequence of F^(s+1) → F^s → F^s/F^(s+1), unrolled
simultaneously for all s, with no supplied exactness hypothesis. -/
def couple : Couple (Slots C.B) (Slots C.G) where
  A := C.A
  E := C.E
  i := C.inc
  j := C.gr
  k := C.conn
  groupA := C.groupA
  groupE := C.groupE
  li := C.inc_linear
  lj _ := move_linear _ _ _ _ _ _ _
  lk _ := move_linear _ _ _ _ _ _ _
  mapI := by
    rintro s t _ e ⟨x,hx,dx,rfl⟩
    exact ⟨x,C.mono e hx,dx,(C.inc_put e x).symm⟩
  mapJ := by
    rintro s _ ⟨x,hx,dx,rfl⟩
    refine ⟨x,hx,?_,(C.gr_put s x).symm⟩
    rw [dx]
    exact (C.F _).closed.1
  mapK := by
    rintro s _ ⟨x,_,dx,rfl⟩
    exact ⟨C.d x,dx,C.square x,(C.conn_put s x).symm⟩
  idI := by
    rintro s _ ⟨x,_,_,rfl⟩
    exact C.inc_put (by omega) x
  comp := by
    rintro s t u _ e f ⟨x,_,_,rfl⟩
    rw [C.inc_put f, C.inc_put e, C.inc_put (by omega)]
  kerJ := C.ker_gr
  kerK := C.ker_conn
  kerI := C.ker_inc

end FilteredComplex

variable {C : FilteredComplex X} {D : FilteredComplex Y}

namespace ChainMap
open Slots
variable (g : ChainMap C D)

theorem boundaries (s : Int) : ∀ x, (C.B s).mem x → (D.B s).mem (g.f x) := by
  rintro _ ⟨x,hx,rfl⟩
  exact ⟨g.f x,g.filtered hx,(g.chain x).symm⟩

theorem graded (s : Int) : ∀ x, (C.G s).mem x → (D.G s).mem (g.f x) := by
  rintro _ ⟨x,y,hx,hy,rfl⟩
  exact ⟨g.f x,g.f y,g.boundaries s x hx,g.filtered hy,(g.linear.2 x y).symm⟩

def onA (s : Int) : Slots C.B → Slots D.B :=
  move C.B D.B s s g.f g.linear (g.boundaries s)

def onE (s : Int) : Slots C.G → Slots D.G :=
  move C.G D.G s s g.f g.linear (g.graded s)

theorem onA_put (s : Int) (x : X) :
    g.onA s (put C.B s x) = put D.B s (g.f x) :=
  move_put _ _ _ _ _ _ _ _

theorem onE_put (s : Int) (x : X) :
    g.onE s (put C.G s x) = put D.G s (g.f x) :=
  move_put _ _ _ _ _ _ _ _

/-- All three naturality squares, including the shift of the connecting map. -/
def morphism : Morphism C.couple D.couple where
  a := g.onA
  e := g.onE
  la _ := move_linear _ _ _ _ _ _ _
  le _ := move_linear _ _ _ _ _ _ _
  mapA := by
    rintro s _ ⟨x,hx,dx,rfl⟩
    refine ⟨g.f x,g.filtered hx,?_,(g.onA_put s x).symm⟩
    rw [← g.chain, dx, g.linear.1]
  mapE := by
    rintro s _ ⟨x,hx,dx,rfl⟩
    refine ⟨g.f x,g.filtered hx,?_,(g.onE_put s x).symm⟩
    rw [← g.chain]
    exact g.filtered dx
  i := by
    rintro s t _ e ⟨x,_,_,rfl⟩
    change g.onA s (C.inc s t _) = D.inc s t _
    rw [C.inc_put e, g.onA_put, g.onA_put, D.inc_put e]
  j := by
    rintro s _ ⟨x,_,_,rfl⟩
    change g.onE s (C.gr s _) = D.gr s _
    rw [C.gr_put, g.onE_put, g.onA_put, D.gr_put]
  k := by
    rintro s _ ⟨x,_,_,rfl⟩
    change g.onA (s+1) (C.conn s _) = D.conn s _
    rw [C.conn_put, g.onA_put, g.onE_put, D.conn_put, g.chain]

end ChainMap

namespace FilteredContraction
open Slots
variable (r : FilteredContraction C D)

/-- On cycles the discrepancy is a boundary within F^s. -/
theorem inverse_A {s : Int} {z : Slots C.B} (hz : C.A s z) :
    r.i.onA s (r.p.onA s z) = z := by
  obtain ⟨x,hx,dx,rfl⟩ := hz
  rw [r.p.onA_put,r.i.onA_put]
  symm
  rw [put_eq, r.homotopy, dx, r.linear.1, Group.sub0, Group.sub0]
  exact ⟨r.h x,r.filtered hx,rfl⟩

/-- The extra h d x term need only lie in F^(s+1). The filtration
hypothesis on h is essential both there and on the primitive of d h x. -/
theorem inverse_E {s : Int} {z : Slots C.G} (hz : C.E s z) :
    r.i.onE s (r.p.onE s z) = z := by
  obtain ⟨x,hx,dx,rfl⟩ := hz
  rw [r.p.onE_put,r.i.onE_put]
  symm
  rw [put_eq, r.homotopy]
  exact ⟨C.d (r.h x),0-r.h (C.d x),⟨r.h x,r.filtered hx,rfl⟩,
    (C.F _).closed.2 (C.F _).closed.1 (r.filtered dx),rfl⟩

/-- Compression and reconstruction give mutually inverse maps of the
actual exact couples. The same maps act at every filtration level. -/
def iso : CoupleIso C.couple D.couple where
  project := r.p.morphism
  sectionMap := r.i.morphism
  splitA := by
    rintro s _ ⟨x,_,_,rfl⟩
    change r.p.onA s (r.i.onA s (put D.B s x)) = _
    rw [r.i.onA_put, r.p.onA_put, r.split]
  splitE := by
    rintro s _ ⟨x,_,_,rfl⟩
    change r.p.onE s (r.i.onE s (put D.G s x)) = _
    rw [r.i.onE_put, r.p.onE_put, r.split]
  leftA := r.inverse_A
  leftE := r.inverse_E

end FilteredContraction

namespace CoupleIso
universe w z q
variable {U : Type w} {V : Type z} {T : Type q} [Group U] [Group V] [Group T]
  {L : Couple X Y} {R : Couple U V}
  (f : CoupleIso L R)

/-- Keep the same designated target group. The receiving colimit maps
are the original maps after reconstruction on homology. -/
def colimitTarget (G : L.Colimit T) : R.Colimit T where
  η s x := G.η s (f.sectionMap.a s x)
  linear s := by
    constructor
    · simp only [(f.sectionMap.la s).1,(G.linear s).1]
    · intro a b
      simp only [(f.sectionMap.la s).2,(G.linear s).2]
  commute h hx := by rw [f.sectionMap.i h hx,G.commute h (f.sectionMap.mapA hx)]
  exhaustive t := by
    obtain ⟨s,a,ha,e⟩ := G.exhaustive t
    exact ⟨s,_,f.project.mapA ha,(congrArg (G.η s) (f.leftA ha)).trans e⟩
  kernel hx := by
    rw [G.kernel (f.sectionMap.mapA hx)]
    constructor
    · intro hk
      have g := f.project.kernel (f.sectionMap.mapA hx) hk
      rwa [f.splitA hx] at g
    · exact f.sectionMap.kernel hx

/-- For the inverse limit, project all coordinates simultaneously.
Lift a thread by reconstructing all coordinates before using the source lift. -/
def limitTarget (G : L.Limit T) : R.Limit T where
  π s x := f.project.a s (G.π s x)
  linear s := by
    constructor
    · simp only [(G.linear s).1,(f.project.la s).1]
    · intro a b
      simp only [(G.linear s).2,(f.project.la s).2]
  member s x := f.project.mapA (G.member s x)
  commute h x := by rw [← f.project.i h (G.member _ x),G.commute h]
  unique x hx := by
    apply G.unique
    intro s
    exact (f.leftA (G.member s x)).symm.trans
      ((congrArg (f.sectionMap.a s) (hx s)).trans (f.sectionMap.la s).1)
  lift s a ha := by
    have th : L.Thread s (fun n => f.sectionMap.a (s+n) (a n)) := by
      refine ⟨fun n => f.sectionMap.mapA (ha.1 n), ?_⟩
      intro n
      exact (f.sectionMap.i (by omega) (ha.1 (n+1))).symm.trans
        (congrArg (f.sectionMap.a (s+n)) (ha.2 n))
    obtain ⟨x,hx⟩ := G.lift s _ th
    exact ⟨x,fun n => (congrArg (f.project.a (s+n)) (hx n)).trans (f.splitA (ha.1 n))⟩

def target : L.Target T → R.Target T
  | .colimit G => .colimit (f.colimitTarget G)
  | .limit G => .limit (f.limitTarget G)

theorem filtration (G : L.Target T) :
    R.Filtration (f.target G) = L.Filtration G := by
  funext s x
  apply propext
  cases G with
  | colimit G =>
    constructor
    · rintro ⟨a,ha,e⟩
      exact ⟨_,f.sectionMap.mapA ha,e⟩
    · rintro ⟨a,ha,e⟩
      exact ⟨_,f.project.mapA ha,(congrArg (G.η s) (f.leftA ha)).trans e⟩
  | limit G =>
    change f.project.a s (G.π s x) = 0 ↔ G.π s x = 0
    constructor
    · intro h
      rw [← f.leftA (G.member s x),h,(f.sectionMap.la s).1]
    · intro h
      rw [h,(f.project.la s).1]

theorem conditional (G : L.Target T) :
    L.Conditional G ↔ R.Conditional (f.target G) := by
  obtain ⟨_,_,lim,rlim,col⟩ := f.toRetract.equivalent f.symm.toRetract
  cases G with
  | colimit _ => exact and_congr lim rlim
  | limit _ => exact col

include f
/-- Boardman 8.2, on the receiving couple and the identical target
filtration. Neither a direction change nor an unrelated target is used. -/
theorem transferStrong (G : L.Target T) (cond : L.Conditional G)
    (re : L.REZero) (w : L.WZero) : R.Strong (L.Filtration G) := by
  rw [← f.filtration G]
  exact f.toRetract.strong (f.target G) ((f.conditional G).mp cond) re w

end CoupleIso


universe r
variable {Z : Type r} [Group Z] {H : FilteredComplex Z}

def ChainMap.comp (f : ChainMap D H) (g : ChainMap C D) : ChainMap C H where
  f x := f.f (g.f x)
  linear := ⟨(congrArg f.f g.linear.1).trans f.linear.1,fun x y =>
    (congrArg f.f (g.linear.2 x y)).trans (f.linear.2 _ _)⟩
  filtered hx := f.filtered (g.filtered hx)
  chain x := (congrArg f.f (g.chain x)).trans (f.chain _)

namespace FilteredContraction

private def sum (x y : X) := x - (0 - y)

private theorem sum_map {f : X → Y} (hf : Linear f) (x y : X) :
    f (sum x y) = sum (f x) (f y) := by
  unfold sum
  rw [hf.2,hf.2,hf.1]

private theorem sum_sub (x y z t : X) :
    sum (x-y) (z-t) = sum x z - sum y t := by
  unfold sum
  rw [Group.exch x (0-z) y (0-t), Group.exch 0 z 0 t, Group.sub0]

private theorem sum_swap (x y z t : X) :
    sum (sum x y) (sum z t) = sum (sum x z) (sum y t) := by
  change sum (x-(0-y)) (z-(0-t)) = _
  rw [sum_sub,sum_sub 0 y 0 t, show sum (0:X) 0 = 0 by unfold sum; rw [Group.sub0,Group.sub0]]
  rfl

private theorem sum_trans (x y z : X) : x - z = sum (x-y) (y-z) := by
  unfold sum
  rw [Group.exch,Group.sub0,Group.swap]

/-- Successive reductions use the homotopy h₁ + i₁ h₂ p₁.
Thus finite compositions do not require a separate coherence assumption. -/
def comp (q : FilteredContraction D H) (r : FilteredContraction C D) :
    FilteredContraction C H where
  p := q.p.comp r.p
  i := r.i.comp q.i
  h x := sum (r.h x) (r.i.f (q.h (r.p.f x)))
  linear := by
    constructor
    · change sum (r.h 0) (r.i.f (q.h (r.p.f 0))) = 0
      rw [r.linear.1, r.p.linear.1, q.linear.1, r.i.linear.1]
      unfold sum
      rw [Group.sub0,Group.sub0]
    · intro x y
      simp only [r.linear.2,r.p.linear.2,q.linear.2,r.i.linear.2,sum_sub]
  filtered := by
    intro s x hx
    exact (C.F s).closed.2 (r.filtered hx)
      ((C.F s).closed.2 (C.F s).closed.1 (r.i.filtered (q.filtered (r.p.filtered hx))))
  split y := by
    change q.p.f (r.p.f (r.i.f (q.i.f y))) = y
    rw [r.split, q.split]
  homotopy x := by
    change x - r.i.f (q.i.f (q.p.f (r.p.f x))) =
      sum (C.d (sum (r.h x) (r.i.f (q.h (r.p.f x)))))
        (sum (r.h (C.d x)) (r.i.f (q.h (r.p.f (C.d x)))))
    rw [sum_trans x (r.i.f (r.p.f x)), ← r.i.linear.2, r.homotopy, q.homotopy]
    change sum (sum (C.d (r.h x)) (r.h (C.d x)))
      (r.i.f (sum (D.d (q.h (r.p.f x))) (q.h (D.d (r.p.f x))))) = _
    rw [sum_map r.i.linear, sum_swap, sum_map C.linear, r.i.chain, r.p.chain]

end FilteredContraction
end RE2.Compression
