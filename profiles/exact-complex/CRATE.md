# Exact complex arithmetic

[crates.io · 2.0.0-alpha.12](https://crates.io/crates/riemann-encabulator-2-exact-complex/2.0.0-alpha.12) · [API](https://docs.rs/riemann-encabulator-2-exact-complex/2.0.0-alpha.12/riemann_encabulator_exact_complex/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8695f0f80224e29d7a28995f56e26c64f0dea01/profiles/exact-complex/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8695f0f80224e29d7a28995f56e26c64f0dea01/docs/PERFORMANCE.md#rust-benchmarks)

Compute with Gaussian rationals, solve finite systems and verify Hermitian certificates. Each component uses the core’s bounded `Rational128`.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This `no_std` library requires Rust 1.85 or later.

```toml
riemann-encabulator-2-exact-complex = "=2.0.0-alpha.12"
```

## Check a unit complex number

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use riemann_encabulator_exact_complex::{GaussianRational, Rational128 as Q};

fn main() {
    let z = GaussianRational::new(Q::new(3, 5).unwrap(), Q::new(4, 5).unwrap());
    assert_eq!(z.checked_norm_squared(), Ok(Q::ONE));
    assert_eq!(z.checked_mul(z.checked_conj().unwrap()), Ok(GaussianRational::ONE));
}
```

The squared norm and the product with the conjugate both equal one.

The certificate applies to the supplied finite matrix. Keep its exact entries available for replay.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.12) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8695f0f80224e29d7a28995f56e26c64f0dea01/docs/API.md#rust-packages-and-entry-points)
