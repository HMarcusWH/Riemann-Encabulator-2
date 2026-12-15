import Init

namespace EncabulatorSlotSum

set_option autoImplicit false
universe u v w

/-- Only addition on the result space must commute. -/
structure SumLaws (V : Type u) [Zero V] [Add V] : Prop where
  zeroAdd : ∀ x : V, 0 + x = x
  addZero : ∀ x : V, x + 0 = x
  assoc : ∀ x y z : V, (x + y) + z = x + (y + z)
  comm : ∀ x y : V, x + y = y + x

/-- An allowed choice can vary by slot. Its action preserves finite sums. -/
structure Action (V : Type u) [Zero V] [Add V] where
  apply : V → V
  mapZero : apply 0 = 0
  mapAdd : ∀ x y : V, apply (x + y) = apply x + apply y

variable {V : Type u} [Zero V] [Add V]

/-- Postcompose a letter with an additive weight action, such as scalar multiplication. -/
def weighted (weight letter : Action V) : Action V where
  apply x := weight.apply (letter.apply x)
  mapZero := by rw [letter.mapZero, weight.mapZero]
  mapAdd x y := by rw [letter.mapAdd, weight.mapAdd]

def total {A : Type v} (f : A → V) : List A → V
  | [] => 0
  | a :: rest => f a + total f rest

/-- The recurrence keeps one vector. Each slot acts on the preceding prefix sum. -/
def runSlots : List (List (Action V)) → V → V
  | [], x => x
  | slot :: rest, x => runSlots rest (total (fun a => a.apply x) slot)

/-- Enumerate one letter per slot, retaining order and multiplicity. -/
def words : List (List (Action V)) → List (List (Action V))
  | [] => [[]]
  | slot :: rest => slot.flatMap fun a => (words rest).map (List.cons a)

/-- The first letter acts on the input first. -/
def runWord : List (Action V) → V → V
  | [], x => x
  | a :: rest, x => runWord rest (a.apply x)

def SlotSumIdentity (V : Type u) [Zero V] [Add V] : Prop :=
  ∀ (slots : List (List (Action V))) (x : V),
    runSlots slots x = total (fun w => runWord w x) (words slots)

end EncabulatorSlotSum
