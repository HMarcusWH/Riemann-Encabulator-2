# Riemann Encabulator 2.0 · Observable discovery

**Rust 2.0.0-alpha.15** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.15) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/fba607397eaa23991c78a8e7374e0fd4b35caac8/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/fba607397eaa23991c78a8e7374e0fd4b35caac8/docs/PERFORMANCE.md#rust-benchmarks) · [Recurrence demo](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/fba607397eaa23991c78a8e7374e0fd4b35caac8/docs/MATHEMATICAL_COMPANIONS.md)

After publication, use the [crates.io package for 2.0.0-alpha.15](https://crates.io/crates/riemann-encabulator-2-discovery/2.0.0-alpha.15) and its [API reference](https://docs.rs/riemann-encabulator-2-discovery/2.0.0-alpha.15/riemann_encabulator_discovery/).

Find the smallest linear state that preserves one output of an integer matrix for **every initial state** and every time step. Call `discover` once for a fixed matrix and output row, then evaluate the resulting `Reduction` for different starting states. The library uses Rust 1.85 or later and the standard library, with no external dependencies.

**Which starting states matter?** For a single starting state, [verify the observed trajectory](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/fba607397eaa23991c78a8e7374e0fd4b35caac8/companions/theorems/README.md). For all possible starts, keep the matrix and output row. One trajectory can hide an entire part of the state space.

## Add the library

For a sibling application, put `riemann-encabulator-2-discovery = { path = "../Riemann-Encabulator-2/companions/discovery/rust" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `riemann_encabulator_discovery`.

```toml
riemann-encabulator-2-discovery = "=2.0.0-alpha.15"
```

The [three-library guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/fba607397eaa23991c78a8e7374e0fd4b35caac8/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application) shows the paths for a sibling application.

## Recover the Fibonacci recurrence

The first two coordinates produce Fibonacci numbers. The third coordinate triples at every step but never reaches the output. Save this program in `src/main.rs` and run `cargo run`.

```rust
use riemann_encabulator_discovery::{discover, replay, samples, Error};

fn main() -> Result<(), Error> {
    let a = vec![vec![0, 1, 0], vec![1, 1, 0], vec![0, 0, 3]];
    let c = [1, 0, 0];
    let x = [0, 1, 7];
    let model = discover(&a, &c)?;
    assert_eq!(model.rank(), 2);
    assert_eq!(model.taps(), &[-1, -1, 1]);
    model.verify(&a, &c)?;

    let restored = replay(&a, &c, model.taps())?;
    let values = restored.samples(&x, 7)?;
    assert_eq!(values, [0, 1, 1, 2, 3, 5, 8]);
    assert_eq!(values, samples(&a, &c, &x, 7)?);
    assert_eq!(values, restored.samples(&[0, 1, 99], 7)?);
    assert!(replay(&a, &c, &[-1, 1, 1]).is_err());
    println!("{values:?}");
    Ok(())
}
```

The program prints `[0, 1, 1, 2, 3, 5, 8]`. The coefficients `[-1, -1, 1]` express the law `y[k+2] = y[k+1] + y[k]`. Changing only the invisible coordinate from 7 to 99 preserves every observation. Changing a coefficient breaks the law and replay rejects it.

## Why one trace can hide a longer law

Consider a cyclic shift on eight coordinates with the first coordinate as output. If the initial vector alternates ones and zeros, its output repeats every two steps. Starting with a single one in the first position instead gives one pulse every eight steps. The first eight output rows are distinct coordinate vectors, so the minimum law valid for every start has degree eight. A solver fed only the alternating trace correctly finds a degree-two law for that particular trace.

## What the reduction proves

Use a row-major matrix `A`, an output row `c` and an initial column `x`. The output at time `k` is `c A^k x`. Discovery builds the history rows `c, c A, ..., c A^(r-1)` until the next row is dependent over the rationals. The number of independent rows gives the smallest possible dimension for a linear summary. `Reduction::basis()` returns those rows.

The taps give coefficients in ascending powers with final coefficient 1. At every shift `k`, the sum of `taps[i] * y[k+i]` is zero. The monic minimal relation divides the matrix's monic integer characteristic polynomial over the rationals, so its coefficients are integers. A zero output has rank zero and taps `[1]`.

To check taps from another process, call `replay` with the original matrix and output. It tests the row identity directly and checks independence by elimination on the transposed history. `Reduction::verify` also compares the stored projection with the reconstructed one.

## Limits and reuse

- Supply a square matrix of dimension 1–128 with matching vectors. Each call accepts a sample count of 0–4,096. Check for `Error::Shape` and `Error::Limit` when validating a request.
- `Error::InvalidCertificate` means the supplied relation failed its form, identity or minimality check. `Error::Overflow` leaves the question open. The direct and reduced paths can encounter different intermediate values in checked `i128` arithmetic.
- A single initial state can have a shorter recurrence. For a proof about that specific trajectory, or to carry a law to another problem, see the [three-library example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/fba607397eaa23991c78a8e7374e0fd4b35caac8/docs/MATHEMATICAL_COMPANIONS.md). The shared workflow handles positive orders through 64.

From this package directory, run `cargo +1.100.1 test --locked --offline` to check the example and the regression suite. The [research implementation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/autonomous/README.md) also explores multiple operators and arbitrary precision.

## Reproduce the alpha.2 integration commit

For historical comparisons, replace the registry line with this Git dependency. It selects the [integration commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/179cf0019691cd28bd111de88c24a6ceb5d64694), which already contained this library under the older version number.

`riemann-encabulator-2-discovery = { git = "https://github.com/HMarcusWH/Riemann-Encabulator-2.git", rev = "179cf0019691cd28bd111de88c24a6ceb5d64694", version = "=2.0.0-alpha.2" }`
