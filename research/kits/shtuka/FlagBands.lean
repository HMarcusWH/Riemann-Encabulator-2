/-!
Finite identities for rational bands, labeled inverse legs, interval witnesses
and Rees coefficients. The results concern the mathematical data supplied
to a reviewer. They do not prove any parser, a real-indexed predicate or an
instance of a power-series library.
-/
namespace RE2.FlagBands

private theorem ltLe {x y z : Rat} (h : x < y) (k : y ≤ z) : x < z :=
  Rat.not_le.mp (fun t => Rat.not_le.mpr h (Rat.le_trans k t))

private theorem leLt {x y z : Rat} (h : x ≤ y) (k : y < z) : x < z :=
  Rat.not_le.mp (fun t => Rat.not_le.mpr k (Rat.le_trans t h))

/-- The state at x is indexed by the number of cuts strictly before x. -/
def index (cuts : List Rat) (x : Rat) := cuts.countP (fun a => decide (a < x))

theorem endpoint (cuts : List Rat) (a x : Rat) :
    index (a :: cuts) a = index cuts a ∧
    (a < x → index (a :: cuts) x = index cuts x + 1) := by
  simp [index, List.countP_cons, Rat.lt_irrefl]

/-- For a table with equal first and last states only points in (a,b]
can differ from the exterior state. This includes an empty cut table. -/
theorem exterior {V : Type} (cuts : List Rat) (state : Nat → V)
    (ends : state cuts.length = state 0) (a b x : Rat)
    (within : ∀ c ∈ cuts, a ≤ c ∧ c ≤ b) (out : x ≤ a ∨ b < x) :
    state (index cuts x) = state 0 := by
  rcases out with left | right
  · have eq : index cuts x = 0 := List.countP_eq_zero.mpr (by
      intro c hc
      exact mt of_decide_eq_true (Rat.not_lt.mpr (Rat.le_trans left (within c hc).1)))
    rw [eq]
  · have eq : index cuts x = cuts.length := List.countP_eq_length.mpr (by
      intro c hc
      exact decide_eq_true (leLt (within c hc).2 right))
    rw [eq, ends]

theorem leftConstant (cuts : List Rat) (x : Rat) (pos : 0 < x) :
    ∃ a, 0 ≤ a ∧ a < x ∧ ∀ y, a < y → y ≤ x → index cuts y = index cuts x := by
  induction cuts with
  | nil => exact ⟨0, Rat.le_refl, pos, fun _ _ _ => rfl⟩
  | cons c cuts ih =>
    obtain ⟨a, ha, ax, plateau⟩ := ih
    have result (b : Rat) (ab : a ≤ b) (bx : b < x) (ok : c < x → c ≤ b) :
        0 ≤ b ∧ b < x ∧ ∀ y, b < y → y ≤ x → index (c :: cuts) y = index (c :: cuts) x := by
      refine ⟨Rat.le_trans ha ab, bx, ?_⟩
      intro y by' yx
      have eq : c < y ↔ c < x := ⟨fun h => ltLe h yx, fun h => leLt (ok h) by'⟩
      have same := plateau y (leLt ab by') yx
      unfold index at *
      rw [List.countP_cons, List.countP_cons, same]
      simp only [decide_eq_true_eq, eq]
    by_cases cx : c < x
    · rcases Rat.le_total (a := a) (b := c) with ac | ca
      · exact ⟨c, result c ac cx (fun _ => Rat.le_refl)⟩
      · exact ⟨a, result a Rat.le_refl ax (fun _ => ca)⟩
    · exact ⟨a, result a Rat.le_refl ax (fun h => False.elim (cx h))⟩

theorem dilate (cuts : List Rat) (x t : Rat) (pos : 0 < t) :
    index (cuts.map (fun a => a*t)) (x*t) = index cuts x := by
  induction cuts with
  | nil => rfl
  | cons c cuts ih =>
    unfold index at *
    rw [List.map_cons, List.countP_cons, List.countP_cons, ih]
    simp only [decide_eq_true_eq, Rat.mul_lt_mul_right pos]

/-- Moving a to a later cut b changes precisely (a,b], including b but
excluding a. Reversing the equality covers movement to an earlier cut. -/
theorem moveIndex (before after : List Rat) (a b x : Rat) (ab : a ≤ b) :
    index (before ++ a :: after) x = index (before ++ b :: after) x +
      (if a < x ∧ x ≤ b then 1 else 0) := by
  unfold index
  rw [List.countP_append, List.countP_append, List.countP_cons, List.countP_cons]
  by_cases bx : b < x
  · simp [bx, leLt ab bx, Rat.not_le.mpr bx]
  · simp [bx, Rat.not_lt.mp bx, Nat.add_assoc]

#print axioms exterior
#print axioms leftConstant
#print axioms dilate
#print axioms moveIndex

/-- Every gap is tested only against the cut immediately before it. -/
def gaps (ε : Rat) : List Rat → Prop
  | [] => True
  | [a] => 0 < a
  | a :: b :: xs => 0 < a ∧ ε ≤ b / a - 1 ∧ gaps ε (b :: xs)

private theorem separate {ε t : Rat} (lo : 1 < t) (hi : t < 1 + ε)
    (xs : List Rat) (h : gaps ε xs) :
    xs.Pairwise (fun a b => a*t < b) := by
  induction xs with
  | nil => exact .nil
  | cons a xs ih =>
    cases xs with
    | nil => exact .cons (by simp) .nil
    | cons b ys =>
      obtain ⟨ha, he, rest⟩ := h
      have ht : t < b / a := by
        have k : ε + 1 ≤ b / a - 1 + 1 := Rat.add_le_add_right.mpr he
        rw [Rat.sub_add_cancel, Rat.add_comm ε] at k
        exact ltLe hi k
      have ab := (Rat.lt_div_iff ha).mp ht
      rw [Rat.mul_comm] at ab
      have tail := ih rest
      refine .cons ?_ tail
      intro c hc
      rcases List.mem_cons.mp hc with rfl | hc
      · exact ab
      have hb : 0 < b := leLt (Rat.le_of_lt (Rat.mul_pos ha (ltLe (by decide : (0 : Rat) < 1)
        (Rat.le_of_lt lo)))) ab
      have bt := Rat.mul_lt_mul_of_pos_left lo hb
      rw [Rat.mul_one] at bt
      exact ltLe ab (Rat.le_trans (Rat.le_of_lt bt)
        (Rat.le_of_lt ((List.pairwise_cons.mp tail).1 c hc)))

def sweep (t μ a : Rat) := a < μ ∧ μ ≤ a*t

theorem crossing {t : Rat} (ht : 0 < t) (μ a : Rat) :
    (μ / t ≤ a ∧ a < μ) ↔ sweep t μ a := by
  have h : μ / t ≤ a ↔ μ ≤ a*t := by
    rw [← Rat.not_lt, ← Rat.not_lt (a := a*t), Rat.lt_div_iff ht]
  exact ⟨fun p => ⟨p.2, h.mp p.1⟩, fun p => ⟨h.mpr p.2, p.1⟩⟩

private theorem uniqueSweep {t μ : Rat} (xs : List Rat)
    (h : xs.Pairwise (fun a b => a*t < b)) :
    (xs.filter (fun a => decide (a < μ ∧ μ ≤ a*t))).length ≤ 1 := by
  induction xs with
  | nil => simp
  | cons a xs ih =>
    obtain ⟨first, rest⟩ := List.pairwise_cons.mp h
    rw [List.filter_cons]
    split
    · next ha =>
      have bound := (of_decide_eq_true ha).2
      have empty : xs.filter (fun b => decide (b < μ ∧ μ ≤ b*t)) = [] := by
        apply List.filter_eq_nil_iff.mpr
        intro b hb
        intro h
        exact Rat.not_le.mpr (of_decide_eq_true h).1 (Rat.le_trans bound (Rat.le_of_lt (first b hb)))
      rw [empty]
      exact Nat.le_refl 1
    · exact ih rest

/-- Dilation of any positive parameter advances by exactly the number
of swept legs, which is either zero or one. Repeated nearby probes are
unnecessary for this statement. -/
theorem smallDilation {ε t μ : Rat} (lo : 1 < t) (hi : t < 1 + ε) (pos : 0 < μ)
    (xs : List Rat) (h : gaps ε xs) :
    let n := (xs.filter (fun a => decide (a < μ ∧ μ ≤ a*t))).length
    index xs μ = index xs (μ/t) + n ∧ n ≤ 1 := by
  have ht := ltLe (by decide : (0 : Rat) < 1) (Rat.le_of_lt lo)
  have decrease : μ/t < μ := by
    apply (Rat.div_lt_iff ht).mpr
    have e := Rat.mul_lt_mul_of_pos_left lo pos
    rwa [Rat.mul_one] at e
  refine ⟨?_, uniqueSweep xs (separate lo hi xs h)⟩
  clear h
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    unfold index at *
    rw [List.countP_cons, List.countP_cons, List.filter_cons]
    by_cases crossed : a < μ ∧ μ ≤ a*t
    · have h₁ := crossed.1
      have h₂ := Rat.not_lt.mpr ((crossing ht μ a).mpr crossed).1
      rw [ite_eq_left (decide_eq_true crossed), ite_eq_left (decide_eq_true h₁),
          ite_eq_right (mt of_decide_eq_true h₂), List.length_cons]
      omega
    · have same : a < μ ↔ a < μ/t := by
        refine ⟨fun ha => Rat.not_le.mp (fun k => crossed ((crossing ht μ a).mp ⟨k, ha⟩)),
                fun ha => ltLe ha (Rat.le_of_lt decrease)⟩
      rw [ite_eq_right (mt of_decide_eq_true crossed)]
      simp only [decide_eq_true_eq, same]
      omega

/-- Factor the unchanged legs into w and p. The weight change has the
opposite sign to the signed degree. -/
theorem moveWeight (a b δ w : Rat) :
    w - b*δ = (w - a*δ) - (b-a)*δ := by
  rw [Rat.sub_eq_add_neg b a, Rat.add_mul, Rat.neg_mul, Rat.sub_eq_add_neg,
      Rat.sub_eq_add_neg, Rat.sub_eq_add_neg, Rat.neg_add, Rat.neg_neg]
  rw [Rat.add_assoc, Rat.add_comm (-(b*δ)), ← Rat.add_assoc (-(a*δ)),
      Rat.neg_add_cancel, Rat.zero_add]

private theorem powMul (a b : Rat) (n : Nat) : (a*b)^n = a^n * b^n := by
  induction n with
  | zero => rw [Rat.pow_zero, Rat.pow_zero, Rat.pow_zero, Rat.one_mul]
  | succ n ih =>
    rw [Rat.pow_succ, ih, Rat.pow_succ, Rat.pow_succ, Rat.mul_assoc, Rat.mul_assoc,
        ← Rat.mul_assoc (b^n), Rat.mul_comm (b^n), Rat.mul_assoc]

private theorem ratioPower (b a : Rat) (q : Int) : (b/a)^q = b^q / a^q := by
  have inv (n : Nat) : (a⁻¹)^n = (a^n)⁻¹ := by
    induction n with
    | zero =>
      have one := Rat.inv_mul_cancel 1 (by decide)
      rw [Rat.mul_one] at one
      rw [Rat.pow_zero, Rat.pow_zero, one]
    | succ n ih =>
      rw [Rat.pow_succ, Rat.pow_succ, ih, Rat.inv_mul_rev, Rat.mul_comm]
  have nat (n : Nat) : (b/a)^(n : Int) = b^(n : Int) / a^(n : Int) := by
    rw [Rat.zpow_natCast, Rat.zpow_natCast, Rat.zpow_natCast, Rat.div_def, powMul, inv, Rat.div_def]
  by_cases pos : 0 ≤ q
  · rw [← Int.toNat_of_nonneg pos]
    exact nat _
  · rw [show q = -((-q).toNat : Int) by omega, Rat.zpow_neg, Rat.zpow_neg, Rat.zpow_neg,
        nat, Rat.div_def, Rat.div_def, Rat.inv_mul_rev, Rat.mul_comm]

theorem moveRank (a b p : Rat) (δ : Int) (ha : 0 < a) :
    p * b ^ (-δ) = (p * a ^ (-δ)) * (b/a) ^ (-δ) := by
  rw [ratioPower]
  have hk : a ^ (-δ) ≠ 0 := (Rat.ne_of_lt (Rat.zpow_pos ha)).symm
  rw [Rat.mul_assoc, Rat.mul_comm (a ^ (-δ)), Rat.div_mul_cancel hk]

#print axioms endpoint
#print axioms crossing
#print axioms smallDilation
#print axioms moveWeight
#print axioms moveRank

/-! Inverse problem on a fixed labeled frame. The exhaustive frontier
does not identify permutations of the *state*. Repeated shifts can repeat
a frontier entry, which has no effect on membership. -/
abbrev State := List Int

def insertions (a : Int) : State → List State
  | [] => [[a]]
  | b :: bs => (a :: b :: bs) :: (insertions a bs).map (fun xs => b :: xs)

def assignments : State → List State
  | [] => [[]]
  | a :: xs => (assignments xs).flatMap (insertions a)

private theorem soundInsertion (a : Int) (xs ys : State) (h : ys ∈ insertions a xs) :
    ys.Perm (a :: xs) := by
  induction xs generalizing ys with
  | nil =>
    simp [insertions] at h
    exact h ▸ List.Perm.refl _
  | cons b bs ih =>
    rw [insertions, List.mem_cons, List.mem_map] at h
    rcases h with rfl | ⟨zs, hz, rfl⟩
    · exact .refl _
    · exact (List.Perm.cons b (ih _ hz)).trans (List.Perm.swap _ _ _)

private theorem splice (a : Int) (ys zs : State) :
    ys ++ a :: zs ∈ insertions a (ys ++ zs) := by
  induction ys with
  | nil =>
    cases zs <;> simp [insertions]
  | cons b bs ih =>
    rw [List.cons_append, List.cons_append, insertions]
    exact .tail _ (List.mem_map.mpr ⟨_, ih, rfl⟩)

theorem allAssignments (xs ys : State) : ys ∈ assignments xs ↔ ys.Perm xs := by
  induction xs generalizing ys with
  | nil => simp [assignments]
  | cons a xs ih =>
    rw [assignments, List.mem_flatMap]
    constructor
    · rintro ⟨zs, hz, hi⟩
      exact (soundInsertion _ _ _ hi).trans (.cons a ((ih zs).mp hz))
    · intro perm
      have ha : a ∈ ys := perm.mem_iff.mpr (.head _)
      obtain ⟨l, r, rfl⟩ := List.append_of_mem ha
      have first := soundInsertion _ _ _ (splice a l r)
      exact ⟨l ++ r, (ih _).mpr (first.symm.trans perm).cons_inv, splice a l r⟩

def advance (x d : State) := List.zipWith (· + ·) x d

def next (x leg : State) : List State :=
  ((assignments leg).filter (fun d => decide (x.length = d.length))).map (advance x)
    |>.filter (fun y => y.all (fun v => decide (0 ≤ v)))

def Step (x leg y : State) : Prop :=
  (∃ d, d.Perm leg ∧ x.length = d.length ∧ advance x d = y) ∧ ∀ v ∈ y, 0 ≤ v

theorem nextCorrect (x leg y : State) : y ∈ next x leg ↔ Step x leg y := by
  unfold next Step
  simp only [List.mem_filter, List.mem_map, allAssignments, decide_eq_true_eq, List.all_eq_true,
             and_assoc]

inductive Path : State → List State → State → Prop where
  | nil (x) : Path x [] x
  | cons {x y z leg legs} : Step x leg y → Path y legs z → Path x (leg :: legs) z

def frontier (x : State) : List State → List State
  | [] => [x]
  | leg :: legs => (next x leg).flatMap (fun y => frontier y legs)

theorem inverseComplete (x z : State) (legs : List State) :
    z ∈ frontier x legs ↔ Path x legs z := by
  induction legs generalizing x with
  | nil =>
    rw [frontier, List.mem_singleton]
    constructor
    · rintro rfl
      exact .nil _
    · intro h
      cases h
      rfl
  | cons leg legs ih =>
    rw [frontier, List.mem_flatMap]
    constructor
    · rintro ⟨y, hy, hz⟩
      exact .cons ((nextCorrect _ _ _).mp hy) ((ih _).mp hz)
    · intro h
      cases h with
      | cons a b => exact ⟨_, (nextCorrect _ _ _).mpr a, (ih _).mpr b⟩

example : ¬ Path [0,0] [[0,2],[-1,1],[-2,0]] [0,0] := by
  rw [← inverseComplete]
  decide

example : Path [0,0] [[0,2],[-1,1],[-1,-1]] [0,0] := by
  rw [← inverseComplete]
  decide

private theorem advanceBound (x d : State) (b : Int) (hx : ∀ v ∈ x, v ≤ b)
    (hd : ∀ v ∈ d, v ≤ 2) : ∀ v ∈ advance x d, v ≤ b + 2 := by
  induction x generalizing d with
  | nil => simp [advance]
  | cons a xs ih =>
    cases d with
    | nil => simp [advance]
    | cons c ds =>
      obtain ⟨ha, tail⟩ := List.forall_mem_cons.mp hx
      obtain ⟨hc, rest⟩ := List.forall_mem_cons.mp hd
      exact List.forall_mem_cons.mpr ⟨show a+c ≤ b+2 by omega, ih _ tail rest⟩

theorem gradeBound {x y : State} {legs : List State} (path : Path x legs y)
    (b : Int) (start : ∀ v ∈ x, v ≤ b) (limit : ∀ d ∈ legs, ∀ v ∈ d, v ≤ 2) :
    ∀ v ∈ y, v ≤ b + 2 * legs.length := by
  induction path generalizing b with
  | nil => simpa using start
  | @cons x y z d ds step _ ih =>
    obtain ⟨first, rest⟩ := List.forall_mem_cons.mp limit
    obtain ⟨⟨a, perm, _, rfl⟩, _⟩ := step
    have le := advanceBound x a b start (fun v h => first v (perm.mem_iff.mp h))
    intro v hv
    have h := ih _ le rest v hv
    rw [List.length_cons]
    omega

#print axioms gradeBound
#print axioms allAssignments
#print axioms inverseComplete

/-! Bar witnesses. A local chart gives three summands, from the left
extension, right extension and the selected complement. Exterior
extensions contribute only zero. -/
section Intervals
variable {V : Type}

def common (W : Nat → V → Prop) (l r : Nat) (x : V) :=
  ∀ j, l ≤ j → j ≤ r → W j x

inductive Span (z : V) (add : V → V → V) (scale : Rat → V → V)
    (B : Nat → Nat → V → Prop) (l r : Nat) : V → Prop where
  | zero : Span z add scale B l r z
  | bar {x i j} : i ≤ l → r ≤ j → B i j x → Span z add scale B l r x
  | plus {x y} : Span z add scale B l r x → Span z add scale B l r y →
      Span z add scale B l r (add x y)
  | times {x} (a : Rat) : Span z add scale B l r x → Span z add scale B l r (scale a x)

structure Chart (n : Nat) (z : V) (add : V → V → V) (scale : Rat → V → V)
    (W : Nat → V → Prop) (B : Nat → Nat → V → Prop) : Prop where
  zero : ∀ i, W i z
  plus : ∀ i x y, W i x → W i y → W i (add x y)
  times : ∀ i a x, W i x → W i (scale a x)
  member : ∀ i j x, B i j x → common W i j x
  split : ∀ l r x, l ≤ r → r < n → common W l r x →
    ∃ a b c, (a = z ∨ 0 < l ∧ common W (l-1) r a) ∧
      (b = z ∨ r+1 < n ∧ common W l (r+1) b) ∧ B l r c ∧ x = add (add a b) c

variable {z : V} {add : V → V → V} {scale : Rat → V → V} {B W} {n : Nat}

theorem restrictSpan {l r i j : Nat} {x : V} (left : i ≤ l) (right : r ≤ j)
    (h : Span z add scale B i j x) : Span z add scale B l r x := by
  induction h with
  | zero => exact .zero
  | bar a b c => exact .bar (Nat.le_trans a left) (Nat.le_trans right b) c
  | plus _ _ a b => exact .plus a b
  | times t _ a => exact .times t a

theorem intervalWitness (C : Chart n z add scale W B) (l r : Nat)
    (lr : l ≤ r) (rn : r < n) (x : V) : common W l r x ↔ Span z add scale B l r x := by
  constructor
  · intro hx
    obtain ⟨a, b, c, ha, hb, hc, rfl⟩ := C.split l r x lr rn hx
    refine .plus (.plus ?_ ?_) (.bar (Nat.le_refl _) (Nat.le_refl _) hc)
    · rcases ha with rfl | ⟨hl, ha⟩
      · exact .zero
      · exact restrictSpan (by omega) (Nat.le_refl _)
          ((intervalWitness C (l-1) r (by omega) rn a).mp ha)
    · rcases hb with rfl | ⟨hr, hb⟩
      · exact .zero
      · exact restrictSpan (Nat.le_refl _) (by omega)
          ((intervalWitness C l (r+1) (by omega) hr b).mp hb)
  · intro hx j hj hj'
    induction hx with
    | zero => exact C.zero _
    | bar ha hb hc => exact C.member _ _ _ hc j (by omega) (by omega)
    | plus _ _ a b => exact C.plus _ _ _ a b
    | times _ _ a => exact C.times _ _ _ a
termination_by l + (n-r)
decreasing_by all_goals omega

/-- Linear independence checked at each single band suffices for every
subfamily of bars covering a nonempty interval. -/
def independent {m : Nat} (combine : (Fin m → Rat) → V) (zero : V)
    (start stop : Fin m → Nat) (l r : Nat) :=
  ∀ c, (∀ i, c i ≠ 0 → start i ≤ l ∧ r ≤ stop i) → combine c = zero → ∀ i, c i = 0

theorem intervalIndependent {m : Nat} (combine : (Fin m → Rat) → V) (zero : V)
    (start stop : Fin m → Nat) (l r : Nat) (lr : l ≤ r)
    (h : independent combine zero start stop l l) :
    independent combine zero start stop l r := by
  intro c support
  exact h c (fun i hi => ⟨(support i hi).1, Nat.le_trans lr (support i hi).2⟩)

end Intervals

/-- A and B have equations z=0 and y=0. The third plane has equation
y=z or x=0. Each of the four intersections with A or B is a line.
The triple intersections differ even though all pair dimensions agree. -/
theorem threePlanes (x y z : Rat) :
    ((z = 0 ∧ y = z) ↔ (y = 0 ∧ z = 0)) ∧
    ((y = 0 ∧ y = z) ↔ (y = 0 ∧ z = 0)) ∧
    ((z = 0 ∧ x = 0) ↔ (x = 0 ∧ z = 0)) ∧
    ((y = 0 ∧ x = 0) ↔ (x = 0 ∧ y = 0)) ∧
    ((z = 0 ∧ y = 0 ∧ y = z) ↔ (y = 0 ∧ z = 0)) ∧
    ((z = 0 ∧ y = 0 ∧ x = 0) ↔ (x = 0 ∧ y = 0 ∧ z = 0)) := by
  simp [and_comm, and_assoc]
  grind

#print axioms intervalWitness
#print axioms intervalIndependent
#print axioms threePlanes

/-! Finite coefficient model of a full preimage in Q[[u]]^n. -/
abbrev Vec (n : Nat) := Fin n → Rat
abbrev Series (n : Nat) := Nat → Vec n
variable {n : Nat}

def annihilator (W : Nat → (Vec n → Rat) → Prop) (r : Nat) (v : Vec n) :=
  ∀ φ, W (r+1) φ → φ v = 0

def rees (H : Nat) (W : Nat → (Vec n → Rat) → Prop) (x : Series n) :=
  ∀ j, j ≤ H → ∀ φ, W j φ → ∀ r, r < j → φ (x r) = 0

theorem divisibility (H : Nat) (W : Nat → (Vec n → Rat) → Prop)
    (nested : ∀ i j, i ≤ j → ∀ φ, W j φ → W i φ) (x : Series n) :
    rees H W x ↔ ∀ r, r < H → annihilator W r (x r) := by
  constructor
  · intro h r hr φ hφ
    exact h (r+1) hr φ hφ r (Nat.lt_succ_self _)
  · intro h j hj φ hφ r hr
    exact h r (by omega) φ (nested _ _ hr _ hφ)

theorem fullTail (H : Nat) (W : Nat → (Vec n → Rat) → Prop)
    (x y : Series n) (eq : ∀ r, r < H → x r = y r) : rees H W x ↔ rees H W y := by
  constructor
  · intro h j hj φ hφ r hr
    rw [← eq r (by omega)]
    exact h j hj φ hφ r hr
  · intro h j hj φ hφ r hr
    rw [eq r (by omega)]
    exact h j hj φ hφ r hr

def shift (x : Series n) : Series n
  | 0 => fun _ => 0
  | r+1 => x r

def sigma (x : Series n) : Series n := fun r j => (2 : Rat)^r * x r j

def atom (k : Nat) (v : Vec n) : Series n :=
  fun i => if i = k then v else fun _ => 0

def layers (S : Series n → Prop) (k : Nat) (v : Vec n) := S (atom k v)

structure PrefixSpace (H : Nat) (S : Series n → Prop) : Prop where
  zero : S (fun _ _ => 0)
  plus : ∀ x y, S x → S y → S (fun r j => x r j + y r j)
  scale : ∀ (a : Rat) x, S x → S (fun r j => a * x r j)
  tail : ∀ x y, (∀ r, r < H → x r = y r) → S x → S y

private theorem powersLt (r k : Nat) (h : r < k) : (2 : Rat)^r < 2^k := by
  induction k with
  | zero => omega
  | succ k ih =>
    have step : (2 : Rat)^k < 2^(k+1) := by
      have m := Rat.mul_lt_mul_of_pos_left (by decide : (1 : Rat) < 2)
        (Rat.pow_pos (n := k) (by decide : (0 : Rat) < 2))
      rw [Rat.mul_one] at m
      rw [Rat.pow_succ]
      exact m
    by_cases rk : r = k
    · exact rk ▸ step
    · exact ltLe (ih (by omega)) (Rat.le_of_lt step)

private theorem distinct (r k : Nat) (h : r ≠ k) : (2 : Rat)^r - 2^k ≠ 0 := by
  intro he
  have eq : (2 : Rat)^r = 2^k := by
    have e := Rat.sub_add_cancel (a := (2 : Rat)^r) (b := 2^k)
    rwa [he, Rat.zero_add, eq_comm] at e
  rcases Nat.lt_or_gt_of_ne h with lt | gt
  · exact Rat.ne_of_lt (powersLt _ _ lt) eq
  · exact Rat.ne_of_lt (powersLt _ _ gt) eq.symm

variable {H : Nat} {S : Series n → Prop}

/-- Use (σ - 2^k)/(2^i - 2^k) to kill degree k while retaining degree i.
Iterating the operation is Lagrange projection, with no truncation of the
coefficient vectors or assumptions about their basis. -/
private theorem eliminate (P : PrefixSpace H S) (stable : ∀ x, S x → S (sigma x))
    (x : Series n) (hx : S x) (i m : Nat) :
    ∃ y, S y ∧ y i = x i ∧ ∀ k, k < m → k ≠ i → y k = (fun _ => 0) := by
  induction m with
  | zero => exact ⟨x, hx, rfl, by intros; omega⟩
  | succ m ih =>
    obtain ⟨y, hy, keep, killed⟩ := ih
    by_cases im : i = m
    · exact ⟨y, hy, keep, fun k hk ne => killed k (by omega) ne⟩
    let eigen := fun r : Nat => (2 : Rat)^r
    let d := eigen i - eigen m
    let z : Series n := fun r j => d⁻¹ * (sigma y r j + (-(eigen m)) * y r j)
    have hz : S z := P.scale _ _ (P.plus _ _ (stable _ hy) (P.scale _ _ hy))
    have expr (r : Nat) (j : Fin n) : z r j = (d⁻¹ * (eigen r - eigen m)) * y r j := by
      rw [Rat.mul_assoc, Rat.sub_eq_add_neg, Rat.add_mul]
      rfl
    refine ⟨z, hz, ?_, ?_⟩
    · rw [← keep]
      funext j
      rw [expr, Rat.inv_mul_cancel d (distinct i m im), Rat.one_mul]
    · intro k hk ne
      funext j
      rw [expr]
      by_cases last : k = m
      · rw [last, Rat.sub_self, Rat.mul_zero, Rat.zero_mul]
      · rw [killed k (by omega) ne, Rat.mul_zero]

private theorem assemble (P : PrefixSpace H S) (x : Series n)
    (parts : ∀ r, r < H → layers S r (x r)) (m : Nat) (hm : m ≤ H) :
    ∃ y, S y ∧ ∀ k, y k = if k < m then x k else fun _ => 0 := by
  induction m with
  | zero => exact ⟨_, P.zero, by simp⟩
  | succ m ih =>
    obtain ⟨y, hy, initial⟩ := ih (by omega)
    refine ⟨_, P.plus _ _ hy (parts m hm), ?_⟩
    intro k
    funext j
    rw [initial k]
    by_cases km : k = m
    · subst k
      simp [atom, Rat.zero_add]
    · by_cases less : k < m
      · simp [atom, km, less, show k < m+1 by omega, Rat.add_zero]
      · simp [atom, km, less, show ¬k < m+1 by omega, Rat.add_zero]

theorem splitLayers (P : PrefixSpace H S) (stable : ∀ x, S x → S (sigma x))
    (x : Series n) : S x ↔ ∀ r, r < H → layers S r (x r) := by
  constructor
  · intro hx r _
    obtain ⟨y, hy, keep, killed⟩ := eliminate P stable x hx r H
    refine P.tail y (atom r (x r)) ?_ hy
    intro i hi
    by_cases ei : i = r
    · simp [atom, ei, keep]
    · simp [atom, ei, killed i hi ei]
  · intro parts
    obtain ⟨y, hy, agree⟩ := assemble P x parts H (Nat.le_refl H)
    exact P.tail y x (fun i hi => by rw [agree i, ite_eq_left hi]) hy

theorem increasingLayers (mult : ∀ x, S x → S (shift x)) (r : Nat) (v : Vec n) :
    layers S r v → layers S (r+1) v := by
  have h : shift (atom r v) = atom (r+1) v := by
    funext i
    cases i <;> simp [shift, atom]
  intro hv
  unfold layers
  rw [← h]
  exact mult _ hv

/-- Recognition in both directions. Multiplication and substitution
are necessary for a layer presentation and sufficient under the
full-preimage and rational-subspace hypotheses. -/
theorem recognize (P : PrefixSpace H S) :
    ((∀ x, S x → S (shift x)) ∧ (∀ x, S x → S (sigma x))) ↔
    ((∀ r v, layers S r v → layers S (r+1) v) ∧
     (∀ x, S x ↔ ∀ r, r < H → layers S r (x r))) := by
  constructor
  · rintro ⟨mult, stable⟩
    exact ⟨increasingLayers mult, splitLayers P stable⟩
  · rintro ⟨nested, split⟩
    constructor
    · intro x hx
      apply (split _).mpr
      intro r hr
      cases r with
      | zero => exact (split _ |>.mp P.zero) _ hr
      | succ r => exact nested r _ ((split _).mp hx r (by omega))
    · intro x hx
      apply (split _).mpr
      intro r hr
      have h := P.scale ((2 : Rat)^r) _ ((split _).mp hx r hr)
      have eq : atom r (sigma x r) = (fun i j => (2 : Rat)^r * atom r (x r) i j) := by
        funext i j
        by_cases ir : i = r <;> simp [ir, atom, sigma, Rat.mul_zero]
      unfold layers
      rw [eq]
      exact h

/-- Inclusion under substitution already gives equality. The inverse
multiplies each layer independently by a nonzero rational. -/
theorem sigmaImage (P : PrefixSpace H S) (stable : ∀ x, S x → S (sigma x)) (x : Series n) :
    S x ↔ ∃ y, S y ∧ sigma y = x := by
  constructor
  · intro hx
    let y : Series n := fun i j => ((2 : Rat)^i)⁻¹ * x i j
    refine ⟨y, (splitLayers P stable y).mpr ?_, ?_⟩
    · intro r hr
      have h := P.scale (((2 : Rat)^r)⁻¹) _ ((splitLayers P stable x).mp hx r hr)
      have eq : atom r (y r) = (fun i j => ((2 : Rat)^r)⁻¹ * atom r (x r) i j) := by
        funext i j
        by_cases ir : i = r <;> simp [ir, atom, y, Rat.mul_zero]
      unfold layers
      rw [eq]
      exact h
    · funext i j
      have pos : 0 < (2 : Rat)^i := Rat.pow_pos (by decide)
      unfold sigma y
      rw [← Rat.mul_assoc, Rat.mul_inv_cancel _ (Rat.ne_of_lt pos).symm, Rat.one_mul]
  · rintro ⟨y, hy, rfl⟩
    exact stable _ hy

#print axioms sigmaImage
#print axioms divisibility
#print axioms fullTail
#print axioms splitLayers
#print axioms recognize

private theorem positivePower {q : Int} (hq : 0 < q) : (2 : Rat)^q ≠ 1 := by
  have lower := powersLt 0 q.toNat (by omega)
  rw [Rat.pow_zero, ← Rat.zpow_natCast, Int.toNat_of_nonneg (by omega)] at lower
  exact (Rat.ne_of_lt lower).symm

/-- On every nonzero integer grade, including negative grades, a fixed
rational coefficient must vanish. Grade zero is unrestricted. -/
theorem fixedGrade (q : Int) (x : Rat) : (2 : Rat)^q * x = x ↔ q = 0 ∨ x = 0 := by
  constructor
  · intro hx
    by_cases zero : x = 0
    · exact .inr zero
    have eq : (2 : Rat)^q = 1 := by
      have h := Rat.mul_div_cancel (a := (2 : Rat)^q) zero
      rw [hx, Rat.div_def, Rat.mul_inv_cancel _ zero] at h
      exact h.symm
    by_cases pos : 0 < q
    · exact False.elim (positivePower pos eq)
    by_cases neg : q < 0
    · have h := Rat.zpow_add (q := (2 : Rat)) (by decide) (-q) q
      rw [eq, Rat.mul_one, show -q+q = 0 by omega, Rat.zpow_zero] at h
      exact False.elim (positivePower (q := -q) (by omega) h.symm)
    exact .inl (by omega)
  · rintro (rfl | rfl)
    · rw [Rat.zpow_zero, Rat.one_mul]
    · rw [Rat.mul_zero]

/-! Each pair (i,j) denotes a simultaneous coordinate with layer entry
i in A and j in B. For r ≥ 0 this coordinate contributes precisely when
B contains it and the shifted A does not. -/
abbrev Grade := Nat × Nat

def layerCount (i j : Nat) (s : Int) : Nat → Int
  | 0 => 0
  | r+1 => layerCount i j s r + if j ≤ r ∧ (r : Int) < s + i then 1 else 0

theorem layerPrefix (i j : Nat) (s : Int) (N : Nat) :
    layerCount i j s N = max 0 (min (N : Int) (s+i) - j) := by
  induction N with
  | zero => unfold layerCount; omega
  | succ N ih =>
    rw [layerCount, ih]
    split <;> omega

def shifted (v : List Grade) (s : Int) (N : Nat) : Int :=
  match v with
  | [] => 0
  | (i,j) :: xs => layerCount i j s N + shifted xs s N

def loss (v : List Grade) (s : Int) : Int :=
  match v with
  | [] => 0
  | (i,j) :: xs => max 0 (s + i - j) + loss xs s

theorem lengthFormula (v : List Grade) (s : Int) (bound : ∀ a ∈ v, a.1 ≤ H) :
    shifted v s (s+H).toNat = loss v s := by
  induction v with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨i,j⟩ := a
    obtain ⟨head, tail⟩ := List.forall_mem_cons.mp bound
    change i ≤ H at head
    rw [shifted, layerPrefix, loss, ih tail]
    omega

/-- The full ambient lattice has B grade 0 on every coordinate. -/
theorem colength (a : List Nat) (bound : ∀ i ∈ a, i ≤ H) :
    shifted (a.map (fun i => (i,0))) 0 H = (a.sum : Int) := by
  induction a with
  | nil => rfl
  | cons i xs ih =>
    obtain ⟨head, tail⟩ := List.forall_mem_cons.mp bound
    rw [List.map_cons, shifted, layerPrefix, ih tail, List.sum_cons]
    omega

def frequency (v : List Grade) (s : Int) : Int :=
  match v with
  | [] => 0
  | (i,j) :: xs => (if (j : Int) - i = s then 1 else 0) + frequency xs s

theorem signedHistogram (v : List Grade) (s : Int) (bound : ∀ a ∈ v, a.1 ≤ H) :
    let h := fun t => shifted v t (t+H).toNat
    h (s+1) - 2*h s + h (s-1) = frequency v s := by
  dsimp
  rw [lengthFormula _ _ bound, lengthFormula _ _ bound, lengthFormula _ _ bound]
  clear bound
  induction v with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨i,j⟩ := a
    simp only [loss, frequency]
    split <;> omega

#print axioms fixedGrade
#print axioms lengthFormula
#print axioms colength
#print axioms signedHistogram
end RE2.FlagBands
