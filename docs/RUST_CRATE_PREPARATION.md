# Rust crate preparation

The `2.0.0-alpha.4` candidate stages the same twelve Rust packages as alpha.3 and adds an [integration check](ALPHA4_RELEASE_CHECKLIST.md) for the staged artifacts. [Analytic core](../companions/analytic-core/README.md) also installs the `analytic-core` CLI for finite Fourier, rank and scalar checks. [Discovery, theorems and accumulation](MATHEMATICAL_COMPANIONS.md) let applications derive, verify and reuse recurrences.

| What you want to test | Procedure | Evidence |
| --- | --- | --- |
| Source APIs and examples | [Test all twelve packages](../INTEGRATED-BUILD.md#test-all-twelve-rust-packages) | Cargo tests and doctests from each manifest |
| What a consumer receives | [Audit a clean checkout](#reproduce-the-local-archive-audit) | Twelve archives, two installed commands and an external Rust application on one host |
| Whether the same revision produced matching artifacts | [Review the hosted candidate](#review-a-hosted-candidate) | Reconciled archives and a replay for one run and attempt on three hosts |

These checks require no registry credentials. The [release status](RELEASE_STATUS.md#what-has-been-tested) identifies the tested source and the limits of each result.

## Package order and dependencies

The [alpha.4 release manifest](../verification/release-packages-alpha4.json) stages the packages in the order below. Each link opens the package's Cargo manifest. The core package is `riemann-encabulator-2`. The remaining names are suffixes after `riemann-encabulator-2-`.

| Package | Direct dependencies within this release |
| --- | --- |
| [Core](../Cargo.toml) | None |
| [integer-lattice](../profiles/integer-lattice/Cargo.toml) | None |
| [arbitrary-precision](../profiles/arbitrary-precision/Cargo.toml) | None |
| [exact-complex](../profiles/exact-complex/Cargo.toml) | Core |
| [finite-combinatorics](../profiles/finite-combinatorics/Cargo.toml) | Core |
| [multivariate](../profiles/multivariate/Cargo.toml) | Core and `integer-lattice` |
| [validated-real](../profiles/validated-real/Cargo.toml) | Core |
| [proof-verifier](../companions/proof-verifier/Cargo.toml) | None |
| [analytic-core](../companions/analytic-core/Cargo.toml) | None |
| [discovery](../companions/discovery/rust/Cargo.toml) | None |
| [theorems](../companions/theorems/Cargo.toml) | None |
| [accumulation](../companions/accumulation/Cargo.toml) | None |

Four profiles depend on the core. Their checkout manifests use local paths and pin each internal dependency to `=2.0.0-alpha.4`. Cargo removes the paths when packaging and retains the exact versions. The offline replay therefore stages the core before those four profiles and `integer-lattice` before `multivariate`.

## Prepare and verify

Only `arbitrary-precision` and `proof-verifier` require third-party crates. Fetch both sets of locked dependencies. Their lockfiles select different versions of `num-integer` and `autocfg`, so the [replay](../verification/replay_profile_packages.py) uses a separate Cargo directory source for the verifier.

The two replay commands exercise different artifacts.

- [Mathematical replay](../verification/replay_mathematical_companions.py) runs the three libraries' own tests, checks 50 supplied laws and their altered controls, and runs an example twice to reload a snapshot. It also checks that a truncated snapshot fails to load.
- [Package replay](../verification/replay_profile_packages.py) builds twelve archives with Cargo 1.85.1, records the commit and checksums, and tests both installed commands. The isolated application imports the six profiles, analytical library and three mathematical companions. It resolves the core through four dependent profiles. Both the application and the installed `analytic-core` command exercise all four analytical operations.

Both replays run the [three-system recurrence example](../verification/mathematical_consumer.rs). The runner checks the source data against the [study checksums](../research/accumulation/bank/BANK.sha256) before generating the consumer. Study data stays outside the crates. The hosted comparison checks the digest of the complete generated source, including the selected cases.

## Reproduce the local archive audit

Start at a clean candidate commit with Git, Python 3.12, rustup and a host linker. Run from the repository root in Bash. On Windows with Git Bash, use `python` if that is the Python 3 command and preserve LF line endings when checking out the source. Skip the installation and fetch steps if both toolchains, the embedded target and the locked dependencies are already available.

~~~sh
set -eu
changes=$(git status --porcelain --untracked-files=all)
if [ -n "$changes" ]; then
  printf 'Start from a clean checkout. Git reports these changes.\n%s\n' "$changes" >&2
  exit 1
fi
work=$(mktemp -d)
commit=$(git rev-parse HEAD)
rustup toolchain install 1.85.0 --profile minimal
rustup toolchain install 1.85.1 --profile minimal --target thumbv7em-none-eabi
cargo +1.85.1 fetch --locked --manifest-path profiles/arbitrary-precision/Cargo.toml
cargo +1.85.1 fetch --locked --manifest-path companions/proof-verifier/Cargo.toml
python3 -B verification/replay_profile_packages.py --check-manifest
python3 -B verification/replay_mathematical_companions.py
python3 -B verification/replay_profile_packages.py --out "$work/archives"
python3 -B verification/rehearse_alpha2.py --local --artifacts "$work/archives" --commit "$commit" > "$work/audit.json"
printf 'Archive audit for %s saved in %s/audit.json\n' "$commit" "$work"
~~~

The existing `rehearse_alpha2.py` entry point retains its historical filename; this checkout targets alpha.4 and emits alpha.4-specific reports. The runner expects exactly twelve `.crate` files, `consumer.Cargo.lock`, `footprint.json` and `replay.json` in `$work/archives`. Keep `audit.json` outside that directory. It reports the commit, tree, checksums and dependency order. The consumer uses Rust 1.85.0 in debug and 1.85.1 in release. The embedded target covers the core and all profiles except `arbitrary-precision`.

The local command audits one of the three [supported hosts](../verification/reconcile_profile_packages.py). Its `encabulator-alpha4-local-audit-v1` report grants no publication authority. The hosted [staging workflow](../.github/workflows/profile-packages.yml) requires matching archives from all three hosts before it creates the reconciliation report. A merge commit requires fresh archives.

## Review a hosted candidate

Use the [staging workflow](../.github/workflows/profile-packages.yml) for the final commit on protected `main`. Record its full commit ID, numeric run ID and attempt. Verify all five jobs on the same attempt, including the manifest check, the Linux, Windows and Intel macOS builds and the comparison job. Download the matching `optional-profile-summary-<commit>-<run>-<attempt>` artifact, verify its digest against the run and extract it to a new directory.

From a clean checkout of that same commit, set `summary` to the absolute path of the extracted directory and `run` and `attempt` to the two identifiers. Keep the downloaded files unchanged.

~~~sh
set -eu
commit=$(git rev-parse HEAD)
review=$(mktemp -d)
python3 -B verification/rehearse_alpha2.py \
  --artifacts "$summary" --commit "$commit" --run "$run" --attempt "$attempt" \
  > "$review/replay.json"
cmp "$summary/alpha4-dry-run.json" "$review/replay.json"
~~~

The comparison should succeed silently. The replay reads `profile-package-summary.json`, checks each archive against the checkout and lists all twelve packages in dependency order. A successful dry run reports `"publicationAuthorized": false`. It establishes agreement with the supplied summary. The reviewer must independently authenticate the run and its artifacts.

## Before changing the registry instructions

1. **Freeze the reviewed files.** The [core manifest](../Cargo.toml) ships the README, changelog and selected guides. Changing a guide can change the package bytes. Even when the tree stays identical, Cargo embeds the new commit in every archive. Stage the final commit again after a merge.
2. **Qualify that revision.** Follow the [production procedure](../verification/epochs/README.md#hosted-production-qualification-v1) with a protected verifier and independently authenticated scope approval. Keep the resulting bounded-core evidence separate from the twelve-package comparison.
3. **Review the publisher.** Check the [manual workflow](../.github/workflows/publish-crates.yml) and [publisher](../verification/publish_crates.py) against the twelve-package manifest and the hosted rehearsal. All three runs must originate on `main`. Staging runs at the candidate commit. Qualification can run at a different approved verifier commit on protected `main`. Its final report must identify the candidate commit and tree, the reviewed run attempt and the exact staged core archive.
4. **Check the research integration attempt.** Run [research integration](../.github/workflows/research-integration.yml) manually at the same candidate with the exact staging ID and attempt. Inspect the case inventory, all twelve archive sizes and hashes and the source and policy digests in `integration.json`.
5. **Obtain a release decision.** Record the [independent review findings](END_TO_END.md#4-determine-what-qualifies-for-release) for the proposed tree (E6). The owner must authorize publication separately for the exact `candidate`, `staging_run`, `staging_attempt`, `qualification_run`, `qualification_attempt`, `integration_run` and `integration_attempt`. If any workflow is rerun, review the new attempt. The manual workflow can upload crates. Its `release_approved` input defaults to false and records the operator's confirmation of that decision.
6. **Verify the registry.** After an authorized upload and indexing, compare all twelve downloaded SHA-256 values with the approved archives. Test a new consumer using only registry dependencies, exercise both installed commands and inspect hosted Rustdoc. Record the immutable commit, run attempts, checksums and consumer results in the release record before switching the quick start.
