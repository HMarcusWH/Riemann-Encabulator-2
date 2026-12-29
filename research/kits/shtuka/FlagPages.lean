/-!
Finite flag identities for RE2. Lean core only.
The rank interface assumes the dimension formula on subspaces. No assertion
about Galois representations, convergence, or an external interpreter.
-/
namespace RE2.FlagPages

abbrev Region (V : Type) := V → Prop

def cap {V : Type} (A B : Region V) : Region V := fun x => A x ∧ B x

/-- Only the additive identities used by the subspace argument are required. -/
structure Space (V : Type) where
  zero : V
  add : V → V → V
  sub : V → V → V
  recover (x y) : sub (add x y) y = x
  addAsSub (x y) : add x y = sub x (sub zero y)
  exchange (a b c d) : sub (add a b) (add c d) = add (sub a c) (sub b d)
  zero_add (x) : add zero x = x
  sub_zero (x) : sub x zero = x
  dim : Region V → Int

variable {V : Type} (S : Space V)

def Closed (A : Region V) := A S.zero ∧ ∀ x y, A x → A y → A (S.sub x y)
def join (A B : Region V) : Region V := fun z => ∃ a b, A a ∧ B b ∧ S.add a b = z
def Modular := ∀ A B, Closed S A → Closed S B →
    S.dim (join S A B) + S.dim (cap A B) = S.dim A + S.dim B

theorem closedCap {A B} (a : Closed S A) (b : Closed S B) : Closed S (cap A B) :=
  ⟨⟨a.1,b.1⟩, fun x y h k => ⟨a.2 x y h.1 k.1, b.2 x y h.2 k.2⟩⟩

theorem closedJoin {A B} (a : Closed S A) (b : Closed S B) : Closed S (join S A B) := by
  refine ⟨⟨_,_,a.1,b.1,S.zero_add _⟩, ?_⟩
  rintro _ _ ⟨x,y,h,k,rfl⟩ ⟨u,v,l,m,rfl⟩
  exact ⟨_,_,a.2 _ _ h l,b.2 _ _ k m,(S.exchange x y u v).symm⟩

structure FilteredD where
  d : V → V
  dz : d S.zero = S.zero
  dadd (x y) : d (S.add x y) = S.add (d x) (d y)
  dsub (x y) : d (S.sub x y) = S.sub (d x) (d y)
  square (x) : d (d x) = S.zero
  F : Int → Region V
  closed (i) : Closed S (F i)
  down (i : Int) (x) : F (i+1) x → F i x
  respects (i x) : F i x → F i (d x)

variable (D : FilteredD S)

/-- Z(i,j) is the space of lifts in F^i whose image belongs to F^j. -/
def Z (i j : Int) : Region V := fun x => D.F i x ∧ D.F j (D.d x)
def I (i j : Int) : Region V := fun y => ∃ x, Z S D i j x ∧ D.d x = y
def R (i j : Int) := S.dim (I S D i j)
def mixed (t : Int → Int → Int) (i j : Int) :=
  t i j - t (i+1) j - t i (j+1) + t (i+1) (j+1)

theorem closedZ (i j) : Closed S (Z S D i j) := by
  refine ⟨⟨(D.closed i).1, ?_⟩, fun x y a b => ⟨(D.closed i).2 x y a.1 b.1, ?_⟩⟩
  · rw [D.dz]; exact (D.closed j).1
  · rw [D.dsub]; exact (D.closed j).2 _ _ a.2 b.2

theorem closedI (i j) : Closed S (I S D i j) := by
  refine ⟨⟨_,(closedZ S D i j).1,D.dz⟩, ?_⟩
  rintro _ _ ⟨x,a,rfl⟩ ⟨y,b,rfl⟩
  exact ⟨_,(closedZ S D i j).2 _ _ a b,D.dsub x y⟩

theorem corner (i j : Int) :
    cap (I S D i (j+1)) (I S D (i+1) j) = I S D (i+1) (j+1) := by
  funext y
  apply propext
  constructor
  · rintro ⟨⟨x,h,e⟩,⟨u,k,f⟩⟩
    exact ⟨u,⟨k.1,by rw [f,← e]; exact h.2⟩,f⟩
  · rintro ⟨x,h,e⟩
    exact ⟨⟨x,⟨D.down i _ h.1,h.2⟩,e⟩,⟨x,⟨h.1,D.down j _ h.2⟩,e⟩⟩

/-- At r=j-i>0, target representatives are reduced modulo
Z_(r-1)^(j+1) + d Z_(r-1)^(i+1). -/
def den (i j : Int) := join S (Z S D (j+1) (j+(j-i))) (I S D (i+1) j)

/-- Uniform description of the source denominator, including page zero. -/
def sourceDen (i j : Int) :=
  join S (Z S D (i+1) j) (I S D (i-(j-i)+1) i)

/-- The map on representatives lands in the target cycles. -/
theorem carriesCycles (i j : Int) (x : V) (h : Z S D i j x) :
    Z S D j (j+(j-i)) (D.d x) :=
  ⟨h.2, by rw [D.square]; exact (D.closed _).1⟩

/-- The representative formula descends modulo the two denominators. -/
theorem carriesDen (i j : Int) (x : V) (h : sourceDen S D i j x) :
    den S D i j (D.d x) := by
  rcases h with ⟨a,_,ha,⟨u,_,rfl⟩,rfl⟩
  rw [D.dadd,D.square,S.addAsSub,S.sub_zero,S.sub_zero]
  exact ⟨_,_,(closedZ S D _ _).1,⟨a,ha,rfl⟩,S.zero_add _⟩

theorem overlap (i j : Int) :
    cap (I S D i j) (den S D i j) =
    join S (I S D i (j+1)) (I S D (i+1) j) := by
  funext y
  apply propext
  constructor
  · rintro ⟨⟨x,h,e⟩,⟨a,b,k,⟨u,l,f⟩,g⟩⟩
    have eq : D.d (S.sub x u) = a := by rw [D.dsub,e,f,← g,S.recover]
    exact ⟨a,b,⟨_,⟨(D.closed i).2 _ _ h.1 (D.down i _ l.1),eq.symm ▸ k.1⟩,eq⟩,⟨u,l,f⟩,g⟩
  · rintro ⟨a,b,⟨x,h,rfl⟩,⟨u,k,rfl⟩,rfl⟩
    have sum (p : Int) (v w : V) (l : D.F p v) (m : D.F p w) : D.F p (S.add v w) := by
      rw [S.addAsSub]
      exact (D.closed p).2 _ _ l ((D.closed p).2 _ _ (D.closed p).1 m)
    refine ⟨⟨S.add x u,⟨sum i x u h.1 (D.down i _ k.1),?_⟩,?_⟩,?_⟩
    · rw [D.dadd]; exact sum j _ _ (D.down j _ h.2) k.2
    · exact D.dadd x u
    · exact ⟨_,_,⟨h.2,by rw [D.square]; exact (D.closed _).1⟩,⟨u,k,rfl⟩,rfl⟩

theorem denZero (i : Int) : den S D i i = D.F (i+1) := by
  funext y
  apply propext
  constructor
  · rintro ⟨a,b,k,⟨u,l,rfl⟩,rfl⟩
    rw [S.addAsSub]
    exact (D.closed _).2 _ _ k.1 ((D.closed _).2 _ _ (D.closed _).1 (D.respects _ _ l.1))
  · intro h
    refine ⟨y,S.zero,⟨h,?_⟩,(closedI S D _ _).1,?_⟩
    · simp only [Int.sub_self, Int.add_zero]
      exact D.down _ _ (D.respects _ _ h)
    · rw [S.addAsSub,S.sub_zero,S.sub_zero]

/-- Dimension of the image of d on lifts, reduced modulo the target denominator.
For actual filtered complexes this is the usual quotient image formula. -/
def imageRank (i j : Int) : Int :=
  S.dim (join S (I S D i j) (den S D i j)) - S.dim (den S D i j)

theorem pageRank (h : Modular S) (i : Int) (r : Nat) :
    imageRank S D i (i+r) = mixed (R S D) i (i+r) := by
  let j := i + (r : Int)
  have a := h _ _ (closedI S D i j)
    (closedJoin S (closedZ S D (j+1) (j+(j-i))) (closedI S D (i+1) j))
  change S.dim (join S (I S D i j) (den S D i j)) +
    S.dim (cap (I S D i j) (den S D i j)) = S.dim (I S D i j) + S.dim (den S D i j) at a
  rw [overlap] at a
  have b := h _ _ (closedI S D i (j+1)) (closedI S D (i+1) j)
  rw [corner] at b
  change imageRank S D i j = mixed (R S D) i j
  unfold imageRank mixed R
  omega

/-- Discrete quadrants. Each label is a single matched pair of grades. -/
abbrev Atom := Int × Int

def tail (v : List Atom) (i j : Int) : Int :=
  match v with
  | [] => 0
  | (x,y)::xs => (if i ≤ x ∧ j ≤ y then 1 else 0) + tail xs i j

def count (v : List Atom) (i j : Int) : Nat :=
  match v with
  | [] => 0
  | (x,y)::xs => (if i = x ∧ j = y then 1 else 0) + count xs i j

theorem inversion (v : List Atom) (i j : Int) :
    mixed (tail v) i j = count v i j := by
  induction v with
  | nil => simp [mixed,tail,count]
  | cons h t ih =>
    rcases h with ⟨x,y⟩
    unfold mixed at *
    simp only [tail,count]
    split <;> split <;> split <;> split <;> split <;> omega

theorem pageCount (h : Modular S) (v : List Atom) (cert : R S D = tail v) (i : Int) (r : Nat) :
    imageRank S D i (i+r) = count v i (i+r) := by rw [pageRank S D h,cert,inversion]

def loss (v : List Atom) (s : Int) : Int :=
  match v with
  | [] => 0
  | (x,y)::xs => max 0 (s+x-y) + loss xs s

def frequency (v : List Atom) (s : Int) : Nat :=
  match v with
  | [] => 0
  | (x,y)::xs => (if y-x = s then 1 else 0) + frequency xs s

theorem secondDifference (v : List Atom) (s : Int) :
    loss v (s+1) - 2*loss v s + loss v (s-1) = frequency v s := by
  induction v with
  | nil => simp [loss,frequency]
  | cons h t ih =>
    rcases h with ⟨x,y⟩
    simp only [loss,frequency]
    split <;> omega

def charge (v : List Atom) := v.foldr (fun p t => p.2 - p.1 + t) (0 : Int)

theorem charge_eq (v : List Atom) :
    charge v = (v.map Prod.snd).sum - (v.map Prod.fst).sum := by
  unfold charge
  induction v with
  | nil => decide
  | cons h t ih => simp only [List.foldr_cons,List.map_cons,List.sum_cons]; omega

/-- A chain of modifications with matching intermediate weights. -/
inductive Path : Int → Int → List (List Atom) → Prop where
  | empty (c) : Path c c []
  | next {c rest} (v : List Atom) (h : Path (v.map Prod.snd).sum c rest) :
      Path (v.map Prod.fst).sum c (v::rest)

theorem telescope {a b : Int} {legs} (p : Path a b legs) :
    (legs.map charge).sum = b-a := by
  induction p with
  | empty => simp
  | next v _ ih => rw [List.map_cons,List.sum_cons,charge_eq,ih]; omega

theorem conservation {legs} (p : Path 0 0 legs) : (legs.map charge).sum = 0 := telescope p

#print axioms carriesCycles
#print axioms carriesDen
#print axioms pageCount
#print axioms denZero
#print axioms secondDifference
#print axioms conservation
end RE2.FlagPages
