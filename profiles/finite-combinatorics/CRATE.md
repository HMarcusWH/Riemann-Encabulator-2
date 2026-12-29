# Finite combinatorics and signed sums

[crates.io · 2.0.0-alpha.12](https://crates.io/crates/riemann-encabulator-2-finite-combinatorics/2.0.0-alpha.12) · [API](https://docs.rs/riemann-encabulator-2-finite-combinatorics/2.0.0-alpha.12/riemann_encabulator_finite_combinatorics/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8695f0f80224e29d7a28995f56e26c64f0dea01/profiles/finite-combinatorics/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8695f0f80224e29d7a28995f56e26c64f0dea01/docs/PERFORMANCE.md#rust-benchmarks)

Evaluate threshold determinants from sorted inputs, enumerate bounded lattice points on spheres and generate signed Möbius sums.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This `no_std` library requires Rust 1.85 or later.

```toml
riemann-encabulator-2-finite-combinatorics = "=2.0.0-alpha.12"
```

## Check an interlacing boundary

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use riemann_encabulator_finite_combinatorics::{threshold_determinant, Rational128 as Q};

fn main() {
    let x = [Q::from_i128(3), Q::ONE];
    assert_eq!(threshold_determinant(&x, &[Q::ONE, Q::ZERO]), Ok(1));
    assert_eq!(threshold_determinant(&x, &x), Ok(0));
}
```

The first determinant is one. Repeating the input list changes it to zero.

Signed Möbius plans generate arithmetic cells. Filter selection and optimality checks are separate steps.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.12) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8695f0f80224e29d7a28995f56e26c64f0dea01/docs/API.md#rust-packages-and-entry-points)
