import IndexedCompression

/-!
Coordinate model for generated integral proofs. The empty module is separate
from a rank-one group. Products are balanced by the translator.
-/
namespace RE2.Compression.Coordinates
open RE2.Boardman
instance : Group Int where
  diff _ _ := by omega
  sub0 _ := by omega
  swap _ _ := by omega
  exch _ _ _ _ := by omega

structure Empty where

instance : Group Empty where
  zero := ⟨⟩
  sub _ _ := ⟨⟩
  diff _ _ := ⟨fun _ => rfl, fun _ => rfl⟩
  sub0 _ := rfl
  swap _ _ := rfl
  exch _ _ _ _ := rfl

structure Pair (X Y : Type) where
  a : X
  b : Y

variable {X Y : Type} [Group X] [Group Y]

omit [Group X] [Group Y] in
theorem pairEq (x y : Pair X Y) : x = y ↔ x.a = y.a ∧ x.b = y.b :=
  ⟨by rintro rfl; exact ⟨rfl,rfl⟩,by
    obtain ⟨a,b⟩ := x
    obtain ⟨c,d⟩ := y
    intro h
    exact (congrArg (fun x => Pair.mk x b) h.1).trans (congrArg (Pair.mk c) h.2)⟩

instance : Group (Pair X Y) where
  zero := ⟨0,0⟩
  sub x y := ⟨x.a-y.a,x.b-y.b⟩
  diff x y := by
    constructor
    · intro h
      exact (pairEq _ _).mpr ⟨(Group.diff _ _).mp (congrArg Pair.a h),
        (Group.diff _ _).mp (congrArg Pair.b h)⟩
    · rintro rfl
      exact (pairEq _ _).mpr ⟨(Group.diff x.a _).mpr rfl,(Group.diff x.b _).mpr rfl⟩
  sub0 x := (pairEq _ _).mpr ⟨Group.sub0 x.a,Group.sub0 x.b⟩
  swap x y := (pairEq _ _).mpr ⟨Group.swap x.a y.a,Group.swap x.b y.b⟩
  exch x y z u := (pairEq _ _).mpr
    ⟨Group.exch x.a y.a z.a u.a,Group.exch x.b y.b z.b u.b⟩

theorem a_sub (x y : Pair X Y) : (x-y).a = x.a-y.a := rfl
theorem b_sub (x y : Pair X Y) : (x-y).b = x.b-y.b := rfl
theorem a_zero : (0 : Pair X Y).a = 0 := rfl
theorem b_zero : (0 : Pair X Y).b = 0 := rfl

/-- Two ray slopes. This is equivalent to an affine function plus c |n|. -/
def level (a b c n : Int) := if 0 ≤ n then a+(b+c)*n else a+(b-c)*n

theorem compareLevel {a b c d e f : Int}
    (h : a ≤ d ∧ b+c ≤ e+f ∧ e-f ≤ b-c) (n : Int) :
    level a b c n ≤ level d e f n := by
  simp only [level]
  split
  · exact Int.add_le_add h.1 (Int.mul_le_mul_of_nonneg_right h.2.1 (by omega))
  · exact Int.add_le_add h.1 (Int.mul_le_mul_of_nonpos_right h.2.2 (by omega))

theorem keep {a b c d e f n s x : Int} (h : level a b c n < s → x = 0)
    (q : level d e f n < s) (horder : a ≤ d ∧ b+c ≤ e+f ∧ e-f ≤ b-c) : x = 0 :=
  h (Int.lt_of_le_of_lt (compareLevel horder n) q)

end RE2.Compression.Coordinates
