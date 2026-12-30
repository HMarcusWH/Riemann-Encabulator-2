import CausalAssembly

/-! A class detected by a functional, with representatives at every depth,
obstructs separatedness of the actual colimit filtration. -/
namespace RE2.Compression.CausalAssembly
open RE2.Boardman RE2.Boardman.QuotientLayers RE2.Compression.Coordinates
open Slots
variable {X : Type} [Group X] {C : FilteredComplex X}

/-- A finite-support detection argument only needs a readout that kills
boundaries. It need not extend continuously to any completed target. -/
structure DeepClass (C : FilteredComplex X) where
  low : ∀ x, (C.F 0).mem x
  x : X
  cycle : C.d x = 0
  deep : ∀ n : Nat, ∃ y, (C.F n).mem (x - C.d y)
  readout : X → Int
  seen : readout x ≠ 0
  kills : ∀ y, readout (C.d y) = 0

/-- A single class relation x = Sx modulo boundaries can be iterated
when S commutes with the differential and raises filtration by one. -/
theorem shifted_deep (x y : X) (S : X → X) (lin : Linear S)
    (commute : ∀ t, C.d (S t) = S (C.d t))
    (raises : ∀ n : Nat, ∀ t, (C.F n).mem t → (C.F (n+1 : Nat)).mem (S t))
    (start : (C.F 0).mem x) (relation : x - C.d y = S x) :
    ∀ n : Nat, ∃ t, (C.F n).mem (x - C.d t) := by
  intro n
  induction n with
  | zero =>
    refine ⟨0,?_⟩
    rw [C.linear.1,Group.sub0]
    exact start
  | succ n ih =>
    obtain ⟨w,hw⟩ := ih
    refine ⟨y - (0 - S w),?_⟩
    have e (a b : X) : x - (a - (0 - b)) = (x-a)-b := by
      have h := Group.exch x 0 a (0-b)
      rw [Group.sub0,Group.swap] at h
      exact h
    rw [C.linear.2,C.linear.2,C.linear.1,e,relation,commute,← lin.2]
    exact raises n _ hw

theorem nonseparated {T : Type} [Group T] (e : DeepClass C) (G : C.couple.Colimit T) :
    ¬ C.couple.Strong (G.F C.couple) := by
  intro h
  have zero : atClass G e.x = 0 := by
    apply h.separated
    intro s
    let n := s.toNat
    obtain ⟨y,hy⟩ := e.deep n
    have d : C.d (e.x - C.d y) = 0 := by rw [C.linear.2,e.cycle,C.square,Group.sub0]
    have b : put C.B 0 (C.d y) = 0 := (put_zero _ _ _).mpr ⟨y,e.low y,rfl⟩
    have hz : atClass G (C.d y) = 0 := by
      unfold atClass
      rw [b,(G.linear _).1]
    apply h.decreasing (t:=(n:Int)) (by simp only [n]; omega)
    refine ⟨_,⟨_,hy,d,rfl⟩,?_⟩
    rw [← class_up G hy d, class_sub, hz, Group.sub0]
  obtain ⟨t,le,kill⟩ := (G.kernel
    (show C.couple.A 0 (put C.B 0 e.x) from ⟨_,e.low _,e.cycle,rfl⟩)).mp zero
  change C.inc t 0 (put C.B 0 e.x) = 0 at kill
  rw [C.inc_put le,put_zero] at kill
  obtain ⟨y,_,dy⟩ := kill
  exact e.seen (dy ▸ e.kills y)

end RE2.Compression.CausalAssembly
