# P3 — Exclusion principles: what cannot prove Beilinson–Soulé

These are negative results. Each says that a class of arguments is *blind* to a hypothetical
counterexample, so any proof must use information from outside that class. Each one comes with a
countermodel.

## X1. Finite coefficients are blind in negative degrees (Route E)

**Proposition X1.** Let F be a field, q ≥ 1 and p ≤ 0. Then:
- H^p(F,Z(q)) is torsion-free;
- if p < 0, it is uniquely divisible, so H^p(F,Z(q)) ≅ H^p(F,Q(q)).

Consequently, integral and rational Beilinson–Soulé for fields are equivalent.

*Proof.* The Bockstein sequence for 0 → Z(q) → Z(q) → Z/m(q) → 0 gives

H^{p−1}(F,Z/m(q)) → H^p(F,Z(q)) →(×m) H^p(F,Z(q)) → H^p(F,Z/m(q)).

- For m prime to char F: the Beilinson–Lichtenbaum statement (Kahn Conj. 17) gives
  H^i(F,Z/m(q)) ≅ H^i_ét(F,μ_m^{⊗q}) for i ≤ q, and this is 0 for i < 0. Kahn Thm 19 shows
  Conj. 17 is equivalent to Bloch–Kato (Suslin–Voevodsky, Geisser–Levine). Bloch–Kato is
  Voevodsky's theorem (Kahn Thm 21 for ℓ = 2; the odd-ℓ case is Voevodsky–Rost, *Ann. of Math.*
  174 (2011). That citation is from memory: UNVERIFIED_DEPENDENCY).
- For m = p^r with p = char F: Z/p^r(q) is concentrated in cohomological degree q (Geisser–Levine;
  citation from memory: UNVERIFIED_DEPENDENCY), so again H^i = 0 for i < 0.

So the left group vanishes when p ≤ 0 (×m is injective), and the right group vanishes when p < 0
(×m is surjective).

For the equivalence: when p < 0 the integral group equals the rational one. When p = 0 the group is
torsion-free, so it vanishes if and only if its rationalization does. ∎

This is Kahn's Lemma 24, which he stated conditionally on Conjecture 17; that conjecture has since
been proved.

**Countermodel X1-CM.** Replace H^p(F,Z(q)) by H^p(F,Z(q)) ⊕ V for any nonzero Q-vector space V,
placed in a degree p < 0. Every group H^i(F,Z/m(q)) and every Bockstein map is unchanged. So no
argument whose inputs are only finite-coefficient or étale data can exclude a nonzero V.

*Status:* PROVED_UNCONDITIONAL, modulo the cited theorems.

## X2. Rational Adams/λ-structure alone is blind (Route B)

**Proposition X2.** Let F be any field, and let V be a nonzero bigraded Q-vector space placed in the
forbidden region (bidegrees (n,q) with n ≥ 2q, q ≥ 1). Form

R' = K_*(F)_Q ⊕ V,

where K_0(F)_Q = Q acts on V by scalars, all positive-degree K-theory classes act on V by 0, and
V·V = 0. Define ψ^k on V^{(n,q)} by k^q. Then:

- R' is a graded-commutative Q-algebra;
- the ψ^k are ring endomorphisms with ψ^kψ^l = ψ^{kl};
- λ-operations are recovered from the ψ^k by the Newton identities;
- the γ-filtration and the eigenspace grading are compatible;
- every class in V is a ψ^k-eigenvector with eigenvalue k^q.

*Proof.* Multiplicativity on products involving V holds because both sides are 0, except for
1·v = v, where ψ^k(1) = 1. Composition: k^q l^q = (kl)^q. Over Q, a λ-ring is the same as an
algebra with commuting Adams operations whose eigenspaces grade the ring: the Newton identities are
invertible, and the Adams–Wilkerson congruence ψ^p(x) ≡ x^p mod p is vacuous in a Q-algebra. ∎

*Engine evidence (E3).* `exact_matrix` (`observe`) on the eigen-equations (ψ²−4)x = 0 and
(ψ³−9)x = 0, over a model of K_4 with weight coordinates 1–4. The forbidden weight-2 coordinate
is **not forced**; the escape direction is (0,1,0,0). This is a finite-model instance of X2.

*Consequence.* Strengthening admissible weight bounds cannot come from the formal λ-structure. The
known Soulé-type bounds sit on the opposite side (high weights), and are unaffected by V. Any Route B
proof needs non-formal input, such as regulators, finiteness, or geometry.

*Status:* PROVED_UNCONDITIONAL. The algebra is elementary.

## X3. The Bass route factors through a property equivalent to BS (Route D)

Kahn's Theorem 39 states: Bass conjecture ⇒ Beilinson–Soulé. His sketch, for i < 0 and X regular
of finite type over Z[1/2], runs:

1. the groups H^i(X,Z_(2)(n)) are finitely generated over Z_(2);
2. H^i(X,Z/2(n)) = 0 for i < 0, by Thms 19 and 21;
3. ×2 is therefore surjective on a finitely generated Z_(2)-module, so the module is 0 by Nakayama.

**Proposition X3.** Fix X = Spec F with F a field, and i < 0. By X1, A = H^i(F,Z(n)) is a
Q-vector space. Each of the following "weakenings of Bass" is then *equivalent* to A = 0:

- (a) A is finitely generated;
- (b) A has finite rank over Z_(ℓ) for some prime ℓ;
- (c) A is ℓ-adically separated, i.e. ∩_k ℓ^k A = 0;
- (d) A contains no nonzero divisible subgroup;
- (e) A has bounded divisibility.

*Proof.* In a Q-vector space, every element is infinitely ℓ-divisible. ∎

So, for fields in negative degrees, the minimal input that the Bass argument consumes is BS itself.
Any weakening of the Bass conjecture that is phrased through divisibility or finiteness is circular
here. What Bass contributes beyond BS is *global*: finite generation for schemes of finite type over
Z, combined with the localization sequences. That is not a weaker property. Kahn himself doubts the
motivic Bass conjecture (Handbook II.4, Sect. 4.9.1). The case i = 0 is not tautological, since A is
then torsion-free but not necessarily divisible. Its minimal input is recorded as OPEN in
`obstruction-registry.json`.

*Status:* PROVED_UNCONDITIONAL (with X1).

## X4. Structural inputs cannot prove BS (Route H)

`lean/BSCountermodel.lean` builds a model, `BS.fakeModel`, satisfying every structural input:

- weights 0 and 1;
- the number-field base case;
- the presentation of finitely generated fields as function fields of curves;
- localization;
- the decomposition of the motive of a curve.

In this model BS fails at δ = 2, q = 2, p = 0. This is FORMALLY_VERIFIED (`BS.hyp_needed`).
Combined with Theorem H, a proof of BS *must* establish the h¹ atom ★ by some non-structural means.

## X5. Restriction to finite extensions cannot kill a class

By the transfer (A2), H^p(F,Q(q)) → H^p(M,Q(q)) is injective for finite M/F. Base change upward
therefore never helps; descent goes only downward. Any "make it split, then vanish" strategy must be
paired with a vanishing statement upstairs.
