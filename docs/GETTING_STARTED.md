# Getting started

To try the library in an existing checkout, [run a supplied example](#run-the-supplied-examples). To build your own Rust application that adds two exact fractions and prints `5/6`, choose one source below. Each uses the Cargo package `riemann-encabulator-2` and the Rust import `riemann_encabulator`.

| What you want to run | Source |
| --- | --- |
| Current alpha.2 candidate and its examples | [Local checkout of main](#install-from-a-local-checkout) |
| Reusable mathematical laws in Rust | [Candidate libraries and joint example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md) |
| Published alpha.1 core in an application | [crates.io](#install-from-cratesio) |
| Source at the alpha.1 release commit | [Pinned Git dependency](#install-from-a-pinned-git-dependency) |

## Prerequisites

- Install [rustup](https://rustup.rs/) and a host linker. For the Windows MSVC target, install the Visual Studio C++ build tools. On macOS, install the Xcode Command Line Tools. On Linux, install the distribution's C toolchain. The core supports Rust 1.85 and the examples use the pinned Rust 1.85.1 toolchain.
- Install Git for a source dependency. Use Bash or PowerShell. The initial toolchain and source downloads need network access.
- The Rust core has zero external Rust dependencies. To construct portable proofs or test an installed Python SDK, see the separate proof and packaging prerequisites in the [end-to-end guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md).

## Install from a local checkout

From an empty parent directory, create the library checkout and application as siblings.

```sh
rustup toolchain install 1.85.1 --profile minimal
git clone --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git
git -C Riemann-Encabulator-2 rev-parse HEAD 'HEAD^{tree}'
cargo +1.85.1 new encabulator-path-demo --edition 2021 --bin
cd encabulator-path-demo
```

For a proposed revision, run `git -C ../Riemann-Encabulator-2 checkout --detach <commit>` from the demo directory and repeat `git -C ../Riemann-Encabulator-2 rev-parse HEAD 'HEAD^{tree}'`. Confirm the packages you need appear in `verification/release-packages-alpha2.json` at that revision.

Keep the commit and tree printed by Git with your application's lockfile. Cargo reads a path dependency directly from disk, including uncommitted changes. To reproduce a result, use a clean checkout at the recorded commit. Add this line to the existing `[dependencies]` table in `encabulator-path-demo/Cargo.toml`.

```toml
riemann-encabulator-2 = { path = "../Riemann-Encabulator-2", version = "=2.0.0-alpha.2" }
```

Replace `src/main.rs` with the [first-calculation example](../README.md#your-first-exact-calculation). Run these commands from the application directory.

```sh
cargo +1.85.1 generate-lockfile --offline
cargo +1.85.1 run --offline --locked
```

Expect `5/6`. For an existing application, set the path relative to its manifest and cache its other dependencies before going offline. To continue with [proof construction and independent replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof), run `cd ../Riemann-Encabulator-2` from the demo directory.

## Install from crates.io

The [quick start](../README.md#quick-start) creates a new application, adds `riemann-encabulator-2 = "=2.0.0-alpha.1"` to its existing `[dependencies]` table and runs the same calculation. Generate the lockfile and fetch once online before running offline.

To import the predecessor and the successor together, assign each package its own dependency key. Cargo exposes those keys as Rust crate names.

```toml
[dependencies]
encabulator_v1 = { package = "riemann-encabulator", version = "=1.0.0-rc.1" }
encabulator_v2 = { package = "riemann-encabulator-2", version = "=2.0.0-alpha.1" }
```

For example, use `encabulator_v1::rational::Rational` and `encabulator_v2::rational::Rational` to distinguish the two types in the same source file.

## Install from a pinned Git dependency

For the [alpha.1 release source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/488b503371d1d573824d6c4b9493afd468dec7fa), create a new application with the [quick start](../README.md#quick-start). Use this dependency in place of its registry entry.

```toml
riemann-encabulator-2 = { git = "https://github.com/HMarcusWH/Riemann-Encabulator-2.git", rev = "488b503371d1d573824d6c4b9493afd468dec7fa", version = "=2.0.0-alpha.1" }
```

```sh
cargo +1.85.1 generate-lockfile
cargo +1.85.1 fetch --locked
cargo +1.85.1 run --offline --locked
```

The consumer lockfile records the resolved Git revision. For another revision, match both the commit and the package version in its manifest. The earlier [December 3 rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#appendix-reproduce-the-december-3-rehearsal) at `cce95268` used an older package name.

## Your first program

The first calculation constructs `Rational::new(1, 2)?` and `Rational::new(1, 3)?`, then uses `checked_add` to obtain the reduced fraction `5/6`. Its `main` returns `Result<(), Error>` so the `?` operator propagates a domain or overflow error to the caller. [Complete program](../README.md#your-first-exact-calculation)

## Run the supplied examples

Run any of these commands from the **library repository root** with Rust 1.85.1 installed. Each example checks its result before printing it.

| Example | What to look for |
| --- | --- |
| [Exact fractions](../examples/rational_arithmetic.rs) | Reduce `2/4`, add `1/3` and obtain `5/6`. Division by zero returns `InvalidDomain`. |
| [Matrix product](../examples/matrix_algebra.rs) | Read the four entries `4, 6, 10, 12` in row order from the caller's output buffer. |
| [Positive definiteness](../examples/matrix_certification.rs) | The supplied factor and shift `3` give zero residual, so the checker prints `Certified`. |
| [Interpolation](../examples/polynomial_interpolation.rs) | Recover $1-2x+3x^2$ from three samples and verify the polynomial at each node. |
| [Finite tree](../examples/finite_tree.rs) | Evaluate a fork with leaf values `1` and `3` and obtain `2` at the root. |

```sh
cargo +1.85.1 run --offline --locked --example rational_arithmetic
cargo +1.85.1 run --offline --locked --example matrix_algebra
cargo +1.85.1 run --offline --locked --example matrix_certification
cargo +1.85.1 run --offline --locked --example polynomial_interpolation
cargo +1.85.1 run --offline --locked --example finite_tree
cargo +1.85.1 test --offline --locked
cargo +1.85.1 doc --offline --locked --no-deps
```

Open `target/doc/riemann_encabulator/index.html` for the generated Rust API. The [cookbook](COOKBOOK.md) includes complete programs for more operations. Copy a recipe's Rust block into the consumer's `src/main.rs` and run the consumer again. The text block following the recipe gives the expected stdout.

## Troubleshooting

| Symptom or result | What to check |
| --- | --- |
| Cargo cannot find the package | Check the package name and prerelease version on crates.io. For a source install, check the local path or pinned Git revision. |
| Native linker or compiler missing | Install the host build tools appropriate to your Rust target. |
| Checkout or lockfile points to another revision | Compare the local Git commit or resolved Git source with the intended commit. |
| Offline acquisition fails | Fetch the Git source and any other dependencies online, and install the required Rust toolchain. |
| Lockfile missing or stale | Generate a lockfile for a new consumer. For an existing application, review the required manifest and lockfile updates before running with `--locked`. |
| Import fails | The successor package is `riemann-encabulator-2` and its library target is `riemann_encabulator`. A dependency alias overrides the Rust import name. |
| `Error::DimensionMismatch` | Check shapes, slice lengths and required output and scratch lengths. |
| `Error::InvalidDomain` | Check the operation's premises, such as a positive denominator, distinct nodes or a nonzero witness. |
| `Error::Overflow` | A required value, conversion or shape exceeded the representation. Discard output as directed by the operation's resource contract. |
| `Ok(Verdict::Inconclusive)` | The supplied witness leaves the stated claim unresolved. |
| `Ok(false)` | The checked predicate is false for the given data. Consult its documented semantics before drawing a wider conclusion. |
| Consumer allocation fails | The application owns the storage. Check the required element counts and available memory. |

Continue with [arithmetic and intervals](guide/01-arithmetic-and-intervals.md) or choose a problem from the [cookbook](COOKBOOK.md). For size calculations, partially written outputs and error interpretation, use [errors and resources](guide/08-errors-and-resources.md).
