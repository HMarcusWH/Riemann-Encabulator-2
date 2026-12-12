module
public import Init

@[expose] public section

namespace EncabulatorComposition

set_option autoImplicit false
universe u v

/-- A finite typed proof graph under external assumptions. Verifier soundness
and semantic transport are part of the mathematical contract of each rule. -/
structure Pipeline {Statement : Type u} {Assumption : Type v}
    (holds : Statement → Prop) (assumptionHolds : Assumption → Prop) (n : Nat) where
  conclusion : Fin n → Statement
  parent : Fin n → Fin n → Prop
  earlier : ∀ i j, parent i j → j.val < i.val
  required : Fin n → Fin n → Statement
  transport : ∀ i j, parent i j → holds (conclusion j) → holds (required i j)
  localAssumption : Fin n → Assumption → Prop
  unresolved : Fin n → Assumption → Prop
  includesLocal : ∀ i a, localAssumption i a → unresolved i a
  includesParent : ∀ i j a, parent i j → unresolved j a → unresolved i a
  receiptValid : Fin n → Prop
  localSound : ∀ i, receiptValid i →
    (∀ a, localAssumption i a → assumptionHolds a) →
    (∀ j, parent i j → holds (required i j)) → holds (conclusion i)

variable {Statement : Type u} {Assumption : Type v} {n : Nat}
  {holds : Statement → Prop} {assumptionHolds : Assumption → Prop}

/-- Nonempty dependency paths point from a conclusion to an earlier premise. -/
inductive Depends (p : Pipeline holds assumptionHolds n) : Fin n → Fin n → Prop where
  | edge {i j : Fin n} : p.parent i j → Depends p i j
  | follow {i j k : Fin n} : p.parent i j → Depends p j k → Depends p i k

def NoCycles (p : Pipeline holds assumptionHolds n) : Prop :=
  ∀ i, ¬ Depends p i i

def InheritsTransitiveAssumptions (p : Pipeline holds assumptionHolds n) : Prop :=
  ∀ i j a, Depends p i j → p.unresolved j a → p.unresolved i a

/-- A sink's backward dependency cone suffices for conditional soundness. -/
def ConditionalSound (p : Pipeline holds assumptionHolds n) : Prop :=
  ∀ i,
    (∀ j, j = i ∨ Depends p i j → p.receiptValid j) →
    (∀ a, p.unresolved i a → assumptionHolds a) →
    holds (p.conclusion i)

/-- An empty unresolved set removes the external mathematical assumptions. -/
def ClosedSound (p : Pipeline holds assumptionHolds n) : Prop :=
  ∀ i,
    (∀ j, j = i ∨ Depends p i j → p.receiptValid j) →
    (∀ a, ¬ p.unresolved i a) →
    holds (p.conclusion i)

end EncabulatorComposition
