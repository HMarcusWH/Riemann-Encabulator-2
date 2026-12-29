# Validated real intervals

[crates.io · 2.0.0-alpha.12](https://crates.io/crates/riemann-encabulator-2-validated-real/2.0.0-alpha.12) · [API](https://docs.rs/riemann-encabulator-2-validated-real/2.0.0-alpha.12/riemann_encabulator_validated_real/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cfee742e3c0d0e254e16a845fa53b2c740e578ed/profiles/validated-real/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cfee742e3c0d0e254e16a845fa53b2c740e578ed/docs/PERFORMANCE.md#rust-benchmarks)

Enclose real calculations in exact rational intervals. Bound elementary functions and verify selected systems and integrals.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This `no_std` library requires Rust 1.85 or later.

```toml
riemann-encabulator-2-validated-real = "=2.0.0-alpha.12"
```

## Multiply intervals across zero

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use riemann_encabulator_validated_real::{Interval, Rational128 as Q};

fn main() {
    let x = Interval::new(Q::from_i128(-2), Q::ONE).unwrap();
    let y = Interval::new(Q::from_i128(-4), Q::from_i128(-2)).unwrap();
    let product = x.checked_mul(y).unwrap();
    assert_eq!(product.endpoints(), (Q::from_i128(-4), Q::from_i128(8)));
    assert_eq!(x.checked_reciprocal(), Ok(None));
}
```

The product spans `[-4, 8]`. The interval containing zero has no bounded reciprocal.

An enclosure records what the input bounds establish. Refine the bounds before asking for a decision they cannot settle.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.12) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/cfee742e3c0d0e254e16a845fa53b2c740e578ed/docs/API.md#rust-packages-and-entry-points)
