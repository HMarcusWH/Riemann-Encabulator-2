# Round 1 — Literature, normalization, positive controls

**Objective.** Fix conventions, reproduce the known cases, and correct the Q(t) error.

**Prerequisites.** Kahn Conj. 5 and Lemma 6; Déglise (1.2.vanish) and §5.2.6; Levine p. 2051.

**Representation.** Bigraded cells (F, q, p) with the reindexing n = 2q − p (see target.md).

**Engine.** E4: `exact_matrix observe` on the Q(t) sequence. Result: forced to 0, with
λ = (1,1,1).

**Lemmas.** L1 (one-variable localization) and P0 (K(t), all weights). C-CORR-1 corrects the first
reply.

**Verification.** The indexing was checked against both sources. The q = 1 boundary is handled by
weight 0.

**Adversarial checks.**
- Is "K algebraic over Q" (not only number fields) safe? Yes, via I-CT.
- Does L1 need left exactness? No; only exactness in the middle is used.

**Remaining obligations.** Exact theorem numbers for I-GY and I-HI.

**Next.** Determine how far L1 iterates (Round 2).
