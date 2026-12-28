# 1.0 release admission checklist

This page preserves the original 1.x candidate's decision at that checkpoint. The [1.x publication record](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/47130984469) documents the later registry release. For the successor, see [release status](RELEASE_STATUS.md), the [alpha.10 checklist](ALPHA10_RELEASE_CHECKLIST.md) and the [production epoch procedure](../verification/epochs/README.md#hosted-production-qualification-v1).

Candidate version: `1.0.0-rc.1`. Status: **BLOCKED / NOT_AUTHENTICATED**. This is a development checklist derived from section 8 of [BUILD_PLAN v1.3](BUILD_PLAN.md), not a completion receipt. The [frozen scope](../verification/release_scope.json) identifies the proposed interface and mathematical bytes. The final candidate identity and review records must be bound externally; this document cannot self-bind to its own future commit hash.

| Requirement | Candidate preparation | Admission evidence still required |
| --- | --- | --- |
| All selected operations have reviewed mathematical/representation contracts | 63 implemented contracts retained | Independent E0–E2 dispositions |
| Source relationships and actual assumptions preserved | 31 source records retained; upstream identities rechecked | Independent source/theorem/bridge review |
| Exact numerical reference cases and controls | 279 cases and 65 controls retained; per-lane replay procedure added | Actual current-attempt case/test reconciliation and authentication |
| Dependency, unsafe, allocation and overflow policy | Existing zero-dependency `no_std` implementation frozen | Current policy and independent resource review |
| Resource and mutation obligations | Operation contracts and API inventory retained | Independent implementation review |
| Supported targets and minimum compiler | Existing Linux, Windows, macOS, Rust 1.85.0 and compile-only bare-metal checks retained | Current complete CI, target-specific reproduction |
| Format, lint, docs, package staging | Existing checks retained | Current successful run and artifact review |
| Evidence archive and graph reproducibility | Exact-source graph and replay records prepared by workflow | Current digests and independently authenticated complete records |
| Complete selected API | 161 source-authored entries retained | Independent actual exported-interface review; no ABI/layout promise |
| Deferred operations | Explicitly excluded; see [register](DEFERRED_OPERATIONS.md) | Reviewer confirms scope |
| Independent reproduction | [Procedure](INDEPENDENT_REVIEW.md) prepared | Human review and attributable reproduction record |
| Ownership, licensing and notices | Apache-2.0 retained; pinned upstream notice read | Owner/reviewer verification |
| Crate-name availability and publication authorization | Not confirmed; publication disabled | Fresh registry availability check and separate explicit owner authorization |

No checkbox in an authored document or structurally reconciled record counts as authentication. Do not tag, publish, claim stable API admission or change `publish` based only on CI. A final version or source change requires a new exact candidate and fresh qualification.

## Additional mandatory technical checks

The four additional E5 checks are described in [complete qualification](COMPLETE_QUALIFICATION.md). Require actual successful archive reconciliation (both Python modes), compiler-derived public API audit, external consumer debug/release execution on all three platforms, and isolated reproduction, plus actual completion of the final technical reporter. Do not treat an intermediate DOWNSTREAM_PENDING entry as a completed check. All independent review and authorization requirements above remain unchanged.

## Consumer package and documentation acceptance

Require the exact allowlisted local Cargo archive, safe inspection of actual members and payload bytes, packaged links, 18 canonical complete recipe programs on all three hosts and both profiles, and final reporter reconciliation of the six recipe inventories. Keep all original contract and control checks. Require the independent [cold-start usability review](INDEPENDENT_REVIEW.md#cold-start-usability-review) before final presentation acceptance. No documentation-only change inherits old candidate evidence or authorizes publication.

## Final usability and source freeze

The 1.0 polish retains every frozen file, the selected operation contracts, API inventory, reference/control inventories, original mathematical source pins, and the 18 canonical recipe IDs. Check the exact candidate diff and byte identities before admission. Confirm both onboarding routes reference one verified historical baseline, that its source contains the intended guides and that the cited qualification run matches its commit; the offline checker does not authenticate the remote objects. Independently exercise both acquisition routes at the exact reviewed candidate, as described in the cold-start procedure. A successful PR merge-commit run must not substitute for the fresh integrated main run. All 13 actual jobs and 14 output artifacts from the same completed attempt remain required; do not mix attempts. Complete the independent review and resolve legitimate findings. Moving to stable 1.0.0 will require a separately authorized version-bound policy and evidence migration; the polish does not change the manifest or publication policy.
