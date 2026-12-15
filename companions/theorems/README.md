# Riemann Encabulator 2.0 · Recurrence conjectures and proofs

Fit an integer recurrence to a finite sequence, then check whether the law holds at **every future step** of a supplied linear model. You can also verify a law obtained elsewhere without running the search. The library uses Rust 1.85 or later, the standard library and checked `i128` arithmetic. It has no external dependencies.

## Reproduce the alpha.2 integration commit

This package is published at `2.0.0-alpha.2`. The pinned Git dependency below reproduces the earlier integration commit at the same package version. For the `2.0.0-alpha.3` source candidate, use the [local checkout guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application). Add the entry under `[dependencies]` in your application's `Cargo.toml`.

```toml
riemann-encabulator-2-theorems = { git = "https://github.com/HMarcusWH/Riemann-Encabulator-2.git", rev = "179cf0019691cd28bd111de88c24a6ceb5d64694", version = "=2.0.0-alpha.2" }
```

For a checkout of the current `main`, use the path dependencies in the [three-library guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application).

## Prove the shortest law for a given orbit

Starting at `(0, 1)`, the transition `(x, y) → (y, x+y)` gives the Fibonacci sequence in the first coordinate. Save this program in `src/main.rs` and run `cargo run`.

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

The program prints `[-1, -1, 1]`. Read the coefficients from oldest observation to newest. The identity `-y[k] - y[k+1] + y[k+2] = 0` gives the next value from the previous two. The last coefficient is 1, so the recurrence is monic.

## Choose a check

| Function | What a successful result establishes |
| --- | --- |
| `conjecture` | A monic integer law of the lowest supported order fits every complete window in the samples. A later observation can still contradict it. |
| `conjecture_on_support` | New samples determine coefficients on a supplied set of allowed powers. The result can have higher order than a fit using other powers. |
| `verify` | The law holds at every shift for the specified transition, output and initial state. Multiples of the shortest law also qualify. |
| `verify_minimal` | The law holds and no nonzero lower-degree polynomial over the rationals gives a law for this orbit. |

For example, passing powers `[0, 2]` to `conjecture_on_support` with samples `[1, 0, 3, 0, 9]` gives `[-3, 0, 1]`. The powers must be strictly increasing. Only the last coefficient is fixed at 1. The [three-library example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md) shows how to derive the powers from an earlier verified law.

## What the proof checks

For transition `A`, initial column `x` and output row `c`, the model specifies `y[k] = c A^k x`. For a polynomial `p` given by the taps, `verify` evaluates `v = p(A)x` by Horner's rule. It checks `c A^k v = 0` for the first `n` shifts, where `n` is the state dimension. Cayley–Hamilton propagates these equalities to all later shifts. Changing any part of the model requires a fresh proof.

For order `r`, `verify_minimal` also checks that the leading `r × r` Hankel matrix has full rank. A lower-order law would give a kernel vector. Conversely a kernel vector gives `r` initial zero residuals and the verified recurrence propagates them. If integer rank elimination overflows, the checker attempts to prove the determinant nonzero modulo `2^31 - 1`. A nonzero residue proves the integer determinant is nonzero. A zero residue leaves the overflow unresolved.

## Interpret limits and failures

- Supply 1–4,096 observations and a maximum order through 64. `conjecture` searches through half the prefix length or the requested ceiling, whichever is smaller. Each order requires a nonsingular leading Hankel system. The all-zero prefix gives `[1]`.
- A search returns `Ok(None)` when the data do not determine an eligible integer fit. A verifier returns `Ok(false)` when the requested claim fails, including a valid but nonminimal law supplied to `verify_minimal`.
- Proofs accept square matrices of dimension 1–64 with matching vectors and monic laws of order 0–64. An `Err` reports invalid input, a size limit or unresolved overflow. It leaves the claim undecided.

From this package directory run `cargo +1.85.1 test --locked --offline` and repeat with `--release`. Tests include a prefix that fails on the next term, all 6,561 two-state models with entries in `{-1, 0, 1}`, and the [held-out recurrence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/research/accumulation/README.md) with ID `4439d495135cd7110e23d0fb`.
