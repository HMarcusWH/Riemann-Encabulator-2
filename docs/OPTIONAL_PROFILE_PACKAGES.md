# Offline consumption of the six optional Rust profiles

The staged-profile workflow packages the finite core and each optional profile
with Cargo 1.85.1. On Linux, Windows and macOS, a separate application consumes
the normalized packages at their exact versions and runs these checks.

| Profile | Consumer assertion |
| --- | --- |
| Arbitrary precision | Add one to a 129-bit integer with a caller-selected bit limit. |
| Exact complex | Multiply the imaginary unit by itself over exact rationals. |
| Finite combinatorics | Distinguish a nonzero interlacing determinant from the equal-coordinate case. |
| Integer lattice | Verify a signed matrix's Smith certificate and compact log, then check compatible and incompatible right-hand sides. |
| Multivariate | Evaluate a sparse two-variable monomial at signed integer coordinates. |
| Validated real | Check interval multiplication and reciprocal behavior, then replay the literal-ramp and Euler–Maclaurin source adapters. |

The external application runs in debug mode on the minimum Rust version 1.85.0
and in release mode on 1.85.1. The workflow also checks the extracted core and
the five fixed-capacity libraries individually for `thumbv7em-none-eabi`. The
allocation-backed arbitrary-precision profile uses the host target.

## Use one profile from a checkout

If your application and `Riemann-Encabulator-2` are sibling directories, add the chosen profile to the application's `[dependencies]`. For example, the finite-combinatorics crate re-exports its exact scalar type.

```toml
[dependencies]
riemann-encabulator-finite-combinatorics = { path = "../Riemann-Encabulator-2/profiles/finite-combinatorics", version = "=2.0.0-alpha.1" }
```

With the Rust 1.85.1 toolchain installed, put this in the application's `src/main.rs`. From the application directory, run `cargo +1.85.1 generate-lockfile --offline` once for a fresh manifest, then `cargo +1.85.1 run --offline --locked`. The finite example needs no external crates. The first call uses a strictly interlacing pair. The second puts an endpoint on the excluded boundary.

```rust
use riemann_encabulator_finite_combinatorics::{threshold_determinant, Rational128 as Q};

fn main() {
    assert_eq!(threshold_determinant(&[Q::ONE], &[Q::ZERO]), Ok(1));
    assert_eq!(threshold_determinant(&[Q::ONE], &[Q::ONE]), Ok(0));
}
```

For another profile, use its manifest's package name and path. The six [profile directories](../profiles) contain the operation and workspace contracts. The arbitrary-precision profile also needs its locked Num dependencies available to Cargo.

## Reproduce the package check

The [external consumer](../verification/profile_package_consumer.rs) constructs a compact Smith log, replays it on the original integer matrix, and checks literal-ramp and Euler–Maclaurin evidence using the packaged validated-real crate. The profile test suites exercise Hermite logs, malformed input, resource limits and the mathematical boundary cases. See the [integer-lattice](../profiles/integer-lattice/README.md) and [validated-real](../profiles/validated-real/README.md) guides for the wire records, worked examples and supported domains.

Install the two Rust toolchains and the embedded target. Fetch the locked Num
dependencies, then run the offline build into a fresh output directory with
Python 3.12 or later. Run from the repository root and choose an output path that does not exist.

```sh
rustup toolchain install 1.85.0 --profile minimal
rustup toolchain install 1.85.1 --profile minimal --target thumbv7em-none-eabi
cargo +1.85.1 fetch --manifest-path profiles/arbitrary-precision/Cargo.toml --locked
python3 -B verification/replay_profile_packages.py --out target/profile-package-evidence
```

The runner creates a private Cargo directory source from the locked upstream
dependencies and the extracted Encabulator archives. The external application
declares version dependencies and resolves everything from that source. Its
generated lockfile must match the complete expected version and checksum set
before either build runs.

Each host archives the seven original `.crate` files, the consumer lockfile
and `replay.json`. The report records the checkout commit, archive SHA-256
and byte size, original and normalized lockfile digests, consumer source and
lockfile digests, and compiler identities. A downstream job reads the raw
archives from all three hosts, rehashes them, checks their internal VCS
commit and normalized lockfile, and requires identical archives, probe and
consumer lock for the exact run and attempt. These are technical preview
receipts for the tested commit. Independent production admission follows the
[production epoch procedure](../verification/epochs/README.md#hosted-production-qualification-v1).
