import Boardman

/-!
The integral-index family as a graded filtered rational complex. Its
two-coordinate presentation at each degree pair uses Boardman's exact
couple of intervals. Degreewise assembly is essential for completion.
-/
namespace RE2.Composition
open RE2.Boardman

instance : Group Rat where
  diff := by intros; grind
  sub0 := by intros; grind
  swap := by intros; grind
  exch := by intros; grind

structure V where
  x : Rat
  y : Rat
  z : Rat
  deriving DecidableEq

theorem congrV {a b c d e f : Rat} (h : a = d) (g : b = e) (j : c = f) :
    V.mk a b c = V.mk d e f := by cases h; cases g; cases j; rfl

instance : Group V where
  zero := ⟨0,0,0⟩
  sub a b := ⟨a.x-b.x,a.y-b.y,a.z-b.z⟩
  diff := by
    rintro ⟨a,b,c⟩ ⟨x,y,z⟩
    change (V.mk (a-x) (b-y) (c-z) = V.mk 0 0 0 ↔ _)
    simp [Group.diff]
  sub0 := by rintro ⟨a,b,c⟩; exact congrV (Group.sub0 a) (Group.sub0 b) (Group.sub0 c)
  swap := by
    rintro ⟨a,b,c⟩ ⟨x,y,z⟩
    exact congrV (Group.swap a x) (Group.swap b y) (Group.swap c z)
  exch a b c d := congrV (Group.exch a.x b.x c.x d.x) (Group.exch a.y b.y c.y d.y)
                                 (Group.exch a.z b.z c.z d.z)


abbrev Triple := Int × Int × Int

/-- Order is x, y, z. Matrix triples are output rows, so d(x)=y has
its 1 in the second row, first column. Levels use 1, n, |n|. -/
structure Source where
  model : String
  coefficients : String
  domain : String
  grading : String
  filtration : String
  basis : String × String × String
  degrees : (Int × Int) × (Int × Int) × (Int × Int)
  levels : Triple × Triple × Triple
  differential : Triple × Triple × Triple
  deriving DecidableEq

def source : Source :=
  ⟨"nonuniform_blocks_v1","Q","Z","cohomological","decreasing",("x","y","z"),
   ((0,2),(1,2),(1,2)),((0,1,0),(1,1,1),(0,1,0)),((0,0,0),(1,0,0),(0,0,0))⟩

def row (r : Triple) (v : V) : Rat :=
  (r.1 : Rat) * v.x + (r.2.1 : Rat) * v.y + (r.2.2 : Rat) * v.z

def d (S : Source) (v : V) : V :=
  ⟨row S.differential.1 v, row S.differential.2.1 v, row S.differential.2.2 v⟩

def deg (r : Int × Int) (n : Int) := r.1 + r.2*n
def weight (r : Triple) (n : Int) := r.1 + r.2.1*n + r.2.2*(n.natAbs : Int)

def homogeneous (S : Source) (n m : Int) (v : V) : Prop :=
  (v.x ≠ 0 → deg S.degrees.1 n = m) ∧ (v.y ≠ 0 → deg S.degrees.2.1 n = m) ∧
  (v.z ≠ 0 → deg S.degrees.2.2 n = m)

def F (S : Source) (n s : Int) (v : V) : Prop :=
  (v.x ≠ 0 → s ≤ weight S.levels.1 n) ∧ (v.y ≠ 0 → s ≤ weight S.levels.2.1 n) ∧
  (v.z ≠ 0 → s ≤ weight S.levels.2.2 n)

def delay (n : Int) : Nat := n.natAbs + 1
def top (n : Int) : Int := n + delay n

theorem top_gt (n : Int) : n < top n := by unfold top delay; omega

theorem d_eq (v : V) : d source v = ⟨0,v.x,0⟩ := by
  simp [d,source,row,Rat.add_zero,Rat.one_mul]

theorem F_eq (n s : Int) (v : V) : F source n s v ↔
    (v.x ≠ 0 → s ≤ n) ∧ (v.y ≠ 0 → s ≤ top n) ∧ (v.z ≠ 0 → s ≤ n) := by
  have e : 1 + n + (n.natAbs : Int) = top n := by unfold top delay; omega
  simp [F,source,weight,e]

theorem degree_eq (n m : Int) (v : V) : homogeneous source n m v ↔
    (v.x ≠ 0 → 2*n = m) ∧ (v.y ≠ 0 → 2*n+1 = m) ∧ (v.z ≠ 0 → 2*n+1 = m) := by
  simp [homogeneous,source,deg,show 1+2*n = 2*n+1 by omega]

/-- Every block has one finite interval and one left ray. -/
structure Bar where
  coefficients : String
  domain : String
  degree : Triple
  left : Option Triple
  right : Triple
  deriving DecidableEq

structure Indexed where
  grading : String
  posPair : Bar
  posSurvivor : Bar
  negPair : Bar
  negSurvivor : Bar
  deriving DecidableEq

def indexed : Indexed :=
  ⟨"cohomological",
   ⟨"Q","N",(1,2,0),some (1,1,0),(1,2,0)⟩, ⟨"Q","N",(1,2,0),none,(0,1,0)⟩,
   ⟨"Q","N",(-1,-2,0),some (0,-1,0),(1,0,0)⟩, ⟨"Q","N",(-1,-2,0),none,(-1,-1,0)⟩⟩

def value (p : Triple) (k : Int) := p.1 + p.2.1*k + p.2.2*k*k
def index (n : Int) := if 0 ≤ n then n else -n-1
def pairBar (P : Indexed) (n : Int) := if 0 ≤ n then P.posPair else P.negPair
def rayBar (P : Indexed) (n : Int) := if 0 ≤ n then P.posSurvivor else P.negSurvivor

def decodes (P : Indexed) (n : Int) : Prop :=
  let a := pairBar P n
  let b := rayBar P n
  let k := index n
  0 ≤ k ∧ value a.degree k = 2*n+1 ∧ value b.degree k = 2*n+1 ∧
    a.left.map (fun p => value p k) = some (n+1) ∧ value a.right k = top n ∧
    b.left = none ∧ value b.right k = n

theorem all_bars (n : Int) : decodes indexed n := by
  by_cases h : 0 ≤ n <;>
    simp [decodes,pairBar,rayBar,index,h,indexed,value,top,delay] <;> omega


/-- The selected two bars are coordinates 0 and 1 of the ambient direct
sum. Higher coordinates have empty interval [1,0]. -/
def family (P : Indexed) (n : Int) : Bars.Family :=
  Bars.intervals
    (fun j => if j = 0 then (pairBar P n).left.map (fun p => value p (index n))
              else if j = 1 then (rayBar P n).left.map (fun p => value p (index n))
              else some 1)
    (fun j => if j = 0 then some (value (pairBar P n).right (index n))
              else if j = 1 then some (value (rayBar P n).right (index n))
              else some 0)

noncomputable def C (P : Indexed) (n : Int) := Bars.couple (family P n) Rat

abbrev W := Nat → Rat

def p (a b : Rat) : W := fun j => if j = 0 then a else if j = 1 then b else 0
@[simp] theorem p0 (a b : Rat) : p a b 0 = a := rfl
@[simp] theorem p1 (a b : Rat) : p a b 1 = b := rfl
theorem pzero : p 0 0 = 0 := by funext j; change p 0 0 j = 0; simp [p]
theorem p_eq {a b c d : Rat} : p a b = p c d ↔ a = c ∧ b = d := by
  constructor
  · intro h
    exact ⟨congrFun h 0, congrFun h 1⟩
  · rintro ⟨rfl,rfl⟩
    rfl

theorem alive (n s : Int) (j : Nat) :
    (family indexed n).alive s j ↔
      (j = 0 ∧ n < s ∧ s ≤ top n) ∨ (j = 1 ∧ s ≤ n) := by
  obtain ⟨_,_,_,hl,hr,ll,rr⟩ := all_bars n
  unfold family Bars.intervals
  simp only [hl,hr,ll,rr,Option.map_none]
  by_cases a : j = 0
  · simp [a]; omega
  by_cases b : j = 1
  · simp [b]
  · simp [a,b]; omega

theorem edge (n s : Int) (j : Nat) :
    Bars.Edge (family indexed n) s j ↔
      (j = 0 ∧ (s = n ∨ s = top n)) ∨ (j = 1 ∧ s = n) := by
  unfold Bars.Edge
  rw [alive, alive]
  have := top_gt n
  omega

theorem pair_mem (P : Nat → Prop) (a b : Rat) :
    Bars.Sum P (p a b) ↔ (a ≠ 0 → P 0) ∧ (b ≠ 0 → P 1) := by
  constructor
  · intro h
    exact ⟨h.2 0,h.2 1⟩
  · rintro ⟨ha,hb⟩
    refine ⟨⟨2, fun j hj => by simp [p,show j ≠ 0 by omega,show j ≠ 1 by omega]⟩, ?_⟩
    intro j ne
    by_cases h : j = 0
    · subst j; exact ha ne
    by_cases g : j = 1
    · subst j; exact hb ne
    exact False.elim (ne (by simp [p,h,g]))

theorem A_pair (n s : Int) (a b : Rat) :
    (C indexed n).A s (p a b) ↔
      (a ≠ 0 → n < s ∧ s ≤ top n) ∧ (b ≠ 0 → s ≤ n) := by
  change Bars.Sum _ _ ↔ _
  rw [pair_mem,alive,alive]
  simp

theorem E_pair (n s : Int) (a b : Rat) :
    (C indexed n).E s (p a b) ↔
      (a ≠ 0 → s = n ∨ s = top n) ∧ (b ≠ 0 → s = n) := by
  change Bars.Sum _ _ ↔ _
  rw [pair_mem,edge,edge]
  simp

theorem is_pair {P : Nat → Prop} {x : W} (hx : Bars.Sum P x)
    (two : ∀ j, P j → j = 0 ∨ j = 1) : x = p (x 0) (x 1) := by
  funext j
  by_cases e : j = 0
  · subst j; rfl
  by_cases f : j = 1
  · subst j; rfl
  have g : x j = 0 := Classical.byContradiction
    (fun ne => (two j (hx.2 j ne)).elim e f)
  simp [p,e,f,g]

theorem A_iff {n s : Int} {x : W} : (C indexed n).A s x ↔
    x = p (x 0) (x 1) ∧ (x 0 ≠ 0 → n < s ∧ s ≤ top n) ∧ (x 1 ≠ 0 → s ≤ n) := by
  constructor
  · intro h
    have e := is_pair (P := (family indexed n).alive s) h
      (fun j hj => by rw [alive] at hj; omega)
    exact ⟨e, (A_pair _ _ _ _).mp (e ▸ h)⟩
  · rintro ⟨e,h⟩
    exact e.symm ▸ (A_pair _ _ _ _).mpr h

theorem E_iff {n s : Int} {x : W} : (C indexed n).E s x ↔
    x = p (x 0) (x 1) ∧ (x 0 ≠ 0 → s = n ∨ s = top n) ∧ (x 1 ≠ 0 → s = n) := by
  constructor
  · intro h
    have e := is_pair (P := Bars.Edge (family indexed n) s) h
      (fun j hj => by rw [edge] at hj; omega)
    exact ⟨e, (E_pair _ _ _ _).mp (e ▸ h)⟩
  · rintro ⟨e,h⟩
    exact e.symm ▸ (E_pair _ _ _ _).mpr h


/-- Cohomology and first-page representatives in the two coordinates. -/
def H (n s : Int) (v : V) := p (if n < s then v.y else 0) v.z
def E (n s : Int) (v : V) := p (if s = n then v.x else if s = top n then v.y else 0)
                              (if s = n then v.z else 0)

def cycle (S : Source) (n s : Int) (v : V) := F S n s v ∧ d S v = 0

theorem cycle_iff (n s : Int) (v : V) : cycle source n s v ↔
    v.x = 0 ∧ (v.y ≠ 0 → s ≤ top n) ∧ (v.z ≠ 0 → s ≤ n) := by
  unfold cycle
  rw [F_eq,d_eq]
  change _ ∧ V.mk _ _ _ = V.mk 0 0 0 ↔ _
  simp only [V.mk.injEq]
  grind

theorem filtered (n s : Int) {v : V} (h : F source n s v) :
    F source n (s+1) (d source v) := by
  rw [F_eq,d_eq]
  have := top_gt n
  rw [F_eq] at h
  simp
  grind

theorem H_mem {n s : Int} {v : V} (h : cycle source n s v) :
    (C indexed n).A s (H n s v) := by
  rw [cycle_iff] at h
  unfold H
  rw [A_pair]
  grind

theorem E_mem (n s : Int) (v : V) : (C indexed n).E s (E n s v) := by
  unfold E
  rw [E_pair]
  grind

theorem H_surj {n s : Int} {x : W} (h : (C indexed n).A s x) :
    ∃ v, cycle source n s v ∧ H n s v = x := by
  obtain ⟨e, ha, hb⟩ := A_iff.mp h
  refine ⟨⟨0,x 0,x 1⟩, (cycle_iff _ _ _).mpr ⟨rfl, fun ne => (ha ne).2,hb⟩, ?_⟩
  apply Eq.trans _ e.symm
  unfold H
  rw [p_eq]
  simp only
  grind

theorem E_surj {n s : Int} {x : W} (h : (C indexed n).E s x) :
    ∃ v, F source n s v ∧ E n s v = x := by
  obtain ⟨e, ha, hb⟩ := E_iff.mp h
  have := top_gt n
  refine ⟨⟨if s = n then x 0 else 0, if s = top n then x 0 else 0,x 1⟩, ?_, ?_⟩
  · rw [F_eq]
    simp only
    grind
  · apply Eq.trans _ e.symm
    unfold E
    rw [p_eq]
    simp only
    grind

theorem H_quotient {n s : Int} {v w : V} (hv : cycle source n s v) (hw : cycle source n s w) :
    H n s v = H n s w ↔ ∃ a, F source n s a ∧ d source a = v-w := by
  rw [cycle_iff] at hv hw
  unfold H
  rw [p_eq]
  constructor
  · rintro ⟨h,g⟩
    refine ⟨⟨v.y-w.y,0,0⟩, ?_, ?_⟩
    · rw [F_eq]
      simp only [ne_eq,Group.diff]
      grind
    · rw [d_eq]
      exact congrV ((Group.diff _ _).mpr (hv.1.trans hw.1.symm)).symm rfl
        ((Group.diff _ _).mpr g).symm
  · rintro ⟨a,ha,e⟩
    rw [F_eq] at ha
    rw [d_eq] at e
    have y : a.x = v.y-w.y := congrArg V.y e
    have z : 0 = v.z-w.z := congrArg V.z e
    refine ⟨?_,(Group.diff _ _).mp z.symm⟩
    by_cases h : n < s
    · have ax : a.x = 0 := Classical.byContradiction (fun g => (Int.not_le.mpr h) (ha.1 g))
      simp [h,(Group.diff _ _).mp (y.symm.trans ax)]
    · simp [h]

theorem E_quotient {n s : Int} {v w : V} (hv : F source n s v) (hw : F source n s w) :
    E n s v = E n s w ↔ F source n (s+1) (v-w) := by
  rw [F_eq] at hv hw
  unfold E
  rw [p_eq,F_eq]
  change _ ↔ (v.x-w.x ≠ 0 → _) ∧ (v.y-w.y ≠ 0 → _) ∧ (v.z-w.z ≠ 0 → _)
  simp only [ne_eq,Group.diff]
  have := top_gt n
  grind


theorem p_sub (a b c d : Rat) : p a b - p c d = p (a-c) (b-d) := by
  funext j
  change p a b j - p c d j = _
  unfold p
  split
  · rfl
  · split
    · rfl
    · exact Group.sub0 0

theorem H_linear (n s : Int) : Linear (H n s) := by
  constructor
  · change p (if n < s then 0 else 0) 0 = 0
    simp [pzero]
  · intro v w
    unfold H
    rw [p_sub,p_eq]
    change (if n < s then v.y-w.y else 0) = _ ∧ v.z-w.z = _
    split <;> simp [Group.sub0]

theorem E_linear (n s : Int) : Linear (E n s) := by
  constructor
  · change p (if s = n then 0 else if s = top n then 0 else 0) (if s=n then 0 else 0) = 0
    simp [pzero]
  · intro v w
    unfold E
    rw [p_sub,p_eq]
    change (if s=n then v.x-w.x else if s=top n then v.y-w.y else 0) = _ ∧
      (if s=n then v.z-w.z else 0) = _
    by_cases h : s = n
    · simp [h]
    · by_cases g : s = top n <;> simp [h,g,Group.sub0] <;> grind

theorem keep_p (P : Nat → Prop) (a b : Rat) [Decidable (P 0)] [Decidable (P 1)] :
    Bars.keep P (p a b) = p (if P 0 then a else 0) (if P 1 then b else 0) := by
  classical
  funext j
  by_cases e : j = 0
  · subst j; simp [Bars.keep]
  by_cases f : j = 1
  · subst j; simp [Bars.keep]
  simp [Bars.keep,p,e,f]

theorem i_pair (n s t : Int) (a b : Rat) :
    (C indexed n).i s t (p a b) =
    p (if n < s ∧ s ≤ top n then a else 0) (if s ≤ n then b else 0) := by
  classical
  change Bars.keep _ _ = _
  rw [keep_p]
  simp [alive]

theorem j_pair (n s : Int) (a b : Rat) :
    (C indexed n).j s (p a b) =
    p (if s = n ∨ s = top n then a else 0) (if s = n then b else 0) := by
  classical
  change Bars.keep _ _ = _
  rw [keep_p]
  simp [edge]

theorem k_pair (n s : Int) (a b : Rat) :
    (C indexed n).k s (p a b) =
    p (if n < s+1 ∧ s+1 ≤ top n then a else 0) (if s+1 ≤ n then b else 0) :=
  i_pair n (s+1) (s+1) a b

theorem induced_i {n s t : Int} {v : V} (h : s ≤ t) (hv : cycle source n t v) :
    (C indexed n).i s t (H n t v) = H n s v := by
  unfold H
  rw [i_pair,p_eq]
  rw [cycle_iff] at hv
  grind

theorem induced_j {n s : Int} {v : V} (hv : cycle source n s v) :
    (C indexed n).j s (H n s v) = E n s v := by
  unfold H E
  rw [j_pair,p_eq]
  rw [cycle_iff] at hv
  have := top_gt n
  grind

theorem induced_k {n s : Int} {v : V} (hv : F source n s v) :
    (C indexed n).k s (E n s v) = H n (s+1) (d source v) := by
  unfold H E
  rw [k_pair,d_eq,p_eq]
  rw [F_eq] at hv
  have := top_gt n
  simp only
  grind


/-- The survivor coordinate is the quotient by unfiltered boundaries. -/
theorem target_quotient {v w : V} (hv : d source v = 0) (hw : d source w = 0) :
    v.z = w.z ↔ ∃ a, d source a = v-w := by
  rw [d_eq] at hv hw
  constructor
  · intro h
    refine ⟨⟨v.y-w.y,0,0⟩, ?_⟩
    rw [d_eq]
    exact congrV ((Group.diff v.x w.x).mpr (congrArg V.y (hv.trans hw.symm))).symm
      rfl ((Group.diff _ _).mpr h).symm
  · rintro ⟨a,e⟩
    rw [d_eq] at e
    exact (Group.diff _ _).mp (congrArg V.z e.symm)

noncomputable def target (n : Int) : (C indexed n).Colimit Rat where
  η _ x := x 1
  linear _ := ⟨rfl,fun _ _ => rfl⟩
  commute := by
    intro s t x st hx
    obtain ⟨v,hv,rfl⟩ := H_surj hx
    rw [induced_i st hv]
    rfl
  exhaustive := by
    intro z
    exact ⟨n,p 0 z,(A_pair _ _ _ _).mpr (by simp),rfl⟩
  kernel := by
    intro s x hx
    obtain ⟨v,hv,rfl⟩ := H_surj hx
    constructor
    · intro h
      refine ⟨min n s, by omega, ?_⟩
      rw [induced_i (by omega) hv]
      change v.z = 0 at h
      simp [H,show ¬ n < min n s by omega,h,pzero]
    · rintro ⟨t,ht,e⟩
      rw [induced_i ht hv] at e
      exact congrFun e 1

theorem target_F (n s : Int) (z : Rat) :
    (target n).F (C indexed n) s z ↔ (z ≠ 0 → s ≤ n) := by
  constructor
  · rintro ⟨a,h,rfl⟩
    exact (A_iff.mp h).2.2
  · intro h
    exact ⟨p 0 z,(A_pair _ _ _ _).mpr ⟨fun ne => False.elim (ne rfl),h⟩,rfl⟩

theorem zeroA {n s : Int} (hs : top n < s) {x : W} (hx : (C indexed n).A s x) :
    x = 0 := by
  obtain ⟨e,g,h⟩ := A_iff.mp hx
  have := top_gt n
  have a : x 0 = 0 := Classical.byContradiction (fun ne => by have := g ne; omega)
  have b : x 1 = 0 := Classical.byContradiction (fun ne => by have := h ne; omega)
  rw [e,a,b,pzero]

theorem zeroE {n s : Int} (hs : s < n ∨ top n < s) {x : W}
    (hx : (C indexed n).E s x) : x = 0 := by
  obtain ⟨e,g,h⟩ := E_iff.mp hx
  have := top_gt n
  have a : x 0 = 0 := Classical.byContradiction (fun ne => by have := g ne; omega)
  have b : x 1 = 0 := Classical.byContradiction (fun ne => by have := h ne; omega)
  rw [e,a,b,pzero]

theorem zeroImage {n s : Int} {r : Nat} (h : top n < s+r) {x : W}
    (hx : (C indexed n).Im s r x) : x = 0 := by
  obtain ⟨y,hy,rfl⟩ := hx
  rw [zeroA h hy]
  exact ((C indexed n).li _ _).1

theorem exits (n : Int) : (C indexed n).Exiting :=
  ⟨top n+1,fun _ h _ hx => zeroE (by omega) hx⟩

theorem conditional (n : Int) : (C indexed n).Conditional (.colimit (target n)) := by
  refine ⟨?_,(C indexed n).exitingRA (exits n)⟩
  intro s x hx
  exact zeroImage (r := (top n+1-s).toNat) (by omega) ((C indexed n).threadQ hx _)

theorem reZero (n : Int) : (C indexed n).REZero :=
  (C indexed n).exitingRE (exits n)

/-- Every inner product difference is onto by the zero image tail. -/
theorem innerZero (n s : Int) : Couple.RZero ((C indexed n).Double s) := by
  let c := C indexed n
  refine constantTail _ (c.doubleClosed s)
    (fun r _ h => ⟨c.imDrop (Nat.le_succ r) h.1,h.2⟩) (top n+1-s).toNat ?_
  intro r hr x hx
  rw [zeroImage (by omega) hx.1]
  exact (c.doubleClosed _ _).1

/-- Uniform across all blocks. For n ≥ 0 the source is zero. For
n < 0 the destination lies strictly above the upper endpoint 1. -/
theorem uniformCrossing (n t u : Int) (ht : t ≤ -1) (hu : 2 ≤ u) :
    (C indexed n).DZero t u := by
  intro z x hz hx eq
  have e : (C indexed n).i (t+1) u x = 0 := by
    by_cases h : 0 ≤ n
    · rw [← eq,zeroE (by omega) hz]
      exact ((C indexed n).lk _).1
    · have htop : top n = 1 := by unfold top delay; omega
      rw [zeroA (by omega) hx]
      exact ((C indexed n).li _ _).1
  exact ⟨x,hx,e,rfl⟩

theorem subgroups (n s : Int) : Closed (F source n s) := by
  constructor
  · rw [F_eq]
    change ((0:Rat) ≠ 0 → _) ∧ ((0:Rat) ≠ 0 → _) ∧ ((0:Rat) ≠ 0 → _)
    simp
  · intro v w g h
    rw [F_eq] at g h ⊢
    change (v.x-w.x ≠ 0 → _) ∧ (v.y-w.y ≠ 0 → _) ∧ (v.z-w.z ≠ 0 → _)
    simp only [ne_eq,Group.diff]
    grind

theorem descending {n s t : Int} {v : V} (h : s ≤ t) (f : F source n t v) :
    F source n s v := by
  rw [F_eq] at f ⊢
  grind

end RE2.Composition
