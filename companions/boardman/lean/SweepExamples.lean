import VariableLag
import StableSweep
import CausalSchur

/-! A nonperiodic dependency, two indistinguishable finite prefixes, and
two families of actual contractions with different stability behavior. -/
namespace RE2.Compression.SweepExamples
open RE2.Boardman RE2.Compression.CausalSchur RE2.Compression.Sweep

def halves (w : Nat → Int) : VariableLag.Pivot (fun _ => Int) where
  diag _ := id
  inv _ := id
  left _ _ := rfl
  right _ _ := rfl
  linear _ := ⟨rfl,fun _ _ => rfl⟩
  lag n x := if h : 0 < n then w n * x (n / 2) (by omega) else 0
  sub n x y := by
    split
    · exact Int.mul_sub _ _ _
    · exact (Int.sub_zero _).symm

def weight (n : Nat) : Int := n
def impostor (n : Nat) := if n < 64 then weight n else 0

theorem common (x : Nat → Int) :
    Agree 64 (VariableLag.apply (halves weight) x)
      (VariableLag.apply (halves impostor) x) := by
  intro n hn
  simp [VariableLag.apply,halves,impostor,hn]

theorem diverge : VariableLag.apply (halves weight) (fun _ => 1) 64 ≠
    VariableLag.apply (halves impostor) (fun _ => 1) 64 := by decide

theorem exact_inverse (x : Nat → Int) :
    VariableLag.apply (halves weight) (VariableLag.solve (halves weight) x) = x ∧
    VariableLag.solve (halves weight) (VariableLag.apply (halves weight) x) = x :=
  ⟨VariableLag.right _ _, VariableLag.left _ _⟩

abbrev Stream := Nat → Int

def C : FilteredComplex Stream where
  d _ := 0
  F := Flag.level
  linear := ⟨rfl, fun _ _ => (Group.sub0 _).symm⟩
  square _ := rfl
  mono := Flag.mono
  filtered := fun _ => at_zero _

theorem space : Space C where
  complete x hx := by
    refine ⟨limit x, fun n => (agree_iff _ _ _).mp ?_⟩
    intro i hi
    have e (k : Nat) (hk : i+1 ≤ k) : x k i = x (i+1) i := by
      induction hk with
      | refl => rfl
      | @step k h ih => have hi' : i+1 ≤ k := h; exact (((agree_iff _ _ _).mpr (hx k) i (by omega)).symm.trans ih)
    exact e n hi
  separated x hx := funext fun i => hx (i+1) i (by omega)

def keep : ChainMap C C := ⟨id, ⟨rfl,fun _ _ => rfl⟩, fun h => h, fun _ => rfl⟩

def stage (mask : Nat → Bool) : FilteredContraction C C where
  p := keep
  i := keep
  h x i := if mask i then x i else 0
  linear := by
    constructor
    · funext i
      change (if mask i then (0 : Int) else 0) = 0
      simp
    · intro x y
      funext i
      change (if mask i then x i - y i else (0 : Int)) =
        (if mask i then x i else 0) - (if mask i then y i else 0)
      split <;> simp
  filtered := by
    intro s x hx i hi
    simp [show x i = 0 from hx i hi]
  split _ := rfl
  homotopy x := by
    funext i
    change x i - x i = 0 - (0 - (if mask i then (0 : Int) else 0))
    simp

def good (k : Nat) := stage (fun i => decide (i < k))
def drift (k : Nat) := stage (fun _ => decide (k % 2 = 0))

theorem stable : Compatible good where
  p _ _ _ _ := (Group.diff _ _).mpr rfl
  i _ _ _ _ := (Group.diff _ _).mpr rfl
  h k x i hi := by
    apply (Group.diff _ _).mpr
    simp [good,stage,show i < k by omega,show i < k+1 by omega]

noncomputable def result : FilteredContraction C C := assemble space space good stable

theorem unstable : ¬ Compatible drift := by
  intro h
  have e := h.h 1 (fun _ => 1) 0 (by decide)
  exact (by decide : (0 : Int) - 1 ≠ 0) e

end RE2.Compression.SweepExamples
