import Std

/-! The rational coordinate argument, independent of the determinant
    criterion. The premise is a strict negative diagonal of the matrix
    reconstructed by a verifier. No assumption about the rank is needed. -/
namespace Encabulator.GramCoordinate

def unit {n : Nat} (i j : Fin n) : Rat := if j = i then 1 else 0

def quadratic {n : Nat} (A : Fin n → Fin n → Rat) (v : Fin n → Rat) : Rat :=
  ((List.finRange n).map fun i =>
    v i * ((List.finRange n).map fun j => v j * A i j).sum).sum

private theorem select {n : Nat} (k : Fin n) (w : Fin n → Rat)
    (xs : List (Fin n)) (h : xs.Nodup) :
    (xs.map fun i => unit k i * w i).sum = if k ∈ xs then w k else 0 := by
  induction xs with
  | nil => simp
  | cons i xs ih =>
    obtain ⟨hne, hn⟩ := List.nodup_cons.mp h
    rw [List.map_cons, List.sum_cons, ih hn]
    by_cases e : i = k
    · subst i
      simp [unit, hne, Rat.one_mul, Rat.add_zero]
    · simp [unit, e, Ne.symm e, Rat.zero_mul, Rat.zero_add]

theorem unit_value {n : Nat} (A : Fin n → Fin n → Rat) (k : Fin n) :
    quadratic A (unit k) = A k k := by
  unfold quadratic
  simp only [select k _ _ (List.nodup_finRange n), List.mem_finRange, if_true]

theorem not_psd {n : Nat} (A : Fin n → Fin n → Rat) (k : Fin n) (h : A k k < 0) :
    ¬ (∀ v, 0 ≤ quadratic A v) := by
  intro pos
  have contra := pos (unit k)
  rw [unit_value] at contra
  simp only [Rat.le_iff, Rat.lt_iff] at h contra
  omega

#print axioms not_psd
end Encabulator.GramCoordinate
