# P1 — Theorem A: weight-2 vanishing is stable under purely transcendental extension

**Status:** PROVED_UNCONDITIONAL, modulo the cited inputs (see P0 for I-W1, I-NF, I-GY, I-HI and I-CT).
The index bookkeeping is FORMALLY_VERIFIED in the abstract skeleton (`lean/BSSkeleton.lean`,
`BS.theoremA`).

**Novelty:** UNVERIFIED. The argument is elementary given the inputs, and experts may know it as
folklore. None of the sources read in this session state it (Kahn, Handbook II.4; Déglise
arXiv:2408.06233; Levine's EMS survey). Levine writes that "even the weak version is only known for
weight n = 1", which refers to arbitrary fields and schemes. Novelty review is required before any
claim of originality.

## Statement

**Theorem A.** Let k be a field of characteristic 0 with H^p(k,Q(2)) = 0 for all p ≤ 0. Let T be a
set of indeterminates of any cardinality. Then H^p(k(T),Q(2)) = 0 for all p ≤ 0.

*Proof.* First let T be finite, and induct on |T|. Write k(t₁,…,t_{m+1}) = k_m(t) with
k_m = k(t₁,…,t_m). Apply Lemma L1 (P0) with q = 2 and N = 0:
- (a) is the induction hypothesis for k_m;
- (b) asks for H^{p}(L,Q(1)) = 0 for p ≤ −1 and every finite L/k_m. This holds by I-W1 for every
  field.

For infinite T, k(T) is the filtered union of the k(T₀) with T₀ ⊂ T finite. Apply I-CT. ∎

The induction never needs the weight-2 hypothesis on residue fields. Those are function fields of
arbitrary varieties, and nothing is known about them in weight 2. The weight drop q ↦ q−1 lands in
weight 1, which is known for all fields. The same step in weight 3 would need weight-2 vanishing for
all residue fields; see `weight3_step_requirement` in the Lean file. This is exactly why the argument
stops at weight 2.

## Corollaries

**A2 (transfer descent).** Let M/F be a finite extension of fields of characteristic 0. Then
H^p(F,Q(q)) → H^p(M,Q(q)) is injective, because cor∘res = [M:F]. *Input I-TR:* transfers on
motivic cohomology of fields and the degree formula. This is standard, but the exact reference is an
UNVERIFIED_DEPENDENCY. So BS(M,q) implies BS(F,q).

**A3.** Let F be a field of characteristic 0 such that some finite extension M ⊃ F is purely
transcendental over a field k that is algebraic over Q. Then BS(F,2) holds. If moreover
trdeg(M/k) ≤ 1, then BS(F,q) holds for every q ≥ 1.

*Proof.* k satisfies BS in all weights (P0, first paragraph). Theorem A gives BS(M,2), and P0 gives
all weights when M = k(t). A2 then descends the result to F. ∎

**A4 (examples).** Let X be a geometrically integral variety over a number field K that is
geometrically unirational. Then BS(K(X),2) holds.

*Proof.* Some finite extension K'/K has a dominant rational map P^N_{K'} ⇢ X_{K'}. Restricting to
a general linear subspace of dimension n = dim X gives a generically finite dominant map. Hence
K'(X) ⊂ K'(t₁,…,t_n) is a finite extension. Also K(X) ⊂ K'(X) is finite, so A3 applies. ∎

This covers, for example, function fields of all geometrically rational varieties over number fields.
These include Severi–Brauer varieties, and conics and quadrics without rational points, which are not
themselves purely transcendental. The genus-0 curve case holds in all weights by the second clause of
A3.

## What Theorem A does *not* give

- Weight 2 for function fields of curves of genus ≥ 1 over number fields. Such a field does not embed
  with finite index into a purely transcendental extension of an algebraic field, because a
  positive-genus curve is not geometrically unirational (Lüroth).
- Weight ≥ 3 for K(t₁,t₂).

The second item would follow from the weak weight-2 h¹ statement for curves over number fields; see
P2 and the engine frontier.
