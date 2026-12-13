# Mathematical provenance

The 2.0 contracts use several pinned revisions of [Zeta23](https://github.com/HMarcusWH/zeta-23-lean). Look up the contract's source, role, specialization and recorded audit in the [2.0 research extraction map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/docs/RESEARCH_EXTRACTION_MAP.md) and [Lean registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md). The original 1.x extraction used [d649f57310bb05a306d3d488ba019e4ab45b0b20](https://github.com/HMarcusWH/zeta-23-lean/tree/d649f57310bb05a306d3d488ba019e4ab45b0b20).

The [reuse catalogue](https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/docs/REUSABLE_COMPONENTS.md) distinguishes portable finite algebra from source-dependent and noncomputable constructions. The machine-readable [theorem map](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/theorem_map.json) identifies the exact reference files and blobs. It is a source correspondence record, not a proof of Rust correctness.

The original [NOTICE](../NOTICE) is retained byte-for-byte. Its reference to `verification/theorem_map.json` identifies a development-repository path, not a required file inside the smaller consumer package. From an unpacked crate, use the immutable theorem-map link above or the included [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md) to navigate the attribution and source records.

The Rust implementation is a fresh bounded finite-integer and rational implementation of the stated mathematical operations. The core Cargo package has no Lean runtime or upstream theorem-prover dependency. The development repository contains local Lean bridges and replay tools. The worked examples and formulas are credited to their source. The original project license and attribution should be consulted before copying any additional code.

The existing repository's Apache-2.0 license is retained. No dual-licensing decision or third-party endorsement is implied.

The rational and closed-interval types are independently specified elementary arithmetic, not extracted Lean declarations. Their specification is in [SPEC](SPEC.md), with independent Python Fraction fixtures. The theorem map for the original finite core remains unchanged.

## Recurrence research and replay

[PR #22](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/22) studied observable reductions, [PR #23](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/23) studied conjectures and mathematical checks, and [PR #24](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/24) studied reuse over ten generations. [PR #25](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/25) exposes selected methods as three bounded Rust libraries. The [research extraction map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/docs/RESEARCH_EXTRACTION_MAP.md#reuse-a-recurrence-in-rust) connects the original experiments to the consumer APIs.

To report a result, identify the source revision, matrix, output row, starting state and proposed coefficients. State whether you fitted a law, verified a supplied law or established minimality. [How to compare discovery with replay](PERFORMANCE.md#discovery-versus-replay)

## REKG-Lite migration

The legacy four-row source correspondence map is preserved in Git history. Its operation-level migration is recorded in [FOUNDATION_QUALIFICATION](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/FOUNDATION_QUALIFICATION.md). The new [structural registry](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/theorem_map.json) retains the original extraction pin and exact blob identities, distinguishes primary, contextual and consumer anchors, and links the separate [contracts](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/module_contracts.json). The [architecture guide](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/ARCHITECTURE.md) describes the offline graph; it cannot authenticate a CI run, promote a mathematical claim or verify Rust by association.

## Historical release-candidate source identity audit

At the merged v0.9 basis `89d0620a5e47176509239c91b1a048cc924157da`, all 31 registered source records (19 distinct upstream paths) were compared to the exact upstream Git tree at `d649f57310bb05a306d3d488ba019e4ab45b0b20`. Every registered blob identity matched. The referenced Lean and research-record text files were fetched at the pin and their blob identities matched; declaration names were located in the Lean text. Manuscript PDF identities were checked against the archive tree, not by an independent re-reading of the manuscripts. This is a source identity and location check, not independent proof or licensing review. The complete pin inventory is retained in [theorem_map.json](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/theorem_map.json) and frozen by [release_scope.json](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/release_scope.json).

The upstream [LICENSE](https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/LICENSE) (blob `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64`) is Apache-2.0. The upstream [NOTICE](https://github.com/HMarcusWH/zeta-23-lean/blob/d649f57310bb05a306d3d488ba019e4ab45b0b20/NOTICE) (blob `8de3803673ccab52dd029d6b9942f4f410c57fe4`) credits Anthropic, PBC and derived contributions from PrimeNumberTheoremAnd and mathlib. The inherited package retains its LICENSE and NOTICE. Independent review of attribution and the release decision for the current candidate are recorded in the [2.0 release process](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c91525273a62c5541fa90553a212ef8df736f86f/docs/RELEASE_STATUS.md).

## Current research reading list

The [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md) records all three manuscript archives (21, 26 and 29 November 2026), including the updated Papers XXX–XXXV. The later bibliography is navigation context, not a silent update of the frozen mathematical extraction pin. It does not change any operation's premise or source correspondence.
