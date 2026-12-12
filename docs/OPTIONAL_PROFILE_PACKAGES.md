# Use the optional Rust profiles

The staged-profile workflow packages the finite core, six optional profiles, the Rust proof verifier and
the analytical scalar checker with Cargo 1.85.1. On Linux, Windows and macOS, a separate application consumes
the normalized packages at their exact versions and runs these checks.

| Profile | Consumer assertion |
| --- | --- |
| Arbitrary precision | Add one to a 129-bit integer with a caller-selected bit limit. |
| Exact complex | Multiply the imaginary unit by itself over exact rationals. |
| Finite combinatorics | Distinguish a nonzero interlacing determinant from the equal-coordinate case. |
| Integer lattice | Verify a signed matrix's Smith certificate and compact log, then check compatible and incompatible right-hand sides. |
| Multivariate | Evaluate a sparse two-variable monomial at signed integer coordinates. |
| Validated real | Check interval multiplication and reciprocal behavior, then replay the literal-ramp and Euler–Maclaurin source adapters. |
| Analytical scalar checker | Check trace rank and compression bounds, reject a malformed bound, and test feasible and infeasible cases for Fourier gaps and minimum rank. |

The external application runs in debug mode on the minimum Rust version 1.85.0
and in release mode on 1.85.1. The workflow also checks the extracted core and
the five fixed-capacity libraries individually for `thumbv7em-none-eabi`. The
allocation-backed arbitrary-precision profile uses the host target.

## Install one profile from crates.io

To use the published alpha.1, choose the package for the mathematical operation you need. For example, run `cargo add "riemann-encabulator-2-finite-combinatorics@=2.0.0-alpha.1"` in your application's directory. The profile's library import is `riemann_encabulator_finite_combinatorics`. The release package table lists the registry names and candidate status. [Rust packages](RELEASE_STATUS.md#rust-packages)

## Use one profile from a checkout

If your application and `Riemann-Encabulator-2` are sibling directories, add the chosen profile to the application's `[dependencies]`. For example, the finite-combinatorics crate re-exports its exact scalar type.

```toml
[dependencies]
riemann-encabulator-2-finite-combinatorics = { path = "../Riemann-Encabulator-2/profiles/finite-combinatorics", version = "=2.0.0-alpha.2" }
```

With the Rust 1.85.1 toolchain installed, put this in the application's `src/main.rs`. From the application directory, run `cargo +1.85.1 generate-lockfile --offline` once for a fresh manifest, then `cargo +1.85.1 run --offline --locked`. The finite example needs no external crates. The first call uses a strictly interlacing pair. The second puts an endpoint on the excluded boundary.

```rust
use riemann_encabulator_finite_combinatorics::{threshold_determinant, Rational128 as Q};

fn main() {
    assert_eq!(threshold_determinant(&[Q::ONE], &[Q::ZERO]), Ok(1));
    assert_eq!(threshold_determinant(&[Q::ONE], &[Q::ONE]), Ok(0));
}
```

For another profile, use its manifest's package name and path. Cargo follows the local paths to the core for `exact-complex`, `finite-combinatorics`, `multivariate` and `validated-real`. The `multivariate` profile also uses `integer-lattice`, which has no dependencies. The only direct dependencies of `arbitrary-precision` are third-party Num crates. See the [package order](RUST_CRATE_PREPARATION.md#package-order-and-dependencies) and the [profile directories](../profiles) for details.

## Reproduce the package check

The [external consumer](../verification/profile_package_consumer.rs) constructs a compact Smith log, replays it on the original integer matrix, and checks literal-ramp and Euler–Maclaurin evidence using the packaged validated-real crate. The profile test suites exercise Hermite logs, malformed input, resource limits and the mathematical boundary cases. See the [integer-lattice](../profiles/integer-lattice/README.md) and [validated-real](../profiles/validated-real/README.md) guides for the wire records, worked examples and supported domains.

Install the two Rust toolchains and the embedded target. Fetch the separately locked
dependencies for arbitrary precision and the proof verifier, then run the offline build with
Python 3.12 or later. Run from the repository root and choose an output path that does not exist.

```sh
rustup toolchain install 1.85.0 --profile minimal
rustup toolchain install 1.85.1 --profile minimal --target thumbv7em-none-eabi
cargo +1.85.1 fetch --manifest-path profiles/arbitrary-precision/Cargo.toml --locked
cargo +1.85.1 fetch --manifest-path companions/proof-verifier/Cargo.toml --locked
python3 -B verification/replay_profile_packages.py --out target/profile-package-evidence
```

The runner installs the proof verifier from its archive using a separate Cargo directory source to preserve its locked dependencies. It runs `encabulator-proof-verifier policy`, installs the analytical CLI from its archive and checks all four subcommands (`trace-rank`, `psd-budget`, `signed-comb` and `hidden-rank`).

The external application declares exact versions of the six profiles and the analytical library. Cargo resolves these packages, the core and the locked third-party crates from the profile directory source. The generated lockfile must match the expected versions and checksums before either build runs.

Each host archives the nine original `.crate` files listed in the [alpha.2 release manifest](../verification/release-packages-alpha2.json), the consumer lockfile
and `replay.json`. The report records the checkout commit, archive SHA-256
and byte size, original and normalized lockfile digests, consumer source and
lockfile digests, and compiler identities. The `syntheticIntegers` field includes
seven ordered widths per build, with typed boundary outcomes, integer controls
and exact baseline call counts. See the [synthetic qualification study](../companions/discovery/SYNTHETIC-CRYPTO-QUALIFICATION.md)
for the fixtures and limits. A downstream job reads the raw
archives from all three hosts, rehashes them, checks their internal VCS
commit and normalized lockfile, and requires identical archives, probe and
consumer lock for the exact run and attempt. It also checks the deterministic
integer results in both builds against the fixed expectations and across hosts.
The separate footprint report records
archive members, byte sizes and isolated consumer wall times by host. These are technical preview
receipts for the tested commit. The published alpha.1 release has its own eight-package record. Independent production admission follows the
[production epoch procedure](../verification/epochs/README.md#hosted-production-qualification-v1).

## Rehearse the alpha.2 package order

The staged profile workflow runs [the offline rehearsal](../verification/rehearse_alpha2.py) after three-host reconciliation. The summary artifact includes `alpha2-dry-run.json` with the commit, tree, run, attempt, manifest digest, reconciliation digest and ordered package checksums. To repeat the check, unpack the summary artifact into a fresh directory, check out its exact commit and supply the matching workflow identifiers.

```sh
python3 -B verification/rehearse_alpha2.py --artifacts "$SUMMARY_DIRECTORY" \
    --commit "$(git rev-parse HEAD)" --run "$RUN_ID" --attempt "$ATTEMPT"
```

The check compares archived source bytes to Git blobs and verifies each crate's VCS path. It reconstructs the packaged lock from the source lock, substituting only earlier sibling archives with their exact registry checksums. It uses no registry credentials or network access. Publication requires separate authorization. The historical publisher remains pinned to alpha.1.
