# Rust crate preparation

The `2.0.0-alpha.2` candidate updates the eight packages published at `2.0.0-alpha.1` and adds four independent host packages. One combines the `analytic_core` library and `analytic-core` CLI. The other three support [recurrence discovery, verification and reuse](MATHEMATICAL_COMPANIONS.md). The checker verifies trace-rank and scalar compression inequalities, decides supported finite Fourier gaps and computes the aggregate minimum rank. The Python analytical companion handles source binding and full analytical receipts.

Use the [local audit](#reproduce-the-local-archive-audit) to test a checkout or [review a hosted candidate](#review-a-hosted-candidate) to reproduce the three-host report. Both procedures run without registry credentials and leave publication pending. For installation, see [release status](RELEASE_STATUS.md).

## Package order and dependencies

The [alpha.2 release manifest](../verification/release-packages-alpha2.json) stages the packages in the order below. Each link opens the package's Cargo manifest. The core package is `riemann-encabulator-2`. The remaining names are suffixes after `riemann-encabulator-2-`.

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

Four profiles depend on the core. Their checkout manifests use local paths and pin each internal dependency to `=2.0.0-alpha.2`. Cargo removes the paths when packaging and retains the exact versions. The offline replay therefore stages the core before those four profiles and `integer-lattice` before `multivariate`.

## Prepare and verify

Only `arbitrary-precision` and `proof-verifier` require third-party crates. Fetch both sets of locked dependencies. Their lockfiles select different versions of `num-integer` and `autocfg`, so the [replay](../verification/replay_profile_packages.py) uses a separate Cargo directory source for the verifier.

The replay packages all twelve crates with Cargo 1.85.1 and records each archive's checksum and Git commit. It installs and exercises both CLIs, then runs an isolated Rust application against the six profiles, the analytical library and the three mathematical companions. The application resolves the core through the four dependent profiles. It runs the [recurrence example](../verification/mathematical_consumer.rs) against the staged libraries. The [replay script](../verification/replay_mathematical_companions.py) binds three cases from the study to the consumer source after checking the data files against their SHA-256 values. Both the installed `analytic-core` CLI and the application exercise all four analytical operations. See the [integrated verification instructions](../INTEGRATED-BUILD.md) for the analytical tests and native fixtures.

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

The runner expects exactly twelve `.crate` files, `consumer.Cargo.lock`, `footprint.json` and `replay.json` in `$work/archives`. Keep `audit.json` outside that directory. It reports the commit, tree, checksums and dependency order. The consumer uses Rust 1.85.0 in debug and 1.85.1 in release. The embedded target covers the core and all profiles except `arbitrary-precision`.

The local command audits one of the three [supported hosts](../verification/reconcile_profile_packages.py). Its `encabulator-alpha2-local-audit-v1` report grants no publication authority. The hosted [staging workflow](../.github/workflows/profile-packages.yml) requires matching archives from all three hosts before it creates the reconciliation report. A merge commit requires fresh archives.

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
cmp "$summary/alpha2-dry-run.json" "$review/replay.json"
~~~

The comparison should succeed silently. The replay reads `profile-package-summary.json`, checks each archive against the checkout and lists all twelve packages in dependency order. A successful dry run reports `"publicationAuthorized": false`. It establishes agreement with the supplied summary. The reviewer must independently authenticate the run and its artifacts.

## Before changing the registry instructions

1. **Freeze the reviewed files.** The [core manifest](../Cargo.toml) ships the README, changelog and selected guides. Changing a guide can change the package bytes. Even when the tree stays identical, Cargo embeds the new commit in every archive. Stage the final commit again after a merge.
2. **Qualify that revision.** Follow the [production procedure](../verification/epochs/README.md#hosted-production-qualification-v1) with a protected verifier and independently authenticated scope approval. Keep the resulting bounded-core evidence separate from the twelve-package comparison.
3. **Review the publisher.** Check the [manual workflow](../.github/workflows/publish-crates.yml) and [publisher](../verification/publish_crates.py) against the twelve-package manifest and the hosted rehearsal. Both staging and qualification runs must originate on `main`. Staging runs at the candidate commit. Qualification can run at a different approved verifier commit on protected `main`. Its final report must identify the candidate commit and tree, the reviewed run attempt and the exact staged core archive.
4. **Obtain a release decision.** Record the [independent review findings](END_TO_END.md#4-determine-what-qualifies-for-release) for the proposed tree (E6). The owner must authorize publication separately for the exact `candidate`, `staging_run`, `staging_attempt`, `qualification_run` and `qualification_attempt`. If either workflow is rerun, review the new attempt. The manual workflow can upload crates. Its `release_approved` input defaults to false and records the operator's confirmation of that decision.
5. **Verify the registry.** After an authorized upload and indexing, compare all twelve downloaded SHA-256 values with the approved archives. Test a new consumer using only registry dependencies, exercise both installed commands and inspect hosted Rustdoc. Record the immutable commit, run attempts, checksums and consumer results in the release record before switching the quick start.
