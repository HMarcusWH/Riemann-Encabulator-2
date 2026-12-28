# Riemann Encabulator 2 · Exact arithmetic

[crates.io · 2.0.0-alpha.10](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.10) · [API](https://docs.rs/riemann-encabulator-2/2.0.0-alpha.10/riemann_encabulator/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/accf712e3babead94e7b8b9121791d78f92fa6d3/docs/GETTING_STARTED.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/accf712e3babead94e7b8b9121791d78f92fa6d3/docs/PERFORMANCE.md#rust-benchmarks)

Compute with reduced fractions, matrices, polynomials and finite trees. Check a witness against the original inputs using exact arithmetic. The dependency-free core uses caller-owned storage, forbids unsafe code and reports capacity or domain errors explicitly.

The core also checks degrees, signed permutations, chain maps and filtrations with the `graded`, `signed_action`, `chain_map` and `filtered_map` modules.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This `no_std` library requires Rust 1.85 or later.

```toml
riemann-encabulator-2 = "=2.0.0-alpha.10"
```

## Add two fractions

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use riemann_encabulator::{rational::Rational, Error};

fn main() -> Result<(), Error> {
    let a = Rational::new(1, 2)?;
    let b = Rational::new(1, 3)?;
    let sum = a.checked_add(b)?;
    assert_eq!(sum, Rational::new(5, 6)?);
    println!("{sum}");
    Ok(())
}
```

The program prints `5/6`. The host supplies `println!`. The arithmetic also runs in a `no_std` library.

Use the [cookbook](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/accf712e3babead94e7b8b9121791d78f92fa6d3/docs/COOKBOOK.md) for matrix certificates, finite sums and more complete programs. The [package guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/accf712e3babead94e7b8b9121791d78f92fa6d3/docs/API.md#rust-packages-and-entry-points) covers the optional profiles, recurrence libraries and verification tools.
