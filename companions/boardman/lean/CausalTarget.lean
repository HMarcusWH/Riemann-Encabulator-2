import CausalSchur

/-!
Strong convergence of the product with one uniform delay.
For a differential z^k M, all calculations refer to the exact couple
of the prefix filtration. M may have nontrivial kernel and cokernel.
No Mittag-Leffler condition on the descending tails is imposed.
-/
namespace RE2.Compression.CausalTarget
open RE2.Boardman RE2.Boardman.QuotientLayers RE2.Compression.Coordinates
open RE2.Compression.CausalSchur RE2.Compression.Slots

variable {X Y : Type} [Group X] [Group Y]

/-- Every input goes to its shifted coordinate. The head has no incoming map. -/
structure Delayed (d : Op (Nat → X) (Nat → Y)) (M : Coeff X Y) (k : Nat) : Prop where
  head : ∀ x n, n < k → d.f x n = 0
  tail : ∀ x n, d.f x (n+k) = M.f (x n)

abbrev stream (X Y : Type) := Pair (Nat → X) (Nat → Y)

variable {d : Op (Nat → X) (Nat → Y)} {M : Coeff X Y} {k : Nat}

theorem cycle_iff (h : Delayed d M k) (x : stream X Y) :
    (twoTerm d).d x = 0 ↔ ∀ n, M.f (x.a n) = 0 := by
  constructor
  · intro p n
    exact (h.tail x.a n).symm.trans (congrFun (congrArg Pair.b p) _)
  · intro p
    refine (pairEq _ _).mpr ⟨rfl,?_⟩
    funext j
    by_cases hj : j < k
    · exact h.head _ j hj
    · change d.f x.a j = 0
      rw [show j = (j-k)+k by omega,h.tail,p]

/-- A boundary deep enough admits a primitive in F^s. We trim the
primitive itself, without requiring the image of M to be saturated. -/
theorem trim (h : Delayed d M k) (s : Int) (x : stream X Y)
    (hx : At (s+k) ((twoTerm d).d x)) :
    ((twoTerm d).B s).mem ((twoTerm d).d x) := by
  let z : Nat → X := fun n => if n < s then 0 else x.a n
  refine ⟨⟨z,0⟩,⟨fun n hn => ite_eq_left hn,at_zero _⟩,?_⟩
  refine (pairEq _ _).mpr ⟨rfl,?_⟩
  change d.f z = d.f x.a
  funext j
  by_cases hj : j < k
  · rw [h.head _ _ hj,h.head _ _ hj]
  · rw [show j = (j-k)+k by omega,h.tail]
    by_cases e : ((j-k : Nat) : Int) < s
    · rw [show z (j-k) = 0 from ite_eq_left e,M.linear.1]
      exact (hx.2 _ (by omega)).symm
    · rw [h.tail,show z (j-k) = x.a (j-k) from ite_eq_right e]

theorem double_zero (h : Delayed d M k) (s : Int) (r : Nat) (hr : k ≤ r)
    {w} (hw : (twoTerm d).couple.Double s r w) : w = 0 := by
  let D := twoTerm d
  obtain ⟨⟨_,⟨x,hx,_,rfl⟩,rfl⟩,t,ht,kill⟩ := hw
  change D.inc t s (D.inc s (s+r) (put D.B (s+r) x)) = 0 at kill
  rw [D.inc_put (by omega),D.inc_put ht,put_zero] at kill
  obtain ⟨v,_,rfl⟩ := kill
  change D.inc s (s+r) (put D.B (s+r) (D.d v)) = 0
  rw [D.inc_put (by omega),put_zero]
  exact trim h s v (D.mono (by omega : s+k ≤ s+r) hx)

theorem cycles_stable (h : Delayed d M k) (s : Int) (r : Nat) (hr : k ≤ r)
    (z) (hz : (twoTerm d).couple.Cycles s r z) :
    (twoTerm d).couple.Permanent s z := by
  let C := (twoTerm d).couple
  have kill : C.K (s+1) (C.k s z) :=
    ⟨s,by omega,(C.kerI (C.mapK hz.1)).mpr ⟨z,hz.1,rfl⟩⟩
  exact C.kerPermanent hz.1 (double_zero h (s+1) r hr ⟨hz.2,kill⟩)

theorem re_zero (h : Delayed d M k) : (twoTerm d).couple.REZero := by
  intro s
  let C := (twoTerm d).couple
  refine constantTail _ (C.cyclesClosed s)
    (fun n _ p => ⟨p.1,C.imDrop (Nat.le_succ n) p.2⟩) k ?_
  exact fun n hn z p => ⟨p.1,(cycles_stable h s n hn z p).2 _⟩

theorem w_zero (h : Delayed d M k) : (twoTerm d).couple.WZero := by
  intro s y hy
  let C := (twoTerm d).couple
  have zero : Couple.RZero (C.Double s) := by
    refine constantTail _ (C.doubleClosed s)
      (fun n _ p => ⟨C.imDrop (Nat.le_succ n) p.1,p.2⟩) k ?_
    intro n hn x p
    rw [double_zero h s n hn p]
    exact (C.doubleClosed _ _).1
  obtain ⟨b,hb,e⟩ := zero y hy
  exact ⟨s,by omega,b,hb,fun n => (e n).trans (C.idI (C.imMem (hy n).1)).symm⟩

/-- Infinite divisibility forces the class to be zero. At each coordinate
take a sufficiently deep approximate primitive. The diagonal is a true
primitive because every coordinate equation uses just one input. -/
theorem q_zero (h : Delayed d M k) (s : Int)
    {w} (hw : (twoTerm d).couple.Q s w) : w = 0 := by
  let D := twoTerm d
  obtain ⟨x,_,_,rfl⟩ := D.couple.qMem hw
  have approx (j : Nat) : ∃ v : stream X Y, At s v ∧
      ∀ n : Nat, n ≤ j+k → x.a n = 0 ∧ x.b n = d.f v.a n := by
    let r := ((j:Int) + k + 1 - s).toNat
    obtain ⟨_,⟨y,hy,_,rfl⟩,eq⟩ := hw r
    change D.inc s (s+r) (put D.B (s+r) y) = put D.B s x at eq
    rw [D.inc_put (by omega)] at eq
    obtain ⟨v,hv,ev⟩ := (put_eq _ _ _ _).mp eq.symm
    refine ⟨v,hv,?_⟩
    intro n hn
    have le : (n:Int) < s + r := by unfold r; omega
    have a : 0 = x.a n - y.a n := congrFun (congrArg Pair.a ev) n
    have b : d.f v.a n = x.b n - y.b n := congrFun (congrArg Pair.b ev) n
    rw [hy.1 n le,Group.sub0] at a
    rw [hy.2 n le,Group.sub0] at b
    exact ⟨a.symm,b.symm⟩
  let v := fun j => Classical.choose (approx j)
  have spec (j : Nat) : At s (v j) ∧ ∀ n : Nat, n ≤ j+k →
      x.a n = 0 ∧ x.b n = d.f (v j).a n := Classical.choose_spec (approx j)
  let a := fun j => (v j).a j
  apply (put_zero _ _ _).mpr
  refine ⟨⟨a,0⟩,⟨fun n hn => (spec n).1.1 n hn,at_zero _⟩,?_⟩
  refine (pairEq _ _).mpr ⟨funext (fun n => ((spec n).2 n (by omega)).1.symm),?_⟩
  change d.f a = x.b
  funext n
  by_cases hn : n < k
  · rw [((spec 0).2 n (by omega)).2,h.head _ _ hn,h.head _ _ hn]
  · have e := ((spec (n-k)).2 n (by omega)).2
    rw [e]
    have j : ∀ i, n = i+k → d.f a n = d.f (v i).a n := by
      intro i eq
      rw [eq,h.tail,h.tail]
    exact j (n-k) (by omega)

theorem lim_zero (h : Delayed d M k) : (twoTerm d).couple.LimZero :=
  fun s _ th => q_zero h s ((twoTerm d).couple.threadQ th)

/-- Sum only as far as a fixed coordinate can still be nonzero. -/
def sumFrom (x : Nat → X) : Nat → Nat → X
  | _, 0 => 0
  | i, r+1 => plus (x i) (sumFrom x (i+1) r)

theorem sum_closed (P : X → Prop) (cl : Closed P) (x : Nat → X)
    (i r : Nat) (hx : ∀ j, i ≤ j → P (x j)) : P (sumFrom x i r) := by
  induction r generalizing i with
  | zero => exact cl.1
  | succ r ih =>
    exact cl.2 (hx i (Nat.le_refl i)) (cl.2 cl.1 (ih (i+1) (fun j hj => hx j (by omega))))

def tails (s : Int) (x : Nat → Nat → X) (i n : Nat) :=
  sumFrom (fun j => x j n) i (((n:Int)+1-s).toNat - i)

theorem tail_level (s : Int) (x : Nat → Nat → X) (hx : ∀ j : Nat, At (s+j) (x j))
    (i : Nat) : At (s+i) (tails s x i) := by
  intro n hn
  have cl : Closed (fun z : X => z = 0) :=
    ⟨rfl,fun a b => (Group.diff _ _).mpr (a.trans b.symm)⟩
  exact sum_closed _ cl (fun j => x j n) i _ (fun j hj => hx j n (by omega))

theorem tail_diff (s : Int) (x : Nat → Nat → X) (hx : ∀ j : Nat, At (s+j) (x j))
    (i : Nat) : tails s x i - tails s x (i+1) = x i := by
  funext n
  let r := ((n:Int)+1-s).toNat
  change sumFrom (fun j => x j n) i (r-i) -
    sumFrom (fun j => x j n) (i+1) (r-(i+1)) = x i n
  by_cases le : r ≤ i
  · rw [show r-i = 0 by omega,show r-(i+1) = 0 by omega,sumFrom,sumFrom,Group.sub0]
    exact (hx i n (by unfold r at le; omega)).symm
  · rw [show r-i = (r-(i+1))+1 by omega,sumFrom,cancel]

theorem rlim_zero (h : Delayed d M k) : (twoTerm d).couple.RLimZero := by
  intro s y hy
  let D := twoTerm d
  let x (i : Nat) := Classical.choose (hy i)
  have spec (i : Nat) : At (s+i) (x i) ∧ D.d (x i) = 0 ∧ put D.B (s+i) (x i) = y i :=
    Classical.choose_spec (hy i)
  let a := fun i => (x i).a
  let b := fun i => (x i).b
  have ha (i : Nat) : At (s+i) (a i) := (spec i).1.1
  have hb (i : Nat) : At (s+i) (b i) := (spec i).1.2
  let z (i : Nat) : stream X Y := ⟨tails s a i,tails s b i⟩
  have mem (i : Nat) : At (s+i) (z i) :=
    ⟨tail_level _ _ ha i,tail_level _ _ hb i⟩
  have cycle (i : Nat) : D.d (z i) = 0 := by
    apply (cycle_iff h _).mpr
    intro n
    exact sum_closed _ (Subgroup.ker M.f M.linear).closed
      (fun j => a j n) i _ (fun j _ => (cycle_iff h _).mp (spec j).2.1 n)
  have diff (i : Nat) : z i - z (i+1) = x i :=
    (pairEq _ _).mpr ⟨tail_diff _ _ ha i,tail_diff _ _ hb i⟩
  refine ⟨fun i => put D.B (s+i) (z i), fun i => ⟨z i,mem i,cycle i,rfl⟩,?_⟩
  intro i
  change put D.B (s+i) (z i) - D.inc (s+i) (s+(i+1:Nat)) (put D.B _ (z (i+1))) = y i
  rw [D.inc_put (by omega), ← (put_linear _ _).2, diff, (spec i).2.2]

theorem strong {T : Type} [Group T] (h : Delayed d M k)
    (g : (twoTerm d).couple.Colimit T) :
    (twoTerm d).couple.Strong (g.F (twoTerm d).couple) :=
  (twoTerm d).couple.wholeColimit g (lim_zero h) (rlim_zero h) (re_zero h) (w_zero h)

/-- The projection on the free kernel arises by keeping the zero Smith
columns and undoing the domain basis change. No splitting of the image
inside the *codomain* is needed. -/
structure KernelProjection (M : Coeff X Y) where
  p : Coeff X X
  maps : ∀ x, M.f (p.f x) = 0
  fixes : ∀ x, M.f x = 0 → p.f x = x

def kernel (M : Coeff X Y) : Layer X where
  mem x := M.f x = 0
  null x := x = 0
  closed := (Subgroup.ker M.f M.linear).closed
  kernel := ⟨rfl,fun x y => (Group.diff _ _).mpr (x.trans y.symm)⟩

def imageM (M : Coeff X Y) : Subgroup Y where
  mem y := ∃ x, M.f x = y
  closed := by
    refine ⟨⟨0,M.linear.1⟩,?_⟩
    rintro _ _ ⟨x,rfl⟩ ⟨y,rfl⟩
    exact ⟨x-y,M.linear.2 x y⟩

instance : Group (Fin k → Y) where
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
  exch a b c e := funext fun n => Group.exch (a n) (b n) (c n) (e n)

/-- H⁰ is a product of kernels. H¹ consists of k unrestricted head
coordinates and one copy of the cokernel at every subsequent index. -/
abbrev Homology (M : Coeff X Y) (k : Nat) :=
  Pair (Nat → (kernel M).Rep) (Pair (Fin k → Y) (Nat → (imageM M).Mod))

def project (p : KernelProjection M) (k : Nat) (x : stream X Y) : Homology M k :=
  ⟨fun n => ⟨p.p.f (x.a n),p.maps _⟩,
   fun n => x.b n.val,fun n => (imageM M).cls (x.b (n+k))⟩

theorem project_linear (p : KernelProjection M) (k : Nat) : Linear (project p k) := by
  constructor
  · exact (pairEq _ _).mpr ⟨funext (fun _ => Layer.Rep.ext p.p.linear.1),rfl⟩
  · intro x y
    exact (pairEq _ _).mpr
      ⟨funext (fun n => Layer.Rep.ext (p.p.linear.2 (x.a n) (y.a n))),rfl⟩

theorem project_onto (h : Delayed d M k) (p : KernelProjection M) (q : Homology M k) :
    ∃ x, (twoTerm d).d x = 0 ∧ project p k x = q := by
  have rep (n : Nat) : ∃ y, (imageM M).cls y = q.b.b n := by
    refine Quotient.inductionOn (q.b.b n) ?_
    exact fun y => ⟨y,rfl⟩
  let b := fun n : Nat => if hn : n < k then q.b.a ⟨n,hn⟩ else Classical.choose (rep (n-k))
  let x : stream X Y := ⟨fun n => (q.a n).val,b⟩
  refine ⟨x,(cycle_iff h x).mpr (fun n => (q.a n).ok),?_⟩
  refine (pairEq _ _).mpr ⟨funext (fun n => Layer.Rep.ext (p.fixes _ (q.a n).ok)),?_⟩
  refine (pairEq _ _).mpr ⟨?_,?_⟩
  · funext n
    exact dite_eq_left n.isLt
  · funext n
    change (imageM M).cls (b (n+k)) = q.b.b n
    unfold b
    rw [dite_eq_right (by omega),Nat.add_sub_cancel]
    exact Classical.choose_spec (rep n)

theorem project_kill (h : Delayed d M k) (p : KernelProjection M) (x : stream X Y) :
    project p k ((twoTerm d).d x) = 0 := by
  refine (pairEq _ _).mpr ⟨funext (fun _ => Layer.Rep.ext p.p.linear.1),?_⟩
  refine (pairEq _ _).mpr ⟨funext (fun n => h.head _ _ n.isLt),?_⟩
  exact funext fun n => ((imageM M).cls_zero _).mpr ⟨x.a n,(h.tail _ _).symm⟩

theorem project_kernel (h : Delayed d M k) (p : KernelProjection M)
    {x : stream X Y} (hx : (twoTerm d).d x = 0) (e : project p k x = 0) :
    ∃ v, (twoTerm d).d v = x := by
  obtain ⟨a,b⟩ := (pairEq _ _).mp e
  obtain ⟨head,tail⟩ := (pairEq _ _).mp b
  have rep (n : Nat) : ∃ y, M.f y = x.b (n+k) :=
    ((imageM M).cls_zero _).mp (congrFun tail n)
  let v := fun n => Classical.choose (rep n)
  refine ⟨⟨v,0⟩,(pairEq _ _).mpr ⟨?_,?_⟩⟩
  · funext n
    exact (congrArg Layer.Rep.val (congrFun a n)).symm.trans (p.fixes _ ((cycle_iff h x).mp hx n))
  · change d.f v = x.b
    funext j
    by_cases hj : j < k
    · exact (h.head v j hj).trans (congrFun head ⟨j,hj⟩).symm
    · rw [show j = (j-k)+k by omega,h.tail]
      exact Classical.choose_spec (rep (j-k))

/-- Evaluate the representative at the given level and take its class
in the fixed target. The ambient linear extension is irrelevant on cycles. -/
def eta (h : Delayed d M k) (p : KernelProjection M) (s : Int)
    (z : Slots (twoTerm d).B) : Homology M k :=
  Quotient.lift (project p k) (by
    intro x y he
    apply (Group.diff _ _).mp
    rw [← (project_linear p k).2]
    obtain ⟨v,_,ev⟩ := he
    rw [← ev]
    exact project_kill h p v) (z.val s)

theorem eta_linear (h : Delayed d M k) (p : KernelProjection M) (s : Int) :
    Linear (eta h p s) := by
  refine ⟨(project_linear p k).1,?_⟩
  intro a b
  unfold eta
  change Quotient.lift _ _ (a.val s - b.val s) = _
  generalize a.val s = x
  generalize b.val s = y
  refine Quotient.inductionOn₂ x y ?_
  exact fun u v => (project_linear p k).2 u v

theorem eta_put (h : Delayed d M k) (p : KernelProjection M) (s : Int)
    (x : stream X Y) : eta h p s (put (twoTerm d).B s x) = project p k x := by
  unfold eta put
  dsimp only
  rw [ite_eq_left rfl]
  rfl

theorem level_zero (x : stream X Y) : At 0 x :=
  ⟨fun _ h => by omega,fun _ h => by omega⟩

def colimit (h : Delayed d M k) (p : KernelProjection M) :
    (twoTerm d).couple.Colimit (Homology M k) where
  η := eta h p
  linear := eta_linear h p
  commute := by
    rintro s t _ le ⟨x,_,_,rfl⟩
    let D := twoTerm d
    change eta h p s (D.inc s t (put D.B t x)) = eta h p t (put D.B t x)
    rw [D.inc_put le,eta_put,eta_put]
  exhaustive := by
    intro g
    obtain ⟨x,cycle,rfl⟩ := project_onto h p g
    exact ⟨0,put (twoTerm d).B 0 x,⟨x,level_zero x,cycle,rfl⟩,eta_put h p 0 x⟩
  kernel := by
    rintro s _ ⟨x,_,cycle,rfl⟩
    let D := twoTerm d
    rw [eta_put]
    constructor
    · intro e
      obtain ⟨v,ev⟩ := project_kernel h p cycle e
      refine ⟨min 0 s,by omega,?_⟩
      change D.inc (min 0 s) s (put D.B s x) = 0
      rw [D.inc_put (by omega),put_zero]
      exact ⟨v,Flag.mono (by omega : min 0 s ≤ 0) (level_zero v),ev⟩
    · rintro ⟨t,le,e⟩
      change D.inc t s (put D.B s x) = 0 at e
      rw [D.inc_put le,put_zero] at e
      obtain ⟨v,_,rfl⟩ := e
      exact project_kill h p v

theorem strong_product (h : Delayed d M k) (p : KernelProjection M) :
    (twoTerm d).couple.Strong ((colimit h p).F (twoTerm d).couple) :=
  strong h (colimit h p)

/-- Feed the reconstructed target and vanishing proofs back through an
actual filtered contraction. All choices of basis have already been fixed. -/
theorem strong_source {V : Type} [Group V] {D : FilteredComplex V}
    (c : FilteredContraction D (twoTerm d)) (h : Delayed d M k)
    (p : KernelProjection M) : D.couple.Strong ((colimit h p).F (twoTerm d).couple) :=
  c.iso.symm.transferStrong (.colimit (colimit h p))
    ⟨lim_zero h,rlim_zero h⟩ (re_zero h) (w_zero h)

namespace Benchmark
open RE2.Compression.CausalSchur.ShiftExample

/-- The two-band example from the composition catalogue:
A=C=1-z, B=1 and F=1+2z. Its inverse is not a polynomial. -/
def two : Coeff Int Int :=
  ⟨fun x => 2*x,⟨rfl,by intro x y; dsimp; omega⟩⟩

def source := Blocks.source pivot (word [one]) pivot.a (word [one,two])

def residual := Blocks.schur pivot (word [one]) pivot.a (word [one,two])

def reduction : FilteredContraction source (twoTerm residual) :=
  Bands.contract lead [minus] [one] [one,minus] [one,two]

theorem residual_eq (x : Nat → Int) (n : Nat) :
    residual.f x n = (word [one,two]).f x n - x n := by
  change (word [one,two]).f x n - pivot.a.f (pivot.u.f ((word [one]).f x)) n = _
  rw [pivot.right,single]
  rfl

theorem delayed : Delayed residual two 1 := by
  constructor
  · intro x n hn
    rw [show n = 0 by omega,residual_eq,word_head]
    exact (Group.diff _ _).mpr rfl
  · intro x n
    rw [residual_eq,word_step,single]
    change x (n+1) - (0 - 2*x n) - x (n+1) = 2*x n
    omega

def projection : KernelProjection two where
  p := ⟨fun _ => 0,⟨rfl,fun _ _ => rfl⟩⟩
  maps _ := rfl
  fixes x h := by change 2*x = 0 at h; change 0 = x; omega

theorem order_two : (imageM two).cls 1 ≠ 0 ∧ (imageM two).cls 2 = 0 := by
  rw [ne_eq,(imageM two).cls_zero,(imageM two).cls_zero]
  refine ⟨?_,⟨1,rfl⟩⟩
  rintro ⟨x,h⟩
  change 2*x = 1 at h
  omega

theorem strong_integral :
    source.couple.Strong ((colimit delayed projection).F (twoTerm residual).couple) :=
  strong_source reduction delayed projection

end Benchmark

end RE2.Compression.CausalTarget
