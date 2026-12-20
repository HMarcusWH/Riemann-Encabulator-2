# Round 5 — Synthesis and adversarial verification

**Objective.** Combine the routes, attempt closure, and try to break every result.

**Synthesis.**
- Every route converges on OB-1: Hom(M₁(C), Q(2)[p]) = 0 for p ≤ 0, for curves C of genus ≥ 1 over
  number fields.
- Routes B, D and E are provably blind to it (X1–X3).
- Route A reduces to it but cannot remove it (X4).
- Route G is circular, and confined to Tate motives in any case.
- Route C is undeveloped.

**Closure attempt.**
- Transfer and isogeny tricks cannot kill the h¹ classes, because restriction is injective (X5).
- An h¹ class over E (δ = d) can be spread over a model of E, but it is not supported on a
  lower-dimensional locus. Localization on the base reduces to the generic fibre, not away from it.
- **No proof of OB-1 was found.**

**Adversarial audit.**
- `tests/audit_claims.py`: the graph is acyclic, and no unconditional claim rests on an open one. It
  lists the unverified citations each claim rests on.
- A finite-truncation bug in the dévissage engine was found and fixed (see research-log.md).
- A false sentence I wrote in a P2 draft, claiming the Lean check had caught a draft indexing error,
  was found and removed.

**Next.** Round 6 tests the conditional consequences of OB-1.
