# Conjecture and verify recurrence laws

[crates.io · 2.0.0-alpha.15](https://crates.io/crates/riemann-encabulator-2-theorems/2.0.0-alpha.15) · [API](https://docs.rs/riemann-encabulator-2-theorems/2.0.0-alpha.15/riemann_encabulator_theorems/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/companions/theorems/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/PERFORMANCE.md#rust-benchmarks)

Fit an integer recurrence to samples and check whether it holds for every future step of a supplied linear model. Screen stored laws before falling back to direct search. Since alpha.8, `classify` reports validity and minimality separately, so an overflow in one never hides a proof of the other.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This library uses the standard library and requires Rust 1.85 or later.

```toml
riemann-encabulator-2-theorems = "=2.0.0-alpha.15"
```

## Check a recurrence and its minimum order

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use riemann_encabulator_theorems::{conjecture, verify, verify_minimal};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let taps = conjecture(&[0, 1, 1, 2, 3, 5], 3)?.ok_or("no integer fit")?;
    let transition = [vec![0, 1], vec![1, 1]];
    let output = [1, 0];
    let initial = [0, 1];
    assert!(verify_minimal(&transition, &output, &initial, &taps)?);
    assert!(!verify(&transition, &output, &initial, &[-1, 1, 1])?);
    println!("{taps:?}");
    Ok(())
}
```

The example checks the fitted law and its minimality against the supplied model.

A prefix fit is a candidate. Retain the transition, initial state and output used to verify it.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.15) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/API.md#rust-packages-and-entry-points)
