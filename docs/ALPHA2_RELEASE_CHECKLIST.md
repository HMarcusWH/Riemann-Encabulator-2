# Alpha.2 release checklist

**Published.** The [alpha.2 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.2) lists the twelve crate checksums from [`f8169b1`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/f8169b150b069919f16097961994059162c61d1e). [Alpha.2 introduced the three recurrence libraries and analytical checker](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f8169b150b069919f16097961994059162c61d1e/CHANGELOG.md).

For a new release, follow the [alpha.5 checklist](ALPHA5_RELEASE_CHECKLIST.md). It adds a manual research integration run tied to the exact staging attempt. The two-run procedure below belongs to alpha.2.

## Identify the candidate and evidence

Use the [original checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f8169b150b069919f16097961994059162c61d1e/docs/ALPHA2_RELEASE_CHECKLIST.md) and [manifest](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f8169b150b069919f16097961994059162c61d1e/verification/release-packages-alpha2.json) at the release commit. Compare the three-host package reconciliation and the independent bounded-core qualification with the commit, tree and archive digests in their reports. The [archive review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f8169b150b069919f16097961994059162c61d1e/docs/RUST_CRATE_PREPARATION.md#review-a-hosted-candidate) describes the checks on the staged bytes.

## Publish the reviewed packages

The [historical publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f8169b150b069919f16097961994059162c61d1e/.github/workflows/publish-crates.yml) accepted the protected commit, staging and qualification run IDs and attempt numbers, and the owner's confirmation following independent review. The [gate at that revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f8169b150b069919f16097961994059162c61d1e/verification/publish_crates.py) checked the archive and qualification evidence. The workflow exercised the registry consumer, both installed commands and all twelve docs.rs pages before creating the tag and prerelease.

## Update the installation guides after publication

To reproduce this release, pin the corresponding Rust dependencies to `=2.0.0-alpha.2` and keep the application's lockfile. Consult the [release status](RELEASE_STATUS.md) for the current registry and source versions. The Python SDK and private Node runtime have separate distribution paths.
