# P2 — Theorem H: rational Beilinson–Soulé reduces to h¹ of curves over finitely generated fields

**Status:** PROVED_UNCONDITIONAL as an *equivalence*, modulo the cited inputs. The induction and
index bookkeeping are FORMALLY_VERIFIED over an abstract setting (`lean/BSSkeleton.lean`, theorems
`BS.theoremH` and `BS.theoremH_weight2`). `lean/BSCountermodel.lean` proves that the h¹ hypothesis
is *not* derivable from the structural inputs alone (`BS.hyp_needed`).

**Novelty:** UNVERIFIED. It is a dévissage in the spirit of Kahn's Lemmas 6 and 7 (Handbook II.4,
pp. 364–365). Those lemmas reduce to *all* smooth projective varieties over Q. Theorem H trades the
complexity of the variety for complexity of the base field: only curves are needed, over
finitely generated bases. I have not found this exact form in the sources read. Treat it as a
candidate structural result (level S3) pending expert novelty review.

## Setting and notation

All fields have characteristic 0. For a finitely generated field F/Q, its Kronecker dimension is
δ(F) = 1 + trdeg(F/Q). A *curve over E* means a smooth projective geometrically connected curve.
For such a curve C, a degree-1 zero-cycle with Q coefficients exists: take (1/deg D)·D for any
effective divisor D. So the Chow motive with Q coefficients decomposes as
h(C) = 1 ⊕ h¹(C) ⊕ L. Its image in DM(E,Q) gives

M(C) ≅ Q ⊕ M₁(C) ⊕ Q(1)[2].   (I-DEC; Murre/Manin for curves, and Voevodsky's embedding of Chow
motives. Exact references are an UNVERIFIED_DEPENDENCY.)

Define the **h¹ atom**: ★(C,q,p) means Hom_{DM(E,Q)}(M₁(C), Q(q)[p]) = 0.

Cancellation (I-CAN, Voevodsky) gives Hom(Q(1)[2], Q(q)[p]) = H^{p−2}(E,Q(q−1)).

## Theorem H

The following are equivalent:

1. **(BS)** For every field F of characteristic 0 and all q ≥ 1, p ≤ 0: H^p(F,Q(q)) = 0.
2. **(★)** For every finitely generated field E/Q, every curve C over E, every q ≥ 2 and every p ≤ 0:
   Hom(M₁(C), Q(q)[p]) = 0.

**Refinements.**

- **(H-d), level by level.** For each d ≥ 1: BS for all finitely generated F with δ(F) ≤ d+1 holds
  if and only if BS holds for δ ≤ d and ★ holds for all curves over all E with δ(E) = d.
- **(H-2), weight by weight.** BS in weight 2 for all fields holds if and only if ★(C,2,p) holds
  for all p ≤ 0 and all curves C over all finitely generated E.

### Proof of (2) ⇒ (1)

By Kahn Lemma 6 [(ii) ⇔ (iii)], it suffices to treat finitely generated F. We use strong induction
on δ(F), with the statement "BS(F,q) for all q ≥ 1".

- **δ(F) = 1:** F is a number field, so I-NF applies.
- **Weight q = 1:** I-W1 applies.
- **Inductive step, δ(F) = d+1 ≥ 2 and q ≥ 2:**
  1. *Presentation.* Choose a transcendence basis t₁,…,t_d of F/Q. Let E be the algebraic closure
     of Q(t₁,…,t_{d−1}) in F. E is finitely generated, since subfields of finitely generated fields
     are, and δ(E) = d. F/E is a regular extension of transcendence degree 1, so F = E(C) for a
     unique curve C over E: the regular projective model, smooth because E is perfect, and
     geometrically connected because E is algebraically closed in F.
  2. *Localization on C (I-GY, I-CT).* Closed points x ∈ C are smooth of codimension 1, with κ(x)
     finite over E, so δ(κ(x)) = d. Passing to the colimit over opens gives the exact sequence
     H^p(C,Q(q)) → H^p(F,Q(q)) → ⊕_x H^{p−1}(κ(x),Q(q−1)).
     For p ≤ 0, the right-hand group has weight q−1 ≥ 1 and degree ≤ −1. It vanishes by the
     induction hypothesis at δ = d.
  3. *Decomposition (I-DEC, I-CAN).* H^p(C,Q(q)) = H^p(E,Q(q)) ⊕ Hom(M₁(C),Q(q)[p]) ⊕
     H^{p−2}(E,Q(q−1)). The first summand vanishes by the induction hypothesis, since δ(E) = d. So
     does the third: its weight q−1 ≥ 1 and its degree is ≤ −2. The middle summand vanishes by ★.
  4. So H^p(C,Q(q)) = 0. By step 2, H^p(F,Q(q)) = 0. ∎

For general (not finitely generated) fields, apply Kahn Lemma 6, or equivalently I-CT.

### Proof of (1) ⇒ (2)

Kahn Lemma 6 [(ii) ⇒ (i)] says BS for fields implies BS for regular schemes. In particular it holds
for C, so H^p(C,Q(q)) = 0 for p ≤ 0. By I-DEC, Hom(M₁(C),Q(q)[p]) is a direct summand of it. ∎

### Proof of (H-d) and (H-2)

**(H-d) ⇐:** this is the inductive step above at a single level.

**(H-d) ⇒:** let C be a curve over E with δ(E) = d. Localization gives the exact sequence
⊕_x H^{p−2}(κ(x),Q(q−1)) → H^p(C) → H^p(E(C)).
The left group vanishes by BS at δ = d. The right group vanishes by BS at δ = d+1. So H^p(C) = 0,
and therefore so is its summand.

**(H-2):** in the inductive step with q = 2, every auxiliary group has weight 1 except H^p(E,Q(2)).
Those weight-1 groups are H^{p−1}(κ,Q(1)) and H^{p−2}(E,Q(1)), and they vanish by I-W1. The group
H^p(E,Q(2)) is handled by induction within weight 2. This is the Lean theorem
`BS.theoremH_weight2`. ∎

## Consequences

- **H3 (conditional on curves over number fields).** Suppose ★(C,q,p) holds for every curve C over
  every number field and all q ≥ 2, p ≤ 0. Then BS holds in all weights for every finitely
  generated field with δ ≤ 2. This includes every function field of a curve over a number field and
  every K(t₁,t₂). The engine confirms it (`devissage-assume-h1-delta1.json`). This is PROVED_CONDITIONAL.
- **H4 (weight 3 needs only weak h¹).** The iteration argument gives BS(K(t₁,t₂),3) from
  ★(C,2,p) for p ≤ −1 alone, over number fields. This is PROVED_CONDITIONAL; the engine's
  `first_open` entry for `PT2,q=3` lists exactly those atoms.
- **H5 (minimal counterexample classification).** Suppose BS fails for some field of characteristic
  0. Among all counterexamples, choose one with δ minimal, then with weight q minimal. Then there
  is a finitely generated E such that:
  - BS holds for every field with δ ≤ δ(E);
  - BS holds in weights < q for every field with δ ≤ δ(E)+1.

  There is also a curve C over E with Hom(M₁(C),Q(q)[p]) ≠ 0 for some p ≤ 0. Moreover:
  - C can be replaced by C_{E'} for any finite E'/E, since restriction is injective (A2);
  - M₁(C) can be replaced by any motive containing it as a direct summand, such as M₁ of a curve
    covering C.

  This is the well-founded ordering requested by Route H. δ is a natural number, and each step of
  the proof strictly decreases it.

## Adversarial checks performed

| Check | Result |
|---|---|
| Index errors | The degrees and weights at each step were rechecked by the Lean kernel; `omega` closes each side condition. The third summand is H^{p−2}(E,Q(q−1)), by cancellation. The engine model had a separate bookkeeping error: its first run truncated the degree window too early, because each CURVE step reaches degree p−2 one level down. That run falsely left FG3 open under full assumptions; it was fixed and recorded in the research log |
| Weight-0 boundary | q = 1 is handled by I-W1 before the inductive step, so weight 0 never appears as a hypothesis |
| Vacuity | `BS.trivialModel` satisfies every hypothesis at once |
| Can the h¹ hypothesis be removed? | No. `BS.fakeModel` satisfies every structural input, yet H^0(F,Q(2)) ≠ 0 for δ(F) = 2 there. Any proof of BS must supply genuinely new information about h¹ of curves |
| Finite vs infinite | Exactness of filtered colimits is used only for Q-vector spaces. Infinite direct sums of residues are harmless because each summand vanishes |
| Characteristic p | Not claimed. Imperfect bases E would need the regular model to be smooth, which may fail; passing to the perfection should fix this rationally, but that is not checked here |
