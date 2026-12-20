# Theorem dependency graph

Machine-readable version: `claims.json`. The audit is `tests/audit_claims.py`, which checks that the
graph is acyclic, that no unconditional claim depends on an open one, and lists the unverified
citations each claim rests on.

```mermaid
graph TD
  subgraph Literature
    W0[I-W0 weight 0] ; W1[I-W1 weight 1] ; NF[I-NF Borel–Beilinson]
    GY[I-GY Gysin*] ; HI[I-HI homotopy inv.*] ; CT[I-CT continuity]
    DEC[I-DEC M(C)=Q+M1+Q(1)[2]*] ; CAN[I-CAN cancellation*] ; TR[I-TR transfers*]
    L6[Kahn Lemma 6] ; BL[Beilinson–Lichtenbaum / Bloch–Kato] ; T39[Kahn Thm 39: Bass⇒BS]
    LEV93[Levine93: BS ⇔ Tate t-structure]
  end
  GY & HI & CT --> L1[Lemma L1 one-variable localization]
  L1 & NF & W0 --> P0[P0: K(t) all weights / Q(t) correction]
  L1 & W1 & CT --> A[Theorem A: weight 2 stable under k ↦ k(T)]
  A & P0 & TR --> A3[A3/A4: weight 2 for geometrically unirational function fields]
  L6 & GY & CT & DEC & CAN & NF & W1 --> H[Theorem H: BS ⇔ h¹ of curves over f.g. fields]
  H --> H3[H3: h¹ over number fields ⇒ BS for δ ≤ 2 ; conditional]
  H --> H4[H4: weak weight-2 h¹ ⇒ BS(K(t1,t2),3) ; conditional]
  H --> H5[H5: minimal counterexample classification]
  BL --> X1[X1: integral ⇔ rational; finite coeffs blind]
  X1 & T39 --> X3[X3: Bass weakenings circular for fields, i<0]
  X2[X2: Adams structure blind]
  H --> X4[X4: structural inputs insufficient — Lean countermodel]
  LEV93 -. circular if used as input .-> BS((OPEN: BS))
  H --> OB1((OB-1: Hom(M1(C),Q(2)[p]) = 0, C/number field, genus ≥ 1))
  OB1 -. equivalent at δ=2 .-> BS
```

`*` marks an UNVERIFIED_DEPENDENCY: the result is standard, but its exact theorem number was not
checked in this session.

## Circularity audit

- **Route G (mixed Tate motives, Bloch–Kriz, t-structures).** The existence of the motivic
  t-structure on Tate motives over K is equivalent to BS over K (I-LEV93). No claim here uses
  MTM(K), Bloch–Kriz or polylogarithmic comparison results as input.
- **Route D (Bass).** X3 shows that the finiteness input Kahn's argument consumes is, for fields in
  degrees < 0, equivalent to BS. That route was abandoned as circular for fields.
- **The weight-2 hypothesis.** Theorem A assumes BS(k,2) only for the base field k. For algebraic k
  that is Borel's theorem. The assumption is never made for residue fields.
- **Theorem H** uses BS only inductively, at strictly smaller δ. The ordering is well-founded
  (natural numbers), and the Lean proof uses `Nat.strongRecOn`.
