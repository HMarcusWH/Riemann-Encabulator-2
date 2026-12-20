# Round 7 — Stacked encabulator campaign (discover_quotient, observable kind)

**Model.** Nine coordinates (`stack/coordinates.json`). Operators: ψ² (Adams) and [2]^* (isogeny).

**How the stack ran.** Each run's verdict selected the next layer.
1. **S0:** α escapes.
2. Add Borel (S1a): the pairing is forced to 0. This is Lemma R.
3. **S1b:** α still escapes.
4. Add links (S2a, S2b): forced, but circular by Proposition L.
5. The remaining known injective maps only rename α. **Fixed point** (OB-8).

**New proved statements.**
- Lemma R (regulator annihilation).
- X6 (base-pairing exhaustion).
- Proposition L, with its audit of every link.

**Outcome.** The engine cannot force α from known structure, and it shows *why*. Each available
arithmetic input either kills the pairing (Lemma R), or detects α only through an injectivity
hypothesis equivalent to the target. Closing OB-1 needs a genuinely new theorem. Details: P5.
