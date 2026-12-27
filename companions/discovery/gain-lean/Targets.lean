import Init

namespace EncabulatorGain

set_option autoImplicit false
universe u v w x y

variable {S : Type u} {Price : Type v} {Budget : Type w} {Value : Type x}

/-- Scales need not be unique at a given height, or exist at every height. -/
def Eventually (height : S → Nat) (p : S → Prop) : Prop :=
  ∃ cutoff, ∀ s, cutoff ≤ height s → p s

def Frequently (height : S → Nat) (p : S → Prop) : Prop :=
  ∀ cutoff, ∃ s, cutoff ≤ height s ∧ p s

/-- All scales and witnesses on both sides use a single family.
The price can be a pair. The admissibility budget stays fixed as the scale grows. -/
structure Family (S : Type u) (Price : Type v) (Budget : Type w) (Value : Type x) where
  height : S → Nat
  excess : S → Prop
  Witness : S → Type y
  allowed : Budget → (s : S) → Witness s → Prop
  gain : Price → (s : S) → Witness s → Value

/-- No numeric representation, linear order or unit increment is needed. -/
structure Comparison (Value : Type x) [LE Value] : Prop where
  chain : ∀ {a b c : Value}, a ≤ b → b ≤ c → a ≤ c
  beyond : ∀ cap : Value, ∃ requested, ¬ requested ≤ cap

variable [LE Value] (f : Family S Price Budget Value)

/-- Conditional on excess, the cap covers every admissible witness.
It may depend on the budget, but is chosen before the scale. -/
def Upper (price : Price) : Prop :=
  ∀ budget, ∃ cap, Eventually f.height fun s =>
    f.excess s → ∀ w, f.allowed budget s w → f.gain price s w ≤ cap

/-- The budget is chosen before the requested gain. The cutoff and
individual witnesses can depend on that request. -/
def Lower (price : Price) : Prop :=
  ∃ budget, ∀ requested, Eventually f.height fun s =>
    ∃ w, f.allowed budget s w ∧ requested ≤ f.gain price s w

def Exclusion : Prop :=
  Comparison Value → ∀ price, Upper f price → Lower f price →
    Eventually f.height (fun s => ¬ f.excess s)

def Incompatibility : Prop :=
  Comparison Value → (∃ price, Upper f price) → (∀ price, Lower f price) →
    ¬ Frequently f.height f.excess

/-- Simultaneous obligations at an arbitrary finite list of indices. -/
def CommonTail (height : S → Nat) (Index : Type y) : Prop :=
  ∀ (ps : Index → S → Prop) (indices : List Index),
    (∀ i, i ∈ indices → Eventually height (ps i)) →
    Eventually height (fun s => ∀ i, i ∈ indices → ps i s)

/-- Process the right side in dependency order, starting at an external
boundary value. Upper triangular systems supply their rows in reverse. -/
def substitute {V : Type u} (step : V → V → V) (previous : V) : List V → List V
  | [] => []
  | b :: rest => let x := step previous b
                 x :: substitute step x rest

/-- Apply the original row equation to each pair of successive values. -/
def evaluate {V : Type u} (row : V → V → V) (previous : V) : List V → List V
  | [] => []
  | x :: rest => row previous x :: evaluate row x rest

def Solves {V : Type u} (row step : V → V → V) : Prop :=
  (∀ a b, row a (step a b) = b) →
    ∀ a rhs, evaluate row a (substitute step a rhs) = rhs

def Unique {V : Type u} (row step : V → V → V) : Prop :=
  (∀ a x, step a (row a x) = x) →
    ∀ a rhs values, evaluate row a values = rhs → values = substitute step a rhs

end EncabulatorGain
