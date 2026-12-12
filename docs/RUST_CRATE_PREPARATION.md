# Rust crate preparation

The published release is 2.0.0-alpha.1. This checkout prepares 2.0.0-alpha.2 for nine Rust packages. Eight continue the published package family. The analytical scalar checker is the new package. It builds the `analytic-core` binary and verifies rank and scalar compression inequalities given the named mathematical premises. The Python analytical companion handles source binding and full analytical receipts.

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

The package verification sequence uses a directory source populated with the extracted candidate packages and checksum-verified third-party sources. This environment checks normalized manifests and lockfiles, dependency resolution, compilation and the executable examples. It represents the intended registry layout. It does not publish to crates.io. The historical [six-profile package replay](../verification/replay_profile_packages.py) recorded the incumbent eight names. The current replay covers nine archives and exercises the installed analytical CLI. The analytical checker also has locked tests and native fixtures. [Integrated verification instructions](../INTEGRATED-BUILD.md)

The verifier lock uses active Serde, Serde Core and Serde Derive 1.0.230. The release plan uses the existing core-first dependency order. A future publication must establish the candidate's hosted qualification, authenticate archive checksums and verify registry-only consumers after indexing. The previous publication workflow and release record remain specific to alpha.1. [Release status](RELEASE_STATUS.md) Â· [Cargo package reference](https://doc.rust-lang.org/cargo/commands/cargo-package.html)
