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

/-- Scalar actions use the multiplication order of a row vector times a matrix.
For ordinary rational vectors this is scalar multiplication. -/
structure Scalars (R : Type v) (V : Type u) [Zero R] [Add R] [Mul R] [OfNat R 1]
    [Zero V] [Add V] where
  act : R → Action V
  zero : ∀ x, (act 0).apply x = 0
  one : ∀ x, (act 1).apply x = x
  add : ∀ r t x, (act (r+t)).apply x = (act r).apply x + (act t).apply x
  mul : ∀ r t x, (act (r*t)).apply x = (act t).apply ((act r).apply x)

variable {R : Type v} [Zero R] [Add R] [Mul R] [OfNat R 1]

structure LinearLetter (S : Scalars R V) where
  op : Action V
  linear : ∀ r x, op.apply ((S.act r).apply x) = (S.act r).apply (op.apply x)

/-- A mask entry has its own transition matrix. Incoming width determines the
summation range, and later layers select the outgoing coordinates they need. -/
structure Transfer (S : Scalars R V) where
  incoming : Nat
  letter : LinearLetter S
  weight : Nat → Nat → R

variable {S : Scalars R V}

/-- Begin in state zero. -/
def initial {X : Type w} [Zero X] (x : X) : Nat → X
  | 0 => x
  | _+1 => 0

/-- Apply the letter before distributing to destination j. -/
def advance (v : Nat → V) (slot : List (Transfer S)) (j : Nat) : V :=
  total (fun e => total (fun i =>
    (S.act (e.weight i j)).apply (e.letter.op.apply (v i))) (List.range e.incoming)) slot

/-- The independent checker mixes incoming vectors first. -/
def mixFirst (v : Nat → V) (slot : List (Transfer S)) (j : Nat) : V :=
  total (fun e => e.letter.op.apply (total (fun i =>
    (S.act (e.weight i j)).apply (v i)) (List.range e.incoming))) slot

/-- For each word, the row vector e₀ G₁ ... Gₖ is its coefficient by destination. -/
def rowProduct (word : List (Transfer S)) : Nat → R :=
  word.foldl (fun row e j =>
    total (fun i => row i * e.weight i j) (List.range e.incoming)) (initial 1)

/-- Prefix-major Cartesian product, preserving duplicate choices. -/
def extendWords {X : Type w} (ws : List (List X)) (slot : List X) : List (List X) :=
  ws.flatMap (fun word => slot.map (fun e => word ++ [e]))

def enumerate {X : Type w} (slots : List (List X)) : List (List X) :=
  slots.foldl extendWords [[]]

def joinWords {X : Type w} (left right : List (List X)) : List (List X) :=
  left.flatMap (fun p => right.map (fun q => p ++ q))

def SplitEnumerationIdentity (X : Type w) : Prop :=
  ∀ (left right : List (List X)),
    enumerate (left ++ right) = joinWords (enumerate left) (enumerate right)

def weightedWord (x : V) (j : Nat) (word : List (Transfer S)) : V :=
  (S.act (rowProduct word j)).apply (runWord (word.map (fun e => e.letter.op)) x)

def StateSumIdentity (S : Scalars R V)
    (step : (Nat → V) → List (Transfer S) → Nat → V) : Prop :=
  ∀ (slots : List (List (Transfer S))) (x : V) (j : Nat),
    slots.foldl step (initial x) j =
      total (weightedWord x j) (enumerate slots)

/-- Arbitrary prefix and suffix labels keep the table indexed by position,
even if two different entries denote the same action. -/
def DenseSplitIdentity (S : Scalars R V) (P Q : Type w) : Prop :=
  ∀ (ps : List P) (qs : List Q) (front : P → List (Action V))
      (back : Q → List (LinearLetter S)) (weight : P → Q → R) (x : V),
    total (fun q => runWord ((back q).map LinearLetter.op)
      (total (fun p => (S.act (weight p q)).apply (runWord (front p) x)) ps)) qs =
    total (fun p => total (fun q => (S.act (weight p q)).apply
      (runWord (front p ++ (back q).map LinearLetter.op) x)) qs) ps

end EncabulatorSlotSum
