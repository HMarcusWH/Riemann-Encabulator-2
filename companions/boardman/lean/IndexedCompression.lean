import FilteredContraction

/-!
Coordinatewise contraction of a two-sided family. In the completed sum, every
fixed filtration quotient has finite support. No bound on a common page, the
ranks of the matrices, or the length of the filtration is used.
-/
namespace RE2.Compression.Indexed
open RE2.Boardman RE2.Boardman.QuotientLayers
universe u v
variable {X : Type u} {Y : Type v} [Group X] [Group Y]

inductive Mode where
  | directSum
  | product
  | completion

def tail (m : Mode) (C : FilteredComplex X) (s : Int) (x : X) : Prop :=
  match m with
  | .directSum => x = 0
  | .product => True
  | .completion => (C.F s).mem x

theorem closed (m : Mode) (C : FilteredComplex X) (s : Int) : Closed (tail m C s) := by
  cases m with
  | directSum =>
    refine ⟨rfl, ?_⟩
    intro x y hx hy
    change x = 0 at hx
    change y = 0 at hy
    exact (Group.diff _ _).mpr (hx.trans hy.symm)
  | product => exact ⟨trivial,fun _ _ => trivial⟩
  | completion => exact (C.F s).closed

structure Family (m : Mode) (C : Int → FilteredComplex X) where
  val : Int → X
  support : ∀ s, ∃ N : Nat, ∀ n : Int, N ≤ n.natAbs → tail m (C n) s (val n)

variable {m : Mode} {C : Int → FilteredComplex X} {D : Int → FilteredComplex Y}

theorem ext {x y : Family m C} (h : ∀ n, x.val n = y.val n) : x = y := by
  cases x
  cases y
  congr
  exact funext h

instance : Group (Family m C) where
  zero := ⟨fun _ => 0, fun s => ⟨0,fun n _ => (closed m (C n) s).1⟩⟩
  sub x y := ⟨fun n => x.val n - y.val n, by
    intro s
    obtain ⟨a,p⟩ := x.support s
    obtain ⟨b,q⟩ := y.support s
    exact ⟨a+b,fun n h => (closed m (C n) s).2 (p n (by omega)) (q n (by omega))⟩⟩
  diff x y := by
    constructor
    · intro h
      exact ext fun n => (Group.diff _ _).mp (congrArg (fun z => z.val n) h)
    · rintro rfl
      exact ext fun n => (Group.diff _ _).mpr rfl
  sub0 x := ext fun n => Group.sub0 (x.val n)
  swap x y := ext fun n => Group.swap (x.val n) (y.val n)
  exch a b c d := ext fun n => Group.exch (a.val n) (b.val n) (c.val n) (d.val n)

/-- Each output has just one input block even on the full product. -/
def lift (f : Int → X → Y) (l : ∀ n, Linear (f n))
    (hf : ∀ n, ∀ {s x}, ((C n).F s).mem x → ((D n).F s).mem (f n x))
    (x : Family m C) : Family m D where
  val n := f n (x.val n)
  support := by
    intro s
    obtain ⟨b,h⟩ := x.support s
    refine ⟨b,fun n hn => ?_⟩
    have e := h n hn
    cases m with
    | directSum =>
      change x.val n = 0 at e
      rw [e]
      exact (l n).1
    | product => trivial
    | completion => exact hf n e

theorem lift_linear (f : Int → X → Y) (l : ∀ n, Linear (f n))
    (hf : ∀ n, ∀ {s x}, ((C n).F s).mem x → ((D n).F s).mem (f n x)) :
    Linear (lift (m:=m) (C:=C) (D:=D) f l hf) :=
  ⟨ext fun n => (l n).1,fun x y => ext fun n => (l n).2 (x.val n) (y.val n)⟩

def assemble (m : Mode) (C : Int → FilteredComplex X) : FilteredComplex (Family m C) where
  d := lift (fun n => (C n).d) (fun n => (C n).linear) (fun n => (C n).filtered)
  F s := ⟨fun x => ∀ n, ((C n).F s).mem (x.val n),
    fun n => ((C n).F s).closed.1,
    fun hx hy n => ((C n).F s).closed.2 (hx n) (hy n)⟩
  linear := lift_linear _ _ _
  square x := ext fun n => (C n).square (x.val n)
  mono le h n := (C n).mono le (h n)
  filtered h n := (C n).filtered (h n)

def map (m : Mode) (p : ∀ n, ChainMap (C n) (D n)) :
    ChainMap (assemble m C) (assemble m D) where
  f := lift (fun n => (p n).f) (fun n => (p n).linear) (fun n => (p n).filtered)
  linear := lift_linear _ _ _
  filtered h n := (p n).filtered (h n)
  chain x := ext fun n => (p n).chain (x.val n)

def contract (m : Mode) (r : ∀ n, FilteredContraction (C n) (D n)) :
    FilteredContraction (assemble m C) (assemble m D) where
  p := map m (fun n => (r n).p)
  i := map m (fun n => (r n).i)
  h := lift (fun n => (r n).h) (fun n => (r n).linear) (fun n => (r n).filtered)
  linear := lift_linear _ _ _
  filtered h n := (r n).filtered (h n)
  split x := ext fun n => (r n).split (x.val n)
  homotopy x := ext fun n => (r n).homotopy (x.val n)

end RE2.Compression.Indexed
