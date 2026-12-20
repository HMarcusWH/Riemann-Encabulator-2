# P0 — Positive control: rational Beilinson–Soulé for Q(t), and for K(t) with K a number field

**Status:** PROVED_UNCONDITIONAL (reconstruction of a known result; Déglise §5.2.6 states that the
vanishing "holds for fields K and K(t) such that δ(K) ≤ 1").

**Correction of the earlier assessment.** In the first reply of this session I wrote that function
fields over Q "such as Q(t)" remain unproven. That was wrong. The argument below proves rational
Beilinson–Soulé for Q(t) from published inputs. The correction is recorded as claim `C-CORR-1`.

## Conventions

All motivic cohomology is Voevodsky motivic cohomology with Q coefficients of smooth schemes over a
field of characteristic 0. For a field F we write H^p(F,Q(q)), and use the comparisons

- H^p(F,Q(q)) ≅ CH^q(F, 2q−p)_Q (Bloch's higher Chow groups),
- H^p(F,Q(q)) ≅ K_{2q−p}(F)_Q^{(q)} (the Adams eigenspace, Gr^q_γ). Déglise intro §1.2 writes
  H_B^{n,i}(X) := Gr^i_γ K_{2i−n}(X)_Q.

With n = 2q − p, the condition "p ≤ 0, q > 0" is the same as "n ≥ 2q, q > 0". The three formulations
in `target.md` index the same groups.

**BS(F,q)** means: H^p(F,Q(q)) = 0 for every p ≤ 0. This is the strong form. The weak form asks
only for p < 0.

## Inputs

| Id | Statement | Source |
|---|---|---|
| I-W0 | H^p(F,Q(0)) = 0 for p ≠ 0 (Q(0) = Q) | Kahn, Handbook II.4, p. 365 |
| I-W1 | H^p(F,Q(1)) = 0 for p ≠ 1 (Q(1) ≅ G_m[−1]) | Kahn p. 365 |
| I-NF | K a number field: H^p(K,Q(q)) = 0 unless (p,q) = (0,0) or p = 1 | Borel, with weights by Beilinson. See Déglise (1.2.vanish) and Thm 5.1.1, and Burgos [BG02] |
| I-GY | Gysin triangle for a smooth closed Z ⊂ X of pure codimension c, and the long exact sequence ⋯ → H^{p−2c}(Z,Q(q−c)) → H^p(X,Q(q)) → H^p(U,Q(q)) → H^{p−2c+1}(Z,Q(q−c)) → ⋯ | Kahn (4.14) and Voevodsky. Exact theorem numbers are an UNVERIFIED_DEPENDENCY |
| I-HI | Homotopy invariance: H^p(A¹_k,Q(q)) ≅ H^p(k,Q(q)) | Voevodsky (standard) |
| I-CT | Continuity: for filtered inverse limits of smooth schemes with affine transition maps, motivic cohomology turns the limit into a direct limit. In particular H^p(k(X),Q(q)) = colim_U H^p(U,Q(q)) | Kahn p. 364 |

## Lemma L1 (one-variable localization)

Let k be a field of characteristic 0, q ≥ 1 and N ∈ Z. Suppose:

- (a) H^p(k,Q(q)) = 0 for all p ≤ N;
- (b) H^{p}(L,Q(q−1)) = 0 for all p ≤ N−1 and every finite extension L/k.

Then H^p(k(t),Q(q)) = 0 for all p ≤ N.

*Proof.* Let S be a finite set of closed points of A¹_k and U = A¹_k ∖ S. Each x ∈ S is a smooth
closed point of codimension c = 1, since k is perfect. Its residue field κ(x) is a finite extension
of k. I-GY gives the exact sequence

H^p(A¹_k,Q(q)) → H^p(U,Q(q)) → ⊕_{x∈S} H^{p−1}(κ(x),Q(q−1)).

Filtered colimits of exact sequences of Q-vector spaces are exact. Pass to the colimit over S, using
I-CT for the middle term and I-HI for the left term:

H^p(k,Q(q)) → H^p(k(t),Q(q)) → ⊕_{x∈A¹_k closed} H^{p−1}(κ(x),Q(q−1))   (exact in the middle).

For p ≤ N the left group is 0 by (a). The right group is 0 by (b), since p−1 ≤ N−1. So the middle
group is 0. ∎

*Remark.* Only exactness in the middle is used, so nothing is needed about the left-hand Gysin term
H^{p−2}(κ(x),Q(q−1)).

## Theorem P0

For every field K algebraic over Q (in particular K = Q or a number field) and every q ≥ 1, BS(K(t),q)
holds.

*Proof.* First, K satisfies BS(K,q) for all q ≥ 1. A number field does by I-NF. A general K is the
filtered union of its number subfields, so this follows by I-CT applied to Spec K = lim Spec K_i.
Every finite extension L/K is again algebraic over Q, so BS(L,q) holds for all q ≥ 1.

Apply L1 with N = 0.
- **q ≥ 2:** (a) is BS(K,q). (b) asks for H^{p}(L,Q(q−1)) = 0 for p ≤ −1. This holds by BS(L,q−1)
  because q−1 ≥ 1.
- **q = 1 (the boundary case):** (b) asks for H^{p}(L,Q(0)) = 0 for p ≤ −1. This holds by I-W0,
  since p ≠ 0. Alternatively, I-W1 applied to K(t) directly gives the same conclusion. ∎

## Engine cross-check

The dimension model of the sequence 0 = H^p(Q) → H^p(Q(t)) → ⊕H^{p−1} = 0 was checked with
`exact_matrix` (`observe`). The target dim H^p(Q(t)) is **forced** to 0, with certificate
λ = (1,1,1). See `experiments/engine-calls.json`, call E4. This checks bookkeeping only: the bridge
from the model to the real groups is Lemma L1.

## How far the argument generalizes

The table lists each extension and where its proof stands.

| Extension | Status | Why |
|---|---|---|
| K(t), K a number field | proved for all weights (P0) | Residue fields are number fields |
| K(t₁,t₂) | **weight ≤ 2 only** (Theorem A) | Residue fields of A¹ over K(t₁) are function fields of *arbitrary* curves over number fields. Weight 3 needs weak BS in weight 2 for those fields |
| K(t₁,…,t_m) | weight ≤ 2 (Theorem A) | Same reason |
| Finite subfields F ⊂ K(t), e.g. function fields of conics | all weights (Corollary A3) | Transfer injectivity |
| Function fields of positive-genus curves over number fields | **open from weight 2** | The h¹ obstruction of Theorem H |
| Finitely generated fields with δ ≥ 2 | open from weight 2 | Reduce to the previous row by Theorem H |

**The first genuine obstruction** is weight q = 2 for function fields K(C) of curves of genus ≥ 1
over number fields K. By Theorem H, the conjecture holds for K(C) in weight 2 if and only if
Hom_{DM(K,Q)}(M₁(C), Q(2)[p]) = 0 for every p ≤ 0. For an elliptic curve E/Q and p = 0, this is the
question whether H^0(E,Q(2)) ≅ K_4(E)_Q^{(2)} vanishes. In weight 3, the iteration argument for
K(t₁,t₂) only needs the weak version, p ≤ −1. The engine run `devissage-unconditional.json` reports
the same frontier.
