/-
  Beilinson–Soulé research workspace: abstract dévissage skeleton.

  SCOPE (read before citing): this file does NOT formalize motivic cohomology.
  It formalizes the *logical and index bookkeeping* of two arguments
  (Theorem A and Theorem H in ../proofs/) over an abstract `Setting` whose
  fields are *hypotheses* standing for cited theorems (localization,
  homotopy invariance, decomposition of the motive of a curve, Borel, ...).
  Every such input appears as an explicit structure field; nothing is an axiom.
  A kernel check here certifies: "if the cited inputs hold with exactly these
  indices, the conclusion follows".  The bridge from each field to the
  literature is recorded in ../claims.json.

  Convention: `V F q p` means  H^p_M(F, Q(q)) = 0.
-/

namespace BS

/-! ## Theorem H: reduction of rational Beilinson–Soulé (char 0) to h¹ of curves -/

structure CurveSetting where
  Fld      : Type                          -- finitely generated fields of characteristic 0
  δ        : Fld → Nat                     -- Kronecker dimension 1 + trdeg/Q
  V        : Fld → Int → Int → Prop        -- V F q p  :  H^p(F,Q(q)) = 0
  Cur      : Fld → Type                    -- smooth projective geom. connected curves over E
  fnField  : {E : Fld} → Cur E → Fld
  HC       : {E : Fld} → Cur E → Int → Int → Prop   -- H^p(C,Q(q)) = 0
  H1       : {E : Fld} → Cur E → Int → Int → Prop   -- Hom(M₁(C), Q(q)[p]) = 0
  /- Inputs (each a cited theorem, see claims.json) -/
  δ_pos     : ∀ F, 1 ≤ δ F                                       -- char 0
  weight0   : ∀ F p, p ≠ 0 → V F 0 p                              -- Q(0) = Q
  weight1   : ∀ F p, p ≠ 1 → V F 1 p                              -- Q(1) = G_m[-1] ⊗ Q
  base      : ∀ F, δ F ≤ 1 → ∀ q p, 1 ≤ q → p ≤ 0 → V F q p      -- Borel–Beilinson (number fields)
  present   : ∀ F, 2 ≤ δ F → ∃ (E : Fld) (C : Cur E), fnField C = F ∧ δ E + 1 = δ F
  -- M(C) ≅ Q ⊕ M₁(C) ⊕ Q(1)[2] in DM(E,Q), plus cancellation:
  decomp    : ∀ (E : Fld) (C : Cur E) q p, V E q p → H1 C q p → V E (q-1) (p-2) → HC C q p
  -- localization on C (colimit over opens), residue fields finite over E (same δ):
  localize  : ∀ (E : Fld) (C : Cur E) q p,
                HC C q p → (∀ L : Fld, δ L = δ E → V L (q-1) (p-1)) → V (fnField C) q p

/-- Theorem H (⇐ direction): if every h¹ of every curve over every f.g. field
    satisfies the vanishing (q ≥ 2, p ≤ 0), then rational BS holds for all f.g.
    fields of characteristic 0 in every weight q ≥ 1. -/
theorem theoremH (S : CurveSetting)
    (hyp : ∀ (E : S.Fld) (C : S.Cur E) q p, 2 ≤ q → p ≤ 0 → S.H1 C q p) :
    ∀ (n : Nat) (F : S.Fld), S.δ F = n → ∀ q p, 1 ≤ q → p ≤ 0 → S.V F q p := by
  intro n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    intro F hF q p hq hp
    by_cases hsmall : S.δ F ≤ 1
    · exact S.base F hsmall q p hq hp
    · have h2 : 2 ≤ S.δ F := by omega
      obtain ⟨E, C, hC, hE⟩ := S.present F h2
      have hlt : S.δ E < n := by omega
      -- all fields of Kronecker dimension δ E satisfy BS (induction hypothesis)
      have ihE : ∀ L : S.Fld, S.δ L = S.δ E → ∀ q' p', 1 ≤ q' → p' ≤ 0 → S.V L q' p' :=
        fun L hL q' p' hq' hp' => ih (S.δ E) hlt L hL q' p' hq' hp'
      rw [← hC]
      by_cases hq1 : q = 1
      · subst hq1
        rw [hC]; exact S.weight1 F p (by omega)
      · have hq2 : 2 ≤ q := by omega
        -- residue terms: weight q-1 ≥ 1, degree p-1 ≤ -1
        have hres : ∀ L : S.Fld, S.δ L = S.δ E → S.V L (q-1) (p-1) :=
          fun L hL => ihE L hL (q-1) (p-1) (by omega) (by omega)
        -- H^p(C,Q(q)) via the decomposition of M(C)
        have hVE  : S.V E q p := ihE E rfl q p hq hp
        have hVE' : S.V E (q-1) (p-2) := ihE E rfl (q-1) (p-2) (by omega) (by omega)
        have hHC : S.HC C q p := S.decomp E C q p hVE (hyp E C q p hq2 hp) hVE'
        exact S.localize E C q p hHC hres

/-- Weight-by-weight refinement: for weight exactly 2 only the weight-2 h¹ hypothesis
    is needed (weight 1 is known for all fields). -/
theorem theoremH_weight2 (S : CurveSetting)
    (hyp : ∀ (E : S.Fld) (C : S.Cur E) p, p ≤ 0 → S.H1 C 2 p) :
    ∀ (n : Nat) (F : S.Fld), S.δ F = n → ∀ p, p ≤ 0 → S.V F 2 p := by
  intro n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    intro F hF p hp
    by_cases hsmall : S.δ F ≤ 1
    · exact S.base F hsmall 2 p (by omega) hp
    · obtain ⟨E, C, hC, hE⟩ := S.present F (by omega)
      have hlt : S.δ E < n := by omega
      rw [← hC]
      have hres : ∀ L : S.Fld, S.δ L = S.δ E → S.V L (2-1) (p-1) :=
        fun L _ => S.weight1 L (p-1) (by omega)
      have hVE  : S.V E 2 p := ih (S.δ E) hlt E rfl p hp
      have hVE' : S.V E (2-1) (p-2) := S.weight1 E (p-2) (by omega)
      exact S.localize E C 2 p (S.decomp E C 2 p hVE (hyp E C p hp) hVE') hres

/-! ## Theorem A: weight-2 vanishing is stable under adjoining a variable -/

structure LineSetting where
  Fld      : Type
  V        : Fld → Int → Int → Prop
  adjoin   : Fld → Fld                      -- k ↦ k(t)
  weight1  : ∀ F p, p ≠ 1 → V F 1 p
  -- localization on A¹_k + homotopy invariance H^p(A¹_k) = H^p(k);
  -- residue fields κ(x) are finite extensions of k (quantified over all fields):
  line     : ∀ k q p, V k q p → (∀ L, V L (q-1) (p-1)) → V (adjoin k) q p

/-- k(t₁,…,t_m) as the m-fold iterate of `adjoin`. -/
def LineSetting.pt (S : LineSetting) (k : S.Fld) : Nat → S.Fld
  | 0     => k
  | m + 1 => S.adjoin (S.pt k m)

theorem theoremA (S : LineSetting) (k : S.Fld) (hk : ∀ p, p ≤ 0 → S.V k 2 p) :
    ∀ m : Nat, ∀ p, p ≤ 0 → S.V (S.pt k m) 2 p := by
  intro m
  induction m with
  | zero => exact hk
  | succ m ih =>
    intro p hp
    exact S.line _ 2 p (ih p hp) (fun L => S.weight1 L (p-1) (by omega))

/-- Sanity check against an indexing error: the same one-step argument in weight 3
    needs weak BS in weight 2 (degrees ≤ -1) for *all* residue fields; it is not
    discharged by weight-1 knowledge. This lemma states exactly that requirement. -/
theorem weight3_step_requirement (S : LineSetting) (k : S.Fld) (p : Int)
    (hk : S.V k 3 p) (hres : ∀ L, S.V L 2 (p-1)) : S.V (S.adjoin k) 3 p :=
  S.line k 3 p hk hres

end BS

#print axioms BS.theoremH
#print axioms BS.theoremH_weight2
#print axioms BS.theoremA
#print axioms BS.weight3_step_requirement
