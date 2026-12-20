# Target and conventions

## The conjecture

**Rational Beilinson–Soulé for fields (primary target).** For every field F, every q > 0 and every
p ≤ 0,

H^p_M(F, Q(q)) = 0.

The same statement can be written in two other ways. The indexing below was checked against Déglise
(intro §1.2) and Kahn (Conj. 5).

| Formulation | Statement | Reindexing |
|---|---|---|
| Motivic | H^p(F,Q(q)) = 0 for p ≤ 0, q > 0 | — |
| Adams | K_n(F)_Q^{(q)} = 0 for n ≥ 2q, q > 0 | n = 2q − p. Déglise writes H_B^{n,i} := Gr^i_γ K_{2i−n} |
| Higher Chow | CH^q(F,n)_Q = 0 for n ≥ 2q, q > 0 | CH^q(F,n) ≅ H^{2q−n}(F,Z(q)) |

**Strong and weak forms.** The strong form includes p = 0; the weak form asks only for p < 0
(Déglise §5.2.7, Levine 1993). This workspace targets the strong form.

**Integral form.** Kahn's Conj. 5 is the integral version: H^i(X,Z(n)) = 0 for i < 0, and also for
i = 0 when n > 0, with X regular.

## Claim registries kept separate (`claims.json`, field `registry`)

| Registry | How it relates to the primary target |
|---|---|
| Rational vanishing (primary) | The target itself |
| Integral vanishing | For fields it is equivalent to the rational form, by X1 (proved here from Beilinson–Lichtenbaum) |
| Finite coefficients | Known: H^p(F,Z/m(q)) = 0 for p < 0. It cannot detect counterexamples (X1) |
| Fields vs regular schemes | Equivalent by Kahn Lemma 6 |
| Restricted classes | Number fields, K(t), and the new weight-2 classes of Theorem A |

## Kronecker dimension

δ(F) = 1 + trdeg(F/Q) in characteristic 0. Known cases: δ ≤ 1, and K(t) with δ(K) ≤ 1.
