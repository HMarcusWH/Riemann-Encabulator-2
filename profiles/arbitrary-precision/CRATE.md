# Arbitrary-precision rational arithmetic

[crates.io · 2.0.0-alpha.12](https://crates.io/crates/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.12) · [API](https://docs.rs/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.12/riemann_encabulator_arbitrary_precision/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8695f0f80224e29d7a28995f56e26c64f0dea01/profiles/arbitrary-precision/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8695f0f80224e29d7a28995f56e26c64f0dea01/docs/PERFORMANCE.md#rust-benchmarks)

Choose a bit budget for heap-backed integers and reduced rationals. Use polynomial ratios to forecast sequences whose successive terms depend on the index. Use the `linear` module to certify the rank, kernel, solutions and relative kernel gaps of large sparse rational matrices, their Smith normal form and LLL-reduced bases. Available since alpha.8, `certify_block_quotient` reduces a system to weighted blocks and bounds the smallest support of a class. `certify_reduction_shared` finds which target columns follow from a set of relations. A separate check replays each certificate against the original matrix.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This library uses the standard library and requires Rust 1.85 or later.

```toml
riemann-encabulator-2-arbitrary-precision = "=2.0.0-alpha.12"
```

## Cross the 128-bit boundary

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use riemann_encabulator_arbitrary_precision::{Arithmetic, ArithmeticError};

fn main() {
    let n = "340282366920938463463374607431768211456";
    let narrow = Arithmetic::new(128).unwrap();
    assert_eq!(narrow.parse_integer(n), Err(ArithmeticError::Capacity));

    let wide = Arithmetic::new(192).unwrap();
    let x = wide.parse_integer(n).unwrap();
    let next = wide.add_integer(&x, &1.into()).unwrap();
    assert_eq!(next.to_string(), "340282366920938463463374607431768211457");
}
```

The first budget rejects 2¹²⁸. A wider budget admits the number and checks its successor exactly.

Budget for intermediate results as well as the final value. A capacity error leaves the calculation unresolved.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.12) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8695f0f80224e29d7a28995f56e26c64f0dea01/docs/API.md#rust-packages-and-entry-points)
