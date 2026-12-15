# Alpha.4 release checklist

Use the [alpha.4 manifest](../verification/release-packages-alpha4.json) and the final protected `main` revision for all twelve Rust packages. Installation examples on crates.io stay at [alpha.3](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.3) until publication and the registry smoke test succeed.

## Prepare one candidate

1. Freeze the source, guides and release records. Save the full commit and tree IDs. Run the [component checks](../INTEGRATED-BUILD.md) and [verification regressions](../CONTRIBUTING.md#check-verification-regressions) with full Git history. Check all twelve manifests and both helper locks. Build and test the private runtime and Python wheel separately.
2. Run [staging](../.github/workflows/profile-packages.yml) for the final commit. Keep its exact run ID, attempt and provider digest. Compare the summary and `alpha4-dry-run.json` with the [local rehearsal](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate). Review the three host results, twelve archive sizes, SHA-256 values, packaged lockfiles and dependency order.
3. Run [production qualification](../.github/workflows/production-qualification.yml) with the [independently reviewed verifier, external approval and predecessor](../verification/epochs/README.md#hosted-production-qualification-v1). Record the successful run and attempt. The protected verifier revision may differ from the candidate. Verify the candidate commit and tree in the final report and compare its core package size and digest against staging.
4. Dispatch [research integration](../.github/workflows/research-integration.yml) manually at the exact candidate, supplying `candidate`, `staging_run` and `staging_attempt`. Record the successful run and attempt. Check every required case and refusal, the exact archive identities and the source, policy and evidence digests in `integration.json`. A scheduled or PR run cannot supply this receipt.
5. Collect attributable [independent review findings](END_TO_END.md#4-determine-what-qualifies-for-release) for this candidate and evidence (E6). Obtain the owner's explicit decision on the twelve packages and three attempts. A successful technical run grants no publication authority. A new staging attempt also needs a fresh integration run. A changed candidate needs all three runs again.

## Review the manual publisher

The [publisher workflow](../.github/workflows/publish-crates.yml) accepts the following inputs. Run it only on the approved protected `main` revision.

| Inputs | Review |
|---|---|
| `candidate` | Exact full commit ID matching the workflow revision |
| `staging_run`, `staging_attempt` | Reconciled package run for this candidate |
| `qualification_run`, `qualification_attempt` | Independent bounded-core evidence for this candidate |
| `integration_run`, `integration_attempt` | Full manual replay on this candidate and exact staging attempt |
| `release_approved` | Owner confirmation after independent review, default false |

The [publisher](../verification/publish_crates.py) checks provider run, job and artifact identities, verifies downloaded ZIP digests, replays the release manifest and checks the integration receipt before upload. The tag job repeats the gate on its own runner. If any check fails, investigate before retrying. An existing registry version must have the approved checksum. A conflicting package version requires a new release. Preserve the recorded attempts and archive checksums.

## Check the delivered release

Confirm the registry-only consumer, both installed commands, all twelve docs.rs pages, the matching immutable tag and prerelease. Update registry examples only after these checks. Keep tagged evidence and historical installation instructions reproducible. The private Node runtime and Python SDK have separate distribution procedures.
