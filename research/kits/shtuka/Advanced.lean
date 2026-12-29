/-!
Elementary transfer lemmas for filtered interval blocks. These lemmas use
ordered rational coordinates. They make no assertion about parsing a
certificate or choosing an interval basis.
-/
namespace RE2.Advanced
set_option warningAsError true

/-- Two-term arrow x ↦ y and a permanent z in the target degree. -/
structure Block where
  x : Rat
  y : Rat
  z : Rat

def d (v : Block) : Block := ⟨0,v.x,0⟩
def filtered (p q u s : Int) (v : Block) : Prop :=
  (s ≤ p ∨ v.x = 0) ∧ (s ≤ q ∨ v.y = 0) ∧ (s ≤ u ∨ v.z = 0)
def cycle (p q u s : Int) (v : Block) : Prop := filtered p q u s v ∧ v.x = 0

def representative (p s : Int) (v : Block) : Rat × Rat :=
  (if p < s then v.y else 0, v.z)

def supported (p q u s : Int) (w : Rat × Rat) : Prop :=
  (p + 1 ≤ s ∧ s ≤ q ∨ w.1 = 0) ∧ (s ≤ u ∨ w.2 = 0)

variable {p q u s t : Int}

theorem filteredDifferential (h : p ≤ q) {v : Block} (hv : filtered p q u s v) :
    cycle p q u s (d v) := by
  simp [cycle, filtered, d]
  exact hv.1.imp_left (fun g => Int.le_trans g h)

theorem support {v : Block} (hv : cycle p q u s v) :
    supported p q u s (representative p s v) := by
  unfold supported representative
  simp only
  constructor
  · split
    · exact hv.1.2.1.imp_left (fun g => ⟨by omega,g⟩)
    · exact Or.inr rfl
  · exact hv.1.2.2

theorem onto {w : Rat × Rat} (hw : supported p q u s w) :
    ∃ v, cycle p q u s v ∧ representative p s v = w := by
  refine ⟨⟨0,w.1,w.2⟩,⟨⟨Or.inr rfl,hw.1.imp_left And.right,hw.2⟩,rfl⟩,?_⟩
  apply Prod.ext
  · change (if p < s then w.1 else 0) = w.1
    split
    · rfl
    · exact (hw.1.resolve_left (by omega)).symm
  · rfl

/-- Equality in the two displayed coordinates is exactly equality
modulo the image of the differential on the same filtration level. -/
theorem quotient {v w : Block} (hv : cycle p q u s v) (hw : cycle p q u s w) :
    representative p s v = representative p s w ↔
    ∃ a, filtered p q u s a ∧ d a = ⟨v.x-w.x,v.y-w.y,v.z-w.z⟩ := by
  constructor
  · intro h
    have hz : v.z = w.z := congrArg Prod.snd h
    refine ⟨⟨v.y-w.y,0,0⟩,⟨?_,Or.inr rfl,Or.inr rfl⟩,?_⟩
    · by_cases hp : p < s
      · have hy : v.y = w.y := by simpa [representative,hp] using congrArg Prod.fst h
        right
        simp [hy, Rat.sub_self]
      · left; omega
    · simp [d, hv.2, hw.2, hz, Rat.sub_self]
  · rintro ⟨a,ha,e⟩
    have hz : 0 = v.z - w.z := congrArg Block.z e
    have hy : a.x = v.y - w.y := congrArg Block.y e
    unfold representative
    apply Prod.ext
    · simp only
      split
      · have ax : a.x = 0 := ha.1.resolve_left (by omega)
        grind
      · rfl
    · change v.z = w.z
      grind

/-- Inclusion of filtered cycles is restriction to surviving coordinates. -/
theorem inclusion (h : s ≤ t) (v : Block) :
    representative p s v =
      (if p < s then (representative p t v).1 else 0, (representative p t v).2) := by
  by_cases hp : p < s
  · simp [representative, hp, show p < t by omega]
  · simp [representative, hp]

theorem equalWeight (v : Block) (hv : cycle p p u s v) :
    (representative p s v).1 = 0 := by
  exact (support hv).1.resolve_left (by omega)

theorem translated (p q u s k : Int) (w : Rat × Rat) :
    supported (p+k) (q+k) (u+k) (s+k) w ↔ supported p q u s w := by
  have a : p+k+1 ≤ s+k ↔ p+1 ≤ s := by omega
  have b : s+k ≤ q+k ↔ s ≤ q := by omega
  have c : s+k ≤ u+k ↔ s ≤ u := by omega
  simp only [supported, a, b, c]

/-- A fixed total degree meets at most one block on each nonconstant
affine degree ray for each of the two cochain positions. -/
theorem injectiveDegree (a b k l : Int) (hb : b ≠ 0)
    (e : a + b*k = a + b*l) : k = l := by
  exact Int.eq_of_mul_eq_mul_left hb (Int.add_left_cancel e)

theorem tailBound (x y b c : Int) (h : x < y) (m : b ≤ c) (k : Nat) :
    x + b*k < y + c*k := by
  have := Int.mul_le_mul_of_nonneg_right m (Int.natCast_nonneg k)
  omega

/-- The arrow survives until the first level whose next cutoff misses y.
This computes its page in the paired basis, including page zero. -/
def active (p q : Int) (r : Nat) : Prop :=
  filtered p q 0 (p+r) (d ⟨1,0,0⟩) ∧ ¬filtered p q 0 (p+r+1) (d ⟨1,0,0⟩)

theorem active_iff (r : Nat) : active p q r ↔ p + r = q := by
  simp [active, filtered, d]
  omega

def top (n : Int) := n + (n.natAbs : Int) + 1

theorem sparse_translation (n : Int) (r : Nat) :
    active n (top n) r ↔ r = n.natAbs + 1 := by
  rw [active_iff]
  unfold top
  omega

theorem positiveRay (k : Nat) : top k = 1 + 2 * (k : Int) := by
  simp [top]
  omega

theorem negativeRay (k : Nat) : top (-(k : Int)-1) = 1 := by
  unfold top
  omega

def stable (n : Int) (r : Nat) := ∀ j, r ≤ j → ¬active n (top n) j

theorem firstStable (n : Int) (r : Nat) : stable n r ↔ n.natAbs + 2 ≤ r := by
  unfold stable
  simp only [sparse_translation]
  constructor
  · intro h
    have := h (n.natAbs+1)
    omega
  · intros; omega

theorem noUniformPage : ¬∃ r, ∀ n : Int, stable n r := by
  rintro ⟨r,h⟩
  have := (firstStable r r).mp (h r)
  omega

/-- A section of reduction mod m must lift the class of 1 to an
m-torsion element. These controls distinguish the two residuals. -/
def generatorLift (m : Int) := ∃ x t : Int, m*x = 0 ∧ x + m*t = 1

theorem nonsplitTwo : ¬generatorLift 2 := by
  unfold generatorLift
  omega

theorem nonsplitThree : ¬generatorLift 3 := by
  unfold generatorLift
  omega

theorem twoCycle (a b : Int) : a*b = 0 ↔ a = 0 ∨ b = 0 := by
  exact Int.mul_eq_zero

/-- The filtered inverse of 1-z on products uses only the input prefix. -/
def prefixSum (y : Nat → Int) : Nat → Int
  | 0 => y 0
  | n+1 => prefixSum y n + y (n+1)

def difference (x : Nat → Int) : Nat → Int
  | 0 => x 0
  | n+1 => x (n+1) - x n

theorem productInverse (y : Nat → Int) : difference (prefixSum y) = y := by
  funext n
  cases n with
  | zero => rfl
  | succ n => rw [difference,prefixSum]; omega

theorem leftInverse (x : Nat → Int) : prefixSum (difference x) = x := by
  funext n
  induction n with
  | zero => rfl
  | succ n ih => rw [prefixSum,difference,ih]; omega

def impulse (n : Nat) : Int := if n = 0 then 1 else 0

theorem infiniteInverse : ¬∃ x : Nat → Int,
    difference x = impulse ∧ ∃ N, ∀ n, N ≤ n → x n = 0 := by
  rintro ⟨x,h,N,e⟩
  have hx : ∀ n, x n = 1 := by
    intro n
    induction n with
    | zero => exact congrFun h 0
    | succ n ih =>
      have step := congrFun h (n+1)
      simp [difference,impulse] at step
      omega
  have := hx N
  have := e N (Nat.le_refl N)
  omega

theorem million :
    active 1000000 (top 1000000) 1000001 ∧
    active (-1000000) (top (-1000000)) 1000001 ∧
    stable 1000000 1000002 ∧ stable (-1000000) 1000002 := by
  simp only [sparse_translation,firstStable]
  decide

/-- Delay and degree transfer under the same translation. -/
theorem shiftedEvent (a : Int) (r : Nat) :
    active (p+a) (q+a) r ↔ active p q r := by
  simp only [active_iff]
  omega

theorem degreeShift (k p q t : Int) :
    (k+t+1)-(q+t) = k-p+1-(q-p) := by omega

#print axioms filteredDifferential
#print axioms support
#print axioms onto
#print axioms quotient
#print axioms inclusion
#print axioms equalWeight
#print axioms translated
#print axioms injectiveDegree
#print axioms tailBound
#print axioms active_iff
#print axioms sparse_translation
#print axioms positiveRay
#print axioms negativeRay
#print axioms firstStable
#print axioms noUniformPage
#print axioms nonsplitTwo
#print axioms nonsplitThree
#print axioms twoCycle
#print axioms productInverse
#print axioms leftInverse
#print axioms infiniteInverse
#print axioms million
#print axioms shiftedEvent
#print axioms degreeShift

end RE2.Advanced
