import CompositionData

/-! Graded assembly and two verified instances of Boardman 8.2. -/
namespace RE2.Composition
open RE2.Boardman

theorem delay_unbounded (M : Nat) : ∃ n, M < delay n := by
  exact ⟨(M : Int),by simp [delay]⟩

/-- Additive representatives for the three source vectors. -/
def xv (a : Rat) : V := ⟨a,0,0⟩
def yv (a : Rat) : V := ⟨0,a,0⟩
def zv (a : Rat) : V := ⟨0,0,a⟩

theorem generators (n : Int) (a : Rat) :
    E n n (xv a) = p a 0 ∧ E n (top n) (yv a) = p a 0 ∧ E n n (zv a) = p 0 a := by
  simp [E,xv,yv,zv,show top n ≠ n from Int.ne_of_gt (top_gt n)]

/-- The subscript r in Cycles represents page r+1. -/
theorem source_cycles (n : Int) (r : Nat) (a : Rat) :
    (C indexed n).Cycles n r (p a 0) ↔ a = 0 ∨ r < delay n := by
  have pos := top_gt n
  unfold Couple.Cycles
  rw [E_pair,k_pair]
  unfold C
  rw [Bars.image_iff]
  simp only [show n < n+1 ∧ n+1 ≤ top n by omega,ite_self]
  change _ ∧ (C indexed n).A (n+1) _ ∧ (C indexed n).A (n+1+r) _ ↔ _
  rw [A_pair,A_pair]
  unfold top at *
  grind

/-- The signed lift of the page differential is x ↦ y with scalar +1. -/
theorem unit_differential (n : Int) (a : Rat) :
    (C indexed n).A (top n) (p a 0) ∧
    (C indexed n).k n (E n n (xv a)) = (C indexed n).i (n+1) (top n) (p a 0) ∧
    (C indexed n).j (top n) (p a 0) = E n (top n) (yv a) := by
  have pos := top_gt n
  rw [(generators n a).1,(generators n a).2.1,A_pair,k_pair,i_pair,j_pair]
  simp [pos]

theorem real_differential (n : Int) : ¬ (C indexed n).DZero n (top n) := by
  intro h
  have pos := top_gt n
  obtain ⟨hx,ex,ey⟩ := unit_differential n 1
  obtain ⟨b,hb,ib,jb⟩ := h _ _ (E_mem n n (xv 1)) hx ex
  have zero := congrFun ib 0
  have one := congrFun (jb.trans ey) 0
  rw [(A_iff.mp hb).1,i_pair] at zero
  rw [(A_iff.mp hb).1,j_pair,(generators n 1).2.1] at one
  change _ = (0:Rat) at zero
  simp [show n < n+1 ∧ n+1 ≤ top n by omega] at zero
  simp [zero] at one

theorem only_differential {n t u : Int} (lt : t < u)
    (h : ¬ (C indexed n).DZero t u) : t = n ∧ u = top n := by
  have pos := top_gt n
  have te : n ≤ t := by
    apply Int.le_of_not_gt
    intro low
    apply h
    intro z x hz hx eq
    rw [zeroE (Or.inl low) hz,((C indexed n).lk _).1] at eq
    exact ⟨x,hx,eq.symm,rfl⟩
  have ue : u = top n := by
    apply Classical.byContradiction
    intro notTop
    apply h
    intro z x hz hx eq
    refine ⟨0,((C indexed n).groupA _).1,((C indexed n).li _ _).1,?_⟩
    rw [((C indexed n).lj _).1,(A_iff.mp hx).1,j_pair]
    simp [notTop,show u ≠ n by omega,pzero]
  refine ⟨?_,ue⟩
  apply Classical.byContradiction
  intro nt
  apply h
  intro z x hz hx eq
  have e : z = 0 := by
    obtain ⟨p',a,b⟩ := E_iff.mp hz
    have e0 : z 0 = 0 := Classical.byContradiction (fun g => by have := a g; omega)
    have e1 : z 1 = 0 := Classical.byContradiction (fun g => by have := b g; omega)
    rw [p',e0,e1,pzero]
  rw [e,((C indexed n).lk _).1] at eq
  exact ⟨x,hx,eq.symm,rfl⟩


theorem survivor (n : Int) (a : Rat) :
    (C indexed n).Permanent n (p 0 a) ∧
    ((C indexed n).Boundary n (p 0 a) ↔ a = 0) := by
  constructor
  · apply (C indexed n).kerPermanent ((E_pair _ _ _ _).mpr (by simp))
    rw [k_pair]
    simp [show ¬ n+1 ≤ n by omega,pzero]
  · constructor
    · rintro ⟨x,hx,hk,eq⟩
      have g : x 1 = 0 := ((target n).kernel hx).mpr hk
      rw [(A_iff.mp hx).1,j_pair] at eq
      simpa [g] using (congrFun eq.symm 1)
    · rintro rfl
      rw [pzero]
      exact ⟨0,((C indexed n).groupA n).1,⟨n,by omega,((C indexed n).li n n).1⟩,
        ((C indexed n).lj n).1⟩

/-- All functions with a fixed homogeneous degree automatically have
finite block support. Their evaluation at floor(m/2) is faithful. -/
def Graded (S : Source) (m : Int) (v : Int → V) : Prop :=
  ∀ n, homogeneous S n m (v n)

def delta (S : Source) (v : Int → V) (n : Int) : V := d S (v n)

theorem one_block {m : Int} {v : Int → V} (hv : Graded source m v)
    {n : Int} (hn : n ≠ m/2) : v n = 0 := by
  have h := (degree_eq _ _ _).mp (hv n)
  have ex : (v n).x = 0 := Classical.byContradiction (fun g => by have := h.1 g; omega)
  have ey : (v n).y = 0 := Classical.byContradiction (fun g => by have := h.2.1 g; omega)
  have ez : (v n).z = 0 := Classical.byContradiction (fun g => by have := h.2.2 g; omega)
  exact congrV ex ey ez

theorem differential_graded {m : Int} {v : Int → V} (hv : Graded source m v) :
    Graded source (m+1) (delta source v) := by
  intro n
  have h := (degree_eq _ _ _).mp (hv n)
  unfold delta
  rw [degree_eq,d_eq]
  simp
  grind

/-- Assemble the cycle quotient in degree m. In even degree the
representative is forced to be zero. In odd degree every scalar occurs. -/
def T (m : Int) (z : Rat) : Prop := z ≠ 0 → 2*(m/2)+1 = m

def TargetF (m s : Int) (z : Rat) : Prop := T m z ∧ (z ≠ 0 → s ≤ m/2)

def Cycles (S : Source) (m : Int) (v : Int → V) : Prop :=
  Graded S m v ∧ ∀ n, d S (v n) = 0

def project (m : Int) (v : Int → V) := (v (m/2)).z

theorem target_range (m : Int) (z : Rat) :
    T m z ↔ ∃ v, Cycles source m v ∧ project m v = z := by
  constructor
  · intro h
    let v := fun n => if n=m/2 then zv z else (0:V)
    refine ⟨v, ⟨?_,?_⟩, ?_⟩
    · intro n
      rw [degree_eq]
      by_cases e : n = m/2
      · subst n
        simp [v,zv]
        exact h
      · simp only [v, ite_eq_right e]
        change ((0:Rat) ≠ 0 → _) ∧ ((0:Rat) ≠ 0 → _) ∧ ((0:Rat) ≠ 0 → _)
        simp
    · intro n
      rw [d_eq]
      by_cases e : n = m/2
      · simp only [v, ite_eq_left e]; rfl
      · simp only [v, ite_eq_right e]; rfl
    · simp [project,v,zv]
  · rintro ⟨v,hv,rfl⟩
    exact ((degree_eq _ _ _).mp (hv.1 (m/2))).2.2

theorem graded_boundaries {m : Int} {v w : Int → V} (hv : Cycles source m v)
    (hw : Cycles source m w) :
    project m v = project m w ↔
      ∃ a, Graded source (m-1) a ∧ ∀ n, d source (a n) = v n - w n := by
  constructor
  · intro h
    let a := fun n => xv ((v n).y-(w n).y)
    refine ⟨a,?_,?_⟩
    · intro n
      have g := ((degree_eq _ _ _).mp (hv.1 n)).2.1
      have f := ((degree_eq _ _ _).mp (hw.1 n)).2.1
      rw [degree_eq]
      simp [a,xv,Group.diff]
      grind
    · intro n
      have q : (v n).z = (w n).z := by
        by_cases e : n = m/2
        · subst n; exact h
        · rw [one_block hv.1 e,one_block hw.1 e]
      have g := (hv.2 n).trans (hw.2 n).symm
      rw [d_eq,d_eq] at g
      rw [d_eq]
      exact congrV ((Group.diff (v n).x (w n).x).mpr (congrArg V.y g)).symm rfl
        ((Group.diff _ _).mpr q).symm
  · rintro ⟨a,_,h⟩
    exact (target_quotient (hv.2 _) (hw.2 _)).mpr ⟨_,h (m/2)⟩

theorem induced_filtration (m s : Int) (z : Rat) :
    TargetF m s z ↔
      ∃ v, Cycles source m v ∧ (∀ n, F source n s (v n)) ∧ project m v = z := by
  constructor
  · rintro ⟨h,g⟩
    obtain ⟨v,hv,e⟩ := (target_range _ _).mp h
    let w := fun n => zv ((v n).z)
    refine ⟨w,⟨?_,fun n => by rw [d_eq]; rfl⟩,?_,e⟩
    · intro n
      rw [degree_eq]
      simp [w,zv]
      exact ((degree_eq _ _ _).mp (hv.1 n)).2.2
    · intro n
      rw [F_eq]
      simp [w,zv]
      by_cases en : n = m/2
      · subst n; rw [← e] at g; exact g
      · rw [one_block hv.1 en]
        exact fun ne => False.elim (ne rfl)
  · rintro ⟨v,hv,hf,rfl⟩
    exact ⟨(target_range _ _).mpr ⟨v,hv,rfl⟩, ((F_eq _ _ _).mp (hf (m/2))).2.2⟩


/-- Restrict cycles at infinity to the image of the m-homogeneous
first-page classes. This retains the grading of the source complex. -/
def GradedPermanent (S : Source) (P : Indexed) (m s : Int) (x : W) : Prop :=
  (C P (m/2)).Permanent s x ∧
    ∃ v, homogeneous S (m/2) m v ∧ F S (m/2) s v ∧ E (m/2) s v = x

theorem permanent_slice (m s : Int) (x : W) :
    GradedPermanent source indexed m s x ↔
      (C indexed (m/2)).Permanent s x ∧ (x ≠ 0 → 2*(m/2)+1 = m) := by
  let n := m/2
  have pos := top_gt n
  have kill (hx : (C indexed n).Permanent s x) (h : s=n) : x 0 = 0 := by
    have q := zeroImage (n := n) (s := s+1) (r := (top n-s).toNat)
      (by omega) (hx.2 _)
    change (C indexed n).k s x = 0 at q
    rw [(E_iff.mp hx.1).1,k_pair] at q
    have e := congrFun q 0
    change _ = (0:Rat) at e
    simpa [show n < s+1 ∧ s+1 ≤ top n by omega] using e
  constructor
  · rintro ⟨hx,v,hv,_,e⟩
    refine ⟨hx,fun ne => ?_⟩
    change E n s v = x at e
    rw [degree_eq] at hv
    apply Classical.byContradiction
    intro even
    have y : v.y = 0 := Classical.byContradiction (fun g => even (hv.2.1 g))
    have z : v.z = 0 := Classical.byContradiction (fun g => even (hv.2.2 g))
    apply ne
    by_cases h : s=n
    · have h0 := kill hx h
      rw [← e] at h0 ⊢
      simp [E,h] at h0
      simp [E,h,h0,z,pzero]
    · rw [← e]
      simp [E,h,y,pzero]
  · rintro ⟨hx,g⟩
    refine ⟨hx,?_⟩
    by_cases ex : x = 0
    · refine ⟨zv 0,?_,?_,?_⟩
      · simp [degree_eq,zv]
      · simp [F_eq,zv]
      · simp [ex,E,zv,pzero]
    have odd := g ex
    obtain ⟨v,hv,e⟩ := E_surj hx.1
    refine ⟨⟨0,v.y,v.z⟩,?_,?_,?_⟩
    · simp [degree_eq,odd]
    · rw [F_eq] at hv ⊢
      exact ⟨fun ne => False.elim (ne rfl),hv.2⟩
    · change E n s v = x at e
      change E n s _ = x
      by_cases h : s = n
      · have h0 := kill hx h
        rw [← e] at h0 ⊢
        simp [E,h] at h0
        simp [E,h,h0]
      · rw [← e]
        simp [E,h]

structure DegreeComparison (S : Source) (P : Indexed) (m s : Int) where
  rel : Rat → W → Prop
  sub : ∀ {x y a b}, rel x a → rel y b → rel (x-y) (a-b)
  left : ∀ z, TargetF m s z ↔ ∃ x, rel z x
  right : ∀ x, GradedPermanent S P m s x ↔ ∃ z, rel z x
  null : ∀ {z x}, rel z x →
    (TargetF m (s+1) z ↔ (C P (m/2)).Boundary s x)

structure DegreeStrong (S : Source) (P : Indexed) (m : Int) : Prop where
  closed : ∀ s, Closed (TargetF m s)
  decreasing : ∀ {s t z}, s ≤ t → TargetF m t z → TargetF m s z
  exhaustive : ∀ z, T m z → ∃ s, TargetF m s z
  separated : Couple.Hausdorff (TargetF m)
  complete : Couple.Complete (TargetF m)
  graded : ∀ s, Nonempty (DegreeComparison S P m s)

theorem assemble (m : Int)
    (block : (C indexed (m/2)).Strong ((target (m/2)).F (C indexed (m/2)))) :
    DegreeStrong source indexed m := by
  let n := m/2
  let c := C indexed n
  have eq (odd : 2*(m/2)+1 = m) :
      TargetF m = (target n).F c := by
    funext s z
    apply propext
    rw [target_F]
    simp [TargetF,T,odd,n]
  refine ⟨?_,?_,?_,?_,?_,?_⟩
  · intro s
    by_cases odd : 2*(m/2)+1=m
    · rw [eq odd]; exact block.closed _
    · have e : TargetF m s = fun z => z = 0 := by
        funext z
        apply propext
        simp [TargetF,T,odd]
        grind
      rw [e]
      exact ⟨rfl,fun g h => (Group.diff _ _).mpr (g.trans h.symm)⟩
  · exact fun h g => ⟨g.1,fun ne => Int.le_trans h (g.2 ne)⟩
  · exact fun _ h => ⟨n,h,fun _ => Int.le_refl _⟩
  · intro z hz
    exact block.separated z (fun s => (target_F _ _ _).mpr (hz s).2)
  · intro x hx
    by_cases odd : 2*(m/2)+1=m
    · rw [eq odd] at hx ⊢
      exact block.complete x hx
    · have h (k : Nat) : x k = x 0 := by
        induction k with
        | zero => rfl
        | succ k ih =>
          have g : x k - x (k+1) = 0 :=
            Classical.byContradiction (fun ne => odd ((hx k).1 ne))
          exact ((Group.diff _ _).mp g).symm.trans ih
      exact ⟨x 0,fun k => by rw [h k,(Group.diff _ _).mpr rfl]; simp [TargetF,T]⟩
  · intro s
    by_cases odd : 2*(m/2)+1=m
    · obtain ⟨H'⟩ := block.graded s
      refine ⟨⟨H'.rel,H'.sub,?_,?_,?_⟩⟩
      · rw [eq odd]; exact H'.left
      · intro x
        rw [permanent_slice]
        simp only [odd,imp_true_iff,and_true]
        exact H'.right x
      · rw [eq odd]; exact H'.null
    · refine ⟨⟨fun z x => z=0 ∧ x=0, ?_, ?_, ?_, ?_⟩⟩
      · rintro _ _ _ _ ⟨rfl,rfl⟩ ⟨rfl,rfl⟩
        exact ⟨Group.sub0 _,Group.sub0 _⟩
      · intro z
        simp [TargetF,T,odd]
        grind
      · intro x
        rw [permanent_slice]
        have zero := c.kerPermanent (c.groupE s).1 (c.lk s).1
        constructor
        · intro h
          exact ⟨0,rfl,Classical.byContradiction (fun ne => odd (h.2 ne))⟩
        · rintro ⟨_,_,rfl⟩
          exact ⟨zero,fun ne => False.elim (ne rfl)⟩
      · rintro _ _ ⟨rfl,rfl⟩
        exact iff_of_true (by simp [TargetF,T])
          ⟨0,(c.groupA s).1,⟨s,by omega,(c.li s s).1⟩,(c.lj s).1⟩


/-- The arrow out of the selected homogeneous degree cannot introduce
a contribution from another block. This applies also at negative degrees. -/
theorem derivative_support {m : Int} {v : Int → V} (hv : Graded source m v)
    {n : Int} (hn : n ≠ m/2 ∨ n ≠ (m+1)/2) : delta source v n = 0 := by
  rcases hn with h | h
  · unfold delta
    rw [one_block hv h,d_eq]
    rfl
  · exact one_block (differential_graded hv) h

/-- All premises linking the filtered complex to the *same* exact couple
and its target. The two quotient presentations use the actual differential. -/
structure Identification (S : Source) (P : Indexed) : Prop where
  decoding : ∀ n, decodes P n
  differential : Linear (d S)
  square : ∀ v, d S (d S v) = 0
  closed : ∀ n s, Closed (F S n s)
  descending : ∀ n s t v, s ≤ t → F S n t v → F S n s v
  filtered : ∀ n s v, F S n s v → F S n (s+1) (d S v)
  homogeneous : ∀ m v, Graded S m v → Graded S (m+1) (delta S v)
  support : ∀ m v, Graded S m v → ∀ n, n ≠ m/2 → v n = 0
  adjacent : ∀ m v, Graded S m v →
    ∀ n, n ≠ m/2 ∨ n ≠ (m+1)/2 → delta S v n = 0
  linearA : ∀ n s, Linear (H n s)
  linearE : ∀ n s, Linear (E n s)
  A : ∀ n s x, (C P n).A s x ↔ ∃ v, cycle S n s v ∧ H n s v = x
  E1 : ∀ n s x, (C P n).E s x ↔ ∃ v, F S n s v ∧ E n s v = x
  quotientA : ∀ n s v w, cycle S n s v → cycle S n s w →
    (H n s v = H n s w ↔ ∃ a, F S n s a ∧ d S a = v-w)
  quotientE : ∀ n s v w, F S n s v → F S n s w →
    (E n s v = E n s w ↔ F S n (s+1) (v-w))
  i : ∀ n s t v, s ≤ t → cycle S n t v → (C P n).i s t (H n t v) = H n s v
  j : ∀ n s v, cycle S n s v → (C P n).j s (H n s v) = E n s v
  k : ∀ n s v, F S n s v → (C P n).k s (E n s v) = H n (s+1) (d S v)
  targetF : ∀ n s z, (target n).F (C indexed n) s z ↔ (z ≠ 0 → s ≤ n)
  comparison : ∀ n s v, (target n).η s (H n s v) = v.z
  range : ∀ m z, T m z ↔ ∃ v, Cycles S m v ∧ project m v = z
  boundaries : ∀ m v w, Cycles S m v → Cycles S m w →
    (project m v = project m w ↔ ∃ a, Graded S (m-1) a ∧ ∀ n, d S (a n) = v n - w n)
  filtration : ∀ m s z, TargetF m s z ↔
    ∃ v, Cycles S m v ∧ (∀ n, F S n s (v n)) ∧ project m v = z

theorem identification : Identification source indexed where
  decoding := all_bars
  differential := by
    constructor
    · rw [d_eq]; rfl
    · intro a b
      rw [d_eq,d_eq,d_eq]
      exact congrV (Group.sub0 _).symm rfl (Group.sub0 _).symm
  square := fun v => by rw [d_eq,d_eq]; rfl
  closed := subgroups
  descending := fun _ _ _ _ => descending
  filtered := fun n s _ => filtered n s
  homogeneous := fun _ _ => differential_graded
  support := fun _ _ hv _ => one_block hv
  adjacent := fun _ _ hv _ => derivative_support hv
  linearA := H_linear
  linearE := E_linear
  A := fun _ _ _ => ⟨H_surj,by rintro ⟨_,h,rfl⟩; exact H_mem h⟩
  E1 := fun _ _ _ => ⟨E_surj,by rintro ⟨_,_,rfl⟩; exact E_mem _ _ _⟩
  quotientA := fun _ _ _ _ => H_quotient
  quotientE := fun _ _ _ _ => E_quotient
  i := fun _ _ _ _ => induced_i
  j := fun _ _ _ => induced_j
  k := fun _ _ _ => induced_k
  targetF := target_F
  comparison := fun _ _ _ => rfl
  range := target_range
  boundaries := fun _ _ _ => graded_boundaries
  filtration := induced_filtration

inductive Route where
  | direct
  | crossing
  deriving DecidableEq

def routeProof (r : Route) (n : Int) : Prop :=
  match r with
  | .direct => ∀ s, Couple.RZero ((C indexed n).Double s)
  | .crossing => ∀ t u, t ≤ -1 → 2 ≤ u → (C indexed n).DZero t u

theorem routeSound {r : Route} {n : Int} (h : routeProof r n) : (C indexed n).WZero := by
  cases r with
  | crossing => exact (C indexed n).crossingW ⟨-1,2,by decide,h⟩
  | direct =>
    intro s y hy
    obtain ⟨b,hb,db⟩ := h s y hy
    let c := C indexed n
    exact ⟨s,by omega,b,hb,fun r => (db r).trans (c.idI (c.imMem (hy r).1)).symm⟩

theorem routes (r : Route) (n : Int) : routeProof r n := by
  cases r with
  | crossing => exact uniformCrossing n
  | direct => exact innerZero n

structure Verified (S : Source) (P : Indexed) (direction rule : String) (route : Route) : Prop where
  subject : S = source ∧ P = indexed
  request : direction = "colimit" ∧ rule = "8.2"
  identification : Identification S P
  noUniformPage : ∀ M : Nat, ∃ n, M < delay n ∧ ¬ (C P n).DZero n (top n)
  differential : ∀ n t u, t < u → ¬ (C P n).DZero t u → t = n ∧ u = top n
  sign : ∀ n a, (C P n).A (top n) (p a 0) ∧
    (C P n).k n (E n n (xv a)) = (C P n).i (n+1) (top n) (p a 0) ∧
    (C P n).j (top n) (p a 0) = E n (top n) (yv a)
  cycles : ∀ n r a, (C P n).Cycles n r (p a 0) ↔ a = 0 ∨ r < delay n
  survivor : ∀ n a, (C P n).Permanent n (p 0 a) ∧ ((C P n).Boundary n (p 0 a) ↔ a = 0)
  conditional : ∀ n, (C P n).LimZero ∧ (C P n).RLimZero
  re : ∀ n, (C P n).REZero
  method : ∀ n, routeProof route n
  obstruction : ∀ n, (C P n).WZero
  convergence : ∀ m, DegreeStrong S P m

theorem certified (r : Route) : Verified source indexed "colimit" "8.2" r where
  subject := ⟨rfl,rfl⟩
  request := ⟨rfl,rfl⟩
  identification := identification
  noUniformPage := fun M => by
    obtain ⟨n,h⟩ := delay_unbounded M
    exact ⟨n,h,real_differential n⟩
  differential := fun _ _ _ => only_differential
  sign := unit_differential
  cycles := source_cycles
  survivor := survivor
  conditional := conditional
  re := reZero
  method := routes r
  obstruction := fun n => routeSound (routes r n)
  convergence := fun m => assemble m
    ((C indexed (m/2)).boardman_strong_convergence (.colimit (target _))
      (conditional _) (reZero _) (routeSound (routes r _)))

end RE2.Composition
