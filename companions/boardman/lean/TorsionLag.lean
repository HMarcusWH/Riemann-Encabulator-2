import QuotientLayers
import TowerSections
import VariableLag

/-! A rank-changing three-term cochain complex on genuine quotient groups.
A triangular pivot updates both adjacent maps. The same coordinate extension
splits the rectangular transitions in the product-difference calculation. -/
namespace RE2.Compression.TorsionLag
open RE2.Boardman RE2.Boardman.QuotientLayers

local instance : Group Int where
  diff _ _ := by omega
  sub0 _ := by omega
  swap _ _ := by omega
  exch _ _ _ _ := by omega

def even : Subgroup Int where
  mem x := ∃ k : Int, x = 2*k
  closed := by
    refine ⟨⟨0,rfl⟩,?_⟩
    rintro a b ⟨u,rfl⟩ ⟨v,rfl⟩
    exact ⟨u-v,by omega⟩

abbrev T := even.Mod
abbrev Cell (n : Nat) := Fin (n+1) → T
abbrev Stream := ∀ n : Nat, Cell n

theorem order_two : even.cls 1 ≠ 0 ∧ even.cls (1+1) = 0 := by
  constructor
  · intro h
    obtain ⟨k,e⟩ := (even.cls_zero 1).mp h
    omega
  · exact (even.cls_zero _).mpr ⟨1,rfl⟩

local instance {n : Nat} : Group (Cell n) where
  zero := fun _ => 0
  sub x y := fun j => x j - y j
  diff x y := by
    constructor
    · exact fun h => funext fun j => (Group.diff _ _).mp (congrFun h j)
    · rintro rfl
      exact funext fun j => (Group.diff (x j) (x j)).mpr rfl
  swap x y := funext fun j => Group.swap (x j) (y j)
  sub0 x := funext fun j => Group.sub0 (x j)
  exch x y z t := funext fun j => Group.exch (x j) (y j) (z j) (t j)

def take (n : Nat) (x : Cell (n+1)) : Cell n := fun i => x ⟨i.val,by omega⟩
def extend (n : Nat) (x : Cell n) : Cell (n+1) :=
  fun i => if h : i.val < n+1 then x ⟨i.val,h⟩ else 0

theorem split (n : Nat) (x : Cell n) : take n (extend n x) = x := by
  funext i
  simp [take,extend,i.isLt]

theorem sub (n : Nat) (x y : Cell n) :
    extend n (x-y) = extend n x - extend n y := by
  funext i
  change _ = extend n x i - extend n y i
  unfold extend
  split
  · rfl
  · exact ((Group.diff _ _).mpr rfl).symm

theorem rectangular (y : Stream) : ∃ x : Stream, ∀ n, x n - take n (x (n+1)) = y n :=
  ⟨Tower.lift extend y, Tower.product_difference take extend split y⟩

def pivot : VariableLag.Pivot Cell where
  diag _ := id
  inv _ := id
  left _ _ := rfl
  right _ _ := rfl
  linear _ := ⟨rfl,fun _ _ => rfl⟩
  lag n := match n with
    | 0 => fun _ => 0
    | j+1 => fun x => extend j (x j (by omega))
  sub n := by
    cases n with
    | zero => exact fun _ _ => ((Group.diff _ _).mpr rfl).symm
    | succ j => exact fun x y => sub j (x j (by omega)) (y j (by omega))

def A := VariableLag.apply pivot
def H := VariableLag.solve pivot

def d₀ (x : Stream) : Stream × Stream := (A x,x)
def d₁ (x : Stream × Stream) : Stream := fun n => x.2 n - H x.1 n
def basis (x : Stream × Stream) := (x.1,d₁ x)
def undo (x : Stream × Stream) : Stream × Stream := (x.1,fun n => H x.1 n - (0 - x.2 n))

theorem square (x : Stream) : d₁ (d₀ x) = fun _ => 0 := by
  funext n
  simp only [d₀,d₁,H,A,VariableLag.left]
  exact (Group.diff _ _).mpr rfl

theorem first (x : Stream) : basis (d₀ x) = (A x, fun _ => 0) :=
  Prod.ext rfl (square x)

theorem second (x : Stream × Stream) : d₁ (undo x) = x.2 := by
  funext n
  let z := H x.1 n
  let t := x.2 n
  change z - (0 - t) - z = t
  have e := Group.exch z (0 - t) 0 (0 - t)
  rw [Group.sub0,Group.swap,(Group.diff _ _).mpr rfl,Group.sub0] at e
  have h := equalDiff (a:=z) (b:=(0 : Cell n)) (e.trans (Group.sub0 z).symm)
  rw [Group.sub0] at h
  exact h

theorem forward (x : Stream × Stream) : basis (undo x) = x :=
  Prod.ext rfl (second x)

theorem backward (x : Stream × Stream) : undo (basis x) = x := by
  refine Prod.ext rfl (funext fun n => ?_)
  let z := H x.1 n
  let t := x.2 n
  change z - (0 - (t-z)) = t
  have e : 0 - (t-z) = z-t := by
    rw [← (Group.diff z z).mpr rfl,Group.exch, (Group.diff z z).mpr rfl,Group.sub0]
  rw [e,Group.swap]

theorem nonzero : (∃ x, (d₀ x).2 0 ⟨0,by decide⟩ ≠ 0) ∧
    (∃ x, d₁ x 0 ⟨0,by decide⟩ ≠ 0) := by
  let y : Stream := fun _ _ => even.cls 1
  exact ⟨⟨y,order_two.1⟩,⟨undo (y,y),by rw [second]; exact order_two.1⟩⟩

theorem inverse_filtered (x y : Stream) (k : Nat) (e : ∀ i, i < k → x i = y i) :
    ∀ i, i < k → H x i = H y i := VariableLag.coherent pivot x y k e

/-- Elimination on the original three-term source, including both neighboring
differentials and the actual quotient tower. -/
def Elimination : Prop :=
  (∀ x, H (A x) = x) ∧ (∀ x, A (H x) = x) ∧
  (∀ x y k, (∀ i, i < k → x i = y i) → ∀ i, i < k → H x i = H y i) ∧
  (∀ x, d₁ (d₀ x) = fun _ => 0) ∧
  (∀ x, undo (basis x) = x) ∧ (∀ x, basis (undo x) = x) ∧
  (∀ x, basis (d₀ x) = (A x, fun _ => 0)) ∧ (∀ x, d₁ (undo x) = x.2) ∧
  (∃ x, (d₀ x).2 0 ⟨0,by decide⟩ ≠ 0) ∧ (∃ x, d₁ x 0 ⟨0,by decide⟩ ≠ 0) ∧
  (∀ y : Stream, ∃ x : Stream, ∀ n, x n - take n (x (n+1)) = y n) ∧
  even.cls 1 ≠ 0 ∧ even.cls (1+1) = 0

theorem eliminate : Elimination :=
  ⟨VariableLag.left pivot, VariableLag.right pivot, inverse_filtered, square,
   backward, forward, first, second, nonzero.1, nonzero.2, rectangular, order_two⟩

/-- Deleting the diagonal leaves the same strict lag. No input can
produce the nonzero class at the initial coordinate. -/
def singular (x : Stream) : Stream := fun n => 0 - pivot.lag n (fun j _ => x j)

theorem no_right : ¬ ∃ g : Stream → Stream, ∀ y, singular (g y) = y := by
  rintro ⟨g, h⟩
  let y : Stream := fun _ _ => even.cls 1
  have e := congrArg (fun z : Stream => z 0 ⟨0, by decide⟩) (h y)
  have st : singular (g y) 0 = 0 := (Group.diff _ _).mpr rfl
  change singular (g y) 0 ⟨0, by decide⟩ = even.cls 1 at e
  rw [st] at e
  exact order_two.1 e.symm

end RE2.Compression.TorsionLag
