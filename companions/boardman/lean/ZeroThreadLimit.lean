import CausalTarget

/-! When all threads vanish, construct the inverse limit. If a strong
colimit exists, the inverse-limit conclusion can hold exactly when the
entire colimit vanishes. No whole-plane obstruction is assumed here. -/
namespace RE2.Compression.ZeroThread
open RE2.Boardman RE2.Compression.Coordinates
universe u v w
variable {X : Type u} {Y : Type v} {T : Type w} [Group X] [Group Y] [Group T]
variable {C : Couple X Y}

def inverse (h : C.LimZero) : C.Limit Coordinates.Empty where
  π _ _ := 0
  linear _ := ⟨rfl,fun _ _ => (Group.sub0 _).symm⟩
  member s _ := (C.groupA s).1
  commute _ _ := (C.li _ _).1
  unique _ _ := rfl
  lift s a ha := by
    refine ⟨0,fun j => ?_⟩
    have th : C.Thread (s+j) (fun k => a (j+k)) := by
      constructor
      · intro k
        simpa only [Int.natCast_add,Int.add_assoc] using ha.1 (j+k)
      · intro k
        simpa only [Int.natCast_add,Int.add_assoc,Nat.add_assoc] using ha.2 (j+k)
    exact (h _ _ th).symm

theorem criterion (l : C.LimZero) (G : C.Colimit T)
    (g : C.Strong (G.F C)) (re : C.REZero) :
    C.Strong ((inverse l).F C) ↔ ∀ x : T, x = 0 := by
  constructor
  · intro h x
    obtain ⟨s,a,ha,rfl⟩ := G.exhaustive x
    apply g.separated
    intro t
    have base : G.F C s (G.η s a) := ⟨_,ha,rfl⟩
    suffices up : ∀ n : Nat, G.F C (s+n) (G.η s a) from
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
  · intro z
    exact C.wholeLimit (inverse l) (fun _ _ hx => (G.kernel hx).mp (z _)) re

open RE2.Compression.CausalSchur RE2.Compression.CausalTarget
open RE2.Boardman.QuotientLayers
variable {M : Coeff Int Int} {d : Op (Nat → Int) (Nat → Int)} {k : Nat}
variable {V : Type} [Group V] {D : FilteredComplex V}
variable (c : FilteredContraction D (twoTerm d)) (h : Delayed d M k)
  (p : KernelProjection M)

def target := inverse (c.iso.symm.toRetract.limit_zero (lim_zero h))

include p in
theorem test :
    D.couple.Strong ((target c h).F D.couple) ↔ ∀ x : Homology M k, x = 0 := by
  apply criterion _ (c.iso.symm.colimitTarget (colimit h p)) _ (c.iso.symm.toRetract.cycles_zero (re_zero h))
  change D.couple.Strong (D.couple.Filtration (c.iso.symm.target (.colimit (colimit h p))))
  rw [c.iso.symm.filtration]
  exact strong_source c h p

theorem head (hk : k > 0) : ¬ ∀ x : Homology M k, x = 0 := by
  intro t
  have e := t ⟨0, fun _ => 1, 0⟩
  have := congrFun (congrArg (fun x => x.b.a) e) ⟨0,hk⟩
  exact (by decide : (1:Int) ≠ 0) this

theorem quotient (a : Int) (ha : ∀ x, M.f x ≠ a) : ¬ ∀ x : Homology M k, x = 0 := by
  intro t
  have e := t ⟨0,0,fun _ => (imageM M).cls a⟩
  have eq := congrFun (congrArg (fun x => x.b.b) e) 0
  obtain ⟨x,hx⟩ := ((imageM M).cls_zero a).mp eq
  exact ha x hx

theorem unit (inj : ∀ x, M.f x = 0 → x = 0) (onto : ∀ y, ∃ x, M.f x = y) :
    ∀ x : Homology M 0, x = 0 := by
  intro x
  apply (pairEq _ _).mpr
  refine ⟨funext (fun n => Layer.Rep.ext (inj _ (x.a n).ok)),(pairEq _ _).mpr ⟨?_,?_⟩⟩
  · exact funext fun n => Fin.elim0 n
  · funext n
    change x.b.b n = 0
    exact Quotient.inductionOn (x.b.b n) (fun z => ((imageM M).cls_zero z).mpr (onto z))

end RE2.Compression.ZeroThread
