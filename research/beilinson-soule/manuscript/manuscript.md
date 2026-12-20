# Weight two and a curve reduction for the rational Beilinson–Soulé conjecture

*Draft for expert review. The novelty of Theorems 1 and 2 has not been established; both may be known
to specialists. The standard inputs are listed in §1, and the exact references of several of them
have not been checked.*

## Abstract

Let F be a field of characteristic 0. We record two consequences of localization in motivic
cohomology with rational coefficients.

1. If H^p(k,Q(2)) = 0 for all p ≤ 0, then the same holds for every purely transcendental extension
   of k. Consequently the weight-2 rational Beilinson–Soulé conjecture holds for the function field
   of every geometrically unirational variety over a number field.
2. The rational Beilinson–Soulé conjecture for all fields of characteristic 0 is equivalent to the
   vanishing of Hom_{DM(E,Q)}(M₁(C), Q(q)[p]) for q ≥ 2, p ≤ 0, for all smooth projective curves C
   over all finitely generated fields E. There are level-by-level and weight-by-weight refinements.

We also record exclusion principles: finite-coefficient data, the rational λ-structure, and
divisibility weakenings of the Bass conjecture each provably cannot detect a counterexample. A
kernel-checked abstract model shows that the formal inputs of Theorem 2 do not by themselves imply
the conjecture.

## 1. Conventions and inputs

H^p(F,Q(q)) denotes rational motivic cohomology. It equals CH^q(F,2q−p)_Q and K_{2q−p}(F)_Q^{(q)}.
BS(F,q) means H^p(F,Q(q)) = 0 for all p ≤ 0. The inputs are:

- (W) weights 0 and 1 [Kahn, p. 365];
- (NF) number fields [Borel, Beilinson; Déglise (1.2.vanish)];
- (GY) the Gysin sequence;
- (HI) homotopy invariance;
- (CT) continuity under filtered limits [Kahn, p. 364];
- (DEC) M(C) ≅ Q ⊕ M₁(C) ⊕ Q(1)[2] for curves;
- (CAN) cancellation;
- (TR) transfers for finite extensions, with cor∘res = degree;
- (L6) Kahn's Lemma 6.

## 2. One-variable localization

**Lemma 2.1.** Let char k = 0, q ≥ 1 and N ∈ Z. Suppose H^p(k,Q(q)) = 0 for p ≤ N, and
H^{p}(L,Q(q−1)) = 0 for p ≤ N−1 and every finite extension L/k. Then H^p(k(t),Q(q)) = 0 for p ≤ N.

*Proof.* Pass to the colimit, over finite sets S of closed points, of the Gysin sequences

H^p(A¹) → H^p(A¹∖S) → ⊕_{x∈S} H^{p−1}(κ(x),Q(q−1)),

and use (HI) and (CT). ∎

**Corollary 2.2** (known; Déglise §5.2.6). BS(K(t),q) holds for every q ≥ 1 and every K algebraic
over Q.

## 3. Weight two

**Theorem 1.** Let char k = 0 and suppose BS(k,2). Then BS(k(T),2) holds for every set T of
indeterminates. If moreover F ⊂ k(T) with k(T)/F finite, then BS(F,2) holds.

*Proof.* Apply Lemma 2.1 with q = 2 and N = 0. The residue hypothesis concerns weight 1 in degrees
≤ −1 and holds by (W). Induct on |T|, use (CT) for infinite T, and descend by (TR). ∎

**Corollary 3.1.** Let X be geometrically integral and geometrically unirational over a number field
K. Then H^p(K(X),Q(2)) = 0 for all p ≤ 0.

**Remark 3.2.**
- The argument stops at weight 2. In weight 3 the residue hypothesis is weak weight-2 vanishing for
  function fields of arbitrary curves over k(t₁,…,t_{m−1}), and these include curves of positive
  genus.
- Levine's survey states that in general even the weak form is known only in weight 1. Theorem 1
  does not contradict this: it concerns special fields.

## 4. Reduction to h¹ of curves

**Theorem 2.** In characteristic 0, the following are equivalent:

- (i) BS(F,q) for all fields F and all q ≥ 1;
- (ii) Hom_{DM(E,Q)}(M₁(C), Q(q)[p]) = 0 for all finitely generated E/Q, all smooth projective
  geometrically connected curves C/E, all q ≥ 2 and all p ≤ 0.

Moreover:
- (a) For each d ≥ 1, BS for all finitely generated F with δ(F) ≤ d+1 is equivalent to BS for
  δ ≤ d together with (ii) for all E with δ(E) = d.
- (b) For fixed q = 2, (i) and (ii) are equivalent in weight 2.

*Proof.*

(ii) ⇒ (i). By (L6) we may take F finitely generated. Induct on δ(F); the case δ = 1 is (NF), and
q = 1 is (W). For δ(F) = d+1 and q ≥ 2, write F = E(C) with E the algebraic closure in F of
Q(t₁,…,t_{d−1}), so that δ(E) = d. Localization on C gives an exact sequence

H^p(C,Q(q)) → H^p(F,Q(q)) → ⊕_x H^{p−1}(κ(x),Q(q−1)).

The right-hand term vanishes by induction: its weight is ≥ 1, its degree is ≤ −1, and
δ(κ(x)) = d. By (DEC) and (CAN),

H^p(C,Q(q)) = H^p(E,Q(q)) ⊕ Hom(M₁(C),Q(q)[p]) ⊕ H^{p−2}(E,Q(q−1)).

The outer summands vanish by induction, and the middle one by (ii).

(i) ⇒ (ii). (L6) gives H^p(C,Q(q)) = 0, and Hom(M₁(C),Q(q)[p]) is a direct summand of it.

For (a) and (b), restrict the induction to one level, respectively to one weight. In weight 2,
every auxiliary group has weight 1. ∎

**Corollary 4.1** (minimal counterexamples). A counterexample to (i) that is minimal for (δ, q)
arises from a nonzero class in Hom(M₁(C),Q(q)[p]), with C a curve over a finitely generated E for
which BS holds in all fields of Kronecker dimension ≤ δ(E).

**Corollary 4.2** (first open case). BS in weight 2 for the function field of a curve C of genus ≥ 1
over a number field K is equivalent to Hom(M₁(C),Q(2)[p]) = 0 for all p ≤ 0. For an elliptic curve
E/Q and p = 0, this says K_4(E)_Q^{(2)} = 0.

## 5. Exclusion principles

**Proposition 5.1** (Bloch–Kato input). For any field F and q ≥ 1, H^p(F,Z(q)) is torsion-free when
p ≤ 0, and uniquely divisible when p < 0. Hence integral and rational BS for fields are equivalent,
and no invariant with finite coefficients detects a counterexample in negative degree.

**Proposition 5.2.** Let V be a nonzero bigraded Q-vector space in the forbidden region. Then
K_*(F)_Q ⊕ V, as a square-zero extension with ψ^k|_{V^{(n,q)}} = k^q, satisfies every identity of a
rational λ-ring with Adams decomposition.

**Proposition 5.3.** For a field F and i < 0, each of the following properties of H^i(F,Z(n)) is
equivalent to its vanishing: finite generation, finite Z_(ℓ)-rank, ℓ-adic separatedness, absence of
divisible subgroups. Hence the finiteness input consumed by Kahn's proof of "Bass ⇒ BS" is, for
fields, equivalent to BS.

**Proposition 5.4** (kernel-checked, abstract). There is a model satisfying (W), (NF), the
presentation of finitely generated fields, localization and (DEC) as abstract implications, in which
BS fails at δ = 2, q = 2, p = 0. So Theorem 2(ii) is not a consequence of these inputs.

## 6. Reproducibility

`research/beilinson-soule/run_all.sh` regenerates every computational artifact and kernel-checks
the Lean files. The Lean files depend only on the axioms `propext` and `Quot.sound`. The full
transcript of engine calls is in `experiments/engine-calls.json`.

## References (read in this work)

- B. Kahn, *Algebraic K-theory, algebraic cycles and arithmetic geometry*, Handbook of K-Theory,
  Springer 2005, Ch. II.4.
- F. Déglise, *Generic motives and motivic cohomology of fields*, arXiv:2408.06233, v3.
- M. Levine, *Motivic cohomology*, survey chapter, EMS Press.

The other references are cited through these sources; see `literature.md`.
