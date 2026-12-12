# Rust crate preparation

The `2.0.0-alpha.2` candidate updates the eight packages published at `2.0.0-alpha.1` and adds the `analytic_core` library and `analytic-core` CLI in a ninth package. The checker verifies trace-rank and scalar compression inequalities, decides supported finite Fourier gaps and computes the aggregate minimum rank. The Python analytical companion handles source binding and full analytical receipts.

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

Four profiles depend on the core. Their checkout manifests use local paths and pin each internal dependency to `=2.0.0-alpha.2`. Cargo removes the paths when packaging and retains the exact versions. The offline replay therefore stages the core before those four profiles and `integer-lattice` before `multivariate`.

## Prepare and verify

Only `arbitrary-precision` and `proof-verifier` require third-party crates. Fetch both sets of locked dependencies. Their lockfiles select different versions of `num-integer` and `autocfg`, so the [replay](../verification/replay_profile_packages.py) uses a separate Cargo directory source for the verifier.

The replay packages all nine crates with Cargo 1.85.1 and records each archive's checksum and Git commit. It installs and exercises both CLIs, then runs an isolated Rust application against the six profiles and the analytical library. The application resolves the core through the four dependent profiles. Both the installed `analytic-core` CLI and the application exercise all four analytical operations. See the [integrated verification instructions](../INTEGRATED-BUILD.md) for the analytical tests and native fixtures.

Publication requires hosted qualification of the candidate, authenticated archive checksums and verification of registry-only consumers after indexing. The existing publication workflow and release record apply only to alpha.1. [Release status](RELEASE_STATUS.md) · [Cargo package reference](https://doc.rust-lang.org/cargo/commands/cargo-package.html)

## Reproduce the local archive audit

Start at a clean candidate commit with Git, Python 3.12, Rust 1.85.0 and 1.85.1, and the 1.85.1 target `thumbv7em-none-eabi`. The two fetch steps can be omitted if the locked sources are cached. Run from the repository root in Bash. Keep the report outside the archive directory because the inventory is exact.

~~~sh
set -eu
work=$(mktemp -d)
commit=$(git rev-parse HEAD)
cargo +1.85.1 fetch --locked --manifest-path profiles/arbitrary-precision/Cargo.toml
cargo +1.85.1 fetch --locked --manifest-path companions/proof-verifier/Cargo.toml
python3 -B verification/replay_profile_packages.py --check-manifest
python3 -B verification/replay_profile_packages.py --out "$work/archives"
python3 -B verification/rehearse_alpha2.py --local --artifacts "$work/archives" --commit "$commit" > "$work/audit.json"
~~~

The output directory contains nine `.crate` files, `consumer.Cargo.lock`, `footprint.json` and `replay.json`. The separate `audit.json` reports the commit, tree, checksums and dependency order. The consumer uses Rust 1.85.0 in debug and 1.85.1 in release. The embedded target covers the core and all profiles except `arbitrary-precision`.

The local command audits one of the three [supported hosts](../verification/reconcile_profile_packages.py). Its `encabulator-alpha2-local-audit-v1` report grants no publication authority. The hosted [staging workflow](../.github/workflows/profile-packages.yml) requires matching archives from all three hosts before it creates the reconciliation report. A merge commit requires fresh archives.

## Review a hosted candidate

Use the [staging workflow](../.github/workflows/profile-packages.yml) for the final commit on `main`. Record its full commit ID, numeric run ID and attempt. Check that the Linux, Windows and macOS jobs and the comparison job all succeeded on that attempt. Download the matching `optional-profile-summary-<commit>-<run>-<attempt>` artifact and verify its identity against that run. Extract it to a new directory.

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

The comparison should succeed silently. The replay reads `profile-package-summary.json`, checks each archive against the checkout and lists all nine packages in dependency order. A successful dry run reports `"publicationAuthorized": false`. It establishes agreement with the supplied summary. The reviewer must independently authenticate the run and its artifacts.

## Before changing the registry instructions

1. **Freeze the reviewed files.** The [core manifest](../Cargo.toml) ships the README, changelog and selected guides. Changing a guide can change the package bytes. Even when the tree stays identical, Cargo embeds the new commit in every archive. Stage the final commit again after a merge.
2. **Qualify that revision.** Follow the [production procedure](../verification/epochs/README.md#hosted-production-qualification-v1) with a protected verifier and independently authenticated scope approval. Keep the resulting bounded-core evidence separate from the nine-package comparison.
3. **Check publication support.** The [publication workflow](../.github/workflows/publish-crates.yml) and [publisher](../verification/publish_crates.py) target eight alpha.1 packages. They cannot publish this manifest. Review nine-package support and obtain a release decision before any upload.
4. **Verify the registry.** After an authorized release, compare all nine downloaded SHA-256 values with the approved archives. Test a new consumer using only registry dependencies and both installed commands. Record the immutable commit, run attempts, checksums and consumer results in the release record before switching the quick start.
