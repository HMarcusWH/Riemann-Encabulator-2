import CausalTarget

/-!
Direct-sum target test for a single residual delay. This tests the
target filtration in Boardman's completeness definition. It does not
replace a proof that a chosen pivot preserves finite support.
-/
namespace RE2.Compression.CausalSupport
open RE2.Boardman RE2.Compression.Coordinates RE2.Compression.CausalSchur
open RE2.Compression.CausalTarget

variable {X Y : Type} [Group X] [Group Y]

/-- A direct sum, with each element carrying its own finite bound. -/
def finite (X : Type) [Group X] : Layer (Nat → X) where
  mem := Bars.Sum (fun _ => True)
  null x := x = 0
  closed := Bars.groupSum _
  kernel := ⟨rfl,fun x y => (Group.diff _ _).mpr (x.trans y.symm)⟩

abbrev Direct (X : Type) [Group X] := (finite X).Rep

def segment (x : X) (r : Nat) : Direct X :=
  ⟨fun n => if n < r then x else 0,
    ⟨r,fun _ hn => ite_eq_right (Nat.not_lt.mpr hn)⟩,fun _ _ => trivial⟩

/-- Kernel coordinates live in their original positions. The cokernel
coordinates start after k unrestricted target coordinates. -/
abbrev Target (M : Coeff X Y) (k : Nat) :=
  Pair (Direct (kernel M).Rep) (Pair (Fin k → Y) (Direct (imageM M).Mod))

variable {M : Coeff X Y} {k : Nat}

def F (M : Coeff X Y) (k : Nat) (s : Int) (z : Target M k) : Prop :=
  Before s z.a.val ∧
  (∀ i : Fin k, (i.val:Int) < s → z.b.a i = 0) ∧
  ∀ n : Nat, (n:Int)+k < s → z.b.b.val n = 0

/-- Partial sums of a repeated kernel class give a compatible family
with no lift unless the class is zero. -/
theorem kernel_zero (complete : Couple.Complete (F M k)) (x : (kernel M).Rep) :
    x = 0 := by
  let q : Nat → Target M k := fun n => ⟨segment x n,0,0⟩
  have compatible : ∀ n : Nat, F M k n (q n - q (n+1)) := by
    intro n
    refine ⟨?_,fun _ _ => Group.sub0 _,fun _ _ => Group.sub0 (0 : (imageM M).Mod)⟩
    intro j hj
    exact (Group.diff _ _).mpr ((ite_eq_left (show j < n by omega)).trans
      (ite_eq_left (show j < n+1 by omega)).symm)
  obtain ⟨b,hb⟩ := complete q compatible
  obtain ⟨n,hn⟩ := b.a.ok.1
  have e : (segment x (n+1)).val n = b.a.val n :=
    (Group.diff _ _).mp ((hb (n+1)).1 n (by omega))
  exact (ite_eq_left (Nat.lt_succ_self n)).symm.trans (e.trans (hn n (Nat.le_refl n)))

/-- The same failure occurs for a repeated torsion class, even though
each class may have finite order. -/
theorem cokernel_zero (complete : Couple.Complete (F M k)) (x : (imageM M).Mod) :
    x = 0 := by
  let q : Nat → Target M k := fun n => ⟨0,0,segment x n⟩
  have compatible : ∀ n : Nat, F M k n (q n - q (n+1)) := by
    intro n
    refine ⟨fun _ _ => Group.sub0 _,fun _ _ => Group.sub0 _,?_⟩
    intro j hj
    exact (Group.diff _ _).mpr ((ite_eq_left (show j < n by omega)).trans
      (ite_eq_left (show j < n+1 by omega)).symm)
  obtain ⟨b,hb⟩ := complete q compatible
  obtain ⟨n,hn⟩ := b.b.b.ok.1
  have e : (segment x (n+k+1)).val n = b.b.b.val n :=
    (Group.diff _ _).mp ((hb (n+k+1)).2.2 n (by omega))
  exact (ite_eq_left (show n < n+k+1 by omega)).symm.trans (e.trans (hn n (Nat.le_refl n)))

theorem complete_iff :
    Couple.Complete (F M k) ↔
      (∀ x : (kernel M).Rep, x = 0) ∧ (∀ y : (imageM M).Mod, y = 0) := by
  constructor
  · intro h
    exact ⟨kernel_zero h,cokernel_zero h⟩
  · rintro ⟨a,b⟩ q hq
    have stable (i : Fin k) (n r : Nat) (hi : i.val < n) :
        (q n).b.a i = (q (n+r)).b.a i := by
      induction r with
      | zero => rfl
      | succ r ih =>
        exact ih.trans ((Group.diff _ _).mp ((hq (n+r)).2.1 i (by omega)))
    refine ⟨q k,?_⟩
    intro n
    refine ⟨fun j _ => a _,?_,fun j _ => b _⟩
    intro i hi
    have e := stable i n k (by omega)
    rw [Nat.add_comm n k] at e
    exact (Group.diff _ _).mpr (e.trans (stable i k n i.isLt).symm)

theorem torsion_failure : ¬ Couple.Complete (F Benchmark.two 1) :=
  fun h => Benchmark.order_two.1 (cokernel_zero h _)

end RE2.Compression.CausalSupport
