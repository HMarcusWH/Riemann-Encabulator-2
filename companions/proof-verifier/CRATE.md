# Portable proof verifier

[crates.io · 2.0.0-alpha.12](https://crates.io/crates/riemann-encabulator-2-proof-verifier/2.0.0-alpha.12) · [API](https://docs.rs/riemann-encabulator-2-proof-verifier/2.0.0-alpha.12/encabulator_proof_verifier/) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/427132712295fdae81f7d47662a58ddc243d3dbc/companions/proof-verifier/README.md) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/427132712295fdae81f7d47662a58ddc243d3dbc/docs/PERFORMANCE.md#rust-benchmarks)

Replay a portable mathematical certificate in Rust. Supply a goal and rule policy independently of the proof. The verifier checks each step with exact arithmetic.

## Install

For the crates.io release, add this line under `[dependencies]` in `Cargo.toml`. This library uses the standard library and requires Rust 1.85 or later.

```toml
riemann-encabulator-2-proof-verifier = "=2.0.0-alpha.12"
```

## Select the exact filter policy

Save this as `src/main.rs` in a Rust application and run `cargo run`.

```rust
use encabulator_proof_verifier::optimum_policy;

fn main() {
    let policy = optimum_policy();
    let rules = policy["allowedRules"].as_array().unwrap();
    assert_eq!(rules.len(), 2);
    assert_eq!(rules[0], "positiveRealFilterOptimum");
    assert_eq!(rules[1], "positiveRealFilterProblem");
}
```

The policy permits just the problem and optimum rules. Select `bounds_policy()` for an interval instead. Select `linear_policy()` to accept closed linear certificates with up to 1,024 variables. It is policy version 2, which allows only the four linear rules; version 1 policies verify exactly as before. Since alpha.8, `verify_sparse` with `sparse_policy()` checks sparse linear statements. It is an opt-in pilot.

Selecting a policy alone establishes no result. Call `verify` with the proof, expected goal and policy. Keep a separate copy of the input and check the returned receipt.

## Install the command

Use the locked dependencies from the crates.io release.

```sh
cargo install --locked --version "=2.0.0-alpha.12" riemann-encabulator-2-proof-verifier
encabulator-proof-verifier optimum-policy
```

The command prints the two allowed rules and the resource limits as JSON. `encabulator-proof-verifier linear-policy` prints policy version 2.

[Core crate](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.12) · [All twelve packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/427132712295fdae81f7d47662a58ddc243d3dbc/docs/API.md#rust-packages-and-entry-points)
