# Validated real intervals

[crates.io · 2.0.0-alpha.13](https://crates.io/crates/riemann-encabulator-2-validated-real/2.0.0-alpha.13) · [API](https://docs.rs/riemann-encabulator-2-validated-real/2.0.0-alpha.13/riemann_encabulator_validated_real/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/profiles/validated-real/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/docs/PERFORMANCE.md#rust-benchmarks)

Enclose real calculations in exact rational intervals. Bound elementary functions and verify selected systems and integrals.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This `no_std` library requires Rust 1.85 or later.

```toml
riemann-encabulator-2-validated-real = "=2.0.0-alpha.13"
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

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.13) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/docs/API.md#rust-packages-and-entry-points)

## Reading finite power-sum endpoints

`replay_euler_maclaurin` accepts integer exponents 2 through 6 and reduced cutoffs from 1 through 16 with denominator at most 256. At an integer the partial sum includes that integer. The verifier combines the tail before adding it to the partial sum and cancels common factors before forming endpoint products. At exponent 6 and cutoff 2835/256 the exact result now fits.

Callers matching `EulerMaclaurinError` should handle the new `EndpointOutOfRange` variant. It means a reduced zeta endpoint exceeds the signed 128-bit representation. `Arithmetic` covers an arithmetic error in another step. Neither error supplies an enclosure. The fixed-width type, evidence bytes and source pins are unchanged.
