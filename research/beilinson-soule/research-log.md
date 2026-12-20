# Research log (chronological, including errors)

1. **Install.** Ran the full installer: 121/121 self-tests. The MCP server attached to this session
   is the repo's base build (native and Lean backends off). The full install's Lean 4.35.0 binary
   was used directly.
2. **First reply (error).** Called Q(t) "unproven". This is corrected in P0 / C-CORR-1.
3. **Literature.** Fetched Kahn, Déglise and Levine; extracted text with pdftotext; quoted the key
   statements in literature.md. Kahn's 1996 Bass ⇒ BS preprint was not read.
4. **Theorem A**, from the observation that weight-2 residues have weight 1.
5. **Theorem H** (curve reduction), then the Lean skeleton. The first compile failed because core
   Lean has no `Nat.iterate`; fixed by defining a local iterate. Lean then printed only the axioms
   `propext` and `Quot.sound`.
6. **Countermodels** in Lean (`trivialModel`, `fakeModel`).
7. **Engine exclusion queries** E1–E4. E3 initially returned BUSY and was resubmitted unchanged.
8. **Dévissage engine.** The first run truncated the degree window: CURVE steps read degree p−2 one
   level down, so FG3 stayed "open" even under full assumptions. The explanation function also
   recursed into δ ≤ 0. Both are fixed: window widened by 2·DMAX, and base cases are checked at any
   degree. The rerun results are the ones recorded.
9. **Exclusion principles** X1–X5. Route C notes.
10. **Claim registry and audit.** 41 claims; listing which "unconditional" claims rest on unverified
    citations (I-GY, I-HI, I-DEC, I-CAN, I-TR).
11. **P2 draft error.** It contained a false sentence claiming Lean had caught an indexing error in
    an earlier draft. That did not happen; the sentence was replaced with the actual history (item 8).
12. **Round 7 (stacked engine campaign).** Ran S0–S2b with discover_quotient, feeding each verdict back as the next layer; derived Lemma R and X6; recognized S2 forced verdicts as circular; stack reached a fixed point (OB-8).
