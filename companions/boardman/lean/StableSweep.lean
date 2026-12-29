import FilteredContraction

/-! Complete filtered groups support countably many compatible corrections.
A stage is a finite contraction on the full groups. Its maps may be extended
by identities on untouched summands. Stability is tested on all inputs. -/
namespace RE2.Compression.Sweep
open RE2.Boardman RE2.Boardman.QuotientLayers
universe u v
variable {X : Type u} {Y : Type v} [Group X] [Group Y]
variable {C : FilteredComplex X} {D : FilteredComplex Y}

structure Space (C : FilteredComplex X) : Prop where
  complete : Couple.Complete (fun s => (C.F s).mem)
  separated : Couple.Hausdorff (fun s => (C.F s).mem)

theorem ext (h : Space C) (x y : X)
    (e : ∀ n : Nat, (C.F n).cls x = (C.F n).cls y) : x = y := by
  apply (Group.diff _ _).mp
  apply h.separated
  intro s
  exact C.mono (s := s) (t := (s.toNat : Int)) (by omega)
    (((C.F _).cls_eq _ _).mp (e s.toNat))

def Stable (D : FilteredComplex Y) (f : Nat → X → Y) : Prop :=
  ∀ (n : Nat) x, (D.F n).mem (f n x - f (n+1) x)

noncomputable def lim (d : Space D) (f : Nat → X → Y) (a : Stable D f) (x : X) : Y :=
  Classical.choose (d.complete (fun n => f n x) (fun n => a n x))

omit [Group X] in
theorem approx (d : Space D) (f : Nat → X → Y) (a : Stable D f) (n : Nat) (x : X) :
    (D.F n).cls (lim d f a x) = (D.F n).cls (f n x) :=
  (((D.F n).cls_eq _ _).mpr (Classical.choose_spec
    (d.complete (fun k => f k x) (fun k => a k x)) n)).symm

theorem linear (d : Space D) (f : Nat → X → Y) (a : Stable D f) (l : ∀ n, Linear (f n)) :
    Linear (lim d f a) := by
  constructor
  · apply ext d
    intro n
    rw [approx, (l n).1]
  · intro x y
    apply ext d
    intro n
    rw [approx, (l n).2, (D.F n).cls_linear.2, (D.F n).cls_linear.2, approx, approx]

theorem filtered (d : Space D) (f : Nat → X → Y) (a : Stable D f)
    (pres : ∀ n s x, (C.F s).mem x → (D.F s).mem (f n x))
    {s : Int} {x : X} (hx : (C.F s).mem x) : (D.F s).mem (lim d f a x) := by
  apply ((D.F s).cls_zero _).mp
  have eq := ((D.F s).cls_eq (lim d f a x) (f s.toNat x)).mpr
    (D.mono (s := s) (t := (s.toNat : Int)) (by omega)
      (((D.F _).cls_eq _ _).mp (approx d f a s.toNat x)))
  exact eq.trans (((D.F s).cls_zero _).mpr (pres _ _ _ hx))

theorem congr (n : Nat) {x y : X} (f : X → Y) (l : Linear f)
    (p : ∀ z, (C.F n).mem z → (D.F n).mem (f z))
    (h : (C.F n).cls x = (C.F n).cls y) : (D.F n).cls (f x) = (D.F n).cls (f y) := by
  apply ((D.F n).cls_eq _ _).mpr
  rw [← l.2]
  exact p _ (((C.F n).cls_eq _ _).mp h)

noncomputable def chain (d : Space D) (f : Nat → ChainMap C D)
    (a : Stable D (fun n => (f n).f)) : ChainMap C D where
  f := lim d _ a
  linear := linear d _ a (fun n => (f n).linear)
  filtered := filtered d _ a (fun n _ _ h => (f n).filtered h)
  chain x := by
    apply ext d
    intro n
    rw [approx, (f n).chain]
    exact (congr n D.d D.linear (fun _ h => D.filtered h) (approx d _ a n x)).symm

structure Compatible (r : Nat → FilteredContraction C D) : Prop where
  p : Stable D (fun n => (r n).p.f)
  i : Stable C (fun n => (r n).i.f)
  h : Stable C (fun n => (r n).h)

noncomputable def assemble (c : Space C) (d : Space D)
    (r : Nat → FilteredContraction C D) (a : Compatible r) : FilteredContraction C D where
  p := chain d (fun n => (r n).p) a.p
  i := chain c (fun n => (r n).i) a.i
  h := lim c _ a.h
  linear := linear c _ a.h (fun n => (r n).linear)
  filtered := filtered c _ a.h (fun n _ _ h => (r n).filtered h)
  split y := by
    apply ext d
    intro n
    change (D.F n).cls (lim d _ a.p (lim c _ a.i y)) = _
    rw [approx, congr n (r n).p.f (r n).p.linear (fun _ h => (r n).p.filtered h) (approx c _ a.i n y)]
    rw [(r n).split]
  homotopy x := by
    apply ext c
    intro n
    change (C.F n).cls (x - lim c _ a.i (lim d _ a.p x)) = _
    simp only [(C.F n).cls_linear.2, approx,
      congr n (r n).i.f (r n).i.linear (fun _ h => (r n).i.filtered h) (approx d _ a.p n x),
      congr n C.d C.linear (fun _ h => C.filtered h) (approx c _ a.h n x)]
    simpa only [(C.F n).cls_linear.2] using congrArg (C.F n).cls ((r n).homotopy x)

end RE2.Compression.Sweep
