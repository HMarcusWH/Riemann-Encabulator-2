# Mathematical and release qualification procedure

This historical procedure describes the 1.x candidate at its recorded revision. The current [2.0 qualification procedure](../verification/epochs/README.md#hosted-production-qualification-v1) uses the successor selection.

**Current scope:** 1.0.0-rc.1, 63 selected contracts, 161 source-authored API entries, 279 mapped reference cases, 65 negative-control records and 31 pinned source records. All review and release-admission requirements remain in force. The immutable [audited BUILD_PLAN v1.3](BUILD_PLAN.md), section 8, remains the underlying checklist. The historical foundation and successor records are preserved in [development history](HISTORY.md).

## Review procedure

**E0 / DOMAIN-SPEC.** Review the actual exported API against the [operation contracts](../verification/module_contracts.json), [API inventory](../verification/api_inventory.json), and all six [soundness documents](../verification/soundness/). Check every function, method, grouped type, field, variant, constant, re-export and relevant trait; verify exact domains, degenerate shapes, strict/non-strict conclusions, errors and mutation. Source census and compiler-derived API evidence are separate.

**E1 / SOURCE-AND-SPECIALIZATION.** Inspect the full [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md) and [theorem map](../verification/theorem_map.json). Compare the exact source pin, path, blob, declaration, role, local mathematical argument, and representation bridge. DIRECT does not prove Rust correctness; ADAPTED requires the actual finite argument; SUPPORT has independently specified elementary mathematics. Context and consumer links are not promoted to proofs. Review new literature separately from the frozen source identity.

**E2 / REPRESENTATION-AND-RESOURCE.** Review actual checked arithmetic and indexing, shape and length checks, canonical rational representation, overflow behavior, output/scratch mutation, constant auxiliary space versus caller storage, allocation/unsafe/dependency policy, and the retained interval MIN reciprocal limitation. Check all public contracts and selected degenerate cases against the actual source. The bare-metal target is compile-only, not a hardware execution result.

**E3–E5.** Follow the exact [complete workflow](COMPLETE_QUALIFICATION.md) and [acceptance registry](../verification/acceptance_gates.json). Require all 279 mapped IDs in both Python modes and the six Rust replay lanes, all 65 mapped controls (35 distinct mapped tests) in each Rust lane, and the original all-target host tests, MSRV, compile-only bare-metal, docs, formatting, lint, dependency, package and graph checks. Verify seven primary raw ZIPs, current source/graph/run/attempt, the six downstream records and final reporter. Require the exact 161-entry compiler-derived API and the external consumer's eight frozen integration targets, 73 signature probes, 47 trait probes, privacy controls, and 18 complete guide programs in both profiles on all three hosts. Inspect actual local Cargo package inventory and bytes, not just repository contents. Clean reproduction and evidence reconciliation are required; do not accept missing, skipped, mixed-attempt, failed, stale, synthetic or unauthenticated records as independent admission. A structurally complete technical report remains BLOCKED / NOT_AUTHENTICATED.

**E6 / INDEPENDENT-REPRODUCTION.** A separate reviewer independently examines the mathematical and implementation contracts and reproduces the selected exact release candidate. Obtain original provider evidence and record attributable dispositions, not a blanket checkbox. Use [independent review](INDEPENDENT_REVIEW.md) and [release qualification](RELEASE_QUALIFICATION.md). The author-side workflow cannot establish reviewer independence.

## Release review

**API:** verify the actual exported surface, packaged documentation, every selected type/operation, signatures, documented errors and workspace behavior. A cold-start consumer should be able to install the exact package, run a checked example and find its mathematical source.

**Provenance:** preserve the upstream source pins, exact archived manuscript identities, frozen mathematical documents, ownership, license and applicable notices. A bibliography refresh alone changes neither source binding nor proof status.

**Authorization:** require actual independent findings, complete exact-candidate and integrated CI evidence, licensing and notice confirmation, crate-name availability and explicit owner approval. Do not equate any offline command, CI green status, proof-source link or generated receipt with permission to tag or publish. Source manifest publication remains disabled.

## Historical records and integration

The original foundation migration, H01–H11/G01–G07 sequence, legacy four-row correspondence, and each milestone's then-current case counts are preserved at [the historical foundation record](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/FOUNDATION_QUALIFICATION.md). They are not active requirements to test only the earlier subset of contracts. Keep the 52-file freeze, full current inventories and all older controls intact. Requalify every changed candidate identity and the final integrated tree.
