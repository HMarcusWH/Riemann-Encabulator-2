# X02 finite source formulas and exact oracle

The source archive is commit `24895bed922d8a24ed8937c1cac56547260d4ddf`, tree
`8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. Audited material is finite exact
linear algebra on centered windows.

| Pinned source | Git blob | Finite material |
| --- | --- | --- |
| [A25, Exact parity inertia and moment filtration][a25] | `91c8d1d06f2453383fd05deff7d7945869d9f6b9` | §4, Lemma 4.2 applies the distinct-node Vandermonde to the first `r` moment rows, under `r <= 2K+1`. |
| [A40, Persistent finite detection][a40] | `28d9b8c56b728f16a640e92a7de87135f88c1162` | §§7–8 distinguish the three-slot boundary-flat repair and the centered padding used with nested blocks. The API checks any claimed principal-block equality on supplied forms. |
| [A33, One-coefficient cross-parity rigidity][a33] | `b9a2774d50fc78060d482831aeab9a9b1f3b84ef` | §§2–4, formulas (27)–(38) identify the quotient-normalized shell, cubic slope, restriction coefficient, and signed correction ratio. |
| [A38, First-bad cubic rigidity][a38] | `aa5711f6b70ca93237b138150524bb6a18d01aba` | §4 identifies the cubic orthogonal projection and nonzero successor exterior coordinate. |
| [SourceMomentVandermondeFiltration.lean][vf] | `dcc45f5a7e3c81526beff15a36eeafdce4ddd8a2` | `centeredMomentMatrix_det_ne_zero`, `momentPrefixMap_surjective`, `finrank_momentFiltration`, `finrank_momentFiltration_succ`. |
| [BoundaryFlatProjection.lean][bf] | `ccad52b06c052e02e49ab220c6ea2b387c726876` | `boundaryFlatProject_boundaryFlat`, `boundaryFlatProject_idempotent` identify the existing three-coordinate repair. |
| [CubicShellIncidence.lean][ci] | `6df04977890635c5671eeb475ea172d46a70b7b2` | `oddCubicCompressionVector_rightOuter_ne_zero`, `euclideanIndexLinearMap_centeredZeroExtend`, and `intrinsicCubicShellPart_ne_zero`. |
| [CrossParityCubicCorrectionCollapse.lean][xc] | `7a08f9e0e66c126228b9c46d5ba62925ed4081f4` | `cubicProjectionResidual_eq_oddCubicProjectionSlope_smul`, `oddCubicGeneratorPredecessorPart_eq_neg_kappa_smul`. |

The paper corpus matched these Git hashes. The corresponding exact Lean
module blobs and declaration bodies were inspected. A fresh default and
trust-zero replay covers the two boundary-flat declarations and three
cubic-incidence declarations. The
[native audit](../source_audits/V18_ADMISSION.md#native-proof-replay-for-p22a-x02-and-x14)
records that result and the open native filtration and normalized collapse
roots. The X02 fragment proposes the independently justified rational
contracts without claiming native source admission.
The local finite argument for arbitrary rows uses the verified shared rank
certificate and an independently checked original matrix product. It requires
no extension of the paper's consecutive-row dimension theorem.

For the cubic specialization, the centered second and fourth moment sums
are the independent slope computation in the oracle. The even shell's
interior polynomial `A+B n²` is determined by the two remaining even moment
equations after fixing its exterior. The odd shell's interior linear term
is similarly determined by the first moment equation. The induced cubic and
transport corrections already satisfy the odd predecessor moment condition.
Their cubic terms cancel at the exact ratio in (38), so the remaining linear
term must vanish. This proof specializes the normalized source geometry and
does not instantiate native spectral parameters.

## Replay

Run from the root of the Rust repository.

```bash
python3 -B verification/x02_reference.py
python3 -BO verification/x02_reference.py
cargo test --locked --test moment_filtration
cargo test --locked --release --test moment_filtration
```

The independent [Fraction reference](../x02_reference.py) uses ordinary
rational RREF of direct centered powers of lifted basis vectors. It solves
the two even shell moment equations without using the production formula
for the quadratic coefficient, and derives exact moments and paired form
and metric evaluations for centered embeddings. The 124 fixture rows bind
136 separate case IDs, including 12 cubic chart and 12 shell cases, in
`tests/fixtures/x02_moments.tsv` with SHA-256
`36ea75304fd9fba60aafeea7aecc926abf7e7120b0dce09faf20679c6719b8de`.
Production tests also check energy and metric block mutations, low cutoffs,
empty axes, parity cancellation at large orders, and the difference between
the orthogonal cubic and the oblique three-slot repair.

[a25]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Exact_Parity_Inertia_Moment_Filtration_Finite_Sign_Rigidity_Weil_CCM_2026-10-24_v0_2_PROOFREAD.pdf
[a40]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Persistent_Finite_Detection_Off_Critical_Zeros_Weil_CCM_2026-09-03_v0_2_PROOFREAD.pdf
[a33]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/One_Coefficient_Cross_Parity_Rigidity_Weil_CCM_2026-09-23_FINAL.pdf
[a38]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/First_Bad_Cubic_Rigidity_Weil_CCM_2026-09-08_v0_2.pdf
[vf]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/SourceMomentVandermondeFiltration.lean
[bf]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/BoundaryFlatProjection.lean
[ci]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/CubicShellIncidence.lean
[xc]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/CrossParityCubicCorrectionCollapse.lean
