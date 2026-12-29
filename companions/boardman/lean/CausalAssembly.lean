import CausalSupport
import FiniteFilteredTarget

/-! Prefix completion, finite support and the difference between a
contraction and a one-way obstruction on the actual source. -/
namespace RE2.Compression.CausalAssembly
open RE2.Boardman RE2.Boardman.QuotientLayers RE2.Compression.Coordinates
open CausalSchur CausalSupport Slots
variable {X Y : Type} [Group X] [Group Y]

/-- Every compatible sequence of finite representatives has exactly one
stream limit. Conversely every stream is approximable by finite representatives. -/
def PrefixCompletion (X : Type) [Group X] : Prop :=
  (∀ x : Nat → Direct X, Coherent (fun n => (x n).val) →
    ∃ z, (∀ k, Agree k z (x k).val) ∧ ∀ y, (∀ k, Agree k y (x k).val) → y = z) ∧
  (∀ z : Nat → X, ∀ k, ∃ y : Direct X, Agree k z y.val)

theorem completion (X : Type) [Group X] : PrefixCompletion X := by
  refine ⟨fun _ h => complete h,?_⟩
  intro z k
  refine ⟨⟨fun n => if n < k then z n else 0,
    ⟨k,fun n h => ite_eq_right (Nat.not_lt.mpr h)⟩,fun _ _ => trivial⟩,?_⟩
  exact fun n h => (ite_eq_left h).symm

theorem single (a : Coeff X Y) (x : Nat → X) (n : Nat) :
    (word [a]).f x n = a.f (x n) := by
  cases n with
  | zero => exact word_head _ _ _
  | succ k => rw [word_step]; exact plus_zero _

instance : Flag (Direct X) where
  level s := ⟨fun x => Before s x.val,fun _ _ => rfl,by
    intro x y hx hy n hn
    exact (Group.diff _ _).mpr ((hx n hn).trans (hy n hn).symm)⟩
  mono := by
    intro s t x h hx n hn
    exact hx n (by omega)

theorem bounded (as : List (Coeff X Y)) (x : Direct X) :
    (finite Y).mem ((word as).f x.val) := by
  induction as with
  | nil => exact (finite Y).closed.1
  | cons a rest ih =>
    obtain ⟨m,hm⟩ := x.ok.1
    obtain ⟨k,hk⟩ := ih.1
    refine ⟨⟨m+k+1,?_⟩,fun _ _ => trivial⟩
    intro n hn
    cases n with
    | zero => omega
    | succ n =>
      rw [word_step,hm _ (by omega),a.linear.1,hk _ (by omega),plus_zero]

def polynomial (as : List (Coeff X Y)) : Op (Direct X) (Direct Y) where
  f x := ⟨_,bounded as x⟩
  linear := ⟨Layer.Rep.ext (word as).linear.1,
     fun x y => Layer.Rep.ext ((word as).linear.2 x.val y.val)⟩
  filtered := by
    intro s x h
    exact (word as).filtered (x:=x.val) (s:=s) h

def unit (a : UnitCoeff X) : Pivot (Direct X) where
  a := polynomial [a.a]
  u := polynomial [a.u]
  left x := Layer.Rep.ext (funext fun n => by
    change (word [_]).f ((word [_]).f x.val) n = _
    rw [single,single,a.left])
  right x := Layer.Rep.ext (funext fun n => by
    change (word [_]).f ((word [_]).f x.val) n = _
    rw [single,single,a.right])

/-- A nonzero quotient class detected in arbitrarily deep coordinates.
Only the boundary identity and actual source cycles are required. -/
structure Escape (C : FilteredComplex X) where
  low : ∀ x, (C.F 0).mem x
  q : Nat → X
  cycles : ∀ n, C.d (q n) = 0
  next : ∀ n : Nat, (C.F n).mem (q n - q (n+1))
  readout : Nat → X → Int
  sub : ∀ n x y, readout n (x-y) = readout n x - readout n y
  finite : ∀ x, ∃ n, readout n x = 0
  deep : ∀ n : Nat, ∀ x, (C.F (n+1 : Nat)).mem x → readout n x = 0
  seen : ∀ n, readout n (q (n+1)) = 1
  boundary : ∀ n x, readout n (C.d x) ≠ 1

variable {C : FilteredComplex X} {T : Type} [Group T]

def atClass (G : C.couple.Colimit T) (x : X) := G.η 0 (put C.B 0 x)

theorem class_sub (G : C.couple.Colimit T) (x y : X) :
    atClass G (x-y) = atClass G x - atClass G y := by
  unfold atClass
  rw [(put_linear _ _).2,(G.linear _).2]

theorem class_up (G : C.couple.Colimit T) {n : Nat} {x : X}
    (hx : (C.F n).mem x) (h : C.d x = 0) :
    atClass G x = G.η n (put C.B n x) := by
  have e := G.commute (show 0 ≤ (n:Int) by omega)
    (show C.couple.A n (put C.B n x) from ⟨x,hx,h,rfl⟩)
  change G.η 0 (C.inc 0 n (put C.B n x)) = _ at e
  rwa [C.inc_put (by omega)] at e

theorem incomplete (e : Escape C) (G : C.couple.Colimit T) :
    ¬ Couple.Complete (G.F C.couple) := by
  intro h
  have compatible : ∀ n : Nat, G.F C.couple n (atClass G (e.q n) - atClass G (e.q (n+1))) := by
    intro n
    have d : C.d (e.q n - e.q (n+1)) = 0 := by
      rw [C.linear.2,e.cycles,e.cycles,Group.sub0]
    exact ⟨_,⟨_,e.next n,d,rfl⟩,(class_up G (e.next n) d).symm.trans (class_sub G _ _)⟩
  obtain ⟨g,hg⟩ := h (fun n => atClass G (e.q n)) compatible
  obtain ⟨s,_,⟨x,hx,dx,rfl⟩,rfl⟩ := G.exhaustive g
  have same : G.η s (put C.B s x) = atClass G x := by
    have a := G.commute (show min 0 s ≤ s by omega)
      (show C.couple.A s (put C.B s x) from ⟨x,hx,dx,rfl⟩)
    have b := G.commute (show min 0 s ≤ 0 by omega)
      (show C.couple.A 0 (put C.B 0 x) from ⟨x,e.low x,dx,rfl⟩)
    change G.η _ (C.inc _ _ (put C.B s x)) = _ at a
    change G.η _ (C.inc _ _ (put C.B 0 x)) = _ at b
    rw [C.inc_put (by omega)] at a b
    exact a.symm.trans b
  obtain ⟨n,hn⟩ := e.finite x
  obtain ⟨_,⟨z,hz,dz,rfl⟩,eq⟩ := hg (n+1)
  rw [same,← class_up G hz dz,← class_sub] at eq
  have d : C.d (e.q (n+1)-x-z) = 0 := by
    rw [C.linear.2,C.linear.2,dx,dz,e.cycles,Group.sub0,Group.sub0]
  have zero : atClass G (e.q (n+1)-x-z) = 0 := by
    rw [class_sub,eq,(Group.diff _ _).mpr rfl]
  obtain ⟨t,le,kill⟩ := (G.kernel
    (show C.couple.A 0 (put C.B 0 (e.q (n+1)-x-z)) from ⟨_,e.low _,d,rfl⟩)).mp zero
  change C.inc t 0 (put C.B 0 _) = 0 at kill
  rw [C.inc_put le,put_zero] at kill
  obtain ⟨y,_,dy⟩ := kill
  apply e.boundary n y
  rw [dy,e.sub,e.sub,e.seen,hn,e.deep n z hz]
  rfl


/-- The order of annihilation can depend on the receiving filtration level. -/
def ProZero (D : Couple X Y) := ∀ s, ∃ k, ∀ z, D.Im s k z → z = 0

theorem vanish (D : Couple X Y) (h : ProZero D) :
    (D.LimZero ∧ D.RLimZero) ∧ D.REZero ∧ D.WZero := by
  refine ⟨⟨?_,?_⟩,?_,?_⟩
  · intro s x hx
    obtain ⟨k,hk⟩ := h s
    exact hk _ (D.threadQ hx k)
  · intro s
    let P := fun n : Nat => D.A (s+n)
    let f := fun n : Nat => D.i (s+n) (s+(n+1 : Nat))
    have mor : Tower.Morphism P f := fun _ _ ha => D.mapI (by omega) ha
    have reach (k n : Nat) (x : X) (hx : Tower.Reach P f k n x) :
        D.Im (s+n) k x := by
      induction k generalizing n x with
      | zero =>
        refine ⟨x,?_,?_⟩
        · simpa only [Int.natCast_zero, Int.add_zero] using (show D.A (s+n) x from hx)
        · simp only [Int.natCast_zero,Int.add_zero]
          exact D.idI hx
      | succ k ih =>
        obtain ⟨y,hy,rfl⟩ := hx
        obtain ⟨z,hz,rfl⟩ := ih _ _ hy
        unfold f
        rw [D.comp (by omega) (by omega) hz]
        unfold Couple.Im
        rw [show s + ↑n + ↑(k+1) = s + ↑(n+1) + ↑k by omega]
        exact ⟨z,hz,rfl⟩
    refine Tower.mlDifference P f (fun _ => D.groupA _) (fun _ => D.li _ _) mor ?_
    intro n
    obtain ⟨k,hk⟩ := h (s+n)
    refine ⟨k,fun x hx r => ?_⟩
    rw [hk _ (reach _ _ _ hx)]
    clear hx x hk
    induction r generalizing n with
    | zero => exact (D.groupA _).1
    | succ r ih => exact ⟨0,ih _,(D.li _ _).1⟩
  · intro s
    obtain ⟨k,hk⟩ := h (s+1)
    refine constantTail _ (D.cyclesClosed s)
      (fun n _ p => ⟨p.1,D.imDrop (Nat.le_succ n) p.2⟩) k ?_
    intro n hn z p
    exact ⟨p.1,(D.kerPermanent p.1 (hk _ (D.imDrop hn p.2))).2 _⟩
  · intro s y hy
    obtain ⟨k,hk⟩ := h s
    have zero : Couple.RZero (D.Double s) := by
      refine constantTail _ (D.doubleClosed s)
        (fun n _ p => ⟨D.imDrop (Nat.le_succ n) p.1,p.2⟩) k ?_
      intro n hn x p
      rw [hk x (D.imDrop hn p.1)]
      exact (D.doubleClosed _ _).1
    obtain ⟨b,hb,e⟩ := zero y hy
    exact ⟨s,by omega,b,hb,fun n => (e n).trans (D.idI (D.imMem (hy n).1)).symm⟩

variable (f : Op (Direct Int) (Direct Int)) (u : Int)
def UnitDelay := (u = 1 ∨ u = -1) ∧ (∀ x, (f.f x).val 0 = 0) ∧
   ∀ x n, (f.f x).val (n+1) = u*x.val n

variable {f u} (h : UnitDelay f u)
include h in
theorem injective (x : Direct Int) (hx : f.f x = 0) : x = 0 := by
  apply Layer.Rep.ext
  funext n
  have e := h.2.2 x n
  rw [hx] at e
  change 0 = u*x.val n at e
  change x.val n = 0
  rcases h.1 with h|h <;> rw [h] at e <;> omega

include h in
def projector : FiniteTarget.Cycles (twoTerm f) where
  p x := ⟨0,x.b⟩
  linear := ⟨rfl,fun _ _ => (pairEq _ _).mpr ⟨(Group.sub0 _).symm,rfl⟩⟩
  cycle _ := (pairEq _ _).mpr ⟨rfl,f.linear.1⟩
  fix x hx := (pairEq _ _).mpr ⟨(injective h x.a ((pairEq _ _).mp hx).2).symm,rfl⟩

theorem low (x : Pair (Direct Int) (Direct Int)) :
    ((twoTerm f).F 0).mem x :=
  ⟨fun _ h => by omega,fun _ h => by omega⟩

include h in
theorem transient : ProZero (twoTerm f).couple := by
  intro s
  let k := (1-s).toNat + 1
  refine ⟨k,?_⟩
  rintro _ ⟨_,⟨x,hx,dx,rfl⟩,rfl⟩
  let D := twoTerm f
  change D.inc s (s+k) (put D.B (s+k) x) = 0
  rw [D.inc_put (by omega),put_zero]
  have zero := injective h x.a ((pairEq _ _).mp dx).2
  obtain ⟨n,hn⟩ := x.b.ok.1
  let y : Direct Int := ⟨fun i => u*x.b.val (i+1),⟨n,fun i hi => by
    change u*x.b.val (i+1) = 0; rw [hn _ (by omega),Int.mul_zero]⟩,fun _ _ => trivial⟩
  refine ⟨⟨y,0⟩,⟨?_,at_zero _⟩,(pairEq _ _).mpr ⟨zero.symm,?_⟩⟩
  · intro i hi
    change u*x.b.val (i+1) = 0
    rw [hx.2 (i+1) (by dsimp [k]; omega),Int.mul_zero]
  · change f.f y = x.b
    apply Layer.Rep.ext
    funext j
    cases j with
    | zero => exact (h.2.1 y).trans (hx.2 0 (by dsimp [k]; omega)).symm
    | succ j =>
      rw [h.2.2]
      change u*(u*x.b.val (j+1)) = _
      rcases h.1 with e|e <;> rw [e] <;> omega

end RE2.Compression.CausalAssembly
