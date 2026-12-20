# P5 — Results of the stacked encabulator campaign: regulator annihilation and the fixed point

The run log is `stack/stack-results.json`; the model coordinates are in `stack/coordinates.json`.
Each run uses `discover_quotient` (observable kind, route `quotient`). It asks whether a target
coordinate, after the word ψ²∘[2]^*, is forced on the affine fibre cut out by the known-constraint
rows. The output of each layer determined the next layer.

| Run | Layer | Target | Engine verdict | What was fed back |
|---|---|---|---|---|
| S0 | Realizations and specializations vanish | α | ambiguous, escape e_α | No constraint touches α. Add the arithmetic input (Borel) |
| S1a | + regulator multiplicativity + Borel injectivity | ⟨α,γ⟩ | **forced 0**, λ = 64(r₆ − r₇) | Lemma R below |
| S1b | same | α | ambiguous, escape e_α | A link (injectivity) hypothesis is needed |
| S2a | + "pairing injective on α" | α | forced 0 | Circular: by S1a the pairing is 0 on every class |
| S2b | + "specialization injective on α" | α | forced 0 | Circular: H⁰(E_v,Q(2)) = 0 (Kahn Lemma 41) |

## Lemma R (regulator annihilation)

**Status:** PROVED_UNCONDITIONAL, modulo cited regulator properties. Novelty unverified; it is
probably implicit in Beilinson's framework.

**Statement.** Let K be a number field and π: X → Spec K a smooth projective variety of dimension d.
Let α ∈ H^p(X,Q(q)) with p ≤ 0 and q ≥ 1, and let γ ∈ H^a(X,Q(b)) be arbitrary. Then
π_*(α ∪ γ) ∈ H^{p+a−2d}(K, Q(q+b−d)) is **zero**.

*Proof.* Write m = q+b−d and s = p+a−2d.

1. **The regulator kills α.** The Beilinson regulator r_D is compatible with cup products and with
   proper pushforward. (Input I-REG: Beilinson; see Schneider and Rapoport–Schappacher–Schneider.
   Exact references are an UNVERIFIED_DEPENDENCY.) Real Deligne cohomology H^p_D(X_R,R(q)) vanishes
   for p ≤ 0 and q ≥ 1. The complex R(q)_D = [R(q) → O → ⋯ → Ω^{q−1}] sits in degrees ≥ 0, and in
   degree 0, R(q) = (2πi)^q R injects into O. So r_D(α) = 0, and hence
   r_D(π_*(α∪γ)) = π_*(r_D α ∪ r_D γ) = 0.
2. **The cases for (s, m).** For a number field, H^s(K,Q(m)) = 0 unless (s,m) = (0,0) or s = 1
   (I-NF).
   - **s = 1, m ≥ 2:** the Borel regulator on H^1(K,Q(m)) is injective (Borel, with Beilinson's
     comparison by Burgos; Déglise §1.2). So π_*(α∪γ) = 0.
   - **s = 1, m = 1:** here b = 1−q+d and a = 2d+1−p ≥ 2d+1. But H^a(X,Q(b)) = 0 for a > b+d, and
     b+d ≤ 2d. So γ = 0.
   - **(s,m) = (0,0):** here b = d−q and a = 2d−p ≥ 2d > b+d = 2d−q. So γ = 0.
   - **Any other (s,m):** the target group is 0.

   The vanishing H^a(X,Q(b)) = 0 for a > b + d is the standard range bound for smooth varieties of
   dimension d, from the Gersten resolution and fields: H^i(F,Q(j)) = 0 for i > j. ∎

**Consequence X6 (base-pairing exhaustion).** For smooth projective X over a number field, no
pairing of a class in the BS range with any motivic class, pushed forward to the base field, can
detect the class. All such pairings vanish identically. This extends X1 (finite coefficients) and
the vanishing of realizations: even the one injectivity theorem known at the base, Borel's, gives no
handle on BS-range classes. Lemma R holds whether or not BS holds, so it gives no information about
α.

## The circularity theorem for link hypotheses (S2)

**Proposition L.** Let f: A → B be a linear map of Q-vector spaces with B = 0. Then f is injective
if and only if A = 0. ∎

Every L2 link tested sends α into a group known to vanish:

| Link | Target group, known to vanish |
|---|---|
| r_D | H^p_D, p ≤ 0 |
| r_ℓ | H^0_cont by weights |
| sp_v | H^0(E_v), Kahn Lemma 41 |
| x^* | H^0(K,Q(2)), Borel |
| π_* | weight 1 in degree −2 |
| ⟨·,γ⟩ | forced 0 by Lemma R |

By Proposition L, each such injectivity hypothesis is **equivalent** to the conclusion. The forced
verdicts S2a and S2b are therefore circular and are registered as such.

This includes the well-known conditional routes, which reappear here as stack layers:
- Beilinson's conjecture on the regulator for the integral part implies BS (via r_D);
- injectivity of ℓ-adic Abel–Jacobi / Chern class maps (Jannsen-type conjectures) implies BS
  (via r_ℓ).

The stack confirms that, within this model, those conjectural injectivities would be exactly what
is needed.

## Fixed point

The only remaining maps out of H^p(X,Q(q)) whose injectivity is *known* are:
- restriction to the generic point, an isomorphism in the BS range by Theorem H;
- restriction along finite extensions, injective by A2.

Their targets are groups of the same unknown kind, so adding them to the model only renames α. The
stack has therefore reached a fixed point: no layer built from known structure forces α, and every
layer that forces α assumes something equivalent to the target.

The model stays ambiguous because nothing in it bears on the h¹ class α beyond structure already
shown blind by X1–X6. Supplying such information is what a proof of OB-1 would have to do.

## What would break the fixed point

The fixed point can only be broken by an injective map out of Hom(h¹(C),Q(2)[p]), p ≤ 0, into a
group that is **not** known to vanish, but whose elements coming from α can be controlled by
independent means. No such map is known to me. Candidates in the literature are all conjectural:
- Beilinson's regulator on the integral part;
- injectivity of ℓ-adic realizations;
- motivic t-structures, which are equivalent to BS (Levine 1993);
- finiteness of K-theory of regular arithmetic surfaces (Bass). For degrees < 0 this is equivalent
  to BS on such schemes, because the groups are uniquely divisible (X1 applied to the surface; that
  extension is an UNVERIFIED_DEPENDENCY, since Beilinson–Lichtenbaum over Dedekind bases was not
  checked).
