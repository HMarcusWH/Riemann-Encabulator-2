# Riemann Encabulator 2.0 · Recurrence conjectures and proofs

**Rust 2.0.0-alpha.15** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.15) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/PERFORMANCE.md#rust-benchmarks) · [Recurrence demo](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/MATHEMATICAL_COMPANIONS.md)

After publication, use the [crates.io package for 2.0.0-alpha.15](https://crates.io/crates/riemann-encabulator-2-theorems/2.0.0-alpha.15) and its [API reference](https://docs.rs/riemann-encabulator-2-theorems/2.0.0-alpha.15/riemann_encabulator_theorems/).

Fit an integer recurrence to a finite sequence, then check whether the law holds at **every future step** of a supplied linear model. You can also verify a law obtained elsewhere without running the search. The library uses Rust 1.85 or later, the standard library and checked `i128` arithmetic. It has no external dependencies.

**Choose the scope.** Use this crate for one starting state. For a law that must hold for every starting state, use [observable discovery](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/companions/discovery/rust/README.md). This crate fits constant coefficients. For an index-dependent ratio, see the [arbitrary-precision profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/profiles/arbitrary-precision).

<a id="screen-stored-laws-in-alpha4"></a>

<a id="screen-stored-laws-in-alpha9"></a>

<a id="screen-stored-laws-in-alpha11"></a>

<a id="screen-stored-laws-in-alpha13"></a>

## Screen stored laws in alpha.15

Call `screened_conjecture(&samples, saved, bounded_order, max_order)` with an iterator of coefficient slices. An accumulation memory supplies `memory.iter().map(|(_, taps)| taps)`. The filter checks monicity, sample count, every window and the rank of the leading Hankel block. A matching multiple of a shorter law cannot win on fit alone.

The first qualified match returns `Route::Stored(i)` with the zero-based iterator position. A miss starts a Hankel search through `bounded_order`, then extends it through `max_order` without restarting. The result records `Route::Bounded` or `Route::Fallback`. Equal bounds stop at the first limit. Search accepts up to 4,096 observations, order 64 and 1,024 saved entries. Errors, including overflow, stop the search. Check `law.taps` with `verify_minimal` on the target model before saving a result.

## Add the library

For a sibling application, put `riemann-encabulator-2-theorems = { path = "../Riemann-Encabulator-2/companions/theorems" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `riemann_encabulator_theorems`.

```toml
riemann-encabulator-2-theorems = "=2.0.0-alpha.15"
```

The [three-library guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application) shows the paths for a sibling application.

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
| `classify` | Validity and minimality as two separate verdicts, each `Holds`, `Fails`, `Open` or `NotRun`. An overflow in the minimality check leaves a proved validity standing. New in alpha.8. |

For example, passing powers `[0, 2]` to `conjecture_on_support` with samples `[1, 0, 3, 0, 9]` gives `[-3, 0, 1]`. The powers must be strictly increasing. Only the last coefficient is fixed at 1. The [three-library example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/MATHEMATICAL_COMPANIONS.md) shows how to derive the powers from an earlier verified law.

## Degree and sparsity answer different questions

For `1, −1, 0` repeating, the shortest law has taps `[1, 1, 1]`. Giving `conjecture_on_support` the positions `[0, 3]` yields `[-1, 0, 0, 1]`. The latter uses fewer nonzero terms but has higher degree. Both pass `verify` against the matching model. Only the degree-two law passes `verify_minimal`. The caller chooses the allowed positions.

## What the proof checks

For transition `A`, initial column `x` and output row `c`, the model specifies `y[k] = c A^k x`. For a polynomial `p` given by the taps, `verify` evaluates `v = p(A)x` by Horner's rule. It checks `c A^k v = 0` for the first `n` shifts, where `n` is the state dimension. Cayley–Hamilton propagates these equalities to all later shifts. Changing any part of the model requires a fresh proof.

For order `r`, `verify_minimal` also checks that the leading `r × r` Hankel matrix has full rank. A lower-order law would give a kernel vector. Conversely a kernel vector gives `r` initial zero residuals and the verified recurrence propagates them. If integer rank elimination overflows, the checker attempts to prove the determinant nonzero modulo `2^31 - 1` and then `2^32 - 5`. A nonzero residue proves the integer determinant is nonzero. Zero residues alone cannot refute full rank, so they leave the overflow unresolved: `verify_minimal` returns the error and `classify` reports minimality as `Open`, never `Fails`.

For example, take `A = diag(2, 3)`, `x = (1, 1)`, `c = (k, k)` with `k = (2^31 - 1)·2^95`, and taps `[6, -5, 1]`. The polynomial kills the state. The Hankel entry `5k` exceeds the signed 128-bit range, and `k` vanishes modulo `2^31 - 1`. The determinant `k²` is nonzero modulo `2^32 - 5`, so the law is proved valid and minimal.

## Interpret limits and failures

- Supply 1–4,096 observations and a maximum order through 64. `conjecture` searches through half the prefix length or the requested ceiling, whichever is smaller. Each order requires a nonsingular leading Hankel system. The all-zero prefix gives `[1]`.
- A search returns `Ok(None)` when the data do not determine an eligible integer fit. A verifier returns `Ok(false)` when the requested claim fails, including a valid but nonminimal law supplied to `verify_minimal`.
- Proofs accept square matrices of dimension 1–64 with matching vectors and monic laws of order 0–64. An `Err` reports invalid input, a size limit or unresolved overflow. It leaves the claim undecided.

From this package directory run `cargo +1.100.1 test --locked --offline` and repeat with `--release`. Tests include a prefix that fails on the next term, all 6,561 two-state models with entries in `{-1, 0, 1}`, and the [held-out recurrence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/research/accumulation/README.md) with ID `4439d495135cd7110e23d0fb`.

## Reproduce the alpha.2 integration commit

For historical comparisons, replace the registry line with this Git dependency. It selects the [integration commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/179cf0019691cd28bd111de88c24a6ceb5d64694), which already contained this library under the older version number.

`riemann-encabulator-2-theorems = { git = "https://github.com/HMarcusWH/Riemann-Encabulator-2.git", rev = "179cf0019691cd28bd111de88c24a6ceb5d64694", version = "=2.0.0-alpha.2" }`
