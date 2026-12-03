# Getting started

The quick start builds a Rust application that adds two exact fractions and prints `5/6`. Use a local path if you have the library checkout. For an application whose lockfile should record the source revision, use the pinned Git dependency below. Both routes use the unpublished `2.0.0-alpha.1` core. [Quick start and example program](../README.md#quick-start)

## Prerequisites

- Install [rustup](https://rustup.rs/) and a host linker. For the Windows MSVC target, install the Visual Studio C++ build tools. On macOS, install the Xcode Command Line Tools. On Linux, install the distribution's C toolchain. The core supports Rust 1.85 and the examples use the pinned Rust 1.85.1 toolchain.
- Use Git to acquire the source. The commands in this guide work in a terminal or PowerShell. Network access is required for the initial toolchain and source downloads.
- The Rust core has zero external Rust dependencies. To construct portable proofs or test an installed Python SDK, see the separate proof and packaging prerequisites in the [end-to-end guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md).

## Install from a local checkout

Follow the [README quick start](../README.md#quick-start) to clone the 2.0 repository at a tested revision and create a separate edition-2021 binary package. Keep the two projects in sibling directories. Add the dependency to the existing `[dependencies]` table of the application's `Cargo.toml`, then build with the lockfile and offline commands in the README.

For an existing application, set the path relative to its `Cargo.toml`. Check the library's Git commit separately. The version requirement `=2.0.0-alpha.1` checks the version declared in the manifest. Preserve the application's lockfile and review dependency-resolution changes. An offline build also needs any other dependencies used by that application already in the Cargo cache.

## Install from a pinned Git dependency

Create a new consumer or use an existing Rust application. To create the example from an empty parent directory, run the following commands.

```sh
rustup toolchain install 1.85.1 --profile minimal
cargo +1.85.1 new encabulator-git-demo --edition 2021 --bin
cd encabulator-git-demo
```

Add this entry to the existing `[dependencies]` table. It selects the same tested commit as the local-path example.

```toml
riemann-encabulator = { git = "https://github.com/HMarcusWH/Riemann-Encabulator-2.git", rev = "cce9526816dc9e84fabfca98d345925a9939372e", version = "=2.0.0-alpha.1" }
```

Save the [first-calculation program](../README.md#your-first-exact-calculation) as `src/main.rs`. For a new consumer, resolve and fetch the dependencies online once. The subsequent locked run can work offline.

```sh
cargo +1.85.1 generate-lockfile
cargo +1.85.1 fetch --locked
cargo +1.85.1 run --offline --locked
```

The program prints `5/6`. Retain `Cargo.lock` and confirm that the resolved Git source uses the chosen 40-character commit. For an existing application, review the lockfile changes from adding the dependency before fetching or running with `--locked`.

## Your first program

The first calculation constructs `Rational::new(1, 2)?` and `Rational::new(1, 3)?`, then uses `checked_add` to obtain the reduced fraction `5/6`. Its `main` returns `Result<(), Error>` so the `?` operator propagates a domain or overflow error to the caller. [Complete program](../README.md#your-first-exact-calculation)

## Run the supplied examples

In the **library repository checkout**, run any example, the default tests or the API documentation build.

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
| Cargo cannot find the package | Confirm the local path relative to the consumer's `Cargo.toml`, or fetch the dependency with its full Git revision. |
| Native linker or compiler missing | Install the host build tools appropriate to your Rust target. |
| Checkout or lockfile points to another revision | Compare the local Git commit or resolved Git source with the intended commit. |
| Offline acquisition fails | Fetch the Git source and any other dependencies online, and install the required Rust toolchain. |
| Lockfile missing or stale | Generate a lockfile for a new consumer. For an existing application, review the required manifest and lockfile updates before running with `--locked`. |
| Import fails | Cargo uses `riemann-encabulator` and Rust uses `riemann_encabulator`. |
| `Error::DimensionMismatch` | Check shapes, slice lengths and required output and scratch lengths. |
| `Error::InvalidDomain` | Check the operation's premises, such as a positive denominator, distinct nodes or a nonzero witness. |
| `Error::Overflow` | A required value, conversion or shape exceeded the representation. Discard output as directed by the operation's resource contract. |
| `Ok(Verdict::Inconclusive)` | The supplied witness leaves the stated claim unresolved. |
| `Ok(false)` | The checked predicate is false for the given data. Consult its documented semantics before drawing a wider conclusion. |
| Consumer allocation fails | The application owns the storage. Check the required element counts and available memory. |

Continue with [arithmetic and intervals](guide/01-arithmetic-and-intervals.md) or choose a problem from the [cookbook](COOKBOOK.md). For size calculations, partially written outputs and error interpretation, use [errors and resources](guide/08-errors-and-resources.md).
