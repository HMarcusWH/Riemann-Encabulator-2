import FilteredContraction

/-! The target is ker d / im d. A splitting of the cycles in the free
ambient group extends eta to noncycles. No splitting on cohomology is used. -/
namespace RE2.Compression.FiniteTarget
open RE2.Boardman RE2.Boardman.QuotientLayers Slots
variable {X Y : Type} [Group X] [Group Y] (C : FilteredComplex X)

def homology : Layer X where
  mem x := C.d x = 0
  null x := ∃ y, C.d y = x
  closed := (Subgroup.ker C.d C.linear).closed
  kernel := by
    refine ⟨⟨0,C.linear.1⟩,?_⟩
    rintro _ _ ⟨u,rfl⟩ ⟨v,rfl⟩
    exact ⟨u-v,C.linear.2 u v⟩

structure Cycles where
  p : X → X
  linear : Linear p
  cycle : ∀ x, C.d (p x) = 0
  fix : ∀ x, C.d x = 0 → p x = x

variable {C} (P : Cycles C)

def out (x : X) : (homology C).Class :=
  (homology C).classOf (P.p x) (P.cycle x)

theorem out_linear : Linear (out P) := by
  let L := homology C
  refine ⟨(L.classOf_zero (P.cycle 0)).mpr ⟨0,C.linear.1.trans P.linear.1.symm⟩,?_⟩
  intro x y
  exact congrArg L.denominator.cls (Layer.Rep.ext (P.linear.2 x y))

theorem kill (x : X) : out P (C.d x) = 0 :=
  ((homology C).classOf_zero (P.cycle _)).mpr ⟨x,(P.fix _ (C.square x)).symm⟩

def eta (s : Int) (z : Slots C.B) : (homology C).Class :=
  Quotient.lift (out P) (by
    intro x y h
    apply (Group.diff _ _).mp
    rw [← (out_linear P).2]
    obtain ⟨u,_,e⟩ := h
    rw [← e]
    exact kill P u) (z.val s)

theorem eta_linear (s : Int) : Linear (eta P s) := by
  refine ⟨(out_linear P).1,?_⟩
  intro a b
  unfold eta
  change Quotient.lift _ _ (a.val s - b.val s) = _
  generalize a.val s = x
  generalize b.val s = y
  refine Quotient.inductionOn₂ x y ?_
  exact fun u v => (out_linear P).2 u v

theorem eta_put (s : Int) (x : X) :
    eta P s (put C.B s x) = out P x := by
  unfold eta put
  dsimp only
  rw [ite_eq_left rfl]
  rfl

variable {l : Int} (low : ∀ x, (C.F l).mem x)
include low in
def colimit : C.couple.Colimit (homology C).Class where
  η := eta P
  linear := eta_linear P
  commute := by
    rintro s t _ le ⟨x,_,_,rfl⟩
    change eta P s (C.inc s t (put C.B t x)) = eta P t (put C.B t x)
    rw [C.inc_put le,eta_put,eta_put]
  exhaustive := by
    intro g
    obtain ⟨x,hx,rfl⟩ := (homology C).total g
    refine ⟨l,put C.B l x,⟨x,low x,hx,rfl⟩,?_⟩
    rw [eta_put]
    exact congrArg (homology C).denominator.cls (Layer.Rep.ext (P.fix x hx))
  kernel := by
    rintro s _ ⟨x,_,cycle,rfl⟩
    rw [eta_put]
    constructor
    · intro e
      obtain ⟨v,ev⟩ := ((homology C).classOf_zero (P.cycle x)).mp e
      refine ⟨min l s,by omega,?_⟩
      change C.inc (min l s) s (put C.B s x) = 0
      rw [C.inc_put (by omega),put_zero]
      exact ⟨v,C.mono (by omega : min l s ≤ l) (low v),ev.trans (P.fix x cycle)⟩
    · rintro ⟨t,le,e⟩
      change C.inc t s (put C.B s x) = 0 at e
      rw [C.inc_put le,put_zero] at e
      obtain ⟨v,_,rfl⟩ := e
      exact kill P v

variable {u : Int} (high : ∀ x, (C.F u).mem x → x = 0)
include high in
theorem exiting : C.couple.Exiting := by
  refine ⟨u,?_⟩
  rintro s le _ ⟨x,hx,_,rfl⟩
  rw [high x (C.mono le hx)]
  exact (put_linear _ _).1

include high in
theorem lim : C.couple.LimZero := by
  intro s x hx
  obtain ⟨_,⟨y,hy,_,rfl⟩,e⟩ := C.couple.threadQ hx (u-s).toNat
  rw [← e, high y (C.mono (by omega) hy), (put_linear _ _).1]
  exact (C.couple.li _ _).1

include low high in
theorem direct : C.couple.Strong ((colimit P low).F C.couple) :=
  C.couple.exitingColimit (colimit P low) (exiting high) (lim high)

include low in
theorem transfer {D : FilteredComplex Y} (c : FilteredContraction C D)
    {t : Int} (upper : ∀ y, (D.F t).mem y → y = 0) :
    C.couple.Strong ((colimit P low).F C.couple) := by
  let G := Couple.Target.colimit (colimit P low)
  have ex := exiting upper
  have cond : D.couple.Conditional (c.iso.target G) :=
    ⟨lim upper,D.couple.exitingRA ex⟩
  have proof := c.iso.symm.transferStrong (c.iso.target G) cond
    (D.couple.exitingRE ex) (D.couple.crossingW (D.couple.exitingCrossing ex))
  rw [c.iso.filtration G] at proof
  exact proof

/-- Actual cochain degree projections. The connecting homomorphism has degree +1. -/
structure Degrees (D : FilteredComplex X) where
  cut : Int → X → X
  linear : ∀ m, Linear (cut m)
  idem : ∀ m x, cut m (cut m x) = cut m x
  filt : ∀ m s x, (D.F s).mem x → (D.F s).mem (cut m x)
  shift : ∀ m x, cut (m+1) (D.d x) = D.d (cut m x)

variable (Q : Degrees C)

theorem cutG (s m : Int) (x : X) (hx : (C.G s).mem x) :
    (C.G s).mem (Q.cut m x) := by
  obtain ⟨_,y,⟨a,ha,rfl⟩,hy,rfl⟩ := hx
  rw [(Q.linear m).2]
  refine ⟨_,_,⟨Q.cut (m-1) a,Q.filt _ _ _ ha,?_⟩,Q.filt _ _ _ hy,rfl⟩
  have e := Q.shift (m-1) a
  rw [show m-1+1 = m by omega] at e
  exact e.symm

include high in
theorem graded_onto (s m : Int) (x : X) (hm : Q.cut m x = x)
    (hx : C.couple.Permanent s (put C.G s x)) :
    ∃ y, Q.cut m y = y ∧ (C.F s).mem y ∧ C.d y = 0 ∧ put C.G s y = put C.G s x := by
  obtain ⟨_,⟨y,hy,dy,rfl⟩,e⟩ := (C.couple.kerK hx.1).mp
    (C.couple.qZero (C.couple.exitingRE (exiting high)) (lim high) hx.2)
  change C.gr s (put C.B s y) = _ at e
  rw [C.gr_put,put_eq] at e
  refine ⟨_,Q.idem m y,Q.filt m s y hy,?_,?_⟩
  · rw [← Q.shift,dy,(Q.linear _).1]
  · have g := cutG Q s m _ e
    rw [(Q.linear _).2,hm] at g
    exact (put_eq _ _ _ _).mpr g

theorem graded_kernel (G : C.couple.Colimit (homology C).Class) (s : Int)
    (x : X) (hx : (C.F s).mem x) (dx : C.d x = 0) :
    G.F C.couple (s+1) (G.η s (put C.B s x)) ↔ C.couple.Boundary s (put C.G s x) := by
  rw [← C.gr_put]
  let L := C.couple
  let a := put C.B s x
  have ha : L.A s a := ⟨x,hx,dx,rfl⟩
  change G.F L (s+1) (G.η s a) ↔ L.Boundary s (L.j s a)
  constructor
  · rintro ⟨b,hb,e⟩
    have hi := L.mapI (show s ≤ s+1 by omega) hb
    have hd := (L.groupA s).2 ha hi
    have hj := (L.kerJ hi).mpr ⟨_,hb,rfl⟩
    refine ⟨_,hd,(G.kernel hd).mp ?_,?_⟩
    · rw [(G.linear _).2,G.commute (by omega) hb,e,(Group.diff _ _).mpr rfl]
    · rw [(L.lj _).2,hj,Group.sub0]
  · rintro ⟨b,hb,hk,e⟩
    have hd := (L.groupA s).2 ha hb
    obtain ⟨y,hy,ey⟩ := (L.kerJ hd).mp (by rw [(L.lj _).2,e,(Group.diff _ _).mpr rfl])
    refine ⟨y,hy,?_⟩
    rw [← G.commute (show s ≤ s+1 by omega) hy,ey,(G.linear _).2,
        (G.kernel hb).mpr hk,Group.sub0]

def Degreewise (G : C.couple.Colimit (homology C).Class) : Prop :=
  ∀ s m : Int, ∀ x, Q.cut m x = x →
    (C.couple.Permanent s (put C.G s x) →
      ∃ y, Q.cut m y = y ∧ (C.F s).mem y ∧ C.d y = 0 ∧ put C.G s y = put C.G s x) ∧
    ((C.F s).mem x → C.d x = 0 →
       (G.F C.couple (s+1) (G.η s (put C.B s x)) ↔ C.couple.Boundary s (put C.G s x)))

include high in
theorem graded (G : C.couple.Colimit (homology C).Class) : Degreewise Q G :=
  fun s m x hm => ⟨graded_onto high Q s m x hm, graded_kernel G s x⟩

end RE2.Compression.FiniteTarget
