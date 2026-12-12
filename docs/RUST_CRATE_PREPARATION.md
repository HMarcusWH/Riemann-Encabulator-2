# Rust crate preparation

The published release is 2.0.0-alpha.1. This checkout prepares 2.0.0-alpha.2 for nine Rust packages. Eight continue the published package family. The analytical scalar checker is the new package. It builds the `analytic-core` binary and checks trace-rank and scalar compression inequalities, decides the supported finite Fourier gaps and computes the aggregate minimum rank. The Python analytical companion handles source binding and full analytical receipts.

The staged workflow uses the alpha.2 package manifest to reconcile all nine raw archives across hosts. It exercises the analytical library in an isolated Cargo consumer and installs the CLI from the same package archive. [Alpha.2 manifest](../verification/release-packages-alpha2.json)

| Package suffix after riemann-encabulator-2 | Manifest |
| --- | --- |
| Core package, no suffix | [Core](../Cargo.toml) |
| arbitrary-precision | [Arbitrary precision](../profiles/arbitrary-precision/Cargo.toml) |
| exact-complex | [Exact complex](../profiles/exact-complex/Cargo.toml) |
| finite-combinatorics | [Finite combinatorics](../profiles/finite-combinatorics/Cargo.toml) |
| integer-lattice | [Integer lattice](../profiles/integer-lattice/Cargo.toml) |
| multivariate | [Multivariate](../profiles/multivariate/Cargo.toml) |
| validated-real | [Validated real](../profiles/validated-real/Cargo.toml) |
| proof-verifier | [Standalone verifier](../companions/proof-verifier/Cargo.toml) |
| analytic-core | [Analytical checker](../companions/analytic-core/Cargo.toml) |

## Prepare and verify

Use the repository's Rust 1.85.1 toolchain. Fetch locked dependencies for the arbitrary-precision profile and proof verifier. Package from a clean commit, retaining a checksum and Cargo VCS identity for each archive. The six profile manifests specify the exact core version and provide the path dependency for checkout builds. Their normalized cargo packages depend on the registry form of the same version. The core archive must therefore be available to an offline rehearsal before packaging and verifying those six profiles. The proof verifier and analytical checker can be staged independently.

The package verification sequence uses a directory source populated with the extracted candidate packages and checksum-verified third-party sources. This environment checks normalized manifests and lockfiles, dependency resolution, compilation and the executable examples. It represents the intended registry layout. It does not publish to crates.io. The [current replay](../verification/replay_profile_packages.py) covers nine archives, exercises both installed CLIs and checks all four analytical operations through the consumer. The analytical checker also has locked tests and native fixtures. [Integrated verification instructions](../INTEGRATED-BUILD.md)

The verifier lock uses active Serde, Serde Core and Serde Derive 1.0.230. The release plan uses the existing core-first dependency order. A future publication must establish the candidate's hosted qualification, authenticate archive checksums and verify registry-only consumers after indexing. The previous publication workflow and release record remain specific to alpha.1. [Release status](RELEASE_STATUS.md) · [Cargo package reference](https://doc.rust-lang.org/cargo/commands/cargo-package.html)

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

A successful directory contains nine `.crate` files, `consumer.Cargo.lock`, `footprint.json` and `replay.json`. The separate audit reports the commit, tree, checksums and dependency order. The six optional profiles use the staged core. The two standalone executables have their own manifests. The [release manifest](../verification/release-packages-alpha2.json) sets the exact order. The consumer uses Rust 1.85.0 in debug and 1.85.1 in release. The embedded target covers the core and five profiles.

The local command accepts the three host triples supported by [archive reconciliation](../verification/reconcile_profile_packages.py). Its output format is `encabulator-alpha2-local-audit-v1` and it never authorizes publication. The hosted [staging workflow](../.github/workflows/profile-packages.yml) requires independent matching archives across all three hosts before it creates the separate reconciliation report. A merge creates a different commit and requires fresh archives. The historical alpha.1 publication workflow is specific to its original release.
