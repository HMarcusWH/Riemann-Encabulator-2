import Boardman
import IntegralSchur

/-! The nonsplit transition in the two-term integral example. Work one
homogeneous pair at a time. At the lower weight the transition is Z → Z/2,
so no decomposition into signed bars with unit transitions is assumed. -/
namespace RE2.IntegralCouple
open RE2.Boardman RE2.IntegralSchur

local instance integers : Group Int where
  diff := by intros; omega
  sub0 := by intros; omega
  swap := by intros; omega
  exch := by intros; omega

abbrev B := Fin 2
local instance binary : Group B where
  diff := by decide
  sub0 := by decide
  swap := by decide
  exch := by decide

structure X where
  free : Int
  bit : B

theorem pair {x y : X} (h : x.free = y.free) (e : x.bit = y.bit) : x = y := by
  cases x; cases y; simp_all

instance : Group X where
  zero := ⟨0,0⟩
  sub x y := ⟨x.free-y.free,x.bit-y.bit⟩
  diff := by
    intro x y
    constructor
    · intro h
      exact pair ((Group.diff _ _).mp (congrArg X.free h)) ((Group.diff _ _).mp (congrArg X.bit h))
    · rintro rfl
      exact pair ((Group.diff _ _).mpr rfl) ((Group.diff _ _).mpr rfl)
  sub0 x := pair (Group.sub0 _) (Group.sub0 _)
  swap x y := pair (Group.swap _ _) (Group.swap _ _)
  exch x y z w := pair (Group.exch _ _ _ _) (Group.exch _ _ _ _)

def mod2 (z : Int) : B := ⟨(z % 2).toNat,by omega⟩
theorem mod_linear : Linear mod2 := by
  refine ⟨rfl,?_⟩
  intro x y
  apply Fin.ext
  simp [mod2,Fin.sub_def]
  omega

theorem mod_kernel (z : Int) : mod2 z = 0 ↔ z % 2 = 0 := by
  rw [Fin.ext_iff]
  change (z % 2).toNat = 0 ↔ _
  omega

def A (n s : Int) (x : X) :=
  if s ≤ n then x.free = 0 else x.bit = 0 ∧ (upper n < s → x.free = 0)
def E (n s y : Int) := s = n ∨ s = upper n ∨ y = 0
def transition (n s t : Int) (x : X) : X :=
  if s ≤ n ∧ n < t then ⟨0,mod2 x.free⟩ else x
def outgoing (n s : Int) (x : X) := if s = upper n then x.free else 0
def connecting (n s y : Int) : X := if s = n then ⟨2*y,0⟩ else 0

theorem gap (n : Int) : n < upper n := by unfold upper; omega

theorem transition_linear (n s t : Int) : Linear (transition n s t) := by
  by_cases h : s ≤ n ∧ n < t
  · refine ⟨by simp only [transition,ite_eq_left h]; rfl,?_⟩
    intro x y
    simp only [transition,ite_eq_left h]
    exact pair (by change (0:Int) = 0-0; rfl) (mod_linear.2 _ _)
  · simp [Linear,transition,h]

theorem adjacent (n s : Int) (x : X) :
    transition n s (s+1) x = if s = n then ⟨0,mod2 x.free⟩ else x := by
  simp [transition, show (s ≤ n ∧ n < s+1) ↔ s = n by omega]

theorem proj_zero {x : X} : x = 0 ↔ x.free = 0 ∧ x.bit = 0 :=
  ⟨by rintro rfl; exact ⟨rfl,rfl⟩,fun h => pair h.1 h.2⟩

theorem exactJ (n s : Int) (x : X) (hx : A n s x) :
    outgoing n s x = 0 ↔ ∃ z, A n (s+1) z ∧ transition n s (s+1) z = x := by
  have pos := gap n
  by_cases e : s = n
  · subst s
    have low : x.free = 0 := by simpa [A] using hx
    refine ⟨fun _ => ⟨⟨x.bit.val,0⟩,?_,?_⟩,fun _ => by simp [outgoing,show n ≠ upper n by omega]⟩
    · simp [A,show ¬ n+1 ≤ n by omega,show ¬ upper n < n+1 by omega]
    · rw [adjacent,ite_eq_left rfl]
      refine pair low.symm ?_
      apply Fin.ext
      change ((x.bit.val : Int) % 2).toNat = x.bit.val
      omega
  · simp only [adjacent,ite_eq_right e,exists_eq_right]
    unfold A at *
    unfold outgoing
    grind

theorem exactK (n s y : Int) (hy : E n s y) :
    connecting n s y = 0 ↔ ∃ x, A n s x ∧ outgoing n s x = y := by
  have pos := gap n
  by_cases e : s = upper n
  · subst s
    refine ⟨fun _ => ⟨⟨y,0⟩,?_,by simp [outgoing]⟩,fun _ => ?_⟩
    · simp [A,show ¬ upper n ≤ n by omega]
    · simp [connecting,show upper n ≠ n by omega]
  · have zero : A n s 0 := by unfold A; split <;> simp [show X.free 0 = 0 from rfl,show X.bit 0 = 0 from rfl]
    constructor
    · intro h
      refine ⟨0,zero,?_⟩
      simp only [outgoing,ite_eq_right e]
      unfold E at hy
      by_cases p : s = n
      · simp [connecting,p,proj_zero] at h
        omega
      · omega
    · rintro ⟨x,_,rfl⟩
      simp [outgoing,e,connecting,proj_zero]

theorem exactI (n s : Int) (z : X) (hz : A n (s+1) z) :
    transition n s (s+1) z = 0 ↔ ∃ y, E n s y ∧ connecting n s y = z := by
  rw [adjacent]
  by_cases h : s = n
  · subst s
    simp [A,show ¬ n+1 ≤ n by omega] at hz
    simp only [ite_true,proj_zero,mod_kernel, true_and]
    constructor
    · intro he
      refine ⟨z.free / 2,Or.inl rfl,?_⟩
      simp only [connecting,ite_true]
      exact pair (show 2 * (z.free / 2) = z.free by omega) hz.1.symm
    · rintro ⟨y,_,rfl⟩
      simp [connecting]
  · simp [h,connecting,eq_comm]
    intro _
    exact ⟨0,Or.inr (Or.inr rfl)⟩

def couple (n : Int) : Couple X Int where
  A := A n
  E := E n
  i := transition n
  j := outgoing n
  k := connecting n
  groupA s := by
    refine ⟨?_,?_⟩
    · unfold A
      split <;> simp [show X.free 0 = 0 from rfl,show X.bit 0 = 0 from rfl]
    · intro a b ha hb
      unfold A at *
      change (if s ≤ n then a.free-b.free = 0 else
        a.bit-b.bit = 0 ∧ (upper n < s → a.free-b.free = 0))
      simp only [Group.diff]
      grind
  groupE s := by
    refine ⟨Or.inr (Or.inr rfl),?_⟩
    unfold E
    grind
  li := transition_linear n
  lj s := by
    by_cases h : s = upper n
    · simp [Linear,outgoing,h]
      exact ⟨rfl,fun _ _ => rfl⟩
    · simp [Linear,outgoing,h]
  lk s := by
    by_cases h : s = n
    · refine ⟨by simp only [connecting,ite_eq_left h]; rfl,?_⟩
      intro a b
      simp only [connecting,ite_eq_left h]
      exact pair (show 2*(a-b) = 2*a-2*b by omega) rfl
    · simp [Linear,connecting,h,Group.sub0]
  mapI := by
    intro s t x st hx
    unfold A transition at *
    grind
  mapJ := by
    intro s x _
    unfold E outgoing
    grind
  mapK := by
    intro s y _
    have pos := gap n
    simp only [A,connecting]
    split <;> split <;> simp_all [show X.free 0 = 0 from rfl,show X.bit 0 = 0 from rfl] <;> omega
  idI := by
    intro s x _
    simp [transition,show ¬ (s ≤ n ∧ n < s) by omega]
  comp := by
    intro s t u x st tu _
    unfold transition
    grind
  kerJ := exactJ n _ _
  kerK := exactK n _ _
  kerI := exactI n _ _

/-- At every level a filtered target vector supplies a class. Below the
pivot, the full residual is reduced modulo two. Above it the residual is free. -/
def representative (n s : Int) (y : V) : X :=
  if s ≤ n then ⟨0,residue y⟩ else ⟨p1 y,0⟩

theorem representative_mem {n s : Int} {y : V} (hy : flag n (upper n) s y) :
    (couple n).A s (representative n s y) := by
  change A n s _
  by_cases e : s ≤ n
  · simp [A,representative,e]
  · simp [A,representative,e]
    unfold flag layer at hy
    unfold p1
    omega

theorem representative_onto {n s : Int} {x : X} (hx : (couple n).A s x) :
    ∃ y, flag n (upper n) s y ∧ representative n s y = x := by
  change A n s x at hx
  by_cases e : s ≤ n
  · have g := gap n
    refine ⟨(0,x.bit.val), by simp [flag,layer]; omega,?_⟩
    simp only [A,e,ite_true,representative] at hx ⊢
    refine pair hx.symm ?_
    apply Fin.ext
    simp [residue,p1]
    omega
  · simp only [A,ite_eq_right e] at hx
    refine ⟨(0,x.free),?_,?_⟩
    · simp [flag,layer]
      omega
    · simp only [representative,ite_eq_right e]
      exact pair (by simp [p1]) hx.1.symm

theorem representative_eq {n s : Int} {y z : V}
    (hy : flag n (upper n) s y) (hz : flag n (upper n) s z) :
    representative n s y = representative n s z ↔
      ∃ x, flag n n s x ∧ D x = sub y z := by
  by_cases e : s ≤ n
  · simp only [representative,ite_eq_left e,X.mk.injEq,true_and]
    rw [← related_iff]
    exact ⟨fun ⟨x,g⟩ => ⟨x,by simp [flag,layer,e],g⟩,fun ⟨x,_,g⟩ => ⟨x,g⟩⟩
  · have h := (flag_subgroup n (upper n) s).2 _ _ hy hz
    rw [intermediate_image n s (by omega) _ h]
    simp [representative,e,p1,sub]
    omega

theorem representative_natural {n s t : Int} (st : s ≤ t) (y : V) :
    (couple n).i s t (representative n t y) = representative n s y := by
  change transition n s t _ = _
  unfold transition representative
  by_cases h : s ≤ n
  · by_cases e : t ≤ n
    · simp [h,e,show ¬ n < t by omega]
    · simp only [h,e,ite_false,ite_true,show n < t by omega,and_self]
      rfl
  · simp [h,show ¬ t ≤ n by omega]

/-- At the lower weight the transition is the parity quotient. -/
theorem mod_transition (n a : Int) :
    (couple n).i n (n+1) ⟨a,0⟩ = ⟨0,mod2 a⟩ := by
  simp [couple,adjacent]

def parity (n s : Int) (x : X) : B :=
  if s ≤ n then x.bit else mod2 x.free

theorem parity_natural {n s t : Int} (h : s ≤ t) (x : X) :
    parity n s (transition n s t x) = parity n t x := by
  unfold parity transition
  grind

theorem parity_class {n s : Int} (y : V) :
    parity n s (representative n s y) = residue y := by
  by_cases h : s ≤ n
  · simp [parity,representative,h]
  · simp only [parity,representative,ite_eq_right h]
    rfl

def target (n : Int) : (couple n).Colimit B where
  η := parity n
  linear s := by
    by_cases h : s ≤ n
    · simp only [Linear,parity,ite_eq_left h]
      exact ⟨rfl,fun _ _ => rfl⟩
    · simp only [Linear,parity,ite_eq_right h]
      exact ⟨rfl,fun _ _ => mod_linear.2 _ _⟩
  commute h _ := parity_natural h _
  exhaustive b := ⟨n,⟨0,b⟩,by simp [couple,A],by simp [parity]⟩
  kernel := by
    intro s x hx
    constructor
    · intro h
      by_cases e : s ≤ n
      · change A n s x at hx
        simp [parity,A,e] at h hx
        exact ⟨s,by omega,by rw [(couple n).idI (show (couple n).A s x from by simp [couple,A,e,hx])]
                             exact proj_zero.mpr ⟨hx,h⟩⟩
      · refine ⟨n,by omega,?_⟩
        change transition n n s x = 0
        simp [parity,e] at h
        simp [transition,show n < s by omega,h,proj_zero]
    · rintro ⟨t,ht,kill⟩
      rw [← parity_natural ht]
      change transition n t s x = 0 at kill
      rw [kill]
      unfold parity
      split <;> rfl

theorem colimit_nonzero (n : Int) : ¬ (couple n).ColimZero := by
  intro h
  have ha : (couple n).A n ⟨0,1⟩ := by simp [couple,A]
  have g := ((target n).kernel ha).mpr (h _ _ ha)
  change parity n n ⟨0,1⟩ = 0 at g
  simp [parity] at g

theorem bounded (n : Int) : (couple n).Exiting := by
  refine ⟨upper n + 1,?_⟩
  intro s hs y hy
  have pos := gap n
  change E n s y at hy
  unfold E at hy
  omega

theorem limit_zero (n : Int) : (couple n).LimZero := by
  intro s x h
  have hi := (couple n).threadQ h (upper n - s + 1).toNat
  obtain ⟨z,hz,g⟩ := hi
  change A n _ z at hz
  have pos := gap n
  have e : z = 0 := by
    apply proj_zero.mpr
    unfold A at hz
    grind
  rw [e,((couple n).li _ _).1] at g
  exact g.symm

theorem convergence (n : Int) :
    (couple n).Strong ((couple n).Filtration (.colimit (target n))) :=
  (couple n).boardman_strong_convergence (.colimit (target n))
    ⟨limit_zero n,(couple n).exitingRA (bounded n)⟩
    ((couple n).exitingRE (bounded n))
    ((couple n).crossingW ((couple n).exitingCrossing (bounded n)))

/-- In a two-term block, cycles in the associated graded are represented
by x in the source and y in the target with D x one level higher. -/
def lift (n s : Int) (x y : V) :=
  flag n n s x ∧ flag n (upper n) s y ∧ flag n (upper n) (s+1) (D x)

def page (n s : Int) (x y : V) : Int :=
  if s = n then x.2 else if s = upper n then y.2 else 0

theorem page_onto (n s a : Int) :
    (couple n).E s a ↔ ∃ x y, lift n s x y ∧ page n s x y = a := by
  have g := gap n
  change E n s a ↔ _
  constructor
  · rintro (rfl | rfl | rfl)
    · refine ⟨i0 a,(0,0),?_,by simp [page,i0]⟩
      simp [lift,flag,layer,D,i0]
      omega
    · refine ⟨(0,0),i1 a,?_,by simp [page,i1,show upper n ≠ n by omega]⟩
      simp [lift,flag,layer,D,i1]
    · exact ⟨(0,0),(0,0),by simp [lift,flag,layer,D],by simp [page]⟩
  · rintro ⟨x,y,_,rfl⟩
    unfold E page
    grind

theorem page_kernel {n s : Int} {x y : V} (h : lift n s x y) :
    page n s x y = 0 ↔
      flag n n (s+1) x ∧ ∃ w, flag n n s w ∧ flag n (upper n) (s+1) (sub y (D w)) := by
  have g := gap n
  simp only [lift,flag,layer,D] at h
  constructor
  · intro p
    have low : s = n → x.2 = 0 := fun e => by simpa [page,e] using p
    have high : s = upper n → y.2 = 0 := fun e => by
      simpa [page,e,show upper n ≠ n by omega] using p
    refine ⟨?_,(y.1,0),?_,?_⟩ <;> simp [flag,layer,sub,D] <;> omega
  · rintro ⟨hx,w,hw,hy⟩
    simp only [flag,layer,sub,D] at hx hw hy
    unfold page
    split <;> try split
    all_goals omega

theorem induced_j {n s : Int} {y : V} (hy : flag n (upper n) s y) :
    (couple n).j s (representative n s y) = page n s (0,0) y := by
  have g := gap n
  change outgoing n s _ = _
  by_cases e : s = upper n
  · subst s
    simp [outgoing,representative,page,show ¬ upper n ≤ n by omega,show upper n ≠ n by omega,p1]
    simp only [flag,layer] at hy
    omega
  · simp [outgoing,page,e]

theorem induced_k {n s : Int} {x y : V} (h : lift n s x y) :
    (couple n).k s (page n s x y) = representative n (s+1) (D x) := by
  change connecting n s _ = _
  by_cases e : s = n
  · simp [connecting,page,representative,e,show ¬ n+1 ≤ n by omega,p1,D]
    omega
  · by_cases lo : s < n
    · have eq : residue (D x) = 0 := by
        change mod2 (p1 (D x)) = 0
        rw [mod_kernel,(chain_maps x 0).1]
        unfold S
        omega
      simp only [connecting,ite_eq_right e,representative,ite_eq_left (show s+1 ≤ n by omega),eq]
      rfl
    · have z : x = (0,0) := by
        apply Prod.ext <;> simp only [lift,flag,layer] at h <;> simp <;> omega
      simp only [connecting,ite_eq_right e,representative,ite_eq_right (show ¬ s+1 ≤ n by omega),z]
      rfl

theorem lifted_differential (n a : Int) :
    let c := couple n
    c.E n a ∧ c.A (upper n) ⟨2*a,0⟩ ∧
    c.k n a = c.i (n+1) (upper n) ⟨2*a,0⟩ ∧ c.j (upper n) ⟨2*a,0⟩ = 2*a := by
  simp [couple,E,A,connecting,transition,outgoing,show ¬ upper n ≤ n by have := gap n; omega,
        show ¬ n+1 ≤ n by omega]

theorem delayed (n : Int) : ¬ (couple n).DZero n (upper n) := by
  intro h
  obtain ⟨ha,hx,hk,hj⟩ := lifted_differential n 1
  obtain ⟨b,_,ib,jb⟩ := h _ _ ha hx hk
  simp [couple,transition,show ¬ n+1 ≤ n by omega] at ib
  rw [ib,((couple n).lj _).1,hj] at jb
  omega

theorem no_uniform_page (r : Nat) :
    ∃ n, (r:Int) < upper n - n ∧ ¬ (couple n).DZero n (upper n) := by
  obtain ⟨n,h⟩ := unbounded_gaps r
  exact ⟨n,h,delayed n⟩

/-- No additive section can split the parity transition. -/
theorem nonsplit (n : Int) :
    ¬ ∃ f : B → X, Linear f ∧ ∀ a, (couple n).i n (n+1) (f a) = ⟨0,a⟩ := by
  rintro ⟨f,h,g⟩
  have e := h.2 0 1
  rw [show (0:B) - 1 = 1 by decide,h.1] at e
  have free : (f 1).free = 0 := by
    have d := congrArg X.free e
    change (f 1).free = 0 - (f 1).free at d
    omega
  have b := g 1
  change transition n n (n+1) (f 1) = _ at b
  simp [adjacent,free,show mod2 0 = 0 from rfl] at b

theorem filtered_target (n s : Int) (z : Coker) :
    (couple n).Filtration (.colimit (target n)) s (encode z) ↔
      ∃ y, flag n (upper n) s y ∧ cls y = z := by
  change (∃ x, (couple n).A s x ∧ parity n s x = encode z) ↔ _
  constructor
  · rintro ⟨x,hx,e⟩
    obtain ⟨y,hy,rfl⟩ := representative_onto hx
    refine ⟨y,hy,?_⟩
    rw [parity_class] at e
    change encode (cls y) = encode z at e
    exact (decode_encode _).symm.trans ((congrArg decode e).trans (decode_encode z))
  · rintro ⟨y,hy,rfl⟩
    exact ⟨_,representative_mem hy,parity_class y⟩

/-- The receiving target is the filtration of the actual integral cokernel,
coded in Z/2. Every n gets a proof, without a common bound on the delay. -/
theorem integral_benchmark (n : Int) :
    Filtered n n n (upper n) ∧ (couple n).REZero ∧ (couple n).WZero ∧
    ¬ (couple n).DZero n (upper n) ∧ ¬ (couple n).ColimZero ∧
    (couple n).Strong ((couple n).Filtration (.colimit (target n))) ∧
    ∀ s, (couple n).Filtration (.colimit (target n)) s (encode (cls (0,1))) ↔ s ≤ upper n :=
  ⟨(indexed_flag n).1, (couple n).exitingRE (bounded n),
    (couple n).crossingW ((couple n).exitingCrossing (bounded n)),
    delayed n, colimit_nonzero n, convergence n,
    fun s => (filtered_target n s _).trans (indexed_cokernel n s)⟩

end RE2.IntegralCouple
