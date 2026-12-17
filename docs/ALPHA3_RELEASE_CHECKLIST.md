# Alpha.3 release checklist

**Published.** The [alpha.3 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.3) lists the twelve crate checksums from [`c30854a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/c30854aaafbf9f6f29304fc752734cf9ab77c053). The [alpha.3 publication run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49441175481) followed the proof verifier dependency update.

For a new release, follow the [alpha.6 checklist](ALPHA6_RELEASE_CHECKLIST.md). It adds a manual research integration run tied to the exact staging attempt. The two-run procedure below belongs to alpha.3.

## Identify the candidate and evidence

Use the [original checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c30854aaafbf9f6f29304fc752734cf9ab77c053/docs/ALPHA3_RELEASE_CHECKLIST.md) and [manifest](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c30854aaafbf9f6f29304fc752734cf9ab77c053/verification/release-packages-alpha3.json) at the release commit. Compare the three-host package reconciliation and the independent bounded-core qualification with the commit, tree and archive digests in their reports. The [archive review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c30854aaafbf9f6f29304fc752734cf9ab77c053/docs/RUST_CRATE_PREPARATION.md#review-a-hosted-candidate) describes the checks on the staged bytes.

## Publish the reviewed packages

The [historical publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c30854aaafbf9f6f29304fc752734cf9ab77c053/.github/workflows/publish-crates.yml) accepted the protected commit, staging and qualification run IDs and attempt numbers, and the owner's confirmation following independent review. The [gate at that revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c30854aaafbf9f6f29304fc752734cf9ab77c053/verification/publish_crates.py) checked the archive and qualification evidence. The workflow exercised the registry consumer, both installed commands and all twelve docs.rs pages before creating the tag and prerelease.

## Update the installation guides after publication

To reproduce this release, pin the corresponding Rust dependencies to `=2.0.0-alpha.3` and keep the application's lockfile. Consult the [release status](RELEASE_STATUS.md) for the current registry and source versions. The Python SDK and private Node runtime have separate distribution paths.
