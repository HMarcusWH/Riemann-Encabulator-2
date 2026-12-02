# Research extraction map

P16a.1 records the research identities for the initial 2.0 qualification epoch. The 63 inherited contracts retain their original [theorem map](../verification/theorem_map.json) and [mathematical foundations](MATHEMATICAL_FOUNDATIONS.md). New contracts require individual source and specification review.

## Research revisions

| Role | Commit | Git tree |
| --- | --- | --- |
| Original 1.x source authority | [`d649f57310bb05a306d3d488ba019e4ab45b0b20`][legacy] | `898318555883631fc1b8ffa0f2480e3360b2df9d` |
| v1.8 manuscript and Lean inspection pin | [`24895bed922d8a24ed8937c1cac56547260d4ddf`][archive] | `8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2` |
| Upstream `main` observed on 2 December 2026 | [`a8f2c5930e79a26657fffeabb6833f68ba0d917b`][observed] | `9d20fb60fd48d0645dce3ba6ea985081c782ae8e` |

Upstream main advanced through [PR #332][round-7], whose merge commit has the archive pin as its first parent. The entire `Zeta23/` subtree (`3a28d4c013264397f3859e76f2176beb6b79f86f`), `lean-toolchain`, `lakefile.toml`, `lake-manifest.json`, and the three dated paper subtrees have identical Git identities at both revisions. The paper index changed, and the merge added Round 7 verification material. The v1.8 pin remains the reference for source inspection. Research finalization and any adoption of later results require review.

## Dated manuscript archive

| Archive date | Current PDFs | Historical manuscripts | Manifest and Git blob |
| --- | ---: | --- | --- |
| 21 November 2026 | 43 | — | [`papers/MANIFEST_2026-11-21.json`][nov21] · `e9852a30387ed0c98418659261ec8e49772510df` |
| 26 November 2026 | 3 | XXX–XXXII v0.2 PDFs and XXXIII v0.1 Markdown | [`papers/2026-11-26/MANIFEST.json`][nov26] · `a819b90a425305cc4688cafcb16a6e4301a4c078` |
| 29 November 2026 | 6 | — | [`papers/2026-11-29/MANIFEST.json`][nov29] · `c8199d6331af00eb9018da9b43928362c2bfefbb` |

All 56 manuscript paths and blob IDs in v1.8 §§3.2–3.3 match the pinned Git tree. All byte counts listed in the specification also match GitHub's metadata. The archive comprises 52 current PDFs, three superseded PDFs, and one Markdown predecessor. This was an inventory check. Manuscript rendering, proof review, and independent remote byte authentication remain separate evidence requirements where applicable. [Archive reading guide][reading-guide]

The v1.8 screening ledger provisionally identifies M53 as the separately stored `RH_Full_Master_v0_9_4.pdf` dated 30 November 2026. The specification records a provider-reported size of 2,850,245 bytes. Corpus inclusion and an authenticated raw-file hash remain open. Preserve the inherited arithmetic attribution to Levent Alpöge with Claude in any extraction that uses that material. [Generalized proof map][generalizations]

## Source review for each new contract

Record the correspondence (`DIRECT`, `ADAPTED`, or `SUPPORT`) separately from the mathematical authority. Use the pinned [reuse catalogue][reuse] and [results and formalization map][results] to locate a source, then record the evidence for the selected authority.

| Authority | Evidence to record |
| --- | --- |
| `FORMAL_SOURCE` | Exact Git commit, path and blob, fully qualified Lean declaration and type, reviewed body, dependency and axiom closure, and the justification for the finite specialization. |
| `PAPER_DERIVATION` | Current pinned manuscript and blob, printed page and numbered result, proof and assumptions, and the finite derivation. |
| `CLASSICAL_INHERITED` | Standalone proposition, supporting proof and attribution to the classical or inherited source. |
| `LOCAL_PROOF` | Explicit local proposition and independently reviewed proof, with related research links recorded as context when appropriate. |

E0 reviews the exact specification, including domain, shape, degenerate cases and mathematical outcomes. E1 reviews source correspondence, the finite specialization, attribution, and proofs of the algorithm and any certificate checker. Review implementation evidence separately under E2–E6. A Lean declaration supplies mathematical authority for its stated conclusion. The Rust algorithm, resource envelope and independently checked outputs require their own evidence.

## Scope for subsequent work

The proposed finite core covers the real, rational and integer operations in G01–G21 and S01–S09. Each operation requires its own E0/E1 disposition, with v1.8 §§13.5–13.6 giving the detailed contracts and §14.7 their prerequisites. G22 profiles, S10–S13, complex S07/S08 variants, allocation and accelerators have separate approval and qualification decisions. P16a.1 records the inherited scope and research references. New mathematical and source admissions remain open. See [Qualification epochs](../verification/epochs/README.md).

[legacy]: https://github.com/HMarcusWH/zeta-23-lean/tree/d649f57310bb05a306d3d488ba019e4ab45b0b20
[archive]: https://github.com/HMarcusWH/zeta-23-lean/tree/24895bed922d8a24ed8937c1cac56547260d4ddf
[observed]: https://github.com/HMarcusWH/zeta-23-lean/commit/a8f2c5930e79a26657fffeabb6833f68ba0d917b
[round-7]: https://github.com/HMarcusWH/zeta-23-lean/pull/332
[nov21]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/MANIFEST_2026-11-21.json
[nov26]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-26/MANIFEST.json
[nov29]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-29/MANIFEST.json
[reading-guide]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/README.md
[reuse]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/docs/REUSABLE_COMPONENTS.md
[results]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/docs/RESULTS_AND_FORMALIZATION.md
[generalizations]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/docs/master-paper-generalizations.md
