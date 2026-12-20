# Round 4 — Cycle complexes and spectral sequences

**Objective.** Look for universal contractions (Route C) or spectral-sequence exclusions (Route F).

**Route F.**
- Built `adapters/coniveau.py`, which enumerates E₁ support for dim ≤ 4, q ≤ 5 and −3 ≤ p ≤ 0.
- Result: H^p(X) ≅ H^p(k(X)) given lower-δ BS. All 80 cases pass, with no extension problems.
- The rational motivic → K-theory spectral sequence offers no exclusion, since it degenerates
  rationally.

**Route C.** Three barriers were identified:
- cycle complexes are not functorial;
- naturality would give integral vanishing;
- Theorem H forces any contraction to kill non-Tate h¹ classes, which the combinatorics of □^n
  cannot see.

No computation was run on actual cycles, so **this route remains undeveloped (OB-6).**

**Next.** Synthesis (Round 5).
