import GradedAdapter
import Nonperiodic

/-! A separately compiled adapter outside the executable quadratic interval
grammar. Every radius function works, including exponential growth. -/
namespace RE2.Boardman.External
open Bars

local instance : Group Int where
  diff := by intros; omega
  sub0 := by intros; omega
  swap := by intros; omega
  exch := by intros; omega

local instance : Group Unit where
  zero := ()
  sub _ _ := ()
  diff _ _ := ⟨fun _ => rfl, fun _ => rfl⟩
  sub0 _ := rfl
  swap _ _ := rfl
  exch _ _ _ _ := rfl

variable (radius : Nat → Nat)

def family : Family where
  alive s n := -(radius n : Int) ≤ s ∧ s ≤ radius n
  convex := by intros; omega

noncomputable def C := couple (family radius) Int

theorem colimit : (C radius).ColimZero := by
  intro s x hx
  refine (kernel_iff (family radius) _ _ hx).mpr (fun n _ => ?_)
  exact ⟨min s (-(radius n : Int)-1), by omega, by simp only [family]; omega⟩

theorem noThread (s : Int) (x : Nat → Nat → Int) (thread : (C radius).Thread s x)
    (m : Nat) : x m = 0 := by
  have lasts (k : Nat) : (C radius).Im (s+m) k (x m) := by
    induction k generalizing m with
    | zero =>
      unfold Couple.Im
      rw [show s + m + ((0 : Nat) : Int) = s + m by omega]
      exact ⟨_, thread.1 m, (C radius).idI (thread.1 m)⟩
    | succ k ih =>
      obtain ⟨a, ha, e⟩ := ih (m+1)
      unfold Couple.Im
      rw [show s + m + ((k+1 : Nat) : Int) = s + (m+1 : Nat) + k by omega]
      refine ⟨a, ha, ?_⟩
      rw [← (C radius).comp (show s+m ≤ s+(m+1 : Nat) by omega) (by omega) ha, e, thread.2]
  funext n
  change x m n = 0
  apply Classical.byContradiction
  intro h
  have alive := ((image_iff (family radius) _ _ _).mp
    (lasts ((radius n : Int) - (s+m) + 1).toNat)).2.2 n h
  simp only [family] at alive
  omega

noncomputable def target : (C radius).Limit Unit where
  π _ _ := 0
  linear _ := ⟨rfl, fun _ _ => (Group.sub0 _).symm⟩
  member _ _ := ((C radius).groupA _).1
  commute _ _ := ((C radius).li _ _).1
  unique _ _ := rfl
  lift s x h := ⟨(), fun n => (noThread radius s x h n).symm⟩

theorem cycles : (C radius).REZero := by
  intro s
  refine constantTail _ ((C radius).cyclesClosed s)
    (fun n _ h => ⟨h.1, (C radius).imDrop (Nat.le_succ n) h.2⟩) (2*s.natAbs+2) ?_
  intro r hr z hz
  have zero : (C radius).k s z = 0 := by
    funext n
    change (C radius).k s z n = 0
    apply Classical.byContradiction
    intro ne
    have alive := ((image_iff (family radius) _ _ _).mp hz.2).2.2 n ne
    have nz : z n ≠ 0 := by
      intro e
      exact ne (by change keep (family radius |>.alive (s+1)) z n = 0; simp [keep,e])
    have edge : Edge (family radius) s n := hz.1.2 n nz
    simp only [Edge, family] at alive edge
    omega
  exact ⟨hz.1, 0, ((C radius).groupA _).1, (((C radius).li _ _).1).trans zero.symm⟩

theorem strong : (C radius).Strong ((target radius).F (C radius)) :=
  (C radius).wholeLimit (target radius) (colimit radius) (cycles radius)

theorem exponential (m : Int) :
    (C (fun n => 2^n)).total.pages.Strong m ((target (fun n => 2^n)).F (C (fun n => 2^n))) :=
  ((C _).strong_pages m _).mp (strong _)

/-- Every degree stabilizes but there is no common stage. -/
def prefixImage (m n : Nat) (x : Int) : Prop := n ≤ m ∨ x = 0

theorem degreewise (m : Nat) : ∃ k, ∀ n, k ≤ n → ∀ x, prefixImage m n x ↔ prefixImage m k x := by
  exact ⟨m+1, by intro n ge x; unfold prefixImage; omega⟩

theorem nonuniform : ¬ ∃ k, ∀ m n, k ≤ n → ∀ x, prefixImage m n x ↔ prefixImage m k x := by
  rintro ⟨k, h⟩
  have := h k (k+1) (by omega) 1
  unfold prefixImage at this
  omega

theorem degreewiseML (m : Nat) : Tower.ML (prefixImage m) (fun _ x => x) := by
  have reach (k n : Nat) (x : Int) :
      Tower.Reach (prefixImage m) (fun _ z => z) k n x ↔ prefixImage m (n+k) x := by
    induction k generalizing n x with
    | zero => rfl
    | succ k ih =>
      rw [Tower.Reach, show n+k.succ = n+1+k by omega]
      constructor
      · rintro ⟨y, hy, rfl⟩; exact (ih _ _).mp hy
      · exact fun h => ⟨x, (ih _ _).mpr h, rfl⟩
  intro n
  refine ⟨m+1, fun x hx r => (reach r n x).mpr ?_⟩
  have := (reach _ _ _).mp hx
  unfold prefixImage at *
  omega

/-- On the original diagonal family, W survives even though the inverse
limit target is strong. The same family and maps occur on both sides. -/
theorem symmetric :
    (C id).Strong ((target id).F (C id)) ∧ ¬ (C id).WZero := by
  refine ⟨strong id, ?_⟩
  have ext (a b : Family) (e : a.alive = b.alive) : a = b := by
    cases a; cases b; cases e; rfl
  have eq : family id = intervals (fun n => some (-(n:Int))) (fun n => some n) := by
    apply ext
    funext s n
    simp [family, intervals]
  unfold C
  rw [eq]
  exact symmetric_nonzero (1:Int) (by omega)

open Shear

def diagonal := action (fun _ => 0) (fun _ => true)

theorem diagonalImage (k n : Nat) (a : Pair) :
    Tower.Reach allPairs diagonal k n a ↔ ∃ z, a.y = (2:Int)^k * z := by
  induction k generalizing n a with
  | zero =>
    simp [Tower.Reach, allPairs]
  | succ k ih =>
    constructor
    · rintro ⟨c, hc, rfl⟩
      obtain ⟨z, he⟩ := (ih _ _).mp hc
      refine ⟨z, ?_⟩
      change 2 * c.y = _
      rw [he, Int.pow_succ, Int.mul_comm ((2:Int)^k) 2, Int.mul_assoc]
    · rintro ⟨z, hz⟩
      refine ⟨⟨a.x, (2:Int)^k * z⟩, (ih _ _).mpr ⟨z, rfl⟩, ?_⟩
      rw [Int.pow_succ, Int.mul_comm ((2:Int)^k) 2, Int.mul_assoc] at hz
      simp [diagonal, action, ← hz]

/-- Every incoming image has full rank but loses a class at the next stage.
This control supplies positive integral multiples of both generators. -/
theorem strictlyShrinking (k n : Nat) :
    Tower.RankWitness (Tower.Reach allPairs diagonal k n) (allPairs n) ∧
    ∃ a, Tower.Reach allPairs diagonal k n a ∧ ¬ Tower.Reach allPairs diagonal (k+1) n a := by
  let e : Int → Pair := fun x => ⟨x, 0⟩
  let f : Int → Pair := fun y => ⟨0, y⟩
  constructor
  · refine ⟨[e,f], ⟨?_, ?_⟩, ?_⟩
    · intro g hg
      simp only [List.mem_cons, List.not_mem_nil, or_false] at hg
      rcases hg with rfl | rfl <;> exact ⟨rfl, fun _ _ => rfl⟩
    · rintro ⟨x,y⟩
      refine ⟨fun _ => ⟨x, f (-y), ⟨-y, 0, rfl, Group.sub0 _⟩, ?_⟩, fun _ => trivial⟩
      change Pair.mk (x-0) (0-(-y)) = Pair.mk x y
      simp
    · intro g hg
      simp only [List.mem_cons, List.not_mem_nil, or_false] at hg
      rcases hg with rfl | rfl
      · exact ⟨1, by omega, (diagonalImage _ _ _).mpr ⟨0, (Int.mul_zero _).symm⟩⟩
      · exact ⟨2^k, Nat.pow_pos (by omega), (diagonalImage _ _ _).mpr
          ⟨1, by simp [f, Int.natCast_pow]⟩⟩
  · refine ⟨⟨0, (2:Int)^k⟩, (diagonalImage _ _ _).mpr ⟨1, (Int.mul_one _).symm⟩, ?_⟩
    intro h
    obtain ⟨z, hz⟩ := (diagonalImage _ _ _).mp h
    change (2:Int)^k = _ at hz
    rw [Int.pow_succ, Int.mul_assoc] at hz
    have := Int.eq_of_mul_eq_mul_left (Int.pow_ne_zero (show (2:Int) ≠ 0 by omega))
      ((Int.mul_one _).trans hz)
    omega

end RE2.Boardman.External
