/-! A bounded page certificate over the checked mixed-rank chart.
The chart is an explicit premise. No arithmetic-program equivalence is assumed. -/
namespace RE2.Integrated

structure Chart where
  dimension : Nat
  gaps : List Nat
  deriving DecidableEq

structure Row where
  page : Nat
  dimension : Nat
  outgoing : Nat
  deriving DecidableEq

def deaths (a : Chart) (p : Nat) := (a.gaps.filter (· < p)).length
def rankAt (a : Chart) (p : Nat) := (a.gaps.filter (· == p)).length
def dimAt (a : Chart) (p : Nat) := a.dimension - 2 * deaths a p
def stop (a : Chart) := a.gaps.foldr (fun r t => max (r+1) t) 0

def rows (a : Chart) := (List.range (stop a + 1)).map fun r =>
  Row.mk r (dimAt a r) (rankAt a r)

def check (a : Chart) (table : List Row) (first survivors : Nat) : Bool :=
  decide (a.dimension ≤ 12 ∧ 2 * a.gaps.length ≤ a.dimension ∧
          first ≤ 33 ∧ stop a = first ∧ rows a = table ∧
          survivors + 2 * a.gaps.length = a.dimension)

theorem stop_iff (a : Chart) (p : Nat) :
    stop a ≤ p ↔ ∀ r ∈ a.gaps, r < p := by
  unfold stop
  induction a.gaps with
  | nil => simp
  | cons r rs ih => simp [Nat.max_le, ih, Nat.succ_le_iff]

theorem deaths_step (a : Chart) (p : Nat) :
    deaths a (p+1) = deaths a p + rankAt a p := by
  unfold deaths rankAt
  induction a.gaps with
  | nil => rfl
  | cons r rs ih =>
    by_cases h : r = p
    · subst r
      simp [ih, Nat.add_assoc]
    · by_cases h' : r < p
      · have lt : r < p+1 := by omega
        simp [h, h', lt, ih]
        omega
      · have ge : ¬r < p+1 := by omega
        simp [h, h', ge, ih]

theorem checker_sound (a : Chart) (table : List Row) (first survivors : Nat)
    (ok : check a table first survivors = true) :
    (∀ p, first ≤ p ↔ ∀ r ∈ a.gaps, r < p) ∧
    (∀ row ∈ table, row.page ≤ first ∧ row.dimension = dimAt a row.page ∧
      row.outgoing = rankAt a row.page) ∧
    (∀ p, dimAt a p = dimAt a (p+1) + 2 * rankAt a p) ∧
    (∀ p, first ≤ p → dimAt a p = survivors ∧ rankAt a p = 0) := by
  unfold check at ok
  obtain ⟨_, cap, _, h, tab, total⟩ := of_decide_eq_true ok
  refine ⟨fun p => h ▸ stop_iff a p, ?_, ?_, ?_⟩
  · intro row mem
    rw [← tab] at mem
    obtain ⟨p, hp, rfl⟩ := List.mem_map.mp mem
    exact ⟨by simpa [List.mem_range, h, Nat.lt_succ_iff] using hp, rfl, rfl⟩
  · intro p
    have le : deaths a (p+1) ≤ a.gaps.length := List.length_filter_le _ _
    have step := deaths_step a p
    unfold dimAt
    omega
  · intro p hp
    have all := (stop_iff a p).mp (by omega)
    have count : deaths a p = a.gaps.length := by
      unfold deaths
      rw [List.filter_eq_self.mpr (by intro x hx; exact decide_eq_true (all x hx))]
    have le : deaths a (p+1) ≤ a.gaps.length := List.length_filter_le _ _
    have step := deaths_step a p
    unfold dimAt
    omega

/-- Adding cancelled equal-level pairs leaves every positive page intact. -/
theorem cancel_zero (a : Chart) (k p : Nat) (positive : 0 < p) :
    let b := Chart.mk (a.dimension+2*k) (List.replicate k 0 ++ a.gaps)
    dimAt b p = dimAt a p ∧ rankAt b p = rankAt a p := by
  dsimp [dimAt, deaths, rankAt]
  have ne : 0 ≠ p := by omega
  simp [List.filter_append, positive, ne]
  omega

/-- The two comparison maps are explicitly inverse, independently of ranks. -/
theorem transport {A B C : Type} (f : A → B) (g : B → A)
    (i : B → C) (j : C → B) (gf : ∀ a, g (f a) = a) (fg : ∀ b, f (g b) = b)
    (ji : ∀ b, j (i b) = b) (ij : ∀ c, i (j c) = c) :
    (∀ a, (g ∘ j) ((i ∘ f) a) = a) ∧ (∀ c, (i ∘ f) ((g ∘ j) c) = c) := by
  simp [gf, fg, ij, ji]

/-- Positive normalization preserves exactly the edges of a support graph. -/
theorem support_scale (x : Int) (s : Nat) (pos : 0 < s) :
    (s : Int) * x ≠ 0 ↔ x ≠ 0 := by
  simp [Int.mul_eq_zero, Nat.ne_of_gt pos]

/-- A signed branch is a local bound, while optimum requires every feasible mask. -/
def winner (cost : Nat → Nat) (feasible : Nat → Bool) (n i : Nat) :=
  decide (i < n) && feasible i &&
    (List.range n).all (fun j => !(feasible j) || decide (cost i ≤ cost j))

theorem minimum_cost (cost : Nat → Nat) (feasible : Nat → Bool) (n i : Nat)
    (ok : winner cost feasible n i = true) :
    i < n ∧ feasible i = true ∧ ∀ j, j < n → feasible j = true → cost i ≤ cost j := by
  simp [winner, List.all_eq_true] at ok
  obtain ⟨⟨hi, fi⟩, h⟩ := ok
  exact ⟨hi, fi, fun j hj fj => by simpa [fj] using h j hj⟩

#print axioms stop_iff
#print axioms deaths_step
#print axioms checker_sound
#print axioms cancel_zero
#print axioms transport
#print axioms support_scale
#print axioms minimum_cost
end RE2.Integrated
