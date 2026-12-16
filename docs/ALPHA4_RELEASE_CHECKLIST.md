# Alpha.4 release checklist

**Published on 16 December 2026.** The [release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.4) lists the twelve package checksums and commit [`b2b979a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/b2b979a2404fc66a3c281906887bddf491bec16a). The [publication run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49690945892/attempts/1) verified the registry install, both commands and hosted Rust documentation.

[Alpha.4 source instructions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b2b979a2404fc66a3c281906887bddf491bec16a/docs/GETTING_STARTED.md#install-from-cratesio) · [Review the three attempts](RELEASE_STATUS.md#alpha4-release-evidence) · [Compare with alpha.3](RELEASE_STATUS.md#trying-alpha4-alongside-alpha3)

The steps below document the release procedure. To reproduce this release, use its tag. For a future release, collect new evidence for the proposed version and tree.

## Prepare one candidate

1. **Check the source and guides.** Follow the [component checks](../INTEGRATED-BUILD.md) and [verification regressions](../CONTRIBUTING.md#check-verification-regressions) with full Git history. Check all twelve manifests, both helper locks and the [links available to Cargo consumers](RUST_CRATE_PREPARATION.md#check-what-readers-receive). Build and test the private Node runtime and Python wheel separately.
2. **Freeze the revision.** From a clean checkout of the final protected `main`, record `git rev-parse HEAD 'HEAD^{tree}'`. Run the [local rehearsal](RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit) on that commit. Cargo records the commit inside each archive. Any new commit, including a documentation fix or merge, requires fresh evidence.
3. **Record three workflow attempts.** Retain each run ID, attempt number, workflow commit, provider artifact digest and the reports below. The latest attempt of each selected run on `main` must have succeeded.

| Run | Evidence to inspect | What must match |
| --- | --- | --- |
| [Package staging](../.github/workflows/profile-packages.yml) on push or manual dispatch | [Rehearsal](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate), `profile-package-summary.json`, `profile-package-footprints.json`, `alpha4-dry-run.json` and twelve archives | Linux, Windows and Intel macOS agree on the candidate, package bytes, lockfiles and dependency order. |
| [Production qualification](../.github/workflows/production-qualification.yml) by manual dispatch | [Reviewed verifier, external approval and predecessor](../verification/epochs/README.md#hosted-production-qualification-v1) and `production-final.json` | Check the candidate commit and tree, verified host digests, compiler recheck and staged core size and SHA-256. The protected verifier can run at a different approved commit on `main`. |
| [Research integration](../.github/workflows/research-integration.yml) by manual dispatch | Supply `candidate`, `staging_run` and `staging_attempt`. Inspect `integration.json` for `status` equal to `success`, all required cases and refusals, and source, policy and evidence digests. | Same candidate and tree, staging run and attempt, and all twelve package names, byte counts and SHA-256 values. A new staging attempt requires a new integration run. |

A pull request, push or scheduled research run produces a preview. The release workflow needs the manual replay against the selected archives. The [bounded-core rehearsal](../.github/workflows/production-rehearsal.yml) checks a proposed scope. Production qualification requires the independently approved scope.

## Review the manual publisher

Collect [independent review findings](END_TO_END.md#4-determine-what-qualifies-for-release) for the candidate and evidence (E6). Record the owner's explicit decision on the twelve packages and three attempts. A successful technical run grants no publication authority.

The [publisher workflow](../.github/workflows/publish-crates.yml) accepts the following inputs. Run it only on the approved protected `main` revision.

| Inputs | Review |
|---|---|
| `candidate` | Exact full commit ID matching the workflow revision |
| `staging_run`, `staging_attempt` | Reconciled package run for this candidate |
| `qualification_run`, `qualification_attempt` | Independent bounded-core evidence for this candidate |
| `integration_run`, `integration_attempt` | Full manual replay on this candidate and exact staging attempt |
| `release_approved` | Owner confirmation after independent review, default false |

The [publisher](../verification/publish_crates.py) checks run, job and artifact identities, verifies downloaded ZIP digests, replays the release manifest and checks the integration report. It compares each Cargo dry run to the reviewed bytes before upload in dependency order. The tag job repeats the evidence checks on its own runner.

If publication stops midway, compare each uploaded version with the reviewed checksum before retrying. The publisher accepts an existing version only when its checksum matches and it has not been yanked. A conflicting package version requires a new release.

## Check the delivered release

- Confirm that the registry-only consumer resolves the twelve approved checksums and runs both core generations alongside the verifier. Inspect the results for `encabulator-proof-verifier`, `analytic-core` and the twelve versioned docs.rs pages.
- Check that `v2.0.0-alpha.4` points to the candidate and that the GitHub prerelease lists all twelve SHA-256 values and the three reviewed attempts.
- Keep installation instructions, profile and companion guides, changelog, [release status](RELEASE_STATUS.md) and [documentation tests](../verification/test_docs.py) aligned with the verified release. Retain the historical reproduction paths. The Rust publisher leaves npm and PyPI untouched.
