import Boardman

/-!
A tower certificate uses actual integral lifts and a finite covering of
one incoming image by cosets, separately at each target.  The entry stage
need not be a stabilization stage.  No uniform bound on the tower is assumed.
-/
namespace RE2.Boardman
universe u v
variable {X : Type u} {Y : Type v} [Group X] [Group Y]

namespace Tower
variable (P : Nat → X → Prop) (f : Nat → X → X)

/-- The persistent subgroup has integral lifts at every level. -/
structure Persistent (S : Nat → X → Prop) : Prop where
  closed : ∀ n, Closed (S n)
  inside : ∀ n x, S n x → P n x
  onto : ∀ n x, S n x ↔ ∃ y, S (n+1) y ∧ f n y = x

def Covered (S H : X → Prop) : Prop :=
  ∃ reps : List X, ∀ x, H x → ∃ y ∈ reps, S (x-y)

theorem persistent_reach {S} (h : Persistent P f S) (k n : Nat) (x : X) (hx : S n x) :
    Reach P f k n x := by
  induction k generalizing n x with
  | zero => exact h.inside n x hx
  | succ k ih =>
    obtain ⟨y, hy, rfl⟩ := (h.onto n x).mp hx
    exact ⟨y, ih _ _ hy, rfl⟩

omit [Group X] in
theorem finiteStage (mor : Morphism P f) (n : Nat) (l : List X) :
    ∃ k, ∀ x ∈ l, Reach P f k n x → ∀ r, Reach P f r n x := by
  induction l with
  | nil => exact ⟨0, by simp⟩
  | cons a l ih =>
    obtain ⟨k, hk⟩ := ih
    have e : ∃ t, Reach P f t n a → ∀ r, Reach P f r n a := by
      by_cases good : ∀ r, Reach P f r n a
      · exact ⟨0, fun _ => good⟩
      · obtain ⟨t, ht⟩ := Classical.not_forall.mp good
        exact ⟨t, fun ha => (ht ha).elim⟩
    obtain ⟨t, ht⟩ := e
    refine ⟨max t k, fun x member hx => ?_⟩
    rcases List.mem_cons.mp member with rfl | m
    · exact ht (drop P f mor _ _ _ (by omega) _ hx)
    · exact hk x m (drop P f mor _ _ _ (by omega) _ hx)

variable (cl : ∀ n, Closed (P n)) (lin : ∀ n, Linear (f n)) (mor : Morphism P f)
include cl lin in
theorem reachClosed (k n : Nat) : Closed (Reach P f k n) := by
  have sub {a b} (ha : Reach P f k n a) (hb : Reach P f k n b) :=
    difference P f cl f f (fun i a b => ((lin i).2 a b).symm) k n ha hb
  obtain ⟨x, hx⟩ := point P f (fun i => (cl i).1) k n
  exact ⟨(Group.diff x x).mpr rfl ▸ sub hx hx, fun ha hb => sub ha hb⟩

include cl lin mor in
theorem finiteResidual (S : Nat → X → Prop) (h : Persistent P f S)
    (cover : ∀ n, ∃ k, Covered (S n) (Reach P f k n)) : ML P f := by
  intro n
  obtain ⟨k, reps, hk⟩ := cover n
  obtain ⟨t, ht⟩ := finiteStage P f mor n reps
  refine ⟨max k t, fun x hx r => ?_⟩
  obtain ⟨y, hy, hxy⟩ := hk _ (drop P f mor _ _ _ (by omega) _ hx)
  have every := fun i => persistent_reach P f h i n _ hxy
  have yt : Reach P f t n y := by
    have xt := drop P f mor n t _ (by omega) x hx
    simpa only [Group.swap] using (reachClosed P f cl lin t n).2 xt (every t)
  have closed := reachClosed P f cl lin r n
  have neg := closed.2 (reachClosed P f cl lin r n).1 (ht _ hy yt r)
  have eq : x - y - (0 - y) = x := by rw [Group.exch, (Group.diff y y).mpr rfl, Group.sub0, Group.sub0]
  exact eq ▸ closed.2 (every r) neg

include cl lin mor in
theorem stableImage (ml : ML P f) : Persistent P f (fun n x => ∀ r, Reach P f r n x) := by
  refine ⟨fun n => ⟨fun r => (reachClosed P f cl lin r n).1,
    fun a b r => (reachClosed P f cl lin r n).2 (a r) (b r)⟩, fun _ _ h => h 0, ?_⟩
  intro n x
  constructor
  · intro hx
    obtain ⟨t, ht⟩ := ml (n+1)
    obtain ⟨y, hy, h⟩ := hx (t+1)
    exact ⟨y, ht _ hy, h⟩
  · rintro ⟨y, hy, rfl⟩ r
    cases r with
    | zero => exact mor n y (hy 0)
    | succ r => exact ⟨y, hy r, rfl⟩

include cl lin mor in
theorem ml_iff_finiteResidual :
    ML P f ↔ ∃ S, Persistent P f S ∧ ∀ n, ∃ k, Covered (S n) (Reach P f k n) := by
  constructor
  · intro ml
    refine ⟨_, stableImage P f cl lin mor ml, fun n => ?_⟩
    obtain ⟨k, hk⟩ := ml n
    exact ⟨k, [0], fun x hx => ⟨0, List.mem_singleton_self _, by
      rw [Group.sub0]; exact hk _ hx⟩⟩
  · rintro ⟨S, h, cover⟩
    exact finiteResidual P f cl lin mor S h cover

/-- Integral generators in an arbitrary group presentation, including torsion.
Each g sends an integer coefficient to the corresponding group element. -/
def Generator (g : Int → X) : Prop :=
  g 0 = 0 ∧ ∀ a b, g (a-b) = g a - g b

def Span : List (Int → X) → X → Prop
  | [], x => x = 0
  | g :: gs, x => ∃ a y, Span gs y ∧ g a - y = x

def Generates (gs : List (Int → X)) (H : X → Prop) : Prop :=
  (∀ g ∈ gs, Generator g) ∧ ∀ x, H x ↔ Span gs x

/-- This is the cleared-denominator version of equal ranks for S ⊆ H.
A positive multiple of each generator has a genuine integral preimage in S. -/
def RankWitness (S H : X → Prop) : Prop :=
  ∃ gs, Generates gs H ∧ ∀ g ∈ gs, ∃ m : Nat, 0 < m ∧ S (g m)

theorem multiple {S : X → Prop} (c : Closed S) (g : Int → X) (hg : Generator g)
    (m : Int) (hm : S (g m)) (k : Int) : S (g (m * k)) := by
  have pos (i : Nat) : S (g (m * i)) := by
    induction i with
    | zero => simpa only [Int.ofNat_zero, Int.mul_zero, hg.1] using c.1
    | succ i ih =>
      rw [Int.natCast_succ, Int.mul_add, Int.mul_one,
          show m * i + m = m * i - (0 - m) by omega, hg.2, hg.2, hg.1]
      exact c.2 ih (c.2 c.1 hm)
  cases k with
  | ofNat i => exact pos i
  | negSucc i =>
    rw [Int.negSucc_eq, Int.mul_neg, show -(m * (i+1)) = 0 - (m * (i+1)) by omega,
        hg.2, hg.1, ← Int.natCast_succ]
    exact c.2 c.1 (pos _)

theorem rankCover {S H : X → Prop} (c : Closed S) (h : RankWitness S H) : Covered S H := by
  obtain ⟨gs, ⟨gen, span⟩, mult⟩ := h
  have aux : Covered S (Span gs) := by
    clear span
    induction gs with
    | nil =>
      refine ⟨[0], fun x hx => ⟨0, List.mem_singleton_self _, ?_⟩⟩
      change x = 0 at hx
      rw [hx, Group.sub0]
      exact c.1
    | cons g gs ih =>
      have hg := gen g (List.mem_cons_self ..)
      obtain ⟨m, hm, hgm⟩ := mult g (List.mem_cons_self ..)
      obtain ⟨reps, cover⟩ := ih (fun f e => mult f (List.mem_cons_of_mem _ e))
        (fun f e => gen f (List.mem_cons_of_mem _ e))
      refine ⟨(List.range m).flatMap (fun i : Nat => reps.map (fun y => g i - y)), ?_⟩
      rintro _ ⟨a, y, hy, rfl⟩
      obtain ⟨z, hz, hyz⟩ := cover y hy
      have lo := Int.emod_nonneg a (show (m : Int) ≠ 0 by omega)
      have hi := Int.emod_lt_of_pos a (show (m : Int) > 0 by omega)
      refine ⟨g (a % m) - z, List.mem_flatMap.mpr ⟨(a % m).toNat, List.mem_range.mpr (by omega),
        List.mem_map.mpr ⟨z, hz, ?_⟩⟩, ?_⟩
      · rw [Int.toNat_of_nonneg lo]
      · have d := Int.emod_add_mul_ediv a m
        rw [Group.exch, ← hg.2, show a - a % m = m * (a / m) by omega]
        exact c.2 (multiple c g hg m hgm _) hyz
  obtain ⟨l, hl⟩ := aux
  exact ⟨l, fun x hx => hl _ ((span x).mp hx)⟩

theorem span_zero (gs : List (Int → X)) (gen : ∀ g ∈ gs, Generator g) : Span gs 0 := by
  induction gs with
  | nil => exact rfl
  | cons g gs ih =>
    refine ⟨0, 0, ih (fun f e => gen f (List.mem_cons_of_mem _ e)), ?_⟩
    rw [Group.sub0, (gen g (List.mem_cons_self ..)).1]

theorem span_single (gs : List (Int → X)) (gen : ∀ g ∈ gs, Generator g)
    (g : Int → X) (hg : g ∈ gs) (z : Int) : Span gs (g z) := by
  induction gs generalizing z with
  | nil => simp at hg
  | cons f gs ih =>
    have tail := fun g h => gen g (List.mem_cons_of_mem f h)
    rcases List.mem_cons.mp hg with rfl | e
    · exact ⟨z, 0, span_zero gs tail, Group.sub0 _⟩
    · refine ⟨0, g (0-z), ih tail e _, ?_⟩
      rw [(gen _ (List.mem_cons_self ..)).1, (tail g e).2, (tail g e).1, Group.swap]

include cl lin mor in
theorem ml_iff_rank (fg : ∀ n k, ∃ gs, Generates gs (Reach P f k n)) :
    ML P f ↔ ∃ S, Persistent P f S ∧ ∀ n, ∃ k, RankWitness (S n) (Reach P f k n) := by
  constructor
  · intro ml
    refine ⟨_, stableImage P f cl lin mor ml, fun n => ?_⟩
    obtain ⟨k, hk⟩ := ml n
    obtain ⟨gs, gen⟩ := fg n k
    exact ⟨k, gs, gen, fun g hg =>
      ⟨1, Nat.zero_lt_one, hk _ ((gen.2 _).mpr (span_single gs gen.1 g hg _))⟩⟩
  · rintro ⟨S, h, levels⟩
    apply finiteResidual P f cl lin mor S h
    intro n
    obtain ⟨k, rank⟩ := levels n
    exact ⟨k, rankCover (h.closed n) rank⟩

end Tower
namespace Couple
variable (C : Couple X Y)

theorem stableCycles (ml : ∀ s, Tower.ML (C.Cycles s) (fun _ x => x)) : C.REZero :=
  fun s => Tower.mlDifference _ _ (C.cyclesClosed s) (fun _ => ⟨rfl, fun _ _ => rfl⟩)
    (fun n _ h => ⟨h.1, C.imDrop (Nat.le_succ n) h.2⟩) (ml s)

/-- Sufficient only. The outer colimit can kill nonzero inner classes. -/
theorem stableDouble (ml : ∀ s, Tower.ML (C.Double s) (fun _ x => x)) : C.WZero := by
  intro s y hy
  obtain ⟨b, hb, e⟩ := Tower.mlDifference _ _ (C.doubleClosed s) (fun _ => ⟨rfl, fun _ _ => rfl⟩)
    (fun n _ h => ⟨C.imDrop (Nat.le_succ n) h.1, h.2⟩) (ml s) y hy
  refine ⟨s, Int.le_refl _, b, hb, fun n => ?_⟩
  obtain ⟨a, ha, eqa⟩ := (hy n).1
  have h : C.A s (y n) := eqa ▸ C.mapI (by omega) ha
  rw [C.idI h]
  exact e n

/-- A single bounded potential must decrease on genuinely nested crossings.
The cap is on actual chains for this same couple and these fixed choices. -/
theorem rankedCrossing {l h : Int} (gap : l < h) (rank : Int → Int → Nat) (bound : Nat)
    (cap : ∀ t u, t ≤ l → h ≤ u → ¬ C.DZero t u → rank t u < bound)
    (step : ∀ t u a b, t ≤ l → h ≤ u → ¬ C.DZero t u →
      a < t → u < b → ¬ C.DZero a b → rank a b < rank t u) : C.WZero := by
  apply C.nested_gain_exclusion gap bound
  intro n
  have aux (k : Nat) (i j : Int) (hi : i ≤ l) (hj : h ≤ j)
      (maximal : ∀ t u, t ≤ i → j ≤ u → ¬ C.DZero t u → rank t u < k)
      (chain : C.Nested n i j) : n ≤ k := by
    induction n generalizing k i j with
    | zero => exact Nat.zero_le _
    | succ n ih =>
      obtain ⟨t, u, ht, hu, actual, tail⟩ := chain
      have small := maximal t u ht hu actual
      have le := ih (rank t u) (t-1) (u+1) (by omega) (by omega)
        (fun a b ha hb => step t u a b (by omega) (by omega) actual (by omega) (by omega)) tail
      omega
  exact aux bound l h (Int.le_refl _) (Int.le_refl _) cap

end Couple
end RE2.Boardman
