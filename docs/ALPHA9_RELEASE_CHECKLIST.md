# Alpha.9 release checklist

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.9) · [All twelve packages](RELEASE_STATUS.md#rust-packages) · [Manifest](../verification/release-packages-alpha9.json)

**[Alpha.9 shipped on 27 December 2026](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.9)** from [`d6bd63f7`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d6bd63f748196c6728807f4a00d954a2ed86b5ff). The [release record](RELEASE_STATUS.md#alpha9-release-evidence) links the three reviewed attempts and the [download checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/df326fbdfa7c08cd69c0b0d218846bb9b1c69b72/release-control/published-downloads.json). Use this checklist to reproduce the release. A subsequent upload requires a new version.

Use the [previous release](ALPHA8_RELEASE_CHECKLIST.md) for historical evidence. The release has two deliverables. The [manual publisher](../.github/workflows/publish-crates.yml) uploads twelve Rust packages. The [MCP workflow](../.github/workflows/mcp.yml) builds MCP 0.7.0 from its source archive, exercises the wheel and supplies a separate installer. The Python proof SDK and private Node runtime have their own versions.

Two crates change executable Rust code. Arbitrary precision gains [divided powers](../profiles/arbitrary-precision/src/divided_power.rs) and faster sparse checks. The verifier adds `negativeGramCoordinate`. Review the default policy, rule registry and verifier source hash separately. The [benchmark replay](../verification/measurements/alpha9/README.md) records the source used for measurements. Release evidence must bind to the final main commit.

## Check the MCP distribution

Build with `python -m build` from the repository root. Install the wheel with the extras for the selected backends and configure the native binaries as in the [MCP guide](../companions/mcp/README.md). Run `python -IB -m encabulator_mcp --check-full` and the full MCP tests with `MCP_REQUIRE_ALL_TOOLS=1` and `ENCABULATOR_STUDIES_ALL=1`. Confirm version 0.7.0 and all 154 tools. Check the versioned wheel and sdist, installer, SHA-256 manifest and a fresh install from the successful main run.

## Prepare one candidate

1. **Check the source and guides.** Follow the [component checks](../INTEGRATED-BUILD.md) and [verification regressions](../CONTRIBUTING.md#check-verification-regressions) with full Git history. Check all twelve manifests, both helper locks and the [links available to Cargo consumers](RUST_CRATE_PREPARATION.md#check-what-readers-receive). Pin the cross-package guides to a commit that already contains the candidate version before staging. The [documentation tests](../verification/test_docs.py) check all twelve pinned manifests, the registry guides and the SDK’s verifier command. Build and test the private Node runtime and Python wheel separately.
2. **Check the evidence on the candidate.** Run the `linear` tests in both build modes, the theorem and sparse replay tests and the three-verifier policy check, which needs Node.js 22 or later on `PATH`. [PR #34](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/34) preserved the four distinct commits used by the five integer-lattice profile records. B01 and B02 share a commit. The [evidence tests](../verification/test_evidence.py) check ancestry and compare each recorded source with both its original commit and the candidate. If the source changes, review and refresh the affected records. Run these checks from the repository root before staging.

   ```sh
   set -eu
   cargo +1.100.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked
   cargo +1.100.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked --release
   cargo +1.100.1 test --manifest-path companions/theorems/Cargo.toml --offline --locked
   cargo +1.100.1 build --manifest-path companions/proof-verifier/Cargo.toml --offline --locked --release
   python3 -B verification/check_linear_policy.py companions/proof-verifier/target/release/encabulator-proof-verifier
   python3 -B verification/test_sparse_linear.py
   python3 -B verification/test_check_linear_reduce.py
   python3 -B verification/test_bs9.py
   python3 -B verification/test_affine_support.py
   python3 -B verification/test_support_trace.py
   python3 -B verification/test_evidence.py
   for id in 01 02 03 04 05; do
       python3 -B "verification/b${id}_reference.py" --check
   done
   ```

3. **Freeze the revision.** From a clean checkout of the final protected `main`, record `git rev-parse HEAD 'HEAD^{tree}'`. Run the [local rehearsal](RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit) on that commit. Cargo records the commit inside each archive. Any new commit, including a documentation fix or merge, requires fresh evidence.
4. **Record three workflow attempts.** Retain each run ID, attempt number, workflow commit, provider artifact digest and the reports below. The latest attempt of each selected run on `main` must have succeeded.

| Run | Evidence to inspect | What must match |
| --- | --- | --- |
| [Package staging](../.github/workflows/profile-packages.yml) on push or manual dispatch | [Rehearsal](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate), `profile-package-summary.json`, `profile-package-footprints.json`, `alpha9-dry-run.json` and twelve archives | Linux, Windows and Intel macOS agree on the candidate, package bytes, lockfiles and dependency order. |
| [Production qualification](../.github/workflows/production-qualification.yml) by manual dispatch | [Reviewed verifier, external approval and predecessor](../verification/epochs/README.md#hosted-production-qualification-v1) and `production-final.json` | Check the candidate commit and tree, verified host digests, compiler recheck and staged core size and SHA-256. The protected verifier can run at a different approved commit on `main`. |
| [Research integration](../.github/workflows/research-integration.yml) by manual dispatch | Supply `candidate`, `staging_run` and `staging_attempt`. Inspect `integration.json` for `status` equal to `success`, all required cases and refusals, and source, policy and evidence digests. | Same candidate and tree, staging run and attempt, and all twelve package names, byte counts and SHA-256 values. A new staging attempt requires a new integration run. |

A pull request, push or scheduled research run produces a preview. The release workflow needs the manual replay against the selected archives. The [bounded-core rehearsal](../.github/workflows/production-rehearsal.yml) checks a proposed scope. Production qualification requires the independently approved scope.

## Review the manual publisher

Collect [independent review findings](END_TO_END.md#4-determine-what-qualifies-for-release) for the candidate and evidence (E6). Record the owner's explicit decision on the twelve packages and three attempts. A successful technical run grants no publication authority.

Finish the documentation before staging. Update each package’s `CRATE.md` for crates.io and `README.md` for GitHub. After merging, use the protected `main` commit for staging, technical review and research integration. A change to either file creates a new candidate and requires fresh evidence.

The [publisher workflow](../.github/workflows/publish-crates.yml) accepts the following inputs. Run it only on the approved protected `main` revision.

| Inputs | Review |
|---|---|
| `candidate` | Exact full commit ID matching the workflow revision |
| `staging_run`, `staging_attempt` | Reconciled package run for this candidate |
| `qualification_run`, `qualification_attempt` | Independent bounded-core evidence for this candidate |
| `integration_run`, `integration_attempt` | Full manual replay on this candidate and exact staging attempt |
| `release_approved` | Owner confirmation after independent review, default false |

The [publisher](../verification/publish_crates.py) checks run, job and artifact identities, verifies downloaded ZIP digests, replays the release manifest and checks the integration report. It opens all twelve archives before the first upload, checks both README files against Git and verifies that Cargo selects `CRATE.md`. The Actions summary lists each versioned registry link and the SHA-256 of the packaged page. The publisher checks the current `main` revision and compares each Cargo dry run with the reviewed bytes before upload in dependency order. The tag job repeats the evidence checks on its own runner.

If `main` advances before the first upload, stage and qualify the new revision. Never copy newer docs into a reviewed archive. After the core has been published, a retry of the original run can finish that exact release even if `main` has advanced.

If publication stops midway, compare each uploaded version with the reviewed checksum before retrying. The publisher accepts an existing version only when its checksum matches and it has not been yanked. A conflicting package version requires a new release.

## Check the delivered release

- Confirm that the registry-only consumer resolves the twelve approved checksums and runs both core generations alongside the verifier. Inspect the results for `encabulator-proof-verifier`, `analytic-core` and the twelve versioned docs.rs pages. Run `encabulator-proof-verifier linear-policy` from the published binary and confirm that docs.rs lists `certify_block_quotient` in the `linear` module.
- Check that `v2.0.0-alpha.9` points to the candidate and that the GitHub prerelease lists all twelve SHA-256 values and the three reviewed attempts.
- Keep installation instructions, profile and companion guides, changelog, [release status](RELEASE_STATUS.md) and [documentation tests](../verification/test_docs.py) aligned with the verified release. Retain the historical reproduction paths. The Rust publisher leaves npm and PyPI untouched.
- Confirm that the published guides still serve the version used by each archive. The [link checker](../verification/check_markdown_links.py) resolves paths and anchors at `GUIDE_REVISION`. Changing that pin after publication cannot update the links inside an existing crate. Keep historical measurements at their original commits.
