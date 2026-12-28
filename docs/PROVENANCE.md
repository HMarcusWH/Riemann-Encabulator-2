# Mathematical provenance

The Encabulator is a computational outcome of the **Zeta23 / RHRC mathematical research programme**. Spectral forms, rank inequalities, singular-operator arguments, energy bounds and finite certificates developed or assembled in that programme provide reusable machinery for other mathematical problems. The extraction step makes the assumptions and finite specialization explicit; the implementation turns the result into an operation, witness or exact decision. The [spectral lineage case study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) follows that process outside its original Riemann setting.

This lineage includes credited upstream mathematics. The original source [NOTICE](https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/NOTICE) identifies Anthropic, PBC, PrimeNumberTheoremAnd and mathlib. The analytical rank work identifies its [source inequality and relative-weight extension](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/analysis/RANKBOUND.md). The historical proof-composition record below preserves its attribution to Levent Alpöge's work with Claude and Anthropic. A research origin is not a claim that every ingredient was invented by this programme.

## Read the evidence at the right level

| Record | What it establishes |
| --- | --- |
| Pinned research source | The stated mathematical proposition, assumptions and attribution at that revision |
| Extraction contract | The finite domain, specialization or adaptation, and bridge obligations connecting source mathematics to an operation |
| Executable and its checks | The implemented arithmetic, bounded behavior, witness validation and results for the tested inputs |
| General proof or formal bridge | The exact proposition covered by that proof; its scope need not include parsers, all Rust paths or every analytical assumption |
| Retained result and reuse history | Which target was checked and how it guided later work; a new target requires new verification |

[NOVELTY](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) describes the contributions and prior-art boundaries. [CAPABILITIES](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/80c9824d1fd9c742f3528eb843aa18f6d33a7a43/CAPABILITIES.md) separates runnable operations from research results. A kernel-checked source theorem does not automatically prove the Rust implementation correct, and a useful finite operation does not depend on adopting a conclusion about the overall Riemann programme.

## Source correspondence and attribution

The 2.0 contracts use several pinned revisions of [Zeta23](https://github.com/HMarcusWH/zeta-23-lean). Look up the contract's source, role, specialization and recorded audit in the [2.0 research extraction map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/80c9824d1fd9c742f3528eb843aa18f6d33a7a43/docs/RESEARCH_EXTRACTION_MAP.md) and [Lean registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md). The original 1.x extraction used [d649f57310bb05a306d3d488ba019e4ab45b0b20](https://github.com/HMarcusWH/zeta-23-lean/tree/d649f57310bb05a306d3d488ba019e4ab45b0b20).

The [reuse catalogue](https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/docs/REUSABLE_COMPONENTS.md) distinguishes portable finite algebra from source-dependent and noncomputable constructions. The machine-readable [theorem map](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/theorem_map.json) identifies the exact reference files and blobs. It is a source correspondence record, not a proof of Rust correctness.

The original [NOTICE](../NOTICE) is retained byte-for-byte. Its reference to `verification/theorem_map.json` identifies a development-repository path, not a required file inside the smaller consumer package. From an unpacked crate, use the immutable theorem-map link above or the included [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md) to navigate the attribution and source records.

The Rust implementation is a fresh bounded finite-integer and rational implementation of the stated mathematical operations. The core Cargo package has no Lean runtime or upstream theorem-prover dependency. The development repository contains local Lean bridges and replay tools. The worked examples and formulas are credited to their source. The original project license and attribution should be consulted before copying any additional code.

The existing repository's Apache-2.0 license is retained. No dual-licensing decision or third-party endorsement is implied.

The rational and closed-interval types are independently specified elementary arithmetic, not extracted Lean declarations. Their specification is in [SPEC](SPEC.md), with independent Python Fraction fixtures. The theorem map for the original finite core remains unchanged.

## Recurrence research and replay

[PR #22](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/22) studied observable reductions, [PR #23](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/23) studied conjectures and mathematical checks, and [PR #24](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/24) studied reuse over ten generations. Merged [PR #25](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/25) integrated those studies and exposed selected methods as three bounded Rust libraries on `main`. The [research extraction map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/80c9824d1fd9c742f3528eb843aa18f6d33a7a43/docs/RESEARCH_EXTRACTION_MAP.md#reuse-a-recurrence-in-rust) connects the original experiments to the consumer APIs.

To report a result, identify the source revision, matrix, output row, starting state and proposed coefficients. State whether you fitted a law, verified a supplied law or established minimality. [How to compare discovery with replay](PERFORMANCE.md#discovery-versus-replay)

## REKG-Lite migration

The legacy four-row source correspondence map is preserved in Git history. Its operation-level migration is recorded in [FOUNDATION_QUALIFICATION](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/FOUNDATION_QUALIFICATION.md). The new [structural registry](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/theorem_map.json) retains the original extraction pin and exact blob identities, distinguishes primary, contextual and consumer anchors, and links the separate [contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/module_contracts.json). The [architecture guide](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/ARCHITECTURE.md) describes the offline graph; it cannot authenticate a CI run, promote a mathematical claim or verify Rust by association.

## Historical release-candidate source identity audit

At the merged v0.9 basis `89d0620a5e47176509239c91b1a048cc924157da`, all 31 registered source records (19 distinct upstream paths) were compared to the exact upstream Git tree at `d649f57310bb05a306d3d488ba019e4ab45b0b20`. Every registered blob identity matched. The referenced Lean and research-record text files were fetched at the pin and their blob identities matched; declaration names were located in the Lean text. Manuscript PDF identities were checked against the archive tree, not by an independent re-reading of the manuscripts. This is a source identity and location check, not independent proof or licensing review. The complete pin inventory is retained in [theorem_map.json](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/theorem_map.json) and frozen by [release_scope.json](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/release_scope.json).

The upstream [LICENSE](https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/LICENSE) (blob `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64`) is Apache-2.0. The upstream [NOTICE](https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/NOTICE) (blob `8de3803673ccab52dd029d6b9942f4f410c57fe4`) credits Anthropic, PBC and derived contributions from PrimeNumberTheoremAnd and mathlib. The inherited package retains its LICENSE and NOTICE. The [alpha.10 release record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha10-release-evidence) identifies the published source and the limits of its technical qualification. Independent E6 review remains pending.

## Current research reading list

The [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md) records all three manuscript archives (21, 26 and 29 November 2026), including the updated Papers XXX–XXXV. The later bibliography is navigation context, not a silent update of the frozen mathematical extraction pin. It does not change any operation's premise or source correspondence.

## Sixth terminal composition in Zeta-23

The [six-endpoint catalogue](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/PROOFS.md) adds an OpenAI tensor arithmetic route to the five earlier compositions. The [extraction and replay study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78cf05fa6844d5350324fe3dfbb47ea617769d7b/docs/tensor-transfer.md) separates the stored Lean evidence for this sixth endpoint from fresh local checks of the general comparison, finite witnesses and substitution rule. The earlier records below retain their original scope.

## Simultaneous constraints in flag descent

The Beilinson–Soulé [additive flags argument](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/ADDITIVE-FLAGS.md) motivates keeping two ranks of equations in one rational system. A combination that fills the target may leave unwanted faces at the other rank. The [RE2 transfer study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d2d9061253a91fec5657ce86ba4591519d451817/docs/beilinson-soule-investigation.md) replays a filling and a separator after restricting the chamber dictionary. Both results depend on the supplied face decompositions and orbit labels. Geometric realization, completeness of the dictionary and the general vanishing question remain outside the finite check.

## Earlier research proof records

The following record is retained from the README, with its original dates, source pins, qualification links and external-replay limitations. It concerns the separate research project.

### Five earlier proof compositions in Zeta-23

As of 3 December 2026, the separate research programme has five terminal proof compositions whose conclusion is Mathlib's exact `RiemannHypothesis` proposition. At the pinned revisions below, each passed stock Lean and separate Nanoda verification, including fresh independent stock replay. The three hosted qualification workflows passed all 25 jobs (counting shared workflows only once). Two compositions have additionally been reproduced externally on a separate machine and account.

| Proof composition | Exact Lean terminal (pinned source) | Hosted qualification | Dual-kernel log | Review packet |
| --- | --- | --- | --- | --- |
| P1 — Compact/Perron | [`riemannHypothesis_compact_literal_ramp_candidate`](https://github.com/HMarcusWH/zeta-23-lean/blob/75c200a9c90f96c5b67e468afd1d8a3afeda4188/Zeta23/RHReference/CompactEnergyAdapter.lean) (`75c200a`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/45992350728) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/45992350728/job/140664677837) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/45992350728/artifacts/15236109332) |
| F2 — Compact spectral | [`riemannHypothesis_compact_windows`](https://github.com/HMarcusWH/zeta-23-lean/blob/699ae49d3838f555eeb4f687d1e083fa3cd5208c/Zeta23/RHReference/CompactWindowAdapter.lean) (`699ae49`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/job/141050981340) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/artifacts/15293082779) |
| F3 — Compact displacement | [`riemannHypothesis_compact_displacement`](https://github.com/HMarcusWH/zeta-23-lean/blob/699ae49d3838f555eeb4f687d1e083fa3cd5208c/Zeta23/RHReference/CompactDisplacementAdapter.lean) (`699ae49`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/job/141050981297) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/artifacts/15293082779) |
| P2 — Native spectral | [`riemannHypothesis_native_direct_windows`](https://github.com/HMarcusWH/zeta-23-lean/blob/4af99494c5c7d40c04aefe7dc41e4f2b0c0a05af/Zeta23/RHReference/NativeDirectWindowAdapter.lean) (`4af9949`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/job/142557727543) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/artifacts/15504387118) |
| P3 — Native displacement | [`riemannHypothesis_native_direct_displacement`](https://github.com/HMarcusWH/zeta-23-lean/blob/4af99494c5c7d40c04aefe7dc41e4f2b0c0a05af/Zeta23/RHReference/NativeDirectDisplacementAdapter.lean) (`4af9949`) | [Passed](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003) | [Lean + Nanoda](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/job/142557727694) | [Evidence](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/artifacts/15503403338) |

All five terminal theorems are in the namespace `Zeta23.RHReference`. The compact/Perron route combines the programme's native spectral construction with credited arithmetic from Levent Alpöge's work with Claude and Anthropic. F2 and F3 use the compact/Perron window supplier with different terminal consumers; P2 and P3 share a native literal-window supplier and use the spectral and displacement consumers respectively. The routes share mathematical dependencies and credited arithmetic; five checked compositions do not establish five mathematically independent proofs.

Fresh stock-kernel reproduction logs: [P1](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/45992350728/job/140585794162), [F2 and F3](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46167574354/job/141050981312), [P2](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/job/142557727615), [P3](https://github.com/HMarcusWH/zeta-23-lean/actions/runs/46622703003/job/142557728153). See also the [pinned P1 reproduction instructions](https://github.com/HMarcusWH/zeta-23-lean/blob/75c200a9c90f96c5b67e468afd1d8a3afeda4188/verification/opica-strict-step4/README.md#reproduction).

#### External independent reproduction (F2 and F3)

Michael Bueltmann, working with Claude, independently reproduced the compact spectral and compact displacement verification procedure on 29–30 November 2026 on a separate machine and account. The external run checked research commit [`e8626e4`](https://github.com/HMarcusWH/zeta-23-lean/commit/e8626e4f5545951d74d32d2efa1f8032b25b5b74), not the earlier hosted F2/F3 revision. Both exact Mathlib RH challenge statements were accepted by Lean and Nanoda under the permitted axioms `propext`, `Classical.choice` and `Quot.sound`. All phases exited successfully; the aggregate reported `COMPACT_WINDOW_FORMAL_VALIDATION_PASS`.

- [Independent reproduction release](https://github.com/bueltmmj/zeta-23-lean/releases/tag/v1.0-compact-window-reproduction)
- [Full external reproduction report, methodology and limitations](https://github.com/bueltmmj/zeta-23-lean/blob/v1.0-compact-window-reproduction/independent-reproduction/README.md)
- [External aggregate review packet](https://github.com/bueltmmj/zeta-23-lean/blob/v1.0-compact-window-reproduction/independent-reproduction/aggregate/REVIEW_PACKET.json)
- [External receipts and checker logs](https://github.com/bueltmmj/zeta-23-lean/tree/v1.0-compact-window-reproduction/independent-reproduction/receipts) · [SHA-256 inventory](https://github.com/bueltmmj/zeta-23-lean/blob/v1.0-compact-window-reproduction/independent-reproduction/SHA256SUMS)

This is independent reproduction of machine checking, not independent mathematical derivation or human peer review. Independent human mathematical review and formal project admission remain pending. The published external receipts omit ten large dependency-edge files for size, so the complete aggregate check cannot be rerun from those retained receipt files alone; the external report records that the check passed on the complete directories.

This research evidence is distinct from the scope of Encabulator's finite certificates, software qualification and implementation soundness. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) distinguishes a source citation from a kernel-checked instance or a soundness proof. The project also preserves the [original demonstration](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/README.md).
