module

public import PortableBernsteinCheck

@[expose] public section

namespace Encabulator.PortableFilter

variable {m n : ℕ}

/-!
Compose independently reduced groups of original rows. A block records only the
attained cost and one vector of signed moments for each sign. Addition preserves
both facts, so no kernel reduction has to walk all the rows in a large packet.
Signed contact masses and either an absolute-sum bound or a Bernstein cover
prove global optimality at the root.
-/

abbrev Objective (n : ℕ) := ℚ → (Fin (n+1) → ℝ) → ℝ

def BlockFacts (f : Objective n) (signs : List ℚ) (s : ℚ) (a : Vec (n+1))
    (v : ℚ) (ms : ℚ → Vec (n+1)) : Prop :=
  f s (fun j => (a j : ℝ)) = (v : ℝ) ∧
  ∀ t ∈ signs, ∀ b : Fin (n+1) → ℝ, (∑ j, (ms t j : ℝ) * b j) ≤ f t b

def blockOk (A : Rows m n) (signs : List ℚ) (s : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (v : ℚ) (ms : ℚ → Vec (n+1)) : Bool :=
  decide (cost A s a = v) && signs.all (fun t =>
    decide ((∀ i, 0 ≤ box t i ∧ box t i ≤ 1) ∧ ∀ j, moment A t (box t) j = ms t j))

theorem block_sound (A : Rows m n) (signs : List ℚ) (s : ℚ) (a : Vec (n+1))
    (box : ℚ → Vec m) (v : ℚ) (ms : ℚ → Vec (n+1)) (h : blockOk A signs s a box v ms = true) :
    BlockFacts (realCost A) signs s a v ms := by
  rw [blockOk, Bool.and_eq_true, decide_eq_true_eq] at h
  constructor
  · rw [← h.1]
    simp [realCost, cost, Rat.cast_sum, Rat.cast_mul, Rat.cast_max]
  · intro t ht b
    obtain ⟨hb,hm⟩ := of_decide_eq_true (List.all_eq_true.mp h.2 t ht)
    have pairing : (∑ j, (ms t j : ℝ) * b j) =
        ∑ i, (box t i : ℝ) * (t * ∑ j, (A i j : ℝ) * b j) := by
      simp only [← hm, moment, Rat.cast_sum, Rat.cast_mul, Finset.sum_mul, Finset.mul_sum, mul_assoc]
      exact Finset.sum_comm
    rw [pairing]
    exact Finset.sum_le_sum fun i _ =>
      hinge _ _ (by exact_mod_cast (hb i).1) (by exact_mod_cast (hb i).2)

def joinBlocksOk (signs : List ℚ) (v₁ v₂ v : ℚ) (p q ms : ℚ → Vec (n+1)) : Bool :=
  decide (v₁ + v₂ = v) && signs.all (fun t => decide (∀ j, p t j + q t j = ms t j))

theorem joinBlocks_sound {f g : Objective n} {signs : List ℚ} {s : ℚ} {a : Vec (n+1)}
    {v₁ v₂ : ℚ} {p q : ℚ → Vec (n+1)}
    (hf : BlockFacts f signs s a v₁ p) (hg : BlockFacts g signs s a v₂ q)
    (v : ℚ) (ms : ℚ → Vec (n+1)) (h : joinBlocksOk signs v₁ v₂ v p q ms = true) :
    BlockFacts (fun t b => f t b + g t b) signs s a v ms := by
  rw [joinBlocksOk, Bool.and_eq_true, decide_eq_true_eq] at h
  constructor
  · simp only [← h.1, Rat.cast_add, hf.1, hg.1]
  · intro t ht b
    have hm := of_decide_eq_true (List.all_eq_true.mp h.2 t ht)
    simp only [← hm, Rat.cast_add, add_mul, Finset.sum_add_distrib]
    exact add_le_add (hf.2 t ht b) (hg.2 t ht b)

/-- Use the absolute-sum certificate directly when no Bernstein cover is supplied. -/
def chunkBoundary (a : Vec (n+1)) : Option Bernstein.Certificate → Bool
  | none => boundaryCheck a none
  | some c => Bernstein.check a c

def closeContactsOk (signs : List ℚ) (s : ℚ) (a : Vec (n+1)) (v : ℚ) (ms : ℚ → Vec (n+1))
    (price : ℚ → ℚ) (atoms : ℚ → Atoms) (boundary : Option Bernstein.Certificate) : Bool :=
  decide (s ∈ signs ∧ a 0 = 1) && chunkBoundary a boundary &&
    signs.all (fun t => validAtoms (atoms t) && decide ((t = -1 ∨ t = 1) ∧ v ≤ price t ∧
      ∀ j, ms t j = (if j = 0 then price t else 0) + charge j.val (atoms t)))

theorem closeContacts_sound {f : Objective n} {signs : List ℚ} {s : ℚ} {a : Vec (n+1)}
    {v : ℚ} {ms : ℚ → Vec (n+1)} (hf : BlockFacts f signs s a v ms)
    (price : ℚ → ℚ) (atoms : ℚ → Atoms) (boundary : Option Bernstein.Certificate)
    (h : closeContactsOk signs s a v ms price atoms boundary = true) :
    s ∈ signs ∧ feasible (fun j => (a j : ℝ)) ∧
    f s (fun j => (a j : ℝ)) = (v : ℝ) ∧
    ∀ t ∈ signs, (t = -1 ∨ t = 1) ∧
      ∀ b : Fin (n+1) → ℝ, feasible b → (v : ℝ) ≤ f t b := by
  rw [closeContactsOk, Bool.and_eq_true, Bool.and_eq_true, decide_eq_true_eq] at h
  obtain ⟨⟨⟨hs,h0⟩,pos⟩,duals⟩ := h
  have positive : ∀ θ : ℝ, 0 ≤ circle a θ := by
    cases boundary with
    | none => exact boundary_sound a none h0 pos
    | some c => exact Bernstein.check_sound a c pos
  refine ⟨hs, ⟨by simp [h0], positive⟩, hf.1, ?_⟩
  intro t ht
  obtain ⟨ha,hdata⟩ := Bool.and_eq_true_iff.mp (List.all_eq_true.mp duals t ht)
  obtain ⟨admissible,hle,mom⟩ := of_decide_eq_true hdata
  refine ⟨admissible, ?_⟩
  intro b hb
  calc
    (v : ℝ) ≤ (price t : ℝ) := by exact_mod_cast hle
    _ ≤ price t + ∑ j : Fin (n+1), (charge j.val (atoms t) : ℝ) * b j :=
      le_add_of_nonneg_right (charge_nonneg (atoms t) ha b hb)
    _ = ∑ j, (ms t j : ℝ) * b j := by
      simp only [mom, Rat.cast_add, add_mul, Finset.sum_add_distrib]
      simp [Fin.sum_univ_succ, hb.1]
    _ ≤ f t b := hf.2 t ht b

end Encabulator.PortableFilter

#print axioms Encabulator.PortableFilter.block_sound
#print axioms Encabulator.PortableFilter.joinBlocks_sound
#print axioms Encabulator.PortableFilter.closeContacts_sound
