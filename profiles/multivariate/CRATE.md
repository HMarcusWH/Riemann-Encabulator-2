# Sparse and modular polynomials

[crates.io · 2.0.0-alpha.13](https://crates.io/crates/riemann-encabulator-2-multivariate/2.0.0-alpha.13) · [API](https://docs.rs/riemann-encabulator-2-multivariate/2.0.0-alpha.13/riemann_encabulator_multivariate/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/profiles/multivariate/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/docs/PERFORMANCE.md#rust-benchmarks)

Use `sparse` for rational polynomials in a fixed list of variables and `residue` for ordinary polynomials modulo an integer.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This `no_std` library requires Rust 1.85 or later.

```toml
riemann-encabulator-2-multivariate = "=2.0.0-alpha.13"
```

## Multiply modulo eight

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use riemann_encabulator_multivariate::residue::multiply_into;

fn main() {
    let mut out = [0; 3];
    let len = multiply_into(&[1, 2], &[1, 4], 8, &mut out, 2, 32).unwrap();
    assert_eq!(&out[..len], &[1, 6]);
}
```

The output starts with the coefficients `[1, 6]` in ascending degree order.

The caller supplies output storage. Use the returned length to identify the coefficients written.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.13) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/docs/API.md#rust-packages-and-entry-points)
