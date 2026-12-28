# Store and reuse recurrence laws

[crates.io · 2.0.0-alpha.10](https://crates.io/crates/riemann-encabulator-2-accumulation/2.0.0-alpha.10) · [API](https://docs.rs/riemann-encabulator-2-accumulation/2.0.0-alpha.10/riemann_encabulator_accumulation/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/80c9824d1fd9c742f3528eb843aa18f6d33a7a43/companions/accumulation/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/80c9824d1fd9c742f3528eb843aa18f6d33a7a43/docs/PERFORMANCE.md#rust-benchmarks)

Save a verified integer recurrence, check it again on load and reuse it to simplify another problem. Your application supplies the verifier and storage.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This library uses the standard library and requires Rust 1.85 or later.

```toml
riemann-encabulator-2-accumulation = "=2.0.0-alpha.10"
```

## Remove a constant component

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use riemann_encabulator_accumulation::{convolve, filter, support, Memory};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let check = |source: &str, taps: &[i128]| {
        source == "constant" && taps.iter().copied().try_fold(0i128, i128::checked_add) == Some(0)
    };
    let mut laws = Memory::new();
    laws.admit("constant", &[-1, 1], check)?;
    let snapshot = laws.to_bytes();
    let restored = Memory::from_bytes(&snapshot, check)?;
    let first = restored.get("constant").ok_or("missing source")?;

    let x = [2, 3, 5, 9, 17];
    assert_eq!(filter(&x, first)?, [1, 2, 4, 8]);
    let candidate = convolve(first, &[-2, 1])?;
    assert_eq!(support(&candidate)?, [0, 1, 2]);
    assert_eq!(filter(&x, &candidate)?, [0, 0, 0]);
    println!("{candidate:?}");
    Ok(())
}
```

The first filter gives `[1, 2, 4, 8]`. Combining the constant and doubling laws gives zero on every available window.

The admission check is specific to the source. Recheck a reused law on the new model before treating it as established.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.10) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/80c9824d1fd9c742f3528eb843aa18f6d33a7a43/docs/API.md#rust-packages-and-entry-points)
