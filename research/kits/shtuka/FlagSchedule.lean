import FlagPages
import FlagReduction

/-!
From ordered rational columns to the per-degree page schedule.
The quotient-image theorem uses the two local split charts of FlagPages.
The schedule, gap and stability theorems use only the ordered matrices.
-/
namespace RE2.FlagSchedule
set_option warningAsError true
open RE2.FlagReduction

variable {n : Nat}

noncomputable def rationalSpace (n : Nat) : FlagPages.Space (Vec n) where
  zero := zero
  add := add
  sub x y := fun r => x r - y r
  recover x y := by funext r; unfold add; grind
  addAsSub x y := by funext r; unfold add zero; grind
  exchange a b c d := by funext r; unfold add; grind
  zero_add x := by funext r; unfold add zero; grind
  sub_zero x := by funext r; unfold zero; grind
  dim := rank

/-- A matrix presentation of an actual filtered differential.
These are membership identities, not rank or multiplicity assumptions. -/
structure Presentation (D : FlagPages.FilteredD (rationalSpace n)) where
  rows : Fin n → Int
  columns : List (Column n)
  ordered : Sorted columns
  source : ∀ i y, (∃ x, D.F i x ∧ D.d x = y) ↔ Span (columnsAt i columns) y
  target : ∀ j y, D.F j y ↔ project rows j y = zero

variable {D : FlagPages.FilteredD (rationalSpace n)}

theorem exactIntersection (M : Presentation D) (i j : Int) :
    FlagPages.I _ D i j = intersection M.rows i j M.columns := by
  funext y
  apply propext
  constructor
  · rintro ⟨x,⟨hx,hy⟩,rfl⟩
    exact ⟨(M.source i _).mp ⟨x,hx,rfl⟩, (M.target j _).mp hy⟩
  · rintro ⟨hy,hj⟩
    obtain ⟨x,hx,rfl⟩ := (M.source i y).mpr hy
    exact ⟨x,⟨hx,(M.target j _).mpr hj⟩,rfl⟩

def pairs (M : Presentation D) := atoms M.rows (pivots M.rows M.columns)

theorem tailAgreement (v : List Atom) (i j : Int) :
    tail v i j = FlagPages.tail v i j := by
  induction v with
  | nil => rfl
  | cons h t ih =>
    obtain ⟨a,b⟩ := h
    rw [tail, FlagPages.tail, ih]

/-- Discharge the former quadrant certificate from rational reduction. -/
theorem pageCertificate (M : Presentation D) :
    FlagPages.R _ D = FlagPages.tail (pairs M) := by
  funext i j
  unfold FlagPages.R
  rw [exactIntersection M]
  change rank (intersection _ _ _ _) = _
  have cert := computedCertificate M.ordered M.rows i j
  exact cert.1.trans (cert.2.1.trans (tailAgreement _ _ _))

/-- The quotient image rank is computed by counting grade pairs.
The only dimension premises are the two local charts in the quotient. -/
theorem quotientRank (M : Presentation D) (i : Int) (r : Nat)
    (first : FlagPages.Split (rationalSpace n) (FlagPages.I _ D i (i+r)) (FlagPages.den _ D i (i+r)))
    (second : FlagPages.Split (rationalSpace n) (FlagPages.I _ D i (i+r+1)) (FlagPages.I _ D (i+1) (i+r))) :
    FlagPages.imageRank _ D i (i+r) = FlagPages.count (pairs M) i (i+r) := by
  apply FlagPages.rankFromRows _ D (pairs M) i (i+r) first second
  intro a b _ _
  rw [pageCertificate M, FlagPages.projectedPivots]

/-- One normalized cochain differential in degree k, with the respective
source grades carried by columns and target grades carried by rows. -/
structure Block where
  k : Int
  n : Nat
  rows : Fin n → Int
  columns : List (Column n)
  ordered : Sorted columns

def events (B : Block) : List FlagPages.Event :=
  (atoms B.rows (pivots B.rows B.columns)).map (fun a => (B.k,a))

def schedule (blocks : List Block) : List FlagPages.Event :=
  blocks.flatMap events

/-- Source cell (i, k-i) on page r, including page zero. -/
def outgoing (k i r : Int) : List FlagPages.Event → Nat
  | [] => 0
  | (u,x,y) :: rest =>
    (if u = k ∧ x = i ∧ y = i+r then 1 else 0) + outgoing k i r rest

theorem taggedCount (k u i r : Int) (xs : List Atom) :
    (outgoing k i r (xs.map (fun x => (u,x))) : Int) =
      if u = k then (count xs i (i+r) : Int) else 0 := by
  induction xs with
  | nil => simp [outgoing,count]
  | cons h t ih =>
    obtain ⟨x,y⟩ := h
    simp only [List.map_cons,outgoing,count]
    by_cases h : u = k
    · simp only [h, true_and, ite_true] at ih ⊢
      split <;> split <;> omega
    · simp only [h,false_and,ite_false] at ih ⊢
      omega

theorem outgoingAppend (k i r : Int) (xs ys : List FlagPages.Event) :
    outgoing k i r (xs ++ ys) = outgoing k i r xs + outgoing k i r ys := by
  induction xs with
  | nil => simp [outgoing]
  | cons x t ih =>
    obtain ⟨u,a,b⟩ := x
    rw [List.cons_append,outgoing,outgoing,ih,Nat.add_assoc]

/-- A reviewer can compute this cell directly from four rank differences
on the input matrices. This definition never invokes the pivot algorithm. -/
noncomputable def rowCount (k i r : Int) : List Block → Int
  | [] => 0
  | B :: rest =>
    (if B.k = k then mixed (rankDifference B.rows B.columns) i (i+r) else 0) +
    rowCount k i r rest

theorem computedCell (blocks : List Block) (k i r : Int) :
    rowCount k i r blocks = (outgoing k i r (schedule blocks) : Int) := by
  induction blocks with
  | nil => rfl
  | cons B rest ih =>
    rw [rowCount,schedule,List.flatMap_cons,outgoingAppend,Int.natCast_add]
    unfold events
    rw [taggedCount, multiplicity (computedTrace B.rows B.ordered), ih]
    rfl

theorem positiveCell (k i r : Int) (xs : List FlagPages.Event) :
    0 < outgoing k i r xs ↔ (k,i,i+r) ∈ xs := by
  induction xs with
  | nil => simp [outgoing]
  | cons h t ih =>
    obtain ⟨u,x,y⟩ := h
    simp only [outgoing,List.mem_cons,Prod.mk.injEq]
    rw [← ih]
    split <;> omega

/-- Stability is simultaneous vanishing on all later pages.
A single zero differential cannot certify it. -/
def StableAt (blocks : List Block) (r : Int) :=
  ∀ t, r ≤ t → ∀ k i, rowCount k i t blocks = 0

theorem computedStability (blocks : List Block) (r : Int) (nonneg : 0 ≤ r) :
    FlagPages.stable (schedule blocks) ≤ r ↔ StableAt blocks r := by
  rw [FlagPages.firstStable]
  constructor
  · rintro ⟨_,bound⟩ t ht k i
    rw [computedCell]
    have z := positiveCell k i t (schedule blocks)
    by_cases pos : 0 < outgoing k i t (schedule blocks)
    · have h : i+t-i < r := bound _ (z.mp pos)
      omega
    · omega
  · intro h
    refine ⟨nonneg,?_⟩
    rintro ⟨k,i,j⟩ mem
    change j-i < r
    by_cases late : r ≤ j-i
    · have zeroCell := h (j-i) late k i
      rw [computedCell] at zeroCell
      have positive := (positiveCell k i (j-i) (schedule blocks)).mpr
        (by rw [show i+(j-i) = j by omega]; exact mem)
      omega
    · omega

def cellDimension (blocks : List Block) (k i r initial : Int) :=
  initial - FlagPages.used (schedule blocks) (i,k-i) r

theorem cellStep (blocks : List Block) (k i r initial : Int) :
    cellDimension blocks k i (r+1) initial = cellDimension blocks k i r initial -
      FlagPages.now (schedule blocks) (i,k-i) r :=
  FlagPages.cellRecurrence _ _ _ _

theorem incidentRanks (xs : List FlagPages.Event) (k i r : Int) :
    FlagPages.now xs (i,k-i) r =
      (outgoing k i r xs : Int) + outgoing (k-1) (i-r) r xs := by
  induction xs with
  | nil => rfl
  | cons h t ih =>
    obtain ⟨u,x,y⟩ := h
    simp only [FlagPages.now,FlagPages.useAt,outgoing,Prod.mk.injEq]
    split <;> (repeat' first | split) <;> omega

/-- Both the outgoing rank and the incoming rank are forced by the
reviewed quadrants, including for a cell used as both endpoints. -/
theorem computedCellStep (blocks : List Block) (k i r initial : Int) :
    cellDimension blocks k i (r+1) initial = cellDimension blocks k i r initial -
      (rowCount k i r blocks + rowCount (k-1) (i-r) r blocks) := by
  rw [cellStep,incidentRanks,computedCell,computedCell]

private theorem belowAll (v : List Atom) (lo t : Int) (bound : ∀ a ∈ v, lo ≤ a.1) :
    FlagPages.above v t = FlagPages.tail v lo t := by
  induction v with
  | nil => rfl
  | cons h rest ih =>
    obtain ⟨x,y⟩ := h
    obtain ⟨head,tail⟩ := List.forall_mem_cons.mp bound
    change lo ≤ x at head
    simp only [FlagPages.above,FlagPages.tail,head,true_and,ih tail]

/-- A finite block row is the difference of two intersection ranks,
using a lower bound on the original source grades. -/
theorem finiteBlock (B : Block) (lo s t : Int) (bound : ∀ c ∈ B.columns, lo ≤ c.grade) :
    FlagPages.crosses (atoms B.rows (pivots B.rows B.columns)) s t =
      rankDifference B.rows B.columns lo t - rankDifference B.rows B.columns s t := by
  have trace := computedTrace B.rows B.ordered
  have lower : ∀ a ∈ atoms B.rows (pivots B.rows B.columns), lo ≤ a.1 := by
    intro a ha
    obtain ⟨p,hp,rfl⟩ := List.mem_map.mp ha
    obtain ⟨c,hc,eq⟩ := trace.sources p hp
    change lo ≤ p.grade
    rw [eq]
    exact bound c hc
  rw [FlagPages.blockIntersection,belowAll _ lo t lower,rankCertificate trace,
    tailAgreement,tailAgreement]

private theorem zeroChoice (w : Fin n → Int) (rs : List (Fin n)) :
    chooseRow w zero rs = none := by
  induction rs with
  | nil => rfl
  | cons r rs ih => simp [chooseRow,ih,zero]

private theorem zeroPivots (w : Fin n → Int) (cs : List (Column n))
    (h : ∀ c ∈ cs, c.v = zero) : pivots w cs = [] := by
  induction cs with
  | nil => rfl
  | cons c cs ih =>
    obtain ⟨head,rest⟩ := List.forall_mem_cons.mp h
    simp [pivots,ih rest,head,reduce,zeroChoice]

theorem zeroStable (blocks : List Block)
    (z : ∀ B ∈ blocks, ∀ c ∈ B.columns, c.v = zero) : StableAt blocks 0 := by
  have empty : schedule blocks = [] := by
    induction blocks with
    | nil => rfl
    | cons B rest ih =>
      obtain ⟨head,tail⟩ := List.forall_mem_cons.mp z
      rw [schedule,List.flatMap_cons]
      change events B ++ schedule rest = []
      rw [ih tail, events, zeroPivots _ _ head]
      rfl
  rw [← computedStability _ _ (by decide),empty]
  exact Int.le_refl _

private def delayed : Block where
  k := 0
  n := 2
  rows r := if r = 0 then 1 else 3
  columns := [⟨0,fun r => if r = 0 then 1 else 0⟩,⟨1,fun _ => 1⟩]
  ordered := by simp [Sorted,List.pairwise_cons]

/-- At the two source grades of the delayed example the degree-zero
differential has ranks 1,0,0,1,0. First stability is exactly page 4. -/
theorem delayedGap :
    let ranks := fun r => rowCount 0 0 r [delayed] + rowCount 0 1 r [delayed]
    [ranks 0,ranks 1,ranks 2,ranks 3,ranks 4] = [1,0,0,1,0] ∧
    ¬ StableAt [delayed] 3 ∧ StableAt [delayed] 4 := by
  dsimp only
  simp only [computedCell, ← computedStability _ 3 (by decide),
    ← computedStability _ 4 (by decide)]
  decide +kernel

#print axioms exactIntersection
#print axioms tailAgreement
#print axioms pageCertificate
#print axioms quotientRank
#print axioms taggedCount
#print axioms outgoingAppend
#print axioms computedCell
#print axioms positiveCell
#print axioms computedStability
#print axioms cellStep
#print axioms incidentRanks
#print axioms computedCellStep
#print axioms finiteBlock
#print axioms zeroStable
#print axioms delayedGap
end RE2.FlagSchedule
