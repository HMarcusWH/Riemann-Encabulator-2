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
