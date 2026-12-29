/-!
Finite rational relations, operator tests and trace transport. Lean core only.
The hypotheses describe checked linear maps, coordinates and row identities.
They do not certify a parser or grant an arithmetic interpretation to an operator.
-/
namespace RE2.FlagTransport

abbrev Vec (n : Nat) := Fin n → Rat
abbrev Region (n : Nat) := Vec n → Prop
abbrev Rel (n m : Nat) := Vec n → Vec m → Prop
variable {n m k t v : Nat}

def zero : Vec n := fun _ => 0
def axpy (a : Rat) (u w : Vec n) : Vec n := fun i => u i + a * w i
def scale (a : Rat) (u : Vec n) : Vec n := fun i => a * u i
def unit (i : Fin n) : Vec n := fun j => if i = j then 1 else 0

structure Linear (n m : Nat) where
  run : Vec n → Vec m
  atZero : run zero = zero
  step (a x y) : run (axpy a x y) = axpy a (run x) (run y)

def Linear.after (g : Linear m k) (f : Linear n m) : Linear n k where
  run x := g.run (f.run x)
  atZero := by rw [f.atZero, g.atZero]
  step := by intros; rw [f.step, g.step]

private def takeCoords (x : Vec n) (k : Nat) : Vec n := fun i => if i.val < k then x i else 0

private theorem extend (x : Vec n) (i : Fin n) :
    takeCoords x (i.val+1) = axpy (x i) (takeCoords x i.val) (unit i) := by
  funext j
  by_cases same : i = j
  · subst j
    simp [takeCoords, axpy, unit, Rat.mul_one, Rat.zero_add]
  · have ne : i.val ≠ j.val := fun h => same (Fin.ext h)
    have iff : j.val < i.val + 1 ↔ j.val < i.val := by omega
    simp [takeCoords, axpy, unit, same, iff, Rat.mul_zero, Rat.add_zero]

/-- It suffices to check a linear identity on the ordered coordinate vectors. -/
theorem onBasis (f g : Linear n m) (h : ∀ i, f.run (unit i) = g.run (unit i)) :
    ∀ x, f.run x = g.run x := by
  intro x
  have prefixEq (j : Nat) (bound : j ≤ n) : f.run (takeCoords x j) = g.run (takeCoords x j) := by
    induction j with
    | zero =>
      have hz : takeCoords x 0 = zero := by funext i; simp [takeCoords, zero]
      rw [hz, f.atZero, g.atZero]
    | succ j ih =>
      let i : Fin n := ⟨j, bound⟩
      rw [show takeCoords x (j+1) = _ from extend x i, f.step, g.step, h]
      rw [show f.run (takeCoords x i.val) = g.run (takeCoords x i.val) from ih (by omega)]
  have all : takeCoords x n = x := by funext i; simp [takeCoords, i.isLt]
  simpa only [all] using prefixEq n (Nat.le_refl n)

def cat (x : Vec k) (y : Vec t) : Vec (k+t) :=
  Fin.addCases (motive := fun _ => Rat) x y

theorem catEq {a c : Vec k} {b d : Vec t} (h : cat a b = cat c d) : a = c ∧ b = d := by
  constructor
  · funext i
    simpa only [cat, Fin.addCases_left] using congrFun h (Fin.castAdd t i)
  · funext j
    simpa only [cat, Fin.addCases_right] using congrFun h (Fin.natAdd k j)

theorem catPieces (z : Vec (k+t)) : ∃ a : Vec k, ∃ b : Vec t, cat a b = z := by
  refine ⟨fun i => z (Fin.castAdd t i), fun j => z (Fin.natAdd k j), ?_⟩
  funext i
  cases i using Fin.addCases <;> simp only [cat, Fin.addCases_left, Fin.addCases_right]

theorem catZero : cat (zero : Vec k) (zero : Vec t) = zero := by
  funext i
  cases i using Fin.addCases <;> simp only [cat, Fin.addCases_left, Fin.addCases_right, zero]

private theorem catStep (a : Rat) (x y : Vec k) (u w : Vec t) :
    cat (axpy a x y) (axpy a u w) = axpy a (cat x u) (cat y w) := by
  funext i
  cases i using Fin.addCases <;> simp only [cat, Fin.addCases_left, Fin.addCases_right, axpy]

private theorem zeroStep (a : Rat) : axpy a (zero : Vec n) zero = zero := by
  funext i
  simp only [axpy, zero, Rat.mul_zero, Rat.add_zero]

private def leftSlot (k t : Nat) : Linear k (k+t) where
  run x := cat x zero
  atZero := catZero
  step a x y := by simpa only [zeroStep] using catStep a x y (zero : Vec t) zero

private def rightSlot (k t : Nat) : Linear t (k+t) where
  run x := cat zero x
  atZero := catZero
  step a x y := by simpa only [zeroStep] using catStep a (zero : Vec k) zero x y

/-- Dimension d is witnessed by a linear bijection from d rational coordinates. -/
def HasDim (S : Region n) (d : Nat) :=
  ∃ f : Linear d n, Function.Injective f.run ∧ ∀ x, S x ↔ ∃ z, f.run z = x

def domain (R : Rel n m) (U : Region n) : Region n := fun x => U x ∧ ∃ y, R x y
def kernel (R : Rel n m) (U : Region n) : Region n := fun x => U x ∧ R x zero
def vertical (R : Rel n m) : Region m := R zero
def image (R : Rel n m) (U : Region n) : Region m := fun y => ∃ x, U x ∧ R x y
def converse (R : Rel n m) : Rel m n := fun y x => R x y
def compose (R : Rel n m) (T : Rel m k) : Rel n k := fun x z => ∃ y, R x y ∧ T y z

theorem imageCompose (R : Rel n m) (T : Rel m k) (U : Region n) (z : Vec k) :
    image (compose R T) U z ↔ image T (image R U) z := by
  constructor
  · rintro ⟨x,h,y,r,s⟩
    exact ⟨y,⟨x,h,r⟩,s⟩
  · rintro ⟨y,⟨x,h,r⟩,s⟩
    exact ⟨x,h,y,r,s⟩

theorem inverseImage (R : Rel n m) (V : Region m) (x : Vec n) :
    image (converse R) V x ↔ ∃ y, V y ∧ R x y := Iff.rfl

theorem imageZero (R : Rel n m) (y : Vec m) :
    image R (fun x => x = zero) y ↔ vertical R y := by
  constructor
  · rintro ⟨_,rfl,h⟩
    exact h
  · exact fun h => ⟨zero,rfl,h⟩

/-- Kernel, transmitted and vertical slots are independent. The same transmitted
coordinate appears at both ends. Neither a dimension nor a rank law is assumed. -/
structure Split (R : Rel n m) (U : Region n) (k t v : Nat) where
  src : Linear (k+t) n
  dst : Linear (t+v) m
  independentSrc : Function.Injective src.run
  independentDst : Function.Injective dst.run
  atOrigin : U zero
  spans (x y) : U x ∧ R x y ↔ ∃ a : Vec k, ∃ d : Vec t, ∃ c : Vec v,
    src.run (cat a d) = x ∧ dst.run (cat d c) = y

variable {R : Rel n m} {U : Region n}

theorem domainDim (s : Split R U k t v) : HasDim (domain R U) (k+t) := by
  refine ⟨s.src,s.independentSrc,?_⟩
  intro x
  constructor
  · rintro ⟨u,y,r⟩
    obtain ⟨a,d,_,e,_⟩ := (s.spans x y).mp ⟨u,r⟩
    exact ⟨_,e⟩
  · rintro ⟨z,rfl⟩
    obtain ⟨a,d,rfl⟩ := catPieces z
    obtain ⟨h,r⟩ := (s.spans _ _).mpr ⟨a,d,zero,rfl,rfl⟩
    exact ⟨h,_,r⟩

theorem kernelDim (s : Split R U k t v) : HasDim (kernel R U) k := by
  refine ⟨s.src.after (leftSlot k t), fun _ _ e => (catEq (s.independentSrc e)).1,?_⟩
  intro x
  constructor
  · intro h
    obtain ⟨a,d,c,e,f⟩ := (s.spans x zero).mp h
    have eq := s.independentDst (f.trans s.dst.atZero.symm)
    rw [← catZero] at eq
    rw [(catEq eq).1] at e
    exact ⟨a,e⟩
  · rintro ⟨a,rfl⟩
    exact (s.spans _ _).mpr ⟨a,zero,zero,rfl,by rw [catZero,s.dst.atZero]⟩

theorem verticalDim (s : Split R U k t v) : HasDim (vertical R) v := by
  refine ⟨s.dst.after (rightSlot t v), fun _ _ e => (catEq (s.independentDst e)).2,?_⟩
  intro y
  constructor
  · intro h
    obtain ⟨a,d,c,e,f⟩ := (s.spans zero y).mp ⟨s.atOrigin,h⟩
    have eq := s.independentSrc (e.trans s.src.atZero.symm)
    rw [← catZero] at eq
    rw [(catEq eq).2] at f
    exact ⟨c,f⟩
  · rintro ⟨c,rfl⟩
    exact ((s.spans zero _).mpr ⟨zero,zero,c,by rw [catZero,s.src.atZero],rfl⟩).2

theorem imageDim (s : Split R U k t v) : HasDim (image R U) (t+v) := by
  refine ⟨s.dst,s.independentDst,?_⟩
  intro y
  constructor
  · rintro ⟨x,h⟩
    obtain ⟨_,d,c,_,f⟩ := (s.spans x y).mp h
    exact ⟨_,f⟩
  · rintro ⟨z,rfl⟩
    obtain ⟨d,c,rfl⟩ := catPieces z
    exact ⟨_,(s.spans _ _).mpr ⟨zero,d,c,rfl,rfl⟩⟩

theorem relationDimension (s : Split R U k t v) :
    HasDim (domain R U) (k+t) ∧ HasDim (kernel R U) k ∧ HasDim (vertical R) v ∧
    HasDim (image R U) ((k+t)-k+v) := by
  rw [show (k+t)-k+v = t+v by omega]
  exact ⟨domainDim s,kernelDim s,verticalDim s,imageDim s⟩

/-- For x related to (x,t), the image of zero contains the second coordinate. -/
theorem verticalExample :
    ∃ y : Vec 2, image (fun (x : Vec 1) y => x 0 = y 0) (fun x => x = zero) y ∧ y ≠ zero := by
  refine ⟨unit 1, ⟨zero,rfl,by decide⟩, ?_⟩
  intro h
  have bad : (1 : Rat) = 0 := by simpa [unit,zero] using congrFun h 1
  exact (by decide : (1 : Rat) ≠ 0) bad

def span (W : Linear k n) : Region n := fun x => ∃ a, W.run a = x

/-- A verified expression for each transformed basis column yields containment
of the entire dual subspace. Apply the result separately at each grade. -/
theorem preservation (W : Linear k n) (dual : Linear n n) (coeff : Linear k k)
    (checked : ∀ i, dual.run (W.run (unit i)) = W.run (coeff.run (unit i))) :
    ∀ x, span W x → span W (dual.run x) := by
  rintro _ ⟨a,rfl⟩
  exact ⟨coeff.run a,(onBasis (dual.after W) (W.after coeff) checked a).symm⟩

theorem commutation (F A : Linear n n)
    (checked : ∀ i, F.run (A.run (unit i)) = A.run (F.run (unit i))) :
    ∀ x, F.run (A.run x) = A.run (F.run x) :=
  onBasis (F.after A) (A.after F) checked

theorem failedContainment (W : Linear k n) (dual : Linear n n)
    (u : Vec k) (separator : Vec n → Rat) (kills : ∀ a, separator (W.run a) = 0)
    (detects : separator (dual.run (W.run u)) ≠ 0) :
    ¬ span W (dual.run (W.run u)) := by
  rintro ⟨a,e⟩
  exact detects (e ▸ kills a)

def rotation (x : Vec 2) : Vec 2 := fun i => if i = 0 then x 1 else -(x 0)
def line (x : Vec 2) := x 1 = 0

theorem commutingCanMoveLine :
    (∀ x, id (rotation x) = rotation (id x)) ∧ ∃ x, line x ∧ ¬ line (rotation x) :=
  ⟨fun _ => rfl,unit 0,by unfold line; decide,by unfold line; decide⟩

private def scalarMap (n : Nat) (s : Rat) : Linear n n where
  run := scale s
  atZero := by funext i; simp only [scale, zero, Rat.mul_zero]
  step := by
    intro a x y
    funext i
    simp only [scale, axpy, Rat.mul_add]
    rw [← Rat.mul_assoc, Rat.mul_comm s a, Rat.mul_assoc]

/-- A scaled decoder checked on generators works on every rational input. -/
theorem scaledDecoder (A : Linear n m) (D : Linear m n) (s : Rat)
    (checked : ∀ i, D.run (A.run (unit i)) = scale s (unit i)) :
    ∀ x, D.run (A.run x) = scale s x :=
  onBasis (D.after A) (scalarMap n s) checked

theorem decode (A : Linear n m) (D : Linear m n) (s : Rat) (nonzero : s ≠ 0)
    (checked : ∀ i, D.run (A.run (unit i)) = scale s (unit i)) (x : Vec n) :
    scale s⁻¹ (D.run (A.run x)) = x := by
  rw [scaledDecoder A D s checked]
  funext i
  simp only [scale, ← Rat.mul_assoc, Rat.inv_mul_cancel s nonzero, Rat.one_mul]

theorem decoderInjective (A : Linear n m) (D : Linear m n) (s : Rat) (nonzero : s ≠ 0)
    (checked : ∀ i, D.run (A.run (unit i)) = scale s (unit i)) :
    Function.Injective A.run := by
  intro x y h
  exact (decode A D s nonzero checked x).symm.trans <|
    (congrArg (fun z => scale s⁻¹ (D.run z)) h).trans (decode A D s nonzero checked y)

/-- Only the algebra identities used in the trace calculation are required.
The trace form may have a nontrivial radical. -/
structure TraceAlgebra (n : Nat) where
  mul : Vec n → Vec n → Vec n
  one : Vec n
  tr : Vec n → Rat
  assoc (x y z) : mul (mul x y) z = mul x (mul y z)
  left (x) : mul one x = x
  right (x) : mul x one = x
  cyclic (x z) : tr (mul x z) = tr (mul z x)
  pairZero (x) : tr (mul x zero) = 0
  pairStep (x a y z) : tr (mul x (axpy a y z)) = tr (mul x y) + a * tr (mul x z)

variable (B : TraceAlgebra n)

def conj (P Q x : Vec n) := B.mul (B.mul P x) Q

theorem undo (P Q : Vec n) (inv : B.mul Q P = B.one) (x : Vec n) :
    conj B Q P (conj B P Q x) = x := by
  unfold conj
  rw [← B.assoc Q (B.mul P x) Q, ← B.assoc Q P x, inv, B.left,
      B.assoc x Q P, inv, B.right]

theorem tracePullback (P Q x z : Vec n) :
    B.tr (B.mul (conj B P Q x) z) = B.tr (B.mul x (conj B Q P z)) := by
  unfold conj
  rw [B.assoc, B.assoc P x, B.cyclic P, B.assoc x, B.assoc Q]

variable {I J : Type}
abbrev Rows (I J : Type) := J → List (Rat × I)
def combination (A : I → Vec n) : List (Rat × I) → Vec n
  | [] => zero
  | (a,i)::r => axpy a (combination A r) (A i)

def reading (y : I → Rat) : List (Rat × I) → Rat
  | [] => 0
  | (a,i)::r => reading y r + a * y i

def observations (A : I → Vec n) (x : Vec n) : I → Rat := fun i => B.tr (B.mul x (A i))
def applyRows (U : Rows I J) (y : I → Rat) : J → Rat := fun j => reading y (U j)

theorem traceCombination (A : I → Vec n) (x : Vec n) (r : List (Rat × I)) :
    reading (observations B A x) r = B.tr (B.mul x (combination A r)) := by
  induction r with
  | nil => exact (B.pairZero x).symm
  | cons p r ih =>
    obtain ⟨a,i⟩ := p
    rw [reading, combination, B.pairStep, ih]
    rfl

/-- A checked expression for each pulled-back probe induces a decoder
on the readings of every algebra element. -/
theorem traceTransfer (P Q : Vec n) (A : I → Vec n) (C : J → Vec n)
    (U : Rows I J) (checked : ∀ j, combination A (U j) = conj B Q P (C j)) (x : Vec n) :
    applyRows U (observations B A x) = observations B C (conj B P Q x) := by
  funext j
  unfold applyRows
  rw [traceCombination, checked]
  exact (tracePullback B P Q x (C j)).symm

/-- The identities hold on the attainable images. Redundant observations
are allowed, so an identity on the entire reading space is unnecessary. -/
theorem traceEquivalence (P Q : Vec n) (qp : B.mul Q P = B.one) (pq : B.mul P Q = B.one)
    (A : I → Vec n) (C : J → Vec n) (U : Rows I J) (V : Rows J I)
    (forward : ∀ j, combination A (U j) = conj B Q P (C j))
    (reverse : ∀ i, combination C (V i) = conj B P Q (A i)) :
    (∀ x, applyRows V (applyRows U (observations B A x)) = observations B A x) ∧
    (∀ y, applyRows U (applyRows V (observations B C y)) = observations B C y) := by
  constructor
  · intro x
    rw [traceTransfer B P Q A C U forward, traceTransfer B Q P C A V reverse, undo B P Q qp]
  · intro y
    rw [traceTransfer B Q P C A V reverse, traceTransfer B P Q A C U forward, undo B Q P pq]

/-- An invisible input and one differing destination reading exclude even a
nonlinear decoder. The same test applies with the panels and action reversed. -/
theorem transferObstruction (P Q : Vec n) (A : I → Vec n) (C : J → Vec n)
    (x y : Vec n) (same : observations B A x = observations B A y)
    (j : J) (diff : observations B C (conj B P Q x) j ≠ observations B C (conj B P Q y) j) :
    ¬ ∃ U : (I → Rat) → (J → Rat), ∀ z, U (observations B A z) = observations B C (conj B P Q z) := by
  rintro ⟨U,h⟩
  apply diff
  rw [← h x, ← h y, same]

#print axioms imageCompose
#print axioms inverseImage
#print axioms imageZero
#print axioms relationDimension
#print axioms verticalExample
#print axioms preservation
#print axioms commutation
#print axioms failedContainment
#print axioms commutingCanMoveLine
#print axioms scaledDecoder
#print axioms decode
#print axioms decoderInjective
#print axioms tracePullback
#print axioms traceTransfer
#print axioms traceEquivalence
#print axioms transferObstruction

end RE2.FlagTransport
