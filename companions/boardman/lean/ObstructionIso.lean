import ObstructionTransport
import QuotientLayers

/-!
Page and obstruction groups under isomorphisms of exact couples.
The inner cokernels are quotients by product differences. The outer
direct limit identifies classes only after applying both transition maps
to a common earlier integer level.
-/
namespace RE2.Compression
open RE2.Boardman RE2.Boardman.QuotientLayers
universe u v w z

variable {X : Type u} {Y : Type v} {U : Type w} {V : Type z}
  [Group X] [Group Y] [Group U] [Group V] {C : Couple X Y} {D : Couple U V}

structure CoupleIso (C : Couple X Y) (D : Couple U V) extends Retract C D where
  leftA : ∀ {s x}, C.A s x → sectionMap.a s (project.a s x) = x
  leftE : ∀ {s y}, C.E s y → sectionMap.e s (project.e s y) = y

def CoupleIso.symm (f : CoupleIso C D) : CoupleIso D C :=
  ⟨⟨f.sectionMap,f.project,f.leftA,f.leftE⟩,f.splitA,f.splitE⟩

/-- An isomorphism of the actual quotient groups, with both linear maps. -/
structure AddIso (X : Type u) (Y : Type v) [Group X] [Group Y] where
  toFun : X → Y
  invFun : Y → X
  linear : Linear toFun
  invLinear : Linear invFun
  left : ∀ x, invFun (toFun x) = x
  right : ∀ y, toFun (invFun y) = y

/-- A subquotient of an ambient group. Restriction to representatives
comes first. The relation outside the subgroup has no effect. -/
structure Layer (X : Type u) [Group X] where
  mem : X → Prop
  null : X → Prop
  closed : Closed mem
  kernel : Closed null

namespace Layer
variable (L : Layer X) (M : Layer Y)

structure Rep (L : Layer X) where
  val : X
  ok : L.mem val

theorem Rep.ext {L : Layer X} {x y : L.Rep} (h : x.val = y.val) : x = y := by
  cases x
  cases y
  cases h
  rfl

instance : Group L.Rep where
  zero := ⟨0,L.closed.1⟩
  sub x y := ⟨x.val-y.val,L.closed.2 x.ok y.ok⟩
  diff x y := ⟨fun h => Rep.ext ((Group.diff x.val y.val).mp (congrArg Rep.val h)),
               by rintro rfl; exact Rep.ext ((Group.diff x.val x.val).mpr rfl)⟩
  sub0 x := Rep.ext (Group.sub0 x.val)
  swap x y := Rep.ext (Group.swap x.val y.val)
  exch x y a b := Rep.ext (Group.exch x.val y.val a.val b.val)

def denominator : Subgroup L.Rep where
  mem x := L.null x.val
  closed := ⟨L.kernel.1,fun hx hy => L.kernel.2 hx hy⟩

abbrev Class := L.denominator.Mod

def classOf (x : X) (hx : L.mem x) : L.Class := L.denominator.cls ⟨x,hx⟩

theorem classOf_eq {x y} (hx : L.mem x) (hy : L.mem y) :
    L.classOf x hx = L.classOf y hy ↔ L.null (x-y) :=
  L.denominator.cls_eq _ _

theorem classOf_zero {x} (hx : L.mem x) : L.classOf x hx = 0 ↔ L.null x :=
  L.denominator.cls_zero _

theorem total (q : L.Class) : ∃ x hx, q = L.classOf x hx := by
  refine Quotient.inductionOn q ?_
  intro x
  exact ⟨x.val,x.ok,rfl⟩

structure Map (L : Layer X) (M : Layer Y) where
  f : X → Y
  linear : Linear f
  keep : ∀ {x}, L.mem x → M.mem (f x)
  kill : ∀ {x}, L.null x → M.null (f x)

namespace Map
variable {L : Layer X} {M : Layer Y} (p : Map L M)

def induced : L.Class → M.Class :=
  descend L.denominator M.denominator (fun x => ⟨p.f x.val,p.keep x.ok⟩)
    ⟨Rep.ext p.linear.1,fun x y => Rep.ext (p.linear.2 x.val y.val)⟩
    (fun _ hx => p.kill hx)

theorem induced_linear : Linear p.induced := by
  unfold induced
  exact descend_linear _ _ _ _ _

theorem classOf {x} (hx : L.mem x) :
    p.induced (L.classOf x hx) = M.classOf (p.f x) (p.keep hx) := rfl

theorem recover (g : Map M L) (h : ∀ x, L.mem x → g.f (p.f x) = x)
    (q : L.Class) : g.induced (p.induced q) = q := by
  obtain ⟨x,hx,rfl⟩ := L.total q
  exact congrArg L.denominator.cls (Rep.ext (h x hx) :
    (⟨g.f (p.f x),g.keep (p.keep hx)⟩ : L.Rep) = ⟨x,hx⟩)

def iso (g : Map M L) (h : ∀ x, L.mem x → g.f (p.f x) = x)
    (k : ∀ y, M.mem y → p.f (g.f y) = y) : AddIso L.Class M.Class :=
  ⟨p.induced,g.induced,p.induced_linear,g.induced_linear,p.recover g h,g.recover p k⟩

end Map
end Layer

/-- Product-difference cokernel of an inverse sequence of subgroups. -/
def derivedLayer (P : Nat → X → Prop) (closed : ∀ n, Closed (P n)) :
    Layer (Nat → X) where
  mem x := ∀ n, P n (x n)
  null x := ∃ b : Nat → X, (∀ n, P n (b n)) ∧ ∀ n, b n - b (n+1) = x n
  closed := ⟨fun n => (closed n).1,fun hx hy n => (closed n).2 (hx n) (hy n)⟩
  kernel := by
    refine ⟨⟨fun _ => 0,fun n => (closed n).1,fun _ => Group.sub0 _⟩,?_⟩
    rintro x y ⟨b,hb,db⟩ ⟨c,hc,dc⟩
    exact ⟨fun n => b n - c n,fun n => (closed n).2 (hb n) (hc n),fun n =>
      (Group.exch _ _ _ _).trans (by rw [db,dc]; rfl)⟩

def derivedMap {P : Nat → X → Prop} {Q : Nat → Y → Prop}
    {hP : ∀ n, Closed (P n)} {hQ : ∀ n, Closed (Q n)}
    (f : X → Y) (hf : Linear f)
    (h : ∀ {n x}, P n x → Q n (f x)) :
    Layer.Map (derivedLayer P hP) (derivedLayer Q hQ) where
  f x n := f (x n)
  linear := ⟨funext (fun _ => hf.1),fun _ _ => funext (fun _ => hf.2 _ _)⟩
  keep hx n := h (hx n)
  kill := by
    rintro x ⟨b,hb,db⟩
    exact ⟨fun n => f (b n),fun n => h (hb n),fun n =>
      (hf.2 _ _).symm.trans (congrArg f (db n))⟩

theorem cyclesClosed (C : Couple X Y) (s : Int) (n : Nat) : Closed (C.Cycles s n) := by
  refine ⟨⟨(C.groupE _).1,0,(C.groupA _).1,((C.li _ _).1).trans (C.lk _).1.symm⟩,?_⟩
  intro x y hx hy
  exact ⟨(C.groupE _).2 hx.1 hy.1,by rw [(C.lk _).2]; exact C.imSub hx.2 hy.2⟩

abbrev RE (C : Couple X Y) (s : Int) := derivedLayer (C.Cycles s) (cyclesClosed C s)

abbrev Inner (C : Couple X Y) (s : Int) := derivedLayer (C.Double s) (C.doubleClosed s)

def Morphism.re (p : Morphism C D) (s : Int) : Layer.Map (RE C s) (RE D s) :=
  derivedMap (p.e s) (p.le s) p.cycles

def Morphism.inner (p : Morphism C D) (s : Int) : Layer.Map (Inner C s) (Inner D s) :=
  derivedMap (p.a s) (p.la s) p.double

def CoupleIso.derived (p : CoupleIso C D) (s : Int) :
    AddIso (RE C s).Class (RE D s).Class :=
  (p.project.re s).iso (p.sectionMap.re s)
    (fun _ hx => funext fun n => p.leftE (hx n).1)
    (fun _ hy => funext fun n => p.splitE (hy n).1)

def CoupleIso.inside (p : CoupleIso C D) (s : Int) :
    AddIso (Inner C s).Class (Inner D s).Class :=
  (p.project.inner s).iso (p.sectionMap.inner s)
    (fun _ hx => funext fun n => p.leftA (C.imMem (hx n).1))
    (fun _ hy => funext fun n => p.splitA (D.imMem (hy n).1))

theorem derived_vanish (C : Couple X Y) :
    C.REZero ↔ ∀ s (q : (RE C s).Class), q = 0 := by
  constructor
  · intro h s q
    obtain ⟨x,hx,rfl⟩ := (RE C s).total q
    exact ((RE C s).classOf_zero hx).mpr (h s x hx)
  · intro h s x hx
    exact ((RE C s).classOf_zero hx).mp (h s _)


/-- Z_(r+1) modulo j of the kernel of the r-step map. -/
def Page (C : Couple X Y) (s : Int) (r : Nat) : Layer Y where
  mem := C.Cycles s r
  null y := ∃ x, C.A s x ∧ C.i (s-r) s x = 0 ∧ C.j s x = y
  closed := cyclesClosed C s r
  kernel := by
    refine ⟨⟨0,(C.groupA _).1,(C.li _ _).1,(C.lj _).1⟩,?_⟩
    rintro _ _ ⟨x,hx,ex,rfl⟩ ⟨y,hy,ey,rfl⟩
    exact ⟨x-y,(C.groupA _).2 hx hy,by rw [(C.li _ _).2,ex,ey,Group.sub0],(C.lj _).2 _ _⟩

def Morphism.onPage (p : Morphism C D) (s : Int) (r : Nat) :
    Layer.Map (Page C s r) (Page D s r) where
  f := p.e s
  linear := p.le s
  keep := p.cycles
  kill := by
    rintro _ ⟨x,hx,ex,rfl⟩
    change ∃ _, _ ∧ D.i (s-r) s _ = 0 ∧ _
    exact ⟨_,p.mapA hx,by rw [← p.i (by omega) hx,ex,(p.la _).1],(p.j hx).symm⟩

def CoupleIso.page (p : CoupleIso C D) (s : Int) (r : Nat) :
    AddIso (Page C s r).Class (Page D s r).Class :=
  (p.project.onPage s r).iso (p.sectionMap.onPage s r)
    (fun _ hx => p.leftE hx.1) (fun _ hy => p.splitE hy.1)

def LastPage (C : Couple X Y) (s : Int) : Layer Y where
  mem := C.Permanent s
  null := C.Boundary s
  closed := by
    refine ⟨⟨(C.groupE _).1,fun n => ((cyclesClosed C s n).1).2⟩,?_⟩
    intro x y hx hy
    exact ⟨(C.groupE _).2 hx.1 hy.1,fun n =>
      ((cyclesClosed C s n).2 ⟨hx.1,hx.2 n⟩ ⟨hy.1,hy.2 n⟩).2⟩
  kernel := by
    refine ⟨⟨0,(C.groupA _).1,⟨s,by omega,(C.li _ _).1⟩,(C.lj _).1⟩,?_⟩
    rintro _ _ ⟨x,hx,kx,rfl⟩ ⟨y,hy,ky,rfl⟩
    have ax : C.Double s 0 x := ⟨by unfold Couple.Im; simp only [Int.natCast_zero, Int.add_zero]; exact ⟨x,hx,C.idI hx⟩,kx⟩
    have ay : C.Double s 0 y := ⟨by unfold Couple.Im; simp only [Int.natCast_zero, Int.add_zero]; exact ⟨y,hy,C.idI hy⟩,ky⟩
    exact ⟨x-y,(C.groupA _).2 hx hy,((C.doubleClosed s 0).2 ax ay).2,(C.lj _).2 _ _⟩

def Morphism.last (p : Morphism C D) (s : Int) : Layer.Map (LastPage C s) (LastPage D s) :=
  ⟨p.e s,p.le s,p.permanent,p.boundary⟩

def CoupleIso.permanentPage (p : CoupleIso C D) (s : Int) :
    AddIso (LastPage C s).Class (LastPage D s).Class :=
  (p.project.last s).iso (p.sectionMap.last s)
    (fun _ hx => p.leftE hx.1) (fun _ hy => p.splitE hy.1)

theorem jCycle (C : Couple X Y) {s x} (hx : C.A s x) (r : Nat) :
    (Page C s r).mem (C.j s x) := by
  have h := C.kerPermanent (C.mapJ hx) ((C.kerK (C.mapJ hx)).mpr ⟨_,hx,rfl⟩)
  exact ⟨h.1,h.2 r⟩

/-- All choices of source representative and lift give the same answer. -/
theorem d_unique (C : Couple X Y) {s r z w x y}
    (hz : (Page C s r).mem z) (hw : (Page C s r).mem w)
    (hx : C.A (s+1+r) x) (hy : C.A (s+1+r) y)
    (ex : C.i (s+1) (s+1+r) x = C.k s z)
    (ey : C.i (s+1) (s+1+r) y = C.k s w)
    (e : (Page C s r).classOf z hz = (Page C s r).classOf w hw) :
    (Page C (s+1+r) r).classOf _ (jCycle C hx r) =
    (Page C (s+1+r) r).classOf _ (jCycle C hy r) := by
  obtain ⟨a,ha,_,ea⟩ := ((Page C s r).classOf_eq hz hw).mp e
  apply ((Page C _ r).classOf_eq _ _).mpr
  refine ⟨x-y,(C.groupA _).2 hx hy,?_,(C.lj _).2 _ _⟩
  rw [show s + 1 + (r:Int) - r = s+1 by omega, (C.li _ _).2,ex,ey,
      ← (C.lk _).2,← ea]
  exact (C.kerK (C.mapJ ha)).mpr ⟨a,ha,rfl⟩

/-- The quotient differential d_(r+1) is computed by lifting k and then applying j. -/
noncomputable def differential (C : Couple X Y) (s : Int) (r : Nat)
    (q : (Page C s r).Class) : (Page C (s+1+r) r).Class :=
  let hz := ((Page C s r).total q).choose_spec.choose
  (Page C (s+1+r) r).classOf _ (jCycle C hz.2.choose_spec.1 r)

theorem d_apply (C : Couple X Y) {s r z x}
    (hz : (Page C s r).mem z)
    (hx : C.A (s+1+r) x) (ex : C.i (s+1) (s+1+r) x = C.k s z) :
    differential C s r ((Page C s r).classOf z hz) =
    (Page C (s+1+r) r).classOf _ (jCycle C hx r) := by
  let h := ((Page C s r).total ((Page C s r).classOf z hz)).choose_spec
  exact d_unique C h.choose hz h.choose.2.choose_spec.1 hx h.choose.2.choose_spec.2 ex h.choose_spec.symm

theorem d_linear (C : Couple X Y) (s : Int) (r : Nat) : Linear (differential C s r) := by
  constructor
  · have eq := d_apply C ((Page C s r).closed.1) ((C.groupA (s+1+r)).1)
      (((C.li _ _).1).trans (C.lk _).1.symm)
    exact eq.trans (((Page C _ r).classOf_zero _).mpr
      ⟨0,(C.groupA _).1,(C.li _ _).1,rfl⟩)
  · intro p q
    obtain ⟨z,hz,rfl⟩ := (Page C s r).total p
    obtain ⟨w,hw,rfl⟩ := (Page C s r).total q
    obtain ⟨x,hx,ex⟩ := hz.2
    obtain ⟨y,hy,ey⟩ := hw.2
    rw [d_apply C hz hx ex,d_apply C hw hy ey]
    have eq := d_apply C ((Page C s r).closed.2 hz hw) ((C.groupA _).2 hx hy)
      (by rw [(C.li _ _).2,ex,ey,(C.lk _).2])
    refine eq.trans ?_
    apply congrArg (Page C _ r).denominator.cls
    exact Layer.Rep.ext ((C.lj _).2 x y)

theorem Morphism.d_commutes (p : Morphism C D) (s : Int) (r : Nat)
    (q : (Page C s r).Class) :
    (p.onPage (s+1+r) r).induced (differential C s r q) =
      differential D s r ((p.onPage s r).induced q) := by
  obtain ⟨z,hz,rfl⟩ := (Page C s r).total q
  obtain ⟨x,hx,ex⟩ := hz.2
  rw [d_apply C hz hx ex,Layer.Map.classOf]
  have lift := (p.i (s:=s+1) (by omega) hx).symm.trans
    ((congrArg (p.a (s+1)) ex).trans (p.k hz.1))
  refine Eq.trans ?_ (d_apply D (p.cycles hz) (p.mapA hx) lift).symm
  apply congrArg (Page D _ r).denominator.cls
  exact Layer.Rep.ext (p.j hx)


/-- The transition keeps every image depth, not merely the kernel. -/
def down (C : Couple X Y) {s t : Int} (ht : t ≤ s) :
    Layer.Map (Inner C s) (Inner C t) :=
  derivedMap (C.i t s) (C.li t s) (C.doubleDown ht)

theorem down_id (C : Couple X Y) {s} (h : s ≤ s) (q : (Inner C s).Class) :
    (down C h).induced q = q := by
  obtain ⟨x,hx,rfl⟩ := (Inner C s).total q
  exact congrArg (Inner C s).denominator.cls (Layer.Rep.ext
    (funext fun n => C.idI (C.imMem (hx n).1)))

theorem down_comp (C : Couple X Y) {s t u} (hu : u ≤ t) (ht : t ≤ s)
    (q : (Inner C s).Class) :
    (down C hu).induced ((down C ht).induced q) =
      (down C (Int.le_trans hu ht)).induced q := by
  obtain ⟨x,hx,rfl⟩ := (Inner C s).total q
  exact congrArg (Inner C u).denominator.cls (Layer.Rep.ext
    (funext fun n => C.comp hu ht (C.imMem (hx n).1)))

theorem Morphism.down_commutes (p : Morphism C D) {s t} (ht : t ≤ s)
    (q : (Inner C s).Class) :
    (p.inner t).induced ((down C ht).induced q) =
      (down D ht).induced ((p.inner s).induced q) := by
  obtain ⟨x,hx,rfl⟩ := (Inner C s).total q
  exact congrArg (Inner D t).denominator.cls (Layer.Rep.ext
    (funext fun n => p.i ht (C.imMem (hx n).1)))

namespace Whole

structure Point (C : Couple X Y) where
  level : Int
  val : (Inner C level).Class

/-- Equality in the colimit must hold in a single cokernel for the whole sequence. -/
def Rel (x y : Point C) : Prop :=
  ∃ t, ∃ hx : t ≤ x.level, ∃ hy : t ≤ y.level,
    (down C hx).induced x.val = (down C hy).induced y.val

theorem earlier {x y : Point C} {t u} {hx : t ≤ x.level} {hy : t ≤ y.level}
    (hu : u ≤ t) (h : (down C hx).induced x.val = (down C hy).induced y.val) :
    (down C (Int.le_trans hu hx)).induced x.val =
    (down C (Int.le_trans hu hy)).induced y.val := by
  rw [← down_comp C hu hx, ← down_comp C hu hy, h]

def agree (C : Couple X Y) : Setoid (Point C) where
  r := Rel
  iseqv := by
    refine ⟨fun x => ⟨x.level,by omega,by omega,rfl⟩,?_,?_⟩
    · rintro x y ⟨_,hx,hy,h⟩
      exact ⟨_,hy,hx,h.symm⟩
    · rintro x y z ⟨s,hx,hy,h⟩ ⟨t,gy,gz,g⟩
      exact ⟨min s t, by omega, by omega,
        (earlier (x:=x) (y:=y) (Int.min_le_left s t) h).trans
          (earlier (x:=y) (y:=z) (Int.min_le_right s t) g)⟩

abbrev W (C : Couple X Y) := Quotient (agree C)

def cls (s : Int) (x : (Inner C s).Class) : W C := Quotient.mk (agree C) ⟨s,x⟩

theorem cls_eq {s t} (x : (Inner C s).Class) (y : (Inner C t).Class) :
    cls s x = cls t y ↔
      ∃ u, ∃ hs : u ≤ s, ∃ ht : u ≤ t, (down C hs).induced x = (down C ht).induced y :=
  ⟨Quotient.exact,@Quotient.sound _ (agree C) ⟨s,x⟩ ⟨t,y⟩⟩

theorem cls_down {s t} (ht : t ≤ s) (x : (Inner C s).Class) :
    cls t ((down C ht).induced x) = cls s x :=
  (cls_eq _ _).mpr ⟨t,by omega,ht,down_id C _ _⟩

theorem total (w : W C) : ∃ s x, w = cls s x := by
  refine Quotient.inductionOn w ?_
  intro x
  exact ⟨x.level,x.val,rfl⟩

def minus (x y : Point C) : Point C :=
  ⟨min x.level y.level,
   (down C (Int.min_le_left _ _)).induced x.val -
   (down C (Int.min_le_right _ _)).induced y.val⟩

theorem minus_down (x y : Point C) {t} (hx : t ≤ x.level) (hy : t ≤ y.level) :
    (down C (show t ≤ (minus x y).level by change t ≤ min _ _; omega)).induced
      (minus x y).val =
    (down C hx).induced x.val - (down C hy).induced y.val := by
  unfold minus
  dsimp only
  rw [(down C (show t ≤ min x.level y.level by omega)).induced_linear.2,down_comp,down_comp]

def sub (x y : W C) : W C :=
  Quotient.liftOn₂ x y (fun a b => Quotient.mk (agree C) (minus a b)) (by
    rintro a b c d ⟨s,ha,hc,e⟩ ⟨t,hb,hd,g⟩
    apply Quotient.sound
    have e' := earlier (x:=a) (y:=c) (Int.min_le_left s t) e
    have g' := earlier (x:=b) (y:=d) (Int.min_le_right s t) g
    refine ⟨min s t, ?_, ?_, ?_⟩
    · change min s t ≤ min _ _
      omega
    · change min s t ≤ min _ _
      omega
    · rw [minus_down a b (show min s t ≤ a.level by omega) (by omega),
          minus_down c d (show min s t ≤ c.level by omega) (by omega),e',g'])

theorem cls_sub {s} (x y : (Inner C s).Class) :
    sub (cls s x) (cls s y) = cls s (x-y) := by
  apply Quotient.sound (s := agree C)
  let a : Point C := ⟨s,x⟩
  let b : Point C := ⟨s,y⟩
  change Rel (minus a b) ⟨s,x-y⟩
  refine ⟨s, by change s ≤ min s s; omega, by change s ≤ s; omega, ?_⟩
  rw [minus_down a b (show s ≤ a.level from Int.le_refl _) (by exact Int.le_refl _)]
  change (down C (Int.le_refl s)).induced x - (down C (Int.le_refl s)).induced y =
    (down C (Int.le_refl s)).induced (x-y)
  exact ((down C _).induced_linear.2 _ _).symm

theorem joint (p q : W C) :
    ∃ s, ∃ (x y : (Inner C s).Class), p = cls s x ∧ q = cls s y := by
  obtain ⟨u,x,rfl⟩ := total p
  obtain ⟨v,y,rfl⟩ := total q
  exact ⟨min u v,_,_,(cls_down (Int.min_le_left _ _) x).symm,
    (cls_down (Int.min_le_right _ _) y).symm⟩


theorem cls_null (C : Couple X Y) (s : Int) :
    cls s (C:=C) 0 = cls 0 0 :=
  (cls_eq _ _).mpr ⟨min s 0,Int.min_le_left _ _,Int.min_le_right _ _,
    ((down C _).induced_linear.1).trans (down C _).induced_linear.1.symm⟩

instance : Group (W C) where
  zero := cls 0 0
  sub := sub
  diff := by
    intro p q
    obtain ⟨s,x,y,rfl,rfl⟩ := joint p q
    change sub (cls s x) (cls s y) = cls (C:=C) 0 0 ↔ cls s x = cls s y
    rw [cls_sub, ← cls_null C s,cls_eq,cls_eq]
    constructor
    · rintro ⟨t,hx,_,e⟩
      rw [(down C hx).induced_linear.2, (down C hx).induced_linear.1] at e
      exact ⟨_,hx,hx,(Group.diff _ _).mp e⟩
    · rintro ⟨t,hx,_,e⟩
      exact ⟨_,hx,hx,by rw [(down C hx).induced_linear.2,
        (down C hx).induced_linear.1,(Group.diff _ _).mpr e]⟩
  sub0 := by
    intro p
    obtain ⟨s,x,rfl⟩ := total p
    change sub (cls s x) (cls (C:=C) 0 0) = cls s x
    rw [← cls_null C s,cls_sub,Group.sub0]
  swap := by
    intro p q
    obtain ⟨s,x,y,rfl,rfl⟩ := joint p q
    change sub _ (sub _ _) = _
    rw [cls_sub,cls_sub,Group.swap]
  exch := by
    intro p q r o
    obtain ⟨s,x,y,rfl,rfl⟩ := joint p q
    obtain ⟨t,a,b,rfl,rfl⟩ := joint r o
    rw [← cls_down (Int.min_le_left s t) x,← cls_down (Int.min_le_left s t) y,
        ← cls_down (Int.min_le_right s t) a,← cls_down (Int.min_le_right s t) b]
    change sub (sub _ _) (sub _ _) = sub (sub _ _) (sub _ _)
    rw [cls_sub,cls_sub,cls_sub,cls_sub,cls_sub,cls_sub,Group.exch]

theorem cls_linear (C : Couple X Y) (s : Int) : Linear (cls (C:=C) s) :=
  ⟨cls_null C s,fun _ _ => (cls_sub _ _).symm⟩

theorem cls_zero {s} (x : (Inner C s).Class) :
    cls s x = 0 ↔ ∃ t, ∃ h : t ≤ s, (down C h).induced x = 0 := by
  change cls s x = cls 0 0 ↔ _
  rw [← cls_null C s,cls_eq]
  constructor
  · rintro ⟨t,hx,hy,e⟩
    exact ⟨t,hx,e.trans (down C hy).induced_linear.1⟩
  · rintro ⟨t,hx,e⟩
    exact ⟨t,hx,hx,e.trans (down C hx).induced_linear.1.symm⟩

/-- This colimit realizes exactly the obstruction used by Boardman 8.2. -/
theorem whole_vanish (C : Couple X Y) :
    C.WZero ↔ ∀ q : W C, q = 0 := by
  constructor
  · intro h q
    obtain ⟨s,w,rfl⟩ := total q
    obtain ⟨x,hx,rfl⟩ := (Inner C s).total w
    obtain ⟨t,ht,kill⟩ := h s x hx
    exact (cls_zero _).mpr ⟨t,ht,((Inner C t).classOf_zero ((down C ht).keep hx)).mpr kill⟩
  · intro h s x hx
    obtain ⟨t,ht,e⟩ := (cls_zero _).mp (h (cls s ((Inner C s).classOf x hx)))
    exact ⟨t,ht,((Inner C t).classOf_zero ((down C ht).keep hx)).mp e⟩

def transport (p : Morphism C D) : W C → W D :=
  Quotient.lift (fun x : Point C => cls x.level ((p.inner x.level).induced x.val)) (by
    rintro x y ⟨u,hx,hy,e⟩
    apply (cls_eq _ _).mpr
    exact ⟨u,hx,hy,by rw [← p.down_commutes hx, ← p.down_commutes hy, e]⟩)

theorem transport_cls (p : Morphism C D) {s} (x : (Inner C s).Class) :
    transport p (cls s x) = cls s ((p.inner s).induced x) := rfl

theorem transport_linear (p : Morphism C D) : Linear (transport p) := by
  constructor
  · change transport p (cls 0 0) = cls 0 0
    rw [transport_cls,(p.inner 0).induced_linear.1]
  · intro a b
    obtain ⟨s,x,y,rfl,rfl⟩ := joint a b
    rw [← (cls_linear C s).2,transport_cls,transport_cls,transport_cls,
        (p.inner s).induced_linear.2,(cls_linear D s).2]

theorem transport_inverse (p : CoupleIso C D) (q : W C) :
    transport p.sectionMap (transport p.project q) = q := by
  obtain ⟨s,x,rfl⟩ := total q
  exact congrArg (cls (C:=C) s) ((p.inside s).left x)
end Whole

def CoupleIso.whole (p : CoupleIso C D) : AddIso (Whole.W C) (Whole.W D) :=
  ⟨Whole.transport p.project, Whole.transport p.sectionMap,
    Whole.transport_linear p.project, Whole.transport_linear p.sectionMap,
    Whole.transport_inverse p, Whole.transport_inverse p.symm⟩

end RE2.Compression
