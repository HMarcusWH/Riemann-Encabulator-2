# Riemann Encabulator 2.0 · Recurrence memory

**Rust 2.0.0-alpha.15** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.15) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/PERFORMANCE.md#rust-benchmarks) · [Recurrence demo](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/MATHEMATICAL_COMPANIONS.md)

After publication, use the [crates.io package for 2.0.0-alpha.15](https://crates.io/crates/riemann-encabulator-2-accumulation/2.0.0-alpha.15) and its [API reference](https://docs.rs/riemann-encabulator-2-accumulation/2.0.0-alpha.15/riemann_encabulator_accumulation/).

Save a verified integer recurrence, recheck it on load and reuse it to simplify another problem. Your application chooses the source models, verifier and persistent storage. The library uses Rust 1.85 or later and the standard library, with no external dependencies.

**What is stored?** A record contains an identifier and the coefficients of a monic integer law. The [screened search worker](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/RESEARCH_METHODS.md#screened-recurrence-search) is a separate checkout tool that selects candidate methods and can fall back to a full Hankel solve. The Rust library leaves search and model verification to your application.

## Add the library

For a sibling application, put `riemann-encabulator-2-accumulation = { path = "../Riemann-Encabulator-2/companions/accumulation" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `riemann_encabulator_accumulation`.

```toml
riemann-encabulator-2-accumulation = "=2.0.0-alpha.15"
```

The [three-library guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application) shows the paths for a sibling application.

## Reuse a law on a second problem

The constant sequence 1 satisfies exactly the laws whose coefficients sum to zero. This gives a small verifier for the source. Its simplest recurrence `[-1, 1]` takes the difference between consecutive observations. Apply it to `1 + 2^k` to isolate the powers of two.

Save this program in `src/main.rs` and run `cargo run`.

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

The program prints `[2, -3, 1]`. Multiplying the two filter polynomials gives `2x[k] - 3x[k+1] + x[k+2] = 0`. The last assertion checks the three available windows. Check the law against the complete target model before admitting it as a new record.

To reuse just the pattern of nonzero powers, pass the result of `support` to `riemann_encabulator_theorems::conjecture_on_support` and fit fresh coefficients. The [three-library example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/aa10014ac32fabbee0de3527a5c4b5631f2adda5/docs/MATHEMATICAL_COMPANIONS.md) shows verification against a matrix model and a full save and reload across two program runs.

## Persistence and bounds

| Operation | Contract |
| --- | --- |
| `Memory::admit` | Supply an immutable identifier of 1–128 ASCII letters, digits or `._-/` characters. A verified insertion returns `Ok(true)`. An exact verified duplicate returns `Ok(false)`. A conflicting law leaves the original intact. |
| `Memory::from_bytes` | The loader checks the complete format before calling your verifier for each entry. Return false for unknown sources or inconclusive evidence. One failed verification rejects the whole snapshot. |
| `filter` | Supply a monic law of order 1–64 and at least one full window, up to 4,096 observations. Order `r` removes `r` terms from the output length. |
| `convolve` | The sum of the two orders must fit within 64. Both polynomial and filter arithmetic return `Error::Overflow` if an intermediate result exceeds `i128`. |

Store `to_bytes()` in caller-managed storage. Limit reads to `MAX_SNAPSHOT_BYTES + 1` bytes so oversized data can be rejected. Treat identifiers as opaque catalog keys. Keep the original models separately. Successful replay establishes the validity of the loaded laws under your verifier. Your application must independently check for missing records or a stale snapshot.

For a transfer between models, the [checkout recurrence planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/PLANNER.md) keeps the source model, transformation and fallback in a separate handoff. Replay the result against the new target and its initial state.

### Snapshot format

Version 1 starts with ASCII `REAM`, one version byte `0x01` and a little-endian 16-bit count of up to 1,024 sources. Records follow in strictly increasing byte order of the identifiers. Each record holds the one-byte identifier length, one-byte order, identifier bytes and the signed little-endian 128-bit coefficients below the leading power. The leading 1 is implicit. No trailing data is permitted.

## Replay the regression

Run `cargo +1.100.1 test --locked --offline` in this directory. The tests apply the generation-seven filter to the generation-eight samples from the [accumulation study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/research/accumulation/README.md). This checks the recorded finite transform and resulting degree-14 support.

## Reproduce the alpha.2 integration commit

For historical comparisons, replace the registry line with this Git dependency. It selects the [integration commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/179cf0019691cd28bd111de88c24a6ceb5d64694), which already contained this library under the older version number.

`riemann-encabulator-2-accumulation = { git = "https://github.com/HMarcusWH/Riemann-Encabulator-2.git", rev = "179cf0019691cd28bd111de88c24a6ceb5d64694", version = "=2.0.0-alpha.2" }`
