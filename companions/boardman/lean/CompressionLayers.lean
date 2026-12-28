import FilteredContraction

/-!
Apply the quotient image and truncated image transfers from Zeta-23 to
the actual filtered projection. Splitting turns the quotient image map
into an isomorphism after removing the full kernel on the source side.
-/
namespace RE2.Compression.FilteredContraction
open RE2.Boardman RE2.Boardman.QuotientLayers
universe u v
variable {X : Type u} {Y : Type v} [Group X] [Group Y]
  {C : FilteredComplex X} {D : FilteredComplex Y} (r : FilteredContraction C D)

def leftLayer (s t : Int) (b : Multiplier r.p.f) : Subgroup X :=
  ((C.G s).join (Subgroup.ker r.p.f r.p.linear)).join ((C.F t).map b.src b.srcLinear)

def rightLayer (s t : Int) (b : Multiplier r.p.f) : Subgroup Y :=
  (D.G s).join (((C.F t).map r.p.f r.p.linear).map b.dst b.dstLinear)

/-- The lifted representative differs by an element of the full kernel.
This applies even when the kernel is not contained in the chosen layer. -/
theorem roundtrip (s t : Int) (b : Multiplier r.p.f) (x : X) :
    (r.leftLayer s t b).cls (r.i.f (r.p.f x)) = (r.leftLayer s t b).cls x := by
  apply (Subgroup.cls_eq _ _ _).mpr
  let z := r.i.f (r.p.f x) - x
  have hz : r.p.f (0-z) = 0 := by
    unfold z
    rw [r.p.linear.2, r.p.linear.1, r.p.linear.2, r.split, (Group.diff _ _).mpr rfl, Group.sub0]
  have rev : 0 - (0 - z) - 0 = z := by rw [Group.sub0, Group.swap]
  exact ⟨_,_,⟨0,0-z,(C.G s).closed.1,hz,rfl⟩,
    ((C.F t).map b.src b.srcLinear).closed.1,rev⟩

theorem restoreLayer (s t : Int) (b : Multiplier r.p.f) :
    ∀ x, (r.rightLayer s t b).mem x → (r.leftLayer s t b).mem (r.i.f x) := by
  rintro _ ⟨u,_,hu,⟨_,⟨x,hx,rfl⟩,rfl⟩,rfl⟩
  let L := r.leftLayer s t b
  have e : L.cls (r.i.f u - b.src x) = 0 := by
    apply (L.cls_zero _).mpr
    exact ⟨_,_,⟨_,0,r.i.graded s _ hu,(Subgroup.ker r.p.f r.p.linear).closed.1,Group.sub0 _⟩,
      ⟨x,hx,rfl⟩,rfl⟩
  apply (L.cls_zero _).mp
  rw [← b.commutes, r.i.linear.2, L.cls_linear.2, r.roundtrip s t b, ← L.cls_linear.2]
  exact e

theorem layers (s t : Int) (a b : Multiplier r.p.f) :
    let L := r.leftLayer s t b
    let T := r.rightLayer s t b
    ∃ e : AddIso L.Mod T.Mod, (∀ x, e.toFun (L.cls x) = T.cls (r.p.f x)) ∧
      image (image (image (C.F t).mem a.src) L.cls) e.toFun =
        image (image (image (C.F t).mem r.p.f) a.dst) T.cls := by
  intro L T
  obtain ⟨g,hg,onRep,_,_,layer⟩ := quotient_image_filtration
    (C.F t) (C.G s) (D.G s) r.p.f r.p.linear (r.p.graded s) a b
  let h := descend T L r.i.f r.i.linear (r.restoreLayer s t b)
  refine ⟨⟨g,h,hg,descend_linear _ _ _ _ _,?_,?_⟩,onRep,layer⟩
  · intro y
    refine Quotient.inductionOn y ?_
    intro x
    change h (g (L.cls x)) = L.cls x
    exact (congrArg h (onRep x)).trans (r.roundtrip s t b x)
  · intro y
    refine Quotient.inductionOn y ?_
    intro x
    change g (L.cls (r.i.f x)) = T.cls x
    exact (onRep (r.i.f x)).trans (congrArg T.cls (r.split x))

/-- A chain endomorphism preserves all graded boundaries. Its powers
advance the marked layer of the receiving quotient. -/
theorem advance (s t : Int) (p : ChainMap D D) {a j : Nat} (ha : a ≤ j) (x : Y)
    (hx : (truncated ((C.F t).map r.p.f r.p.linear) (D.G s) p.f p.linear a).mem x) :
    (truncated ((C.F t).map r.p.f r.p.linear) (D.G s) p.f p.linear j).mem
      (power p.f (j-a) x) :=
  pow_sub_smul_mem_truncated_image _ _ _ _ (p.graded s) ha x hx

end RE2.Compression.FilteredContraction
