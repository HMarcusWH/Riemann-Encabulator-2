/-!
Rational division and weighted jets, with no imported library.

Profiles can be represented as multiplicities or as lists with repeated
sites. S1 works with ascending coefficient lists at fixed values of the
other coordinate. S3 proves the local threshold from a finite coefficient
recurrence. Its passage to general split polynomial ideals explicitly
assumes the reduction to local algebras. The rank theorem is conditional
on the stated splitting and dimension laws.
-/
namespace RE2.FlagDivision

abbrev Profile := Rat → Nat
abbrev Coeff := List Rat

def product (sites : List Rat) (x : Rat) : Rat :=
  match sites with
  | [] => 1
  | a :: xs => (x-a) * product xs x

/-- S0. Dividing the linear form by a nonzero pivot transports every
site by its reciprocal, with no sign restriction on the pivot. -/
theorem normalize (sites : List Rat) (x c : Rat) (hc : c ≠ 0) :
    product sites x = c^sites.length * product (sites.map (· / c)) (x/c) := by
  induction sites with
  | nil => simp [product, Rat.pow_zero, Rat.mul_one]
  | cons a xs ih =>
    have h : x-a = c*(x/c-a/c) := by
      rw [Rat.sub_eq_add_neg (x/c), Rat.mul_add, Rat.mul_neg,
          Rat.mul_comm c (x/c), Rat.div_mul_cancel hc, Rat.mul_comm c (a/c),
          Rat.div_mul_cancel hc, Rat.sub_eq_add_neg]
    rw [List.map_cons, List.length_cons, Rat.pow_succ, product, product, ih, h]
    grind

theorem siteInjective (a b c : Rat) (hc : c ≠ 0) : a/c = b/c ↔ a = b := by
  constructor
  · intro h
    have e := congrArg (· * c) h
    rwa [Rat.div_mul_cancel hc, Rat.div_mul_cancel hc] at e
  · rintro rfl
    rfl

/-- S2. A profile imposes lower bounds on the orders at the sites of
one fixed form. Repeated sites use their total multiplicity. -/
def meets (φ orders : Profile) := ∀ t, φ t ≤ orders t
def sup (φ ψ : Profile) : Profile := fun t => max (φ t) (ψ t)

theorem intersect (φ ψ orders : Profile) :
    meets (sup φ ψ) orders ↔ meets φ orders ∧ meets ψ orders := by
  unfold meets sup
  constructor
  · intro h
    exact ⟨fun t => (Nat.max_le.mp (h t)).1, fun t => (Nat.max_le.mp (h t)).2⟩
  · rintro ⟨a,b⟩ t
    exact Nat.max_le.mpr ⟨a t, b t⟩

/-! Arity one. K is the coordinate restriction after identifying the
arity-one extension with the identity. A rank can be infinite. We
eliminate the infinite case before doing rational subtraction. -/
abbrev Region (V : Type) := V → Prop
def cap {V : Type} (A B : Region V) : Region V := fun x => A x ∧ B x

theorem antitone {V : Type} (K : Profile → Region V)
    (s2 : ∀ φ ψ, K (sup φ ψ) = cap (K φ) (K ψ))
    (φ ψ : Profile) (h : ∀ t, φ t ≤ ψ t) : ∀ x, K ψ x → K φ x := by
  have eq : sup φ ψ = ψ := funext (fun t => Nat.max_eq_right (h t))
  intro x hx
  have both : cap (K φ) (K ψ) x := by rw [← s2, eq]; exact hx
  exact both.1

inductive Rank where
  | finite (r : Rat)
  | infinity

def sumRank : Rank → Rank → Rank
  | .finite u, .finite v => .finite (u+v)
  | _, _ => .infinity

def join {V : Type} (add : V → V → V) (A B : Region V) : Region V :=
  fun x => ∃ a b, A a ∧ B b ∧ add a b = x

/-- The rank computation at v = integral φ and w is represented
by one local rank law on U and L ∩ K. The hypotheses allow infinite K.
No measure or continuous tensor construction is assumed to exist. -/
theorem St_shtuka_rank {V : Type} (zero : V) (add : V → V → V)
    (T : Rat → Region V) (K : Profile → Region V) (rank : Region V → Rank)
    (φ : Profile) (v w : Rat) (hv : 0 ≤ v) (hw : v ≤ w)
    (mono : ∀ a b, 0 ≤ a → a ≤ b → ∀ x, T a x → T b x)
    (rankT : ∀ t, 0 ≤ t → rank (T t) = .finite t)
    (rankZero : rank (fun x => x = zero) = .finite 0)
    (closed : ∀ a b, T w a → T w b → T w (add a b))
    (cancel : ∀ a b, T w a → T w (add a b) → T w b)
    (s1 : ∀ x, join add (T v) (K φ) x)
    (direct : ∀ x, (T v x ∧ K φ x) ↔ x = zero)
    (modular :
      sumRank (rank (T v)) (rank (cap (T w) (K φ))) =
      sumRank (rank (join add (T v) (cap (T w) (K φ))))
              (rank (cap (T v) (cap (T w) (K φ))))) :
    rank (cap (T w) (K φ)) = .finite (w-v) := by
  have sub := mono v w hv hw
  have span : join add (T v) (cap (T w) (K φ)) = T w := by
    funext x
    apply propext
    constructor
    · rintro ⟨a,b,ha,hb,rfl⟩
      exact closed _ _ (sub a ha) hb.1
    · intro hx
      obtain ⟨a,b,ha,hb,e⟩ := s1 x
      exact ⟨a,b,ha,⟨cancel a b (sub a ha) (e ▸ hx), hb⟩,e⟩
  have disjoint : cap (T v) (cap (T w) (K φ)) = (fun x => x = zero) := by
    funext x
    apply propext
    rw [← direct]
    exact ⟨fun p => ⟨p.1, p.2.2⟩, fun p => ⟨p.1, sub _ p.1, p.2⟩⟩
  rw [span, disjoint, rankZero, rankT v hv, rankT w (Rat.le_trans hv hw)] at modular
  cases h : rank (cap (T w) (K φ)) with
  | infinity => rw [h] at modular; contradiction
  | finite r =>
    rw [h, sumRank, sumRank, Rat.add_zero] at modular
    have eq := Rank.finite.inj modular
    rw [← eq, Rat.add_comm, Rat.add_sub_cancel]

#print axioms normalize
#print axioms siteInjective
#print axioms intersect
#print axioms antitone
#print axioms St_shtuka_rank

/-! S1. One synthetic pass at a site computes the value followed by
the coefficients of the quotient. undo reconstructs coefficients of
r + (X - s)q. Scanning at several sites gives Newton coordinates for
the remainder followed by the coefficients of the final quotient. -/

def eval (x : Rat) : Coeff → Rat
  | [] => 0
  | a :: p => a + x * eval x p

def scan (s : Rat) : Coeff → Coeff
  | [] => []
  | a :: p => let q := scan s p; (a + s * q.headD 0) :: q

def undo (s : Rat) : Coeff → Coeff
  | [] => []
  | a :: p => (a - s * p.headD 0) :: undo s p

theorem scanUndo (s : Rat) (p : Coeff) : scan s (undo s p) = p := by
  induction p with
  | nil => rfl
  | cons a p ih => simp only [undo, scan, ih, Rat.sub_add_cancel]

theorem undoScan (s : Rat) (p : Coeff) : undo s (scan s p) = p := by
  induction p with
  | nil => rfl
  | cons a p ih => simp only [scan, undo, ih, Rat.add_sub_cancel]

theorem synthetic (s x a : Rat) (q : Coeff) :
    eval x (undo s (a :: q)) = a + (x-s) * eval x q := by
  induction q generalizing a with
  | nil => simp [undo, eval, Rat.mul_zero, Rat.sub_eq_add_neg, Rat.neg_zero, Rat.add_zero]
  | cons b q ih =>
    rw [undo, eval, ih b, List.headD_cons, eval]
    grind

def readout : List Rat → Coeff → Coeff
  | [], p => p
  | _ :: _, [] => []
  | s :: sites, a :: p =>
    let q := scan s p
    (a + s * q.headD 0) :: readout sites q

def rebuild : List Rat → Coeff → Coeff
  | [], p => p
  | _ :: _, [] => []
  | s :: sites, a :: p => undo s (a :: rebuild sites p)

theorem readRebuild (sites : List Rat) (p : Coeff) :
    readout sites (rebuild sites p) = p := by
  induction sites generalizing p with
  | nil => rfl
  | cons s sites ih =>
    cases p with
    | nil => rfl
    | cons a p => simp only [rebuild, undo, readout, scanUndo, Rat.sub_add_cancel, ih]

theorem rebuildRead (sites : List Rat) (p : Coeff) :
    rebuild sites (readout sites p) = p := by
  induction sites generalizing p with
  | nil => rfl
  | cons s sites ih =>
    cases p with
    | nil => rfl
    | cons a p => simp only [readout, rebuild, ih, undo, undoScan, Rat.add_sub_cancel]

theorem readLength (sites : List Rat) (p : Coeff) : (readout sites p).length = p.length := by
  have scanLen (s : Rat) (q : Coeff) : (scan s q).length = q.length := by
    induction q <;> simp_all only [scan, List.length_cons]
  induction sites generalizing p with
  | nil => rfl
  | cons s sites ih =>
    cases p with
    | nil => rfl
    | cons a p => simp only [readout, List.length_cons, ih, scanLen]

theorem rebuildLength (sites : List Rat) (p : Coeff) : (rebuild sites p).length = p.length := by
  rw [← readLength sites (rebuild sites p), readRebuild]

private theorem splitCode (sites : List Rat) (p : Coeff) (x : Rat) :
    eval x (rebuild sites p) =
      eval x (rebuild sites (p.take sites.length)) + product sites x * eval x (p.drop sites.length) := by
  induction sites generalizing p with
  | nil => simp [rebuild, product, eval, Rat.one_mul, Rat.zero_add]
  | cons s sites ih =>
    cases p with
    | nil => simp [rebuild, eval, Rat.mul_zero, Rat.add_zero]
    | cons a p =>
      rw [List.length_cons, List.take_succ_cons, List.drop_succ_cons,
          rebuild, rebuild, synthetic, synthetic, product, ih]
      grind

def rem (sites : List Rat) (p : Coeff) :=
  rebuild sites ((readout sites p).take sites.length)

def quot (sites : List Rat) (p : Coeff) := (readout sites p).drop sites.length

theorem splitIdentity (sites : List Rat) (p : Coeff) (x : Rat) :
    eval x p = eval x (rem sites p) + product sites x * eval x (quot sites p) := by
  have h := splitCode sites (readout sites p) x
  rwa [rebuildRead] at h

theorem strictRemainder (sites : List Rat) (p : Coeff) :
    (rem sites p).length = min sites.length p.length ∧
    (quot sites p).length = p.length - sites.length := by
  simp only [rem, quot, rebuildLength, List.length_take, readLength, List.length_drop, and_self]

/-- Shorter inputs are padded with trailing zeros when a full d-coordinate
remainder is requested. The two coefficient blocks are unique. -/
theorem uniqueSplit (sites : List Rat) (r q p : Coeff)
    (len : r.length = sites.length) (h : rebuild sites (r ++ q) = p) :
    rem sites p = rebuild sites r ∧ quot sites p = q := by
  subst p
  unfold rem quot
  rw [readRebuild, ← len, List.take_append, List.drop_append]
  simp

private theorem scaleHead (c : Rat) (p : Coeff) :
    (p.map (c * ·)).headD 0 = c * p.headD 0 := by
  cases p <;> simp [Rat.mul_zero]

private theorem scaleScan (c s : Rat) (p : Coeff) :
    scan s (p.map (c * ·)) = (scan s p).map (c * ·) := by
  induction p with
  | nil => rfl
  | cons a p ih =>
    simp only [List.map_cons, scan, ih, scaleHead, List.cons.injEq, and_true]
    grind

private theorem scaleUndo (c s : Rat) (p : Coeff) :
    undo s (p.map (c * ·)) = (undo s p).map (c * ·) := by
  induction p with
  | nil => rfl
  | cons a p ih =>
    simp only [List.map_cons, undo, ih, scaleHead, List.cons.injEq, and_true]
    grind

/-- At every value of the independent variable, both factors commute
with an arbitrary scalar, including a zero of C(y). -/
theorem independentFactor (c : Rat) (sites : List Rat) (p : Coeff) :
    quot sites (p.map (c * ·)) = (quot sites p).map (c * ·) ∧
    rem sites (p.map (c * ·)) = (rem sites p).map (c * ·) := by
  have read (u : List Rat) (q : Coeff) :
      readout u (q.map (c * ·)) = (readout u q).map (c * ·) := by
    induction u generalizing q with
    | nil => rfl
    | cons s u ih =>
      cases q with
      | nil => rfl
      | cons a q =>
        simp only [List.map_cons, readout, scaleScan, ih, scaleHead, List.cons.injEq, and_true]
        grind
  have write (u : List Rat) (q : Coeff) :
      rebuild u (q.map (c * ·)) = (rebuild u q).map (c * ·) := by
    induction u generalizing q with
    | nil => rfl
    | cons s u ih =>
      cases q with
      | nil => rfl
      | cons a q => rw [List.map_cons, rebuild, rebuild, ih, ← List.map_cons, scaleUndo]
  unfold quot rem
  rw [read, List.map_drop, ← List.map_take, write]
  exact ⟨rfl, rfl⟩

/-- Eliminating X^i Y^j by a monic polynomial of total degree d adds
terms X^(i-d+k) Y^(j+l). Every nonleading term has smaller X degree. -/
theorem degreeStep (d i j k l s : Nat) (monic : k+l ≤ d) (lower : k < d)
    (divides : d ≤ i) (bounded : i+j < s) :
    i-d+k < i ∧ i-d+k+(j+l) ≤ i+j ∧ i-d+k+(j+l) < s := by omega

#print axioms synthetic
#print axioms splitIdentity
#print axioms strictRemainder
#print axioms uniqueSplit
#print axioms independentFactor
#print axioms degreeStep

/-! Weighted projective jets. The calculation is componentwise, with
v one component of an arbitrary input basis column. j counts positions
before v and k those after v, so e = j+1+k. -/
def impulse (j k : Nat) (v : Rat) : Coeff :=
  List.replicate j 0 ++ v :: List.replicate k 0

def lift (site : Option Rat) (c : Coeff) : Coeff :=
  match site with
  | none => c.reverse
  | some s => rebuild (List.replicate c.length s) c

def jets (site : Option Rat) (p : Coeff) : Coeff :=
  match site with
  | none => p.reverse
  | some s => readout (List.replicate p.length s) p

theorem recover (site : Option Rat) (c : Coeff) : jets site (lift site c) = c := by
  cases site <;> simp [jets, lift, rebuildLength, readRebuild]

theorem uniqueLift (site : Option Rat) (p : Coeff) : lift site (jets site p) = p := by
  cases site <;> simp [jets, lift, readLength, rebuildRead]

private theorem zeroTaylor (s x : Rat) (k : Nat) :
    eval x (rebuild (List.replicate k s) (List.replicate k 0)) = 0 := by
  induction k with
  | zero => rfl
  | succ k ih =>
    rw [List.replicate_succ, List.replicate_succ, rebuild, synthetic, ih, Rat.mul_zero, Rat.add_zero]

theorem finiteJet (s v x : Rat) (j k : Nat) :
    eval x (lift (some s) (impulse j k v)) = (x-s)^j * v := by
  induction j with
  | zero =>
    simp only [impulse, List.replicate_zero, List.nil_append, lift, List.length_cons,
               List.length_replicate, List.replicate_succ (n := k) (a := s)]
    rw [rebuild, synthetic, zeroTaylor, Rat.mul_zero, Rat.add_zero, Rat.pow_zero, Rat.one_mul]
  | succ j ih =>
    have step : impulse (j+1) k v = 0 :: impulse j k v := by
      rw [impulse, List.replicate_succ]; rfl
    rw [step, lift, List.length_cons, List.replicate_succ, rebuild, synthetic, Rat.zero_add]
    rw [lift] at ih
    rw [ih, Rat.pow_succ]
    grind

theorem infinityJet (v x : Rat) (j k : Nat) :
    eval x (lift none (impulse j k v)) = x^k * v := by
  have zeros (m : Nat) : eval x (List.replicate m 0) = 0 := by
    induction m with
    | zero => rfl
    | succ m ih => rw [List.replicate_succ, eval, ih, Rat.mul_zero, Rat.add_zero]
  have rev : lift none (impulse j k v) = impulse k j v := by
    simp [lift, impulse, List.reverse_append, List.append_assoc]
  rw [rev]
  clear rev
  induction k with
  | zero =>
    simp only [impulse, List.replicate_zero, List.nil_append, eval, zeros,
               Rat.mul_zero, Rat.add_zero, Rat.pow_zero, Rat.one_mul]
  | succ k ih =>
    have step : impulse (k+1) j v = 0 :: impulse k j v := by
      rw [impulse, List.replicate_succ]; rfl
    rw [step, eval, ih, Rat.pow_succ]
    grind

theorem weightedJet (site : Option Rat) (j k w : Nat) (v : Rat) (bound : w + (j+1+k) - 1 ≤ 16) :
    let col := lift site (impulse j k v)
    col.length = j+1+k ∧ jets site col = impulse j k v ∧ w+j ≤ 16 := by
  refine ⟨?_, recover _ _, by omega⟩
  cases site <;> simp only [lift, List.length_reverse, rebuildLength, impulse, List.length_append,
    List.length_replicate, List.length_cons] <;> omega

#print axioms recover
#print axioms uniqueLift
#print axioms finiteJet
#print axioms infinityJet
#print axioms weightedJet

/-! S3. Multiplication by X+Y sends a coefficient to the sum of its
two predecessors, with missing predecessors equal to zero. Natural
multiplicities embed injectively into the rational coefficient field. -/
def diagonal : Nat → Nat → Nat → Nat
  | 0, i, j => if i = 0 ∧ j = 0 then 1 else 0
  | _+1, 0, 0 => 0
  | d+1, i+1, 0 => diagonal d i 0
  | d+1, 0, j+1 => diagonal d 0 j
  | d+1, i+1, j+1 => diagonal d i (j+1) + diagonal d (i+1) j

theorem support (d i j : Nat) : 0 < diagonal d i j ↔ i+j = d := by
  induction d generalizing i j with
  | zero => rw [diagonal]; split <;> omega
  | succ d ih =>
    cases i with
    | zero =>
      cases j with
      | zero => rw [diagonal]; omega
      | succ j => rw [diagonal, ih]; omega
    | succ i =>
      cases j with
      | zero => rw [diagonal, ih]; omega
      | succ j =>
        rw [diagonal]
        have h := ih i (j+1)
        have k := ih (i+1) j
        omega

private theorem nonzero (d i j : Nat) : (diagonal d i j : Rat) ≠ 0 ↔ i+j = d := by
  rw [← support]
  change ((diagonal d i j : Rat) ≠ ((0 : Nat) : Rat)) ↔ _
  rw [Ne, Rat.natCast_inj]
  omega

def vanishes (a b d : Nat) := ∀ i j, i < a → j < b → (diagonal d i j : Rat) = 0

/-- In Q[X,Y]/(X^a,Y^b) the nilpotence index of X+Y is a+b-1.
The lower bound supplies a surviving coefficient for every smaller d. -/
theorem threshold (a b d : Nat) (ha : 0 < a) (hb : 0 < b) :
    vanishes a b d ↔ a+b-1 ≤ d := by
  constructor
  · intro h
    by_cases small : d < a+b-1
    · let i := min d (a-1)
      have lo : i < a := by unfold i; omega
      have hi : d-i < b := by unfold i; omega
      have e : i + (d-i) = d := by unfold i; omega
      exact False.elim ((nonzero _ _ _).mpr e (h _ _ lo hi))
    · omega
  · intro large i j hi hj
    by_cases h : (diagonal d i j : Rat) = 0
    · exact h
    · have eq := (nonzero _ _ _).mp h
      omega

/-- A coefficient array represents a polynomial whenever it satisfies
the strict support bound. These parts are separately degree bounded. -/
abbrev Poly := Nat → Nat → Rat
def below (s : Nat) (p : Poly) := ∀ i j, p i j ≠ 0 → i+j < s
def inSum (a b s : Nat) (p : Poly) :=
  ∃ l r : Poly, below s l ∧ below s r ∧
    (∀ i j, i < a → l i j = 0) ∧ (∀ i j, j < b → r i j = 0) ∧
    ∀ i j, p i j = l i j + r i j

def boxZero (a b : Nat) (p : Poly) := ∀ i j, i < a → j < b → p i j = 0

theorem normalForm (a b s : Nat) (p : Poly) :
    inSum a b s p ↔ below s p ∧ boxZero a b p := by
  constructor
  · rintro ⟨l,r,lo,hi,hl,hr,eq⟩
    constructor
    · intro i j h
      by_cases zl : l i j = 0
      · exact hi i j (fun zr => h (by rw [eq, zl, zr, Rat.add_zero]))
      · exact lo i j zl
    · intro i j i' j'
      rw [eq, hl i j i', hr i j j', Rat.add_zero]
  · rintro ⟨small, clearBox⟩
    refine ⟨(fun i j => if i < a then 0 else p i j),
            (fun i j => if i < a then p i j else 0), ?_, ?_, ?_, ?_, ?_⟩
    · intro i j h
      exact small i j (fun hp => h (by simp [hp]))
    · intro i j h
      exact small i j (fun hp => h (by simp [hp]))
    · intro i j hi
      simp [hi]
    · intro i j hj
      dsimp only
      split
      · next hi => exact clearBox i j hi hj
      · rfl
    · intro i j
      by_cases h : i < a
      · simp [h, Rat.zero_add]
      · simp [h, Rat.add_zero]

/-- At the origin, the left generator is Y^c (X+Y)^d. This is
the coefficient array after multiplying by a further X^u Y^v. -/
def shift (c d u v : Nat) : Poly :=
  fun i j => if u ≤ i ∧ c+v ≤ j then (diagonal d (i-u) (j-(c+v)) : Rat) else 0

theorem shiftSupport (c d u v i j : Nat) :
    shift c d u v i j ≠ 0 ↔ u ≤ i ∧ c+v ≤ j ∧ i+j = u+v+c+d := by
  unfold shift
  split
  · rw [nonzero]; omega
  · simp only [ne_eq, not_true_eq_false, false_iff]; omega

theorem cancelAuxiliary (a b c d : Nat) :
    boxZero a (b+c) (shift c d 0 0) ↔ vanishes a b d := by
  constructor
  · intro h i j hi hj
    have e := h i (c+j) hi (by omega)
    simp [shift] at e
    simp [e]
  · intro h i j hi hj
    unfold shift
    split
    · exact h _ _ (by omega) (by omega)
    · rfl

/-- A finite sum of scalar multiples of admissible monomial shifts.
A generator at or above the strict cap allows only the zero polynomial. -/
inductive Multiples (c d s : Nat) : Poly → Prop where
  | zero : Multiples c d s (fun _ _ => 0)
  | term (u v : Nat) : u+v+c+d < s → Multiples c d s (shift c d u v)
  | plus {p q} : Multiples c d s p → Multiples c d s q →
      Multiples c d s (fun i j => p i j + q i j)
  | scale {p} (k : Rat) : Multiples c d s p → Multiples c d s (fun i j => k * p i j)

theorem vacuous (c d s : Nat) (bound : s ≤ c+d) (p : Poly)
    (h : Multiples c d s p) : p = (fun _ _ => 0) := by
  induction h with
  | zero => rfl
  | term => omega
  | plus _ _ hp hq => simp [hp, hq, Rat.add_zero]
  | scale _ _ hp => simp [hp, Rat.mul_zero]

/-- Exact, unconditional single-site decision, including the independent
factor and the cap. Every admissible polynomial gets a bounded split. -/
theorem singleSite (a b c d s : Nat) (ha : 0 < a) (hb : 0 < b) :
    (∀ p, Multiples c d s p → inSum a (b+c) s p) ↔ s ≤ c+d ∨ a+b-1 ≤ d := by
  constructor
  · intro test
    by_cases fits : c+d < s
    · have decision := test _ (.term 0 0 (by omega))
      have clearBox := ((normalForm _ _ _ _).mp decision).2
      exact .inr ((threshold _ _ _ ha hb).mp ((cancelAuxiliary _ _ _ _).mp clearBox))
    · exact .inl (by omega)
  · intro valid p h
    rw [normalForm]
    induction h with
    | zero => exact ⟨by intro i j ne; contradiction, fun _ _ _ _ => rfl⟩
    | term u v degree =>
      constructor
      · intro i j nz
        have e := (shiftSupport _ _ _ _ _ _).mp nz
        omega
      · intro i j hi hj
        by_cases z : shift c d u v i j = 0
        · exact z
        · have e := (shiftSupport _ _ _ _ _ _).mp z
          omega
    | @plus p q _ _ hp hq =>
      constructor
      · intro i j nz
        by_cases z : p i j = 0
        · exact hq.1 _ _ (fun h => nz (by simp only [z, h, Rat.add_zero]))
        · exact hp.1 _ _ z
      · intro i j hi hj
        simp only [hp.2 i j hi hj, hq.2 i j hi hj, Rat.add_zero]
    | scale k _ hp =>
      constructor
      · intro i j nz
        exact hp.1 _ _ (fun h => nz (by simp only [h, Rat.mul_zero]))
      · intro i j hi hj
        simp only [hp.2 i j hi hj, Rat.mul_zero]

example : shift 0 2 0 0 1 1 = 2 := by decide
example : ¬inSum 2 2 4 (shift 0 2 0 0) := by
  intro h
  have contradiction := ((normalForm _ _ _ _).mp h).2 1 1 (by decide) (by decide)
  exact (by decide : shift 0 2 0 0 1 1 ≠ 0) contradiction

#print axioms support
#print axioms threshold
#print axioms normalForm
#print axioms cancelAuxiliary
#print axioms vacuous
#print axioms singleSite

/-! Collisions in the product of local algebras. The other factors of
D are units at an occupied sum. Only their nonzero constant coefficient
is needed in the lowest homogeneous layer. -/
structure Pair where
  u : Rat
  v : Rat
  a : Nat
  b : Nat
  ha : 0 < a
  hb : 0 < b

def required : List Pair → Profile
  | [] => fun _ => 0
  | p :: ps => fun w => if p.u + p.v = w then max (p.a+p.b-1) (required ps w)
                        else required ps w

theorem collisions (ps : List Pair) (D : Profile) :
    meets (required ps) D ↔ ∀ p ∈ ps, p.a+p.b-1 ≤ D (p.u+p.v) := by
  induction ps with
  | nil => simp [meets, required]
  | cons p ps ih =>
    rw [List.forall_mem_cons, ← ih]
    constructor
    · intro h
      have atSum := h (p.u+p.v)
      simp only [required, ite_true] at atSum
      refine ⟨(Nat.max_le.mp atSum).1, ?_⟩
      intro w
      have bound := h w
      simp only [required] at bound
      split at bound
      · exact (Nat.max_le.mp bound).2
      · exact bound
    · rintro ⟨here, rest⟩ w
      simp only [required]
      split
      · next eq => exact Nat.max_le.mpr ⟨eq ▸ here, rest _⟩
      · exact rest _

def leading (d : Nat) (f : Poly) :=
  ∃ k : Rat, k ≠ 0 ∧ ∀ i j, i+j ≤ d → f i j = k * (diagonal d i j : Rat)

theorem localTest (p : Pair) (d : Nat) (f : Poly) (h : leading d f) :
    boxZero p.a p.b f ↔ p.a+p.b-1 ≤ d := by
  obtain ⟨k, hk, layer⟩ := h
  constructor
  · intro test
    apply (threshold p.a p.b d p.ha p.hb).mp
    intro i j hi hj
    by_cases zero : (diagonal d i j : Rat) = 0
    · exact zero
    · have eq := (nonzero d i j).mp zero
      have z := test i j hi hj
      rw [layer i j (by omega)] at z
      exact (Rat.mul_eq_zero.mp z).resolve_left hk
  · intro bound i j hi hj
    have z := (threshold p.a p.b d p.ha p.hb).mpr bound i j hi hj
    rw [layer i j (by omega), z, Rat.mul_zero]

/-- The box test in the finite product of local algebras is exact.
Multiple pairs at a single sum impose the maximum of their bounds. -/
theorem localProduct (ps : List Pair) (D : Profile) (residue : Pair → Poly)
    (layers : ∀ p ∈ ps, leading (D (p.u+p.v)) (residue p)) :
    (∀ p ∈ ps, boxZero p.a p.b (residue p)) ↔ meets (required ps) D := by
  rw [collisions]
  exact ⟨fun h p hp => (localTest _ _ _ (layers p hp)).mp (h p hp),
         fun h p hp => (localTest _ _ _ (layers p hp)).mpr (h p hp)⟩

/-- Conditional bridge for several distinct rational sites. The witness
supplies the lowest homogeneous layers at the occupied sums. The hypothesis
crt includes cancellation of C and reduction of the bounded generator
test to the local boxes. Neither polynomial CRT nor the general monic
division implementation is postulated as a global axiom. -/
theorem splitSites (ps : List Pair) (D : Profile) (residue : Pair → Poly)
    (s degC degD : Nat) (included : Prop)
    (empty : s ≤ degC+degD → included)
    (crt : degC+degD < s → (included ↔ ∀ p ∈ ps, boxZero p.a p.b (residue p)))
    (layers : ∀ p ∈ ps, leading (D (p.u+p.v)) (residue p)) :
    (included ↔ s ≤ degC+degD ∨ meets (required ps) D) ∧
    ((∀ p ∈ ps, p.a+p.b ≤ D (p.u+p.v)) → included) := by
  by_cases small : s ≤ degC+degD
  · exact ⟨⟨fun _ => .inl small, fun _ => empty small⟩, fun _ => empty small⟩
  have eq := (crt (by omega)).trans (localProduct ps D residue layers)
  refine ⟨⟨fun h => .inr (eq.mp h), fun h => eq.mpr (h.resolve_left small)⟩, ?_⟩
  intro sufficient
  apply eq.mpr
  rw [collisions]
  intro p hp
  have h := sufficient p hp
  omega

#print axioms collisions
#print axioms localTest
#print axioms localProduct
#print axioms splitSites
end RE2.FlagDivision
