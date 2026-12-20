/-
  Adversarial models for the CurveSetting skeleton (copied structure, self-contained).
  1. `trivialModel`  : all hypotheses are jointly satisfiable (no vacuous theorem).
  2. `hyp_needed`    : a model satisfying EVERY input field of CurveSetting in which
     the conclusion fails at δ = 2, weight 2, degree 0. Hence the h¹ hypothesis of
     Theorem H cannot be derived from the formal inputs (localization, decomposition,
     weights 0/1, number-field base case) alone: any proof of BS must inject
     information about h¹ of curves beyond these structural facts.
-/
namespace BS

structure CurveSetting where
  Fld      : Type
  δ        : Fld → Nat
  V        : Fld → Int → Int → Prop
  Cur      : Fld → Type
  fnField  : {E : Fld} → Cur E → Fld
  HC       : {E : Fld} → Cur E → Int → Int → Prop
  H1       : {E : Fld} → Cur E → Int → Int → Prop
  δ_pos     : ∀ F, 1 ≤ δ F
  weight0   : ∀ F p, p ≠ 0 → V F 0 p
  weight1   : ∀ F p, p ≠ 1 → V F 1 p
  base      : ∀ F, δ F ≤ 1 → ∀ q p, 1 ≤ q → p ≤ 0 → V F q p
  present   : ∀ F, 2 ≤ δ F → ∃ (E : Fld) (C : Cur E), fnField C = F ∧ δ E + 1 = δ F
  decomp    : ∀ (E : Fld) (C : Cur E) q p, V E q p → H1 C q p → V E (q-1) (p-2) → HC C q p
  localize  : ∀ (E : Fld) (C : Cur E) q p,
                HC C q p → (∀ L : Fld, δ L = δ E → V L (q-1) (p-1)) → V (fnField C) q p

def trivialModel : CurveSetting where
  Fld := Nat
  δ := fun F => F + 1
  V := fun _ _ _ => True
  Cur := fun _ => Unit
  fnField := fun {E} _ => E + 1
  HC := fun _ _ _ => True
  H1 := fun _ _ _ => True
  δ_pos := by intro F; omega
  weight0 := by intros; trivial
  weight1 := by intros; trivial
  base := by intros; trivial
  present := by
    intro F h
    exact ⟨F - 1, (), by show F - 1 + 1 = F; omega, by show F - 1 + 1 + 1 = F + 1; omega⟩
  decomp := by intros; trivial
  localize := by intros; trivial

/-- Countermodel: "fake motivic cohomology" nonzero exactly in the BS range for δ ≥ 2,
    weights ≥ 2, with h¹-groups nonzero and H^p(C) nonzero. -/
def fakeModel : CurveSetting where
  Fld := Nat
  δ := fun F => F + 1
  V := fun F q p => F = 0 ∨ q ≤ 0 ∧ p ≠ 0 ∨ q = 1 ∧ p ≠ 1 ∨ 0 < p ∨ q < 0
  Cur := fun _ => Unit
  fnField := fun {E} _ => E + 1
  HC := fun _ _ _ => False
  H1 := fun _ _ _ => False
  δ_pos := by intro F; omega
  weight0 := by intro F p hp; exact Or.inr (Or.inl ⟨by omega, hp⟩)
  weight1 := by intro F p hp; exact Or.inr (Or.inr (Or.inl ⟨rfl, hp⟩))
  base := by intro F hF q p _ _; exact Or.inl (by omega)
  present := by
    intro F h
    exact ⟨F - 1, (), by show F - 1 + 1 = F; omega, by show F - 1 + 1 + 1 = F + 1; omega⟩
  decomp := by intro _ _ _ _ _ h _; exact h.elim
  localize := by intro _ _ _ _ h _; exact h.elim

/-- In `fakeModel` the conclusion of Theorem H fails: H^0(F,Q(2)) ≠ 0 for δ F = 2. -/
theorem hyp_needed : ¬ fakeModel.V (1 : Nat) 2 0 := by
  intro h
  show False
  rcases h with h | ⟨h, _⟩ | ⟨h, _⟩ | h | h <;> omega

/-- …and the h¹ hypothesis also fails there, consistently. -/
theorem fake_h1_fails : ¬ fakeModel.H1 (E := (0 : Nat)) () 2 0 := id

end BS

#print axioms BS.hyp_needed
#print axioms BS.trivialModel
#print axioms BS.fakeModel
