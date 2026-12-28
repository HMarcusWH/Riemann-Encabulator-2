import Boardman

/-!
Preservation of obstruction *vanishing* under a retract of exact couples.
All levels, structure maps, and connecting shifts are part of the hypothesis.
No finiteness, uniform page bound, or inverse in a coefficient field is used.
-/
namespace RE2.Compression
open RE2.Boardman
universe u v w z q

structure Morphism {X : Type u} {Y : Type v} {U : Type w} {V : Type z}
    [Group X] [Group Y] [Group U] [Group V] (C : Couple X Y) (D : Couple U V) where
  a : Int → X → U
  e : Int → Y → V
  la : ∀ s, Linear (a s)
  le : ∀ s, Linear (e s)
  mapA : ∀ {s x}, C.A s x → D.A s (a s x)
  mapE : ∀ {s y}, C.E s y → D.E s (e s y)
  i : ∀ {s t x}, s ≤ t → C.A t x → a s (C.i s t x) = D.i s t (a t x)
  j : ∀ {s x}, C.A s x → e s (C.j s x) = D.j s (a s x)
  k : ∀ {s y}, C.E s y → a (s+1) (C.k s y) = D.k s (e s y)

variable {X : Type u} {Y : Type v} {U : Type w} {V : Type z}
  [Group X] [Group Y] [Group U] [Group V] {C : Couple X Y} {D : Couple U V}

namespace Morphism
variable (f : Morphism C D)

theorem image {s r x} (hx : C.Im s r x) : D.Im s r (f.a s x) := by
  obtain ⟨y,hy,rfl⟩ := hx
  exact ⟨_,f.mapA hy,(f.i (by omega) hy).symm⟩

theorem kernel {s x} (ha : C.A s x) (hx : C.K s x) : D.K s (f.a s x) := by
  obtain ⟨t,h,kill⟩ := hx
  exact ⟨t,h,by rw [← f.i h ha,kill,(f.la t).1]⟩

theorem double {s r x} (h : C.Double s r x) : D.Double s r (f.a s x) :=
  ⟨f.image h.1, f.kernel (C.imMem h.1) h.2⟩

theorem cycles {s r y} (h : C.Cycles s r y) : D.Cycles s r (f.e s y) :=
  ⟨f.mapE h.1,by rw [← f.k h.1]; exact f.image h.2⟩

theorem boundary {s y} (h : C.Boundary s y) : D.Boundary s (f.e s y) := by
  obtain ⟨x,ha,hk,rfl⟩ := h
  exact ⟨_, f.mapA ha, f.kernel ha hk, (f.j ha).symm⟩

theorem permanent {s y} (h : C.Permanent s y) : D.Permanent s (f.e s y) :=
  ⟨f.mapE h.1,fun r => (f.cycles (s:=s) (r:=r) ⟨h.1,h.2 r⟩).2⟩
end Morphism

/-- Only the represented subgroups need split, not the ambient groups. -/
structure Retract (C : Couple X Y) (D : Couple U V) where
  project : Morphism C D
  sectionMap : Morphism D C
  splitA : ∀ {s x}, D.A s x → project.a s (sectionMap.a s x) = x
  splitE : ∀ {s y}, D.E s y → project.e s (sectionMap.e s y) = y

namespace Retract
variable (f : Retract C D)
include f

theorem cycles_zero (h : C.REZero) : D.REZero := by
  intro s y hy
  obtain ⟨b,hb,db⟩ := h s (fun n => f.sectionMap.e s (y n))
    (fun n => f.sectionMap.cycles (hy n))
  refine ⟨fun n => f.project.e s (b n), fun n => f.project.cycles (hb n), ?_⟩
  intro n
  exact ((f.project.le s).2 _ _).symm.trans
    ((congrArg (f.project.e s) (db n)).trans (f.splitE (hy n).1))

/-- The earlier level t is chosen *after* lifting the entire sequence.
Naturality of i carries its coboundary back at precisely that level. -/
theorem whole_zero (h : C.WZero) : D.WZero := by
  intro s y hy
  obtain ⟨t,ht,b,hb,db⟩ := h s (fun n => f.sectionMap.a s (y n))
    (fun n => f.sectionMap.double (hy n))
  refine ⟨t,ht,fun n => f.project.a t (b n),fun n => f.project.double (hb n),?_⟩
  intro n
  have ha := D.imMem (hy n).1
  have g := f.project.i ht (f.sectionMap.mapA ha)
  rw [f.splitA ha] at g
  exact ((f.project.la t).2 _ _).symm.trans ((congrArg (f.project.a t) (db n)).trans g)

theorem limit_zero (h : C.LimZero) : D.LimZero := by
  intro s x hx
  have hl : C.Thread s (fun n => f.sectionMap.a (s+n) (x n)) := by
    refine ⟨fun n => f.sectionMap.mapA (hx.1 n), ?_⟩
    intro n
    exact (f.sectionMap.i (by omega) (hx.1 (n+1))).symm.trans
      (congrArg (f.sectionMap.a (s+n)) (hx.2 n))
  exact (f.splitA (hx.1 0)).symm.trans
    ((congrArg (f.project.a (s+(0:Nat))) (h s _ hl)).trans (f.project.la _).1)

theorem derived_zero (h : C.RLimZero) : D.RLimZero := by
  intro s y hy
  obtain ⟨b,hb,db⟩ := h s (fun n => f.sectionMap.a (s+n) (y n))
    (fun n => f.sectionMap.mapA (hy n))
  refine ⟨fun n => f.project.a (s+n) (b n),fun n => f.project.mapA (hb n),?_⟩
  intro n
  have g := f.project.i (s:=s+n) (by omega) (hb (n+1))
  have eq := congrArg (f.project.a (s+n)) (db n)
  rw [(f.project.la _).2,g,f.splitA (hy n)] at eq
  exact eq

theorem colimit_zero (h : C.ColimZero) : D.ColimZero := by
  intro s x hx
  have g := f.project.kernel (f.sectionMap.mapA hx) (h s _ (f.sectionMap.mapA hx))
  rw [f.splitA hx] at g
  exact g

/-- A target is still required on the recipient. Reaching it is a
direction-specific mathematical obligation. -/
theorem strong {T : Type q} [Group T] (target : D.Target T)
    (cond : D.Conditional target) (re : C.REZero) (w : C.WZero) :
    D.Strong (D.Filtration target) :=
  D.boardman_strong_convergence target cond (f.cycles_zero re) (f.whole_zero w)

theorem equivalent (g : Retract D C) :
    (C.REZero ↔ D.REZero) ∧ (C.WZero ↔ D.WZero) ∧
    (C.LimZero ↔ D.LimZero) ∧ (C.RLimZero ↔ D.RLimZero) ∧ (C.ColimZero ↔ D.ColimZero) :=
  ⟨⟨f.cycles_zero,g.cycles_zero⟩,⟨f.whole_zero,g.whole_zero⟩,
    ⟨f.limit_zero,g.limit_zero⟩,⟨f.derived_zero,g.derived_zero⟩,
    ⟨f.colimit_zero,g.colimit_zero⟩⟩

end Retract
end RE2.Compression
