# Getting started

The quick start builds a Rust application that adds two exact fractions and prints `5/6`. The 2.0 core package is `riemann-encabulator-2`, and its default Rust import is `riemann_encabulator`. The registry examples use the published alpha.1. The checkout examples use the alpha.2 candidate. [Quick start and example program](../README.md#quick-start)

## Prerequisites

- Install [rustup](https://rustup.rs/) and a host linker. For the Windows MSVC target, install the Visual Studio C++ build tools. On macOS, install the Xcode Command Line Tools. On Linux, install the distribution's C toolchain. The core supports Rust 1.85 and the examples use the pinned Rust 1.85.1 toolchain.
- Install Git if you use a source dependency. The commands in this guide work in a terminal or PowerShell. Network access is required for the initial toolchain and source downloads.
- The Rust core has zero external Rust dependencies. To construct portable proofs or test an installed Python SDK, see the separate proof and packaging prerequisites in the [end-to-end guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md).

## Install from crates.io

Create an application and add `riemann-encabulator-2 = "=2.0.0-alpha.1"` to its existing `[dependencies]` table. Generate a lockfile, fetch once with `cargo fetch --locked`, then build with `cargo build --offline --locked`. The [quick start](../README.md#quick-start) provides the complete commands and program.

To import the predecessor and the successor together, assign each package its own dependency key. Cargo exposes those keys as Rust crate names.

```toml
[dependencies]
encabulator_v1 = { package = "riemann-encabulator", version = "=1.0.0-rc.1" }
encabulator_v2 = { package = "riemann-encabulator-2", version = "=2.0.0-alpha.1" }
```

For example, use `encabulator_v1::rational::Rational` and `encabulator_v2::rational::Rational` to distinguish the two types in the same source file.

## Install from a local checkout

From an empty parent directory, create the library checkout and application as siblings.

```sh
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git
git -C Riemann-Encabulator-2 fetch origin refs/pull/19/head
git -C Riemann-Encabulator-2 checkout --detach FETCH_HEAD
git -C Riemann-Encabulator-2 rev-parse HEAD
cargo +1.85.1 new encabulator-path-demo --edition 2021 --bin
cd encabulator-path-demo
```

These commands select the head of PR #19. Record the full commit hash for reproducibility. For a qualified release, check out the commit identified by its release record. Confirm the checkout's root manifest declares `name = "riemann-encabulator-2"`, then add this entry to the application's existing `[dependencies]` table.

```toml
riemann-encabulator-2 = { path = "../Riemann-Encabulator-2", version = "=2.0.0-alpha.2" }
```

Copy the [first-calculation example](../README.md#your-first-exact-calculation) into `src/main.rs`. Run `cargo +1.85.1 generate-lockfile --offline` once for a fresh manifest, then `cargo +1.85.1 run --offline --locked`. For an existing application, set the path relative to its own manifest. An offline build also requires any other dependencies in that application to be cached.

## Install from a pinned Git dependency

Add the following entry to `[dependencies]`, replacing `RELEASE_COMMIT` with the reviewed 40-character commit hash from the release record. Resolve the Git source once with network access.

```toml
riemann-encabulator-2 = { git = "https://github.com/HMarcusWH/Riemann-Encabulator-2.git", rev = "RELEASE_COMMIT", version = "=2.0.0-alpha.1" }
```

```sh
cargo +1.85.1 generate-lockfile
cargo +1.85.1 fetch --locked
cargo +1.85.1 run --offline --locked
```

The consumer lockfile records the resolved source revision. To reproduce the earlier three-host rehearsal at `cce95268`, use the historical checkout and dependency name in the [end-to-end guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md).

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
