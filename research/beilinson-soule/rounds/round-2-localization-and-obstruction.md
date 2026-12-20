# Round 2 — Localization, residues, minimal obstruction

**Objective.** Iterate L1 and find the first genuine obstruction.

**Finding 1 (Theorem A).** In weight 2, the residue terms have weight 1, which is known for every
field. So BS(·,2) propagates through any purely transcendental extension, and descends along finite
extensions by A2. This gives A3 and A4.

**Finding 2 (iteration barrier, OB-3).** In weight 3 over K(t₁), the residue fields are function
fields of arbitrary curves over number fields. The step needs weak weight-2 BS for them.

**Finding 3 (Theorem H).** Combine localization on a curve over a lower-δ base with the decomposition
M(C) = Q ⊕ M₁ ⊕ Q(1)[2]. Every obstruction is pushed into Hom(M₁(C), Q(q)[p]). The argument is an
equivalence, refined both level by level and weight by weight.

**Engine.**
- E1: f − h forced to 0 (λ = (1,−1,1,1)).
- E2: f not forced; the escape direction is the h¹ coordinate.
- Lean: `theoremH`, `theoremH_weight2`, `theoremA` and `weight3_step_requirement` all kernel-check.

**Adversarial checks.**
- `trivialModel`: the hypotheses are consistent.
- `fakeModel`: the h¹ hypothesis cannot be removed (X4).
- Positive-genus curves are not covered by Theorem A, by Lüroth.

**Next.** Can non-localization structure (Adams operations, divisibility, Bass) kill the h¹ atom?
(Round 3.)
