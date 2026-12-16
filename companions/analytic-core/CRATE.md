# Finite analytical decisions

[crates.io · 2.0.0-alpha.5](https://crates.io/crates/riemann-encabulator-2-analytic-core/2.0.0-alpha.5) · [API](https://docs.rs/riemann-encabulator-2-analytic-core/2.0.0-alpha.5/analytic_core/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/companions/analytic-core/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/PERFORMANCE.md#rust-benchmarks)

Check Fourier constraints and rank bounds without constructing the full matrix. Use the Rust library or install the `analytic-core` command.

## Install

Add this line under `[dependencies]` in `Cargo.toml`. This library uses the standard library and requires Rust 1.85 or later.

```toml
riemann-encabulator-2-analytic-core = "=2.0.0-alpha.5"
```

## Find the boundary of a Fourier constraint

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use analytic_core::signed_comb_feasible;

fn main() {
    assert_eq!(signed_comb_feasible(8, 16), Ok(true));
    assert_eq!(signed_comb_feasible(8, 17), Ok(false));
    assert!(signed_comb_feasible(4, 3).is_err());
}
```

For the supplied input, 16 is feasible and 17 is infeasible. The final assertion checks invalid input handling.

The library distinguishes infeasibility from errors. Conditional inequalities require the hypotheses listed in the guide.

## Install the command

```sh
cargo install --locked --version "=2.0.0-alpha.5" riemann-encabulator-2-analytic-core
analytic-core hidden-rank 1000000000 100 100 100 1/100
```

The command prints `999900`, the minimum rank under these constraints.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.5) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/f6e04aaf2274a5f5327752594462f57672f61c5b/docs/API.md#rust-packages-and-entry-points)
