import FiniteFilteredTarget
import IntegralCoordinates

/-! The inverse limit of a bounded-above finite filtered complex is zero.
Convergence to this target is equivalent to acyclicity of the total complex. -/
namespace RE2.Compression.FiniteTarget
open RE2.Boardman RE2.Boardman.QuotientLayers Slots
variable {X : Type} [Group X] {C : FilteredComplex X}
variable {u : Int} (high : ∀ x, (C.F u).mem x → x = 0)

include high in
def inverse : C.couple.Limit Coordinates.Empty where
  π _ _ := 0
  linear _ := ⟨rfl,fun _ _ => (Group.sub0 _).symm⟩
  member s _ := (C.couple.groupA s).1
  commute _ _ := (C.couple.li _ _).1
  unique _ _ := rfl
  lift s a ha := by
    refine ⟨0,fun j => ?_⟩
    have th : C.couple.Thread (s+j) (fun k => a (j+k)) := by
      constructor
      · intro k
        simpa only [Int.natCast_add,Int.add_assoc] using ha.1 (j+k)
      · intro k
        simpa only [Int.natCast_add,Int.add_assoc,Nat.add_assoc] using ha.2 (j+k)
    exact (lim high _ _ th).symm

variable (P : Cycles C) {l : Int} (low : ∀ x, (C.F l).mem x)

include P low in
theorem acyclic_iff : C.couple.ColimZero ↔ ∀ x, C.d x = 0 → ∃ y, C.d y = x := by
  constructor
  · intro h x hx
    have he := ((colimit P low).kernel (s:=l) (x:=put C.B l x) ⟨x,low x,hx,rfl⟩).mpr
      (h _ _ ⟨x,low x,hx,rfl⟩)
    change eta P l (put C.B l x) = 0 at he
    rw [eta_put] at he
    have hn := ((homology C).classOf_zero (P.cycle x)).mp he
    rwa [P.fix _ hx] at hn
  · rintro solve s _ ⟨x,hx,dx,rfl⟩
    apply ((colimit P low).kernel ⟨x,hx,dx,rfl⟩).mp
    change eta P s (put C.B s x) = 0
    rw [eta_put]
    obtain ⟨y,e⟩ := solve x dx
    rw [← e]
    exact kill P y

include high P low in
theorem limit_iff :
    C.couple.Strong ((inverse high).F C.couple) ↔ ∀ x, C.d x = 0 → ∃ y, C.d y = x := by
  rw [← acyclic_iff P low]
  constructor
  · intro h s a ha
    let G := colimit P low
    have g := direct P low high
    apply (G.kernel ha).mp
    apply g.separated
    intro t
    have base : G.F C.couple s (G.η s a) := ⟨_,ha,rfl⟩
    suffices up : ∀ n : Nat, G.F C.couple (s+n) (G.η s a) from
      g.decreasing (t:=s+(t-s).toNat) (by omega) (up _)
    intro n
    induction n with
    | zero => simpa only [Int.natCast_zero, Int.add_zero] using base
    | succ n ih =>
      obtain ⟨A⟩ := g.graded (s+n)
      obtain ⟨B⟩ := h.graded (s+n)
      obtain ⟨z,hz⟩ := (A.left _).mp ih
      obtain ⟨y,hy⟩ := (B.right z).mp ((A.right z).mpr ⟨_,hz⟩)
      rw [Int.natCast_succ,← Int.add_assoc]
      exact (A.null hz).mpr ((B.null hy).mp rfl)
  · exact C.couple.exitingLimit (inverse high) (exiting high)
end RE2.Compression.FiniteTarget
