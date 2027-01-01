# Use the optional Rust profiles

**Rust 2.0.0-alpha.14** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.14) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

This checkout targets 2.0.0-alpha.14. For local testing, use the matching checkout until the [release record](RELEASE_STATUS.md#alpha14-release-evidence) lists the registry checksums. Each has a separate [Cargo package name and Rust import](API.md#rust-packages-and-entry-points). The first five profiles use `no_std` and fixed-capacity arithmetic. Arbitrary precision uses heap allocation and explicit limits.

[Use the alpha.14 checkout](#use-one-profile-from-a-checkout) · [Install from crates.io](#install-one-profile-from-cratesio) · [Check the staged packages](#reproduce-the-package-check)

| Profile guide | Use it for | Example checked by the packaged consumer | Registry |
| --- | --- | --- | --- |
| [Exact complex](../profiles/exact-complex/README.md) | Gaussian rationals and Hermitian forms | Multiply the imaginary unit by itself. | [alpha.14](https://crates.io/crates/riemann-encabulator-2-exact-complex/2.0.0-alpha.14) |
| [Finite combinatorics](../profiles/finite-combinatorics/README.md) | Threshold determinants and bounded sphere enumeration | Distinguish strict interlacing from an equal endpoint. | [alpha.14](https://crates.io/crates/riemann-encabulator-2-finite-combinatorics/2.0.0-alpha.14) |
| [Integer lattice](../profiles/integer-lattice/README.md) | Smith and Hermite forms, integer systems, homology and [factor-free modular algebra](../profiles/integer-lattice/README.md#factor-free-modular-algebra) | Replay a compact Smith log and check compatible and incompatible right-hand sides. Eliminate over a composite modulus and extract a unit-ideal generator without factoring it. | [alpha.14](https://crates.io/crates/riemann-encabulator-2-integer-lattice/2.0.0-alpha.14) |
| [Multivariate](../profiles/multivariate/README.md) | Sparse rational polynomials and residue rings | Evaluate a two-variable monomial at signed integer coordinates. | [alpha.14](https://crates.io/crates/riemann-encabulator-2-multivariate/2.0.0-alpha.14) |
| [Validated real](../profiles/validated-real/README.md) | Rational enclosures, interval systems and source evidence | Check interval products and reciprocals, then replay literal-ramp and Euler–Maclaurin evidence. | [alpha.14](https://crates.io/crates/riemann-encabulator-2-validated-real/2.0.0-alpha.14) |
| [Arbitrary precision](../profiles/arbitrary-precision/README.md) | Owned integers and rationals with bit and work budgets, and [certified linear algebra](../profiles/arbitrary-precision/README.md#certify-linear-algebra) on large sparse rational matrices | Add one to a 129-bit integer with a caller-selected bit limit. Certify and replay a rank and a relative kernel gap. | [alpha.14](https://crates.io/crates/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.14) |

## Choose a companion alongside a profile

The other five optional crates run on the host. The [proof verifier](../companions/proof-verifier/README.md) checks portable proofs. [Analytic core](../companions/analytic-core/README.md) handles finite Fourier decisions, minimum rank and conditional scalar bounds. Both provide a library and a CLI. Install the [alpha.14 verifier](https://crates.io/crates/riemann-encabulator-2-proof-verifier/2.0.0-alpha.14) or [alpha.14 analytic core](https://crates.io/crates/riemann-encabulator-2-analytic-core/2.0.0-alpha.14).

For [recurrence discovery, verification and reuse](MATHEMATICAL_COMPANIONS.md), [choose a solver](RECURRENCE_SOLVERS.md) based on the data you have and the statement you want to check. All three recurrence libraries exchange integer coefficients in ascending powers of the shift. They retain checked `i128` arithmetic even when your application also uses arbitrary precision. The multivariate profile operates on finite polynomials and residue rings. General discovery of recurrences indexed by several variables remains open here.

## Install one profile from crates.io

Cargo resolves the [alpha.14 core](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.14) as a dependency of the [alpha.14 finite-combinatorics crate](https://crates.io/crates/riemann-encabulator-2-finite-combinatorics/2.0.0-alpha.14). Run this from your application's directory.

```sh
cargo +1.100.1 add "riemann-encabulator-2-finite-combinatorics@=2.0.0-alpha.14"
```

The Rust import is `riemann_encabulator_finite_combinatorics`. Continue to the [example](#run-the-example) without adding a path dependency. The first registry build may need network access. For other domains, use the [package and import table](RELEASE_STATUS.md#rust-packages).

## Use one profile from a checkout

Two profiles expose [native research APIs](API.md#native-research-apis-in-alpha8). Finite combinatorics generates signed Möbius cells without allocation. Arbitrary precision fits polynomial ratios under a work budget. The [staged consumer](../verification/profile_package_consumer.rs) exercises both and forecasts [107 archived sequences](PERFORMANCE.md#native-ratio-replay).

In Alpha 13 the arbitrary-precision profile also integrates caller-supplied ramp events, encloses integer logarithms and applies a structured secant matrix without allocating a dense matrix. The validated-real profile distinguishes reduced Euler endpoints outside its return type. The [external consumer](../verification/profile_package_consumer.rs) exercises these interfaces and altered-evidence controls from the packaged crates.

For local changes, use a [matching checkout](GETTING_STARTED.md#install-from-a-local-checkout) containing the core and profiles together. If your application and `Riemann-Encabulator-2` are sibling directories, use this dependency table in the application's `Cargo.toml`. If the table already exists, copy just the package entry. The finite-combinatorics crate re-exports its exact scalar type.

```toml
[dependencies]
riemann-encabulator-2-finite-combinatorics = { path = "../Riemann-Encabulator-2/profiles/finite-combinatorics", version = "=2.0.0-alpha.14" }
```

## Run the example

With Rust 1.100.1 installed, put this in the application's `src/main.rs`. The first call uses a strictly interlacing pair. The second puts an endpoint on the excluded boundary.

```rust
use riemann_encabulator_finite_combinatorics::{threshold_determinant, Rational128 as Q};

fn main() {
    assert_eq!(threshold_determinant(&[Q::ONE], &[Q::ZERO]), Ok(1));
    assert_eq!(threshold_determinant(&[Q::ONE], &[Q::ONE]), Ok(0));
}
```

Run the application from its directory. Both assertions pass silently.

- **Registry alpha.14** — run `cargo +1.100.1 run --locked` after adding the registry dependency.
- **Checkout alpha.14** — run `cargo +1.100.1 generate-lockfile --offline` once for a fresh manifest, then `cargo +1.100.1 run --offline --locked`. This example needs no external crates.

To run the profile's own tests from the checkout root, use `cargo +1.100.1 test --manifest-path profiles/finite-combinatorics/Cargo.toml --offline --locked`. For another profile, substitute its manifest path. [Generate Rustdoc](API.md#generate-rustdoc)

Cargo follows the local paths to the core for `exact-complex`, `finite-combinatorics`, `multivariate` and `validated-real`. The `multivariate` profile also uses `integer-lattice`, which has no dependencies. For `arbitrary-precision`, fetch its locked Num dependencies before offline tests. A new application using this profile may need network access for its initial lockfile and fetch. [Package order and dependencies](RUST_CRATE_PREPARATION.md#package-order-and-dependencies)

## Reproduce the package check

The [staging workflow](../.github/workflows/profile-packages.yml) packages the core, six profiles, two standalone tools and three mathematical companions with Cargo 1.100.1 on Linux and Windows. Its [external consumer](../verification/profile_package_consumer.rs) runs the examples above, checks the four analytical functions and runs a [joint recurrence example](../verification/mathematical_consumer.rs). It runs in debug mode on Rust 1.85.0 and in release mode on 1.100.1. The workflow also checks the extracted core and five fixed-capacity profiles individually for `thumbv7em-none-eabi`.

From the root of a clean Git checkout, install the two Rust toolchains and embedded target, fetch the two sets of locked dependencies and run the offline build with Python 3.12. Choose an output path that does not exist. For the full mathematical replay and comparison with Git source bytes, follow the [local archive audit](RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit).

```sh
rustup toolchain install 1.85.0 --profile minimal
rustup toolchain install 1.100.1 --profile minimal --target thumbv7em-none-eabi
cargo +1.100.1 fetch --manifest-path profiles/arbitrary-precision/Cargo.toml --locked
cargo +1.100.1 fetch --manifest-path companions/proof-verifier/Cargo.toml --locked
python3 -B verification/replay_profile_packages.py --out target/profile-package-evidence
```

The runner extracts the TOML and Rust examples on this page and runs the application against the finite-combinatorics profile from the selected commit. The local check uses the checkout without fetching the alpha.14 archive from crates.io.

The runner installs the proof verifier from its archive using a separate Cargo directory source to preserve its locked dependencies. It runs `encabulator-proof-verifier policy`, installs the analytical CLI from its archive and checks all four subcommands (`trace-rank`, `psd-budget`, `signed-comb` and `hidden-rank`).

The external application declares exact versions of the six profiles, the analytical library and the three mathematical companions. Cargo resolves these packages, the core and the locked third-party crates from the profile directory source. The generated lockfile must match the expected versions and checksums before either build runs.

Each host archives the twelve original `.crate` files listed in the [alpha.14 release manifest](../verification/release-packages-alpha14.json), `consumer.Cargo.lock`,
`footprint.json` and `replay.json`. The replay report records the checkout commit, archive SHA-256
and byte size, original and normalized lockfile digests, consumer source and
lockfile digests, and compiler identities. The `syntheticIntegers` field includes
seven ordered widths per build, with typed boundary outcomes, integer controls
and exact baseline call counts. See the [synthetic qualification study](../companions/discovery/SYNTHETIC-CRYPTO-QUALIFICATION.md)
for the fixtures and limits. A downstream job reads the raw
archives from both required hosts, rehashes them, checks their internal VCS
commit and normalized lockfile, and requires identical archives, probe and
consumer lock for the exact run and attempt. It also checks the deterministic
integer results in both builds against the fixed expectations and across hosts.
The separate footprint report records
archive members, byte sizes and isolated consumer wall times by host. These are technical preview
receipts for the tested commit. The [release history](HISTORY.md) identifies the earlier package sets. Independent production admission follows the
[production epoch procedure](../verification/epochs/README.md#hosted-production-qualification-v1).

<a id="rehearse-the-alpha9-package-order"></a>

<a id="rehearse-the-alpha13-package-order"></a>

## Rehearse the alpha.14 package order

After Linux and Windows agree the staging workflow runs the [offline rehearsal](../verification/rehearse_alpha2.py). The summary artifact includes `alpha14-dry-run.json` with the commit, tree, run, attempt, manifest digest, reconciliation digest and ordered package checksums. [Repeat the hosted check and compare the reports](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate).

The rehearsal compares archived source bytes to Git blobs and verifies each crate's VCS path. It reconstructs the packaged lock from the source lock, substituting only earlier sibling archives with their exact registry checksums. It runs offline without registry credentials. The [manual publisher](../.github/workflows/publish-crates.yml) requires independent [release review and authorization](RUST_CRATE_PREPARATION.md#before-changing-the-registry-instructions).
