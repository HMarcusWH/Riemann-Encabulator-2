module

public import PortableFilterCheck

/-! Exact lower bounds for circle-positive competitors. A nonnegative linear
combination of rational Chebyshev evaluations certifies the nonflat moments.
No density assertion about rational contacts is needed. -/

@[expose] public section

namespace Encabulator.PortableFilter

variable {m n : ℕ}

abbrev Atoms := List (ℚ × ℚ)

def charge (j : ℕ) : Atoms → ℚ
  | [] => 0
  | (x,t) :: rest => t * (pair x j).1 + charge j rest

def validAtoms (atoms : Atoms) : Bool :=
  atoms.all fun z => decide (-1 ≤ z.1 ∧ z.1 ≤ 1 ∧ 0 < z.2)

def contact (A : Rows m n) (s q price : ℚ) (w : Vec m) (atoms : Atoms) : Bool :=
  validAtoms atoms && decide (q ≤ price ∧ (∀ i, 0 ≤ w i ∧ w i ≤ 1) ∧
    ∀ j, moment A s w j = (if j = 0 then price else 0) + charge j.val atoms)

def dualCheck (A : Rows m n) (signs : List ℚ) (q : ℚ) (box : ℚ → Vec m)
    (price : ℚ → ℚ) (atoms : ℚ → Atoms) : Bool :=
  (signs.any fun t => decide (price t = q)) &&
    signs.all (fun t => decide (t = -1 ∨ t = 1) && contact A t q (price t) (box t) (atoms t))

def checkContacts (A : Rows m n) (signs : List ℚ) (s q : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (price : ℚ → ℚ) (atoms : ℚ → Atoms) (boundary : Option ℕ) : Bool :=
  decide (s ∈ signs ∧ a 0 = 1 ∧ cost A s a = q) &&
    boundaryCheck a boundary && dualCheck A signs q box price atoms

noncomputable section

def feasible (b : Fin (n+1) → ℝ) : Prop :=
  b 0 = 1 ∧ ∀ θ : ℝ, 0 ≤ ∑ j, b j * Real.cos (j.val * θ)

theorem charge_nonneg (atoms : Atoms) (h : validAtoms atoms = true)
    (b : Fin (n+1) → ℝ) (hb : feasible b) :
    0 ≤ ∑ j : Fin (n+1), (charge j.val atoms : ℝ) * b j := by
  induction atoms with
  | nil => simp [charge]
  | cons z rest ih =>
    obtain ⟨x,t⟩ := z
    rw [validAtoms, List.all_cons, Bool.and_eq_true] at h
    obtain ⟨hl,hr,ht⟩ := of_decide_eq_true h.1
    have hc : Real.cos (Real.arccos (x : ℝ)) = x :=
      Real.cos_arccos (by exact_mod_cast hl) (by exact_mod_cast hr)
    simp only [charge, Rat.cast_add, Rat.cast_mul, add_mul, Finset.sum_add_distrib,
      (pair_cos x _ hc _).1]
    refine add_nonneg ?_ (ih h.2)
    simp only [mul_assoc, ← Finset.mul_sum]
    refine mul_nonneg (by exact_mod_cast ht.le) ?_
    simpa only [mul_comm] using hb.2 (Real.arccos (x : ℝ))

theorem contact_sound (A : Rows m n) (s q price : ℚ) (w : Vec m) (atoms : Atoms)
    (h : contact A s q price w atoms = true) (b : Fin (n+1) → ℝ) (hb : feasible b) :
    (q : ℝ) ≤ realCost A s b := by
  obtain ⟨ha,hdata⟩ := Bool.and_eq_true_iff.mp h
  obtain ⟨hle,hw,mom⟩ := of_decide_eq_true hdata
  have pairing : (∑ j, (moment A s w j : ℝ) * b j) =
      ∑ i, (w i : ℝ) * (s * ∑ j, (A i j : ℝ) * b j) := by
    simp only [moment, Rat.cast_sum, Rat.cast_mul, Finset.sum_mul, Finset.mul_sum, mul_assoc]
    exact Finset.sum_comm
  calc
    (q : ℝ) ≤ (price : ℝ) := by exact_mod_cast hle
    _ ≤ price + ∑ j : Fin (n+1), (charge j.val atoms : ℝ) * b j :=
      le_add_of_nonneg_right (charge_nonneg atoms ha b hb)
    _ = ∑ j, (moment A s w j : ℝ) * b j := by
      simp only [mom, Rat.cast_add, add_mul, Finset.sum_add_distrib]
      simp [Fin.sum_univ_succ, hb.1]
    _ ≤ realCost A s b := by
      rw [pairing]
      exact Finset.sum_le_sum fun i _ =>
        hinge _ _ (by exact_mod_cast (hw i).1) (by exact_mod_cast (hw i).2)

theorem dual_sound (A : Rows m n) (signs : List ℚ) (q : ℚ) (box : ℚ → Vec m)
    (price : ℚ → ℚ) (atoms : ℚ → Atoms) (h : dualCheck A signs q box price atoms = true) :
    ∀ t ∈ signs, (t = -1 ∨ t = 1) ∧
      ∀ b : Fin (n+1) → ℝ, feasible b → (q : ℝ) ≤ realCost A t b := by
  intro t ht
  have hall := (Bool.and_eq_true_iff.mp h).2
  obtain ⟨hs,hc⟩ := Bool.and_eq_true_iff.mp (List.all_eq_true.mp hall t ht)
  exact ⟨of_decide_eq_true hs, contact_sound A t q (price t) (box t) (atoms t) hc⟩

/-- An admitted optimum remains valid for normalized real competitors with
nonnegative boundary values on the entire circle. -/
theorem checkContacts_sound (A : Rows m n) (signs : List ℚ) (s q : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (price : ℚ → ℚ) (atoms : ℚ → Atoms) (boundary : Option ℕ)
    (h : checkContacts A signs s q a box price atoms boundary = true) :
    s ∈ signs ∧ feasible (fun j => (a j : ℝ)) ∧
    realCost A s (fun j => (a j : ℝ)) = (q : ℝ) ∧
    ∀ t ∈ signs, (t = -1 ∨ t = 1) ∧
      ∀ b : Fin (n+1) → ℝ, feasible b → (q : ℝ) ≤ realCost A t b := by
  obtain ⟨first, duals⟩ := Bool.and_eq_true_iff.mp h
  obtain ⟨data, pos⟩ := Bool.and_eq_true_iff.mp first
  obtain ⟨hs, h0, hq⟩ := of_decide_eq_true data
  refine ⟨hs, ⟨by simp [h0], boundary_sound a boundary h0 pos⟩, ?_,
    dual_sound A signs q box price atoms duals⟩
  rw [← hq]
  simp [realCost, cost, Rat.cast_sum, Rat.cast_mul, Rat.cast_max]

end
end Encabulator.PortableFilter

#print axioms Encabulator.PortableFilter.contact_sound
#print axioms Encabulator.PortableFilter.checkContacts_sound
