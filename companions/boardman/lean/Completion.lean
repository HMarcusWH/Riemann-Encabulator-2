import IndexedCompression

/-!
The restricted product used by indexed compression models the inverse
limit of the finite-support sum modulo its filtration when the filtration
is eventually zero on each block. The bound can depend arbitrarily on the
block. Truncation proves density, and each coordinate stabilizes separately.
-/
namespace RE2.Compression.Indexed
open RE2.Boardman RE2.Boardman.QuotientLayers
universe u
variable {X : Type u} [Group X] {C : Int → FilteredComplex X}

/-- No common upper bound is assumed. -/
def PointwiseBounded (C : Int → FilteredComplex X) : Prop :=
  ∀ n, ∃ t, ∀ x, ((C n).F t).mem x → x = 0

namespace Completion

/-- Finite-support subgroup at level s. -/
def level (C : Int → FilteredComplex X) (s : Int) : Subgroup (Family .directSum C) :=
  (assemble .directSum C).F s

/-- Quotient transition defined on representatives by the identity. -/
def down (C : Int → FilteredComplex X) {s t : Int} (e : s ≤ t) :
    (level C t).Mod → (level C s).Mod :=
  descend _ _ (fun x => x) ⟨rfl,fun _ _ => rfl⟩
    (fun _ hx => (assemble .directSum C).mono e hx)

theorem down_linear {s t : Int} (e : s ≤ t) : Linear (down C e) :=
  descend_linear _ _ _ _ _

theorem down_cls {s t : Int} (e : s ≤ t) (x : Family .directSum C) :
    down C e ((level C t).cls x) = (level C s).cls x := rfl

theorem down_self (s : Int) (q : (level C s).Mod) :
    down C (show s ≤ s from Int.le_refl _) q = q := by
  refine Quotient.inductionOn q ?_
  intro x
  rfl

theorem down_trans {s t v : Int} (e : s ≤ t) (e' : t ≤ v) (q : (level C v).Mod) :
    down C e (down C e' q) = down C (Int.le_trans e e') q := by
  refine Quotient.inductionOn q ?_
  intro x
  rfl

/-- The projective limit of the actual quotient groups. -/
structure System (C : Int → FilteredComplex X) where
  q : ∀ s, (level C s).Mod
  compat : ∀ {s t} (e : s ≤ t), down C e (q t) = q s

theorem extSys {a b : System C} (h : ∀ s, a.q s = b.q s) : a = b := by
  cases a
  cases b
  congr
  exact funext h

instance : Group (System C) where
  zero := ⟨fun _ => 0, fun h => (down_linear h).1⟩
  sub a b := ⟨fun s => a.q s - b.q s, by
    intro s t e
    rw [(down_linear e).2, a.compat e, b.compat e]⟩
  diff a b := by
    constructor
    · intro h
      exact extSys fun s => (Group.diff _ _).mp (congrArg (fun x => x.q s) h)
    · rintro rfl
      exact extSys fun _ => (Group.diff _ _).mpr rfl
  sub0 a := extSys fun s => Group.sub0 (a.q s)
  swap a b := extSys fun s => Group.swap (a.q s) (b.q s)
  exch a b c d := extSys fun s => Group.exch (a.q s) (b.q s) (c.q s) (d.q s)

/-- Agreement represented in the original filtration, before taking classes. -/
def Approx (x : Family .completion C) (s : Int) (a : Family .directSum C) : Prop :=
  ∀ n, ((C n).F s).mem (x.val n - a.val n)

def truncate (x : Family .completion C) (b : Nat) : Family .directSum C where
  val n := if b ≤ n.natAbs then 0 else x.val n
  support _ := ⟨b,fun _ h => ite_eq_left h⟩

theorem dense (x : Family .completion C) (s : Int) :
    ∃ a : Family .directSum C, Approx x s a := by
  obtain ⟨b,hb⟩ := x.support s
  refine ⟨truncate x b, ?_⟩
  intro n
  change ((C n).F s).mem (x.val n - (if b ≤ n.natAbs then 0 else x.val n))
  by_cases h : b ≤ n.natAbs
  · rw [ite_eq_left h, Group.sub0]
    exact hb n h
  · rw [ite_eq_right h,(Group.diff _ _).mpr rfl]
    exact ((C n).F s).closed.1

theorem same_class {x : Family .completion C} {s : Int} {a b : Family .directSum C}
    (ha : Approx x s a) (hb : Approx x s b) : (level C s).cls a = (level C s).cls b := by
  rw [Subgroup.cls_eq]
  intro n
  have e := ((C n).F s).closed.2 (ha n) (hb n)
  rw [Group.exch, (Group.diff _ _).mpr rfl] at e
  have h := ((C n).F s).closed.2 ((C n).F s).closed.1 e
  rw [Group.swap] at h
  change ((C n).F s).mem (a.val n - b.val n)
  exact h

noncomputable def residue (x : Family .completion C) (s : Int) : (level C s).Mod :=
  (level C s).cls (Classical.choose (dense x s))

theorem residue_eq {x : Family .completion C} {s : Int} {a : Family .directSum C} :
    residue x s = (level C s).cls a ↔ Approx x s a := by
  let b := Classical.choose (dense x s)
  have hb : Approx x s b := Classical.choose_spec (dense x s)
  constructor
  · intro h n
    have e := ((level C s).cls_eq a b).mp h.symm
    have z := ((C n).F s).closed.2 (hb n) (e n)
    change ((C n).F s).mem ((x.val n - b.val n) - (a.val n - b.val n)) at z
    rwa [Group.exch, (Group.diff _ _).mpr rfl, Group.sub0] at z
  · exact same_class hb

theorem residue_zero (x : Family .completion C) (s : Int) :
    residue x s = 0 ↔ ((assemble .completion C).F s).mem x := by
  rw [← (level C s).cls_linear.1, residue_eq]
  change (∀ n, ((C n).F s).mem (x.val n - 0)) ↔ _
  simp only [Group.sub0]
  rfl

noncomputable def reduce (x : Family .completion C) : System C where
  q := residue x
  compat := by
    intro s t e
    obtain ⟨a,ha⟩ := dense x t
    rw [residue_eq.mpr ha, down_cls]
    exact (residue_eq.mpr (fun n => (C n).mono e (ha n))).symm

theorem reduce_linear : Linear (reduce (C:=C)) := by
  constructor
  · apply extSys
    intro s
    exact (residue_zero 0 s).mpr ((assemble .completion C).F s).closed.1
  · intro x y
    apply extSys
    intro s
    obtain ⟨a,ha⟩ := dense x s
    obtain ⟨b,hb⟩ := dense y s
    change residue (x-y) s = residue x s - residue y s
    rw [residue_eq.mpr ha, residue_eq.mpr hb, ← (level C s).cls_linear.2, residue_eq]
    intro n
    change ((C n).F s).mem ((x.val n - y.val n) - (a.val n - b.val n))
    rw [Group.exch]
    exact ((C n).F s).closed.2 (ha n) (hb n)

theorem unique (bound : PointwiseBounded C) {x y : Family .completion C}
    (eq : reduce x = reduce y) : x = y := by
  have zero : reduce (x-y) = 0 := (reduce_linear.2 x y).trans ((Group.diff _ _).mpr eq)
  apply ext
  intro n
  obtain ⟨s,h⟩ := bound n
  have hx := (residue_zero (x-y) s).mp (congrArg (fun z => z.q s) zero)
  exact (Group.diff _ _).mp (h _ (hx n))

/-- Quotient representatives need not form a coherent system in the sum.
At a fixed block n they stabilize once the filtration there has vanished. -/
theorem exists_lift (bound : PointwiseBounded C) (y : System C) :
    ∃ x : Family .completion C, reduce x = y := by
  let a := fun s => Classical.choose (Quotient.exists_rep (y.q s))
  have reps (s : Int) : (level C s).cls (a s) = y.q s :=
    Classical.choose_spec (Quotient.exists_rep (y.q s))
  have stable {s t : Int} (e : s ≤ t) (n : Int) :
      ((C n).F s).mem ((a t).val n - (a s).val n) := by
    have eq := y.compat e
    rw [← reps t, ← reps s, down_cls, Subgroup.cls_eq] at eq
    exact eq n
  let b := fun n => Classical.choose (bound n)
  let v := fun n => (a (b n)).val n
  have converge (s n : Int) : ((C n).F s).mem (v n - (a s).val n) := by
    by_cases h : s ≤ b n
    · exact stable h n
    · have eq : (a s).val n = v n :=
        (Group.diff _ _).mp (Classical.choose_spec (bound n) _
          (stable (show b n ≤ s by omega) n))
      rw [eq,(Group.diff _ _).mpr rfl]
      exact ((C n).F s).closed.1
  have support : ∀ s, ∃ N : Nat, ∀ n : Int, N ≤ n.natAbs → tail .completion (C n) s (v n) := by
    intro s
    obtain ⟨N,h⟩ := (a s).support s
    refine ⟨N,fun n hn => ?_⟩
    have e : (a s).val n = 0 := h n hn
    have u := converge s n
    rw [e, Group.sub0] at u
    exact u
  refine ⟨⟨v,support⟩,extSys fun s => ?_⟩
  exact ((residue_eq (x:=⟨v,support⟩) (s:=s) (a:=a s)).mpr (converge s)).trans (reps s)

noncomputable def restore (bound : PointwiseBounded C) (y : System C) :
    Family .completion C :=
  Classical.choose (exists_lift bound y)

theorem reduce_restore (bound : PointwiseBounded C) (y : System C) :
    reduce (restore bound y) = y :=
  Classical.choose_spec (exists_lift bound y)

theorem restore_linear (bound : PointwiseBounded C) : Linear (restore bound) := by
  constructor
  · apply unique bound
    rw [reduce_restore, reduce_linear.1]
  · intro a b
    apply unique bound
    rw [reduce_restore, reduce_linear.2, reduce_restore, reduce_restore]

end Completion

/-- The completed sum is the inverse limit of the sum modulo filtration.
The coordinates of the original filtration are exactly the projection
kernels, by Completion.residue_zero. -/
noncomputable def completionIso (bound : PointwiseBounded C) :
    AddIso (Family .completion C) (Completion.System C) where
  toFun := Completion.reduce
  invFun := Completion.restore bound
  linear := Completion.reduce_linear
  invLinear := Completion.restore_linear bound
  left _ := Completion.unique bound (Completion.reduce_restore bound _)
  right := Completion.reduce_restore bound


namespace Completion
universe v
variable {Y : Type v} [Group Y] {D : Int → FilteredComplex Y}
  (f : Int → X → Y) (l : ∀ n, Linear (f n))
  (hf : ∀ n, ∀ {s x}, ((C n).F s).mem x → ((D n).F s).mem (f n x))

/-- The quotient map induced by a filtered family. This applies to the
differential and homotopy as well as projection and inclusion. -/
def atLevel (s : Int) : (level C s).Mod → (level D s).Mod :=
  descend _ _ (lift f l hf) (lift_linear f l hf) (fun _ hx n => hf n (hx n))

theorem atLevel_linear (s : Int) : Linear (atLevel f l hf s) :=
  descend_linear _ _ _ _ _

theorem atLevel_cls (s : Int) (a : Family .directSum C) :
    atLevel f l hf s ((level C s).cls a) = (level D s).cls (lift f l hf a) := rfl

theorem atLevel_down {s t : Int} (e : s ≤ t) (q : (level C t).Mod) :
    down D e (atLevel f l hf t q) = atLevel f l hf s (down C e q) := by
  refine Quotient.inductionOn q ?_
  intro a
  rfl

def systemMap (x : System C) : System D where
  q s := atLevel f l hf s (x.q s)
  compat e := (atLevel_down f l hf e _).trans (congrArg (atLevel f l hf _) (x.compat e))

theorem systemMap_linear : Linear (systemMap f l hf) :=
  ⟨extSys fun s => (atLevel_linear f l hf s).1,
   fun x y => extSys fun s => (atLevel_linear f l hf s).2 (x.q s) (y.q s)⟩

/-- The action defined by the indexed contraction agrees with the inverse
limit of its finite-support quotient maps. -/
theorem natural (x : Family .completion C) :
    reduce (lift f l hf x) = systemMap f l hf (reduce x) := by
  apply extSys
  intro s
  obtain ⟨a,ha⟩ := dense x s
  change residue (lift f l hf x) s = atLevel f l hf s (residue x s)
  rw [residue_eq.mpr ha, atLevel_cls, residue_eq]
  intro n
  change ((D n).F s).mem (f n (x.val n) - f n (a.val n))
  rw [← (l n).2]
  exact hf n (ha n)

theorem restore_natural (c : PointwiseBounded C) (d : PointwiseBounded D)
    (x : System C) :
    lift f l hf (restore c x) = restore d (systemMap f l hf x) := by
  apply unique d
  rw [natural, reduce_restore, reduce_restore]

end Completion
end RE2.Compression.Indexed
