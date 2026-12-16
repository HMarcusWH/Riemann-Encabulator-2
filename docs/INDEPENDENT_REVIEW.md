# Independent release-candidate review

This is the historical 1.x review template. For the [published alpha.4 evidence](RELEASE_STATUS.md#alpha4-release-evidence) and future 2.0 reviews, use the [production epoch procedure](../verification/epochs/README.md#hosted-production-qualification-v1).

**Status: independent review pending.** This is a procedure and record template, not a completed review or an attestation by the implementation author. Review the exact checked commit, not a moving branch or a historical green run.

## Reproduction

1. Select an exact candidate commit and tree. Record both Git object identities, the package version, graph digest, CI run/attempt, toolchain, platform and review date. Verify a clean checkout and the independently obtained source and artifact identities.
2. Read [API.md](API.md), [SPEC.md](SPEC.md), [NUMERICS.md](NUMERICS.md), [LIMITATIONS.md](LIMITATIONS.md), [DEFERRED_OPERATIONS.md](DEFERRED_OPERATIONS.md) and the actual source and contract registries. Compare the frozen file inventory to the exact candidate. Treat a source census as a review aid, not a compiler-complete inventory.
3. Reproduce normal and optimized reference checks, Rust debug/release tests on the claimed platforms, minimum supported compiler, documentation, formatting, lint, package staging, graph validation and graph reproducibility using the current workflow's commands. Distinguish bare-metal compile-only evidence from execution evidence.
4. Independently review the finite mathematical premises and checked arithmetic, shape/indexing, workspace and failure behavior. Examine the pinned source declarations where used. The source identity audit alone is not a proof of the theorem or of Rust correctness.
5. Independently download the complete fourteen output ZIPs for the same exact CI run and attempt, including the primary archives containing the eight replay JSON files and original outcome record. Validate their origin and archive digests independently. Retain the downstream records and the final reporter separately. Follow the [reconciliation procedure](RELEASE_QUALIFICATION.md). Inspect the actual step outcomes, benchmark records and artifact upload receipts; the reporting job does not attest itself. Check the 279 case IDs in each reference/host profile and the 65 mapped controls in each host profile (35 distinct named control tests). Reject missing, skipped, duplicated, stale, failed or ambiguous results.
6. Record an explicit disposition for each selected contract and each global gate. Attach exact references to findings and evidence; do not accept a blanket checkmark. Reopen the review for every changed candidate identity.

## Review record (blank until independently completed)

| Field | Required reviewer input |
| --- | --- |
| Reviewer identity and independence | Pending |
| Review date and scope | Pending |
| Checked repository, commit and tree | Pending |
| Graph SHA-256 | Pending |
| Run ID and run attempt | Pending |
| Toolchain and reproduced targets | Pending |
| Independently obtained artifact references and digests | Pending |
| Contract-by-contract E0–E6 findings and dispositions | Pending |
| Global gate findings and unresolved limitations | Pending |
| API, ownership, license and notice review | Pending |
| Final reviewer decision and attributable signed review reference | Pending |

The owner must separately confirm release authorization, crate-name availability and publication eligibility. This review procedure, automated evidence capture and structural reconciliation cannot approve on their own. `publish = false` remains in force. A stable version change is a different candidate and requires fresh evidence.

## Expanded technical reproduction

The [complete qualification workflow](COMPLETE_QUALIFICATION.md) automates the technical portion of reproduction. Independently obtain all fourteen output ZIPs for the chosen successful full run and verify the actual thirteen job conclusions, including the final reporter. Inspect compiler-derived signature/lifetime metadata, the external consumer probes, deterministic replay and source identities. A provider-confirmed technical report is not a substitute for the independent review record above.

## Cold-start usability review

Ask a reader unfamiliar with the research and internal qualification workflow to follow the exact candidate's consumer documentation, without author guidance. Record the actual platform, package/source identity, Rust version, linker, time and difficulties. The reproducible onboarding pin in the public guide is a historical tested baseline; substitute the exact candidate commit from the external qualification record in each route before reviewing a different candidate. Do not use a historical green run to qualify a later source. The reader should:

1. Identify the library's purpose and unpublished candidate status. Exercise both documented acquisition routes in separate clean consumer directories: local pinned checkout/path dependency, and exact pinned Git dependency with online acquisition before offline locked execution. Record actual source commit, version, dependency resolution, cache/preprovisioning state and lockfile for each. Obtain the exact fraction result 5/6 on both routes; verify the checkout and resolved Git source independently.
2. Find and run a rational matrix or certificate recipe, interpret the result, and correctly distinguish an inconclusive certificate from a refutation.
3. Identify the exact caller-owned workspace and rejection semantics, exercise runtime-sized hosted storage or the core-compatible caller-buffer example, then deliberately trigger both a documented invalid input and a representational overflow. Distinguish allocation failure, mathematical error, inconclusive evidence and a rejected supplied equality. Confirm that no partially written result is accepted.
4. Locate the API declaration, mathematical contract and appropriate pinned Lean declaration or independent local justification for the chosen operation.
5. Find the license, attribution, numerical and secret-data limitations, the exact qualification evidence and independent admission status.

| Field | Reviewer record |
| --- | --- |
| Reader, date and independence from document author | Pending |
| Source/package, platform/linker and exact toolchain identity | Pending |
| Local-path acquisition, commit/lockfile and first output | Pending |
| Pinned Git acquisition, resolved source/lockfile and offline first output | Pending |
| Fresh/cached acquisition conditions and time | Pending |
| Second recipe, result and error interpretation | Pending |
| Workspace and proof-navigation observations | Pending |
| Broken or ambiguous steps and remediation | Pending |
| Usability disposition and attributable review reference | Pending |

Automated compilation of the canonical snippets is not a substitute for this human navigation test, and this test is not a substitute for E0–E6 mathematical and implementation review. The existing consumer CI stages an actual Cargo package and tests a separate path-dependent consumer; it does not by itself replay the complete documented clone or network Git-dependency acquisition journey. The offline documentation checker validates command/pin consistency, not live link availability or the provenance of the remote objects. Record direct external verification and both cold-start journeys rather than upgrading an automated pass into a human receipt.
