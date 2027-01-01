# Discover observable recurrences

[crates.io · 2.0.0-alpha.15](https://crates.io/crates/riemann-encabulator-2-discovery/2.0.0-alpha.15) · [API](https://docs.rs/riemann-encabulator-2-discovery/2.0.0-alpha.15/riemann_encabulator_discovery/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/companions/discovery/rust/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/PERFORMANCE.md#rust-benchmarks)

Find a smaller linear state that preserves one output of an integer matrix for every initial state. Replay the result against the original transition matrix and output row.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This library uses the standard library and requires Rust 1.85 or later.

```toml
riemann-encabulator-2-discovery = "=2.0.0-alpha.15"
```

## Recover the Fibonacci law

Save this as `src/main.rs` in a Rust application and run `cargo run`.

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

The reduction has rank two and reproduces `0, 1, 1, 2, 3, 5, 8`.

A single trace can hide modes of the original model. Use the full transition matrix when the law must hold for every starting state.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.15) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/API.md#rust-packages-and-entry-points)
