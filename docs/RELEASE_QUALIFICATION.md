# Release qualification inventory (1.0.0-rc.1 candidate)

These inventories, restrictions and commands describe the recorded 1.x candidate. For 2.0, use the [alpha.10 release checklist](ALPHA10_RELEASE_CHECKLIST.md) and [hosted qualification guide](../verification/epochs/README.md#hosted-production-qualification-v1).

The selected finite mathematics implementation is frozen. The current qualification procedure covers the full technical workflow and consumer documentation/package checks; independent review and release admission are separate. The authoritative release checklist is [BUILD_PLAN v1.3](BUILD_PLAN.md), section 8.

## Current-candidate review packet

- [API inventory](../verification/api_inventory.json): source-authored declarations, grouped type members and explicit/derived trait implementations; exact audited file blob identities.
- [API and resource inventory](API.md): representation, caller storage, failure behavior, public symbol mapping and review boundary.
- [Operation registry](../verification/module_contracts.json), [source registry](../verification/theorem_map.json), [negative controls](../verification/counterexamples.json) and [required gates](../verification/acceptance_gates.json): the existing REKG-Lite authority. These remain separate from the API census and measurement data.
- [Benchmark protocol](PERFORMANCE.md): supplementary independent correctness examples and actual host measurement procedure.
- Current CI artifacts: structural graph and digest, actual job outcome inventory, benchmark record, and per-contract `qualification-inventory.json` in the outcome artifact. The latter is produced by [qualification_inventory.py](../verification/qualification_inventory.py) from the exact checked tree, graph digest and actual preceding job outcomes. It includes required review and check locators, reference IDs, negative-control records and job context for each selected contract and global gate.

The generated inventory deliberately marks primary automated entries `UNAUTHENTICATED_JOB_CONTEXT`, downstream entries `DOWNSTREAM_PENDING`, human checks `REVIEW_PENDING`, and release `BLOCKED` / `NOT_AUTHENTICATED`. A job conclusion is coarse evidence, not proof that each mapped case/check has been independently reconciled. No receipt is fabricated. It is necessary to review actual logs and artifacts for the current attempt, confirm their coverage and authenticity, and obtain the independent review. The original offline receipt validator and outcome reporting remain fail-closed. A green benchmark is not release authorization.

## Admission boundaries

| Gate level | Required evidence | Current release-candidate disposition |
|---|---|---|
| E0 | Domain and specification review | Operation contracts available; review pending |
| E1 | Pinned source and mathematical specialization | Anchors and local arguments available; review pending |
| E2 | Representation, indexing, mutation and resource review | Contracts and source census available; independent review pending |
| E3 | Exact normal/optimized reference and Rust fixture records | Require current candidate run and case reconciliation |
| E4 | Negative controls | Require current candidate run and test reconciliation |
| E5 | Current multi-platform tests and repository policy | Require current candidate and integrated run; compile-only target separately labeled |
| E6 | Independent reproduction, API coverage, provenance/license and explicit release authorization | Not authenticated; review pending |

A complete selected module inventory is not a complete scientific or release proof. The source census and the separate pinned Rustdoc JSON inspection/typed consumer probes provide different technical evidence; none is a complete compiler correctness proof or independent review. Compiler-derived blanket/auto traits, ABI, layout, debug text and stable hash digests are not individually promised by the pre-release API. Any changes to the proposed stable scope, representation or semantics require explicit review and new evidence.

No optional integer Charges extension, analytic/source-specific module, interval-valued matrix certificate or general solver is admitted. Release admission must record disposition of all deferred operations in the audited plan and must verify actual provenance, license and notices, crate-name availability and owner authorization. `publish = false` is unchanged. No release tag or publication is authorized by this increment.

## Exact candidate scope and replay reconciliation

The [release scope](../verification/release_scope.json) freezes the selected mathematical and public-interface files at the merged v0.9 basis. The [replay tool](../verification/reconcile_evidence.py) validates that scope against the current tracked bytes and existing graph and API inventories. It adds no release-admission authority. The independent-review procedure and [admission checklist](RELEASE_CHECKLIST.md) remain pending; [excluded operations](DEFERRED_OPERATIONS.md) are explicitly out of scope.

Frozen identities refer to exact Git blob bytes, not to newline-normalized working-tree text. The repository's `.gitattributes` pins the protected text formats, including the extensionless `LICENSE` and `NOTICE`, to LF on every checkout. The evidence-control suite reconstructs all frozen paths in a temporary Git index and materializes them with `core.autocrlf=true` to check their raw byte identities. Use a fresh checkout honoring these attributes for reproduction; do not modify a frozen hash or normalize a mismatched file in the evidence checker.

The workflow retains the original parallel all-target debug/release and reference checks. It additionally records two Python reference lanes and six Rust replay lanes, one per host and profile. Each Rust replay invokes each of the six mapped integration-test targets separately with one test thread. This avoids ambiguous interleaving when assigning a case marker to its owning test. Every command must exit successfully. The checker matches all 279 exact case identifiers, the actual owning test name and target, complete successful libtest totals and all 65 mapped negative-control records (35 distinct named tests) in each Rust lane. The original and replay logs are distinct executions: do not count the whole combined job log as one fixture run. The ten supplemental benchmark references and actual benchmark artifact remain separately required. Log digests cover the decoded UTF-8 text retained in the JSON, not independently downloaded archive bytes.

Obtain the replay artifacts and original `run-outcomes.json` for the same run and attempt directly from the CI provider, independently verify their provenance, and extract the eight lane JSON files plus the outcome file into an otherwise empty directory. Check out the exact tested commit (the synthetic PR merge commit for a PR run, or the actual integrated commit for a push run), with a clean working tree. Use:

```sh
python3 -B verification/reconcile_evidence.py scope
python3 -B verification/reconcile_evidence.py reconcile --directory /path/to/replay-files --run-id RUN_ID --attempt ATTEMPT
```

Use actual integer run and attempt identifiers in place of the placeholders. The tool checks the exact checkout identity, graph digest, all eight expected lane labels and commands, log digest consistency, case/test ownership and counts, and matching preceding job outcomes. A partial or mixed-attempt bundle is rejected. The outcome reporter does not attest itself: independently check the evidence-report job, all required step results and actual artifact identities as part of E5. The standalone reconciliation report, even with coverage `STRUCTURALLY_RECONCILED`, is always `NOT_AUTHENTICATED`, `BLOCKED` and publication unauthorized. A local JSON file can be fabricated; its shape or matching hash alone is not proof of origin. Archive independently authenticated references and review findings separately. The complete RC run, independent reproduction, source/license review, name availability and release authorization are required before admission.
## Archive-level review

Use the [offline archive intake utility](../verification/review_bundle.py) from the reviewed assurance revision with the exact tested checkout supplied separately. See the [adversarial audit and reproduction instructions](ADVERSARIAL_AUDIT.md). This verifies the archive bytes against independently obtained provider metadata before invoking the historical checker, rather than treating extracted JSON files alone as sufficient provenance. It does not replace independent review or generate an authenticated receipt.

## Complete hosted technical qualification

See [complete qualification](COMPLETE_QUALIFICATION.md) for the downstream archive-to-checkout verification, compiler-derived public interface, external consumer matrix, isolated reproduction and final evidence join. The original seven archives and five-job predecessor report remain distinct from the downstream layer. A successful final technical report is not an authenticated admission receipt.

## Consumer documentation and package evidence

The complete workflow includes the [consumer documentation contract](COMPLETE_QUALIFICATION.md#consumer-package-and-docs) and exact 18-recipe inventory. The original source and fixture replay remains mandatory. The final join requires each consumer profile to record the exact documentation source and stdout digests and the inspected local Cargo archive inventory. A successful package check is not a publication receipt or a human usability review.
