# Recurrence memory

The dependency-free `riemann-encabulator-2-accumulation` crate stores source-verified integer recurrences and turns them into reusable filters or sets of powers. Import it as `riemann_encabulator_accumulation`. The library requires Rust 1.85 and the standard library. The caller owns the source models, verifier and persistent storage.

## Reuse a law on a second problem

A recurrence is a list of integer coefficients in ascending powers of the forward shift. For example, `[-1, 1]` encodes `x[k+1] - x[k] = 0`. The constant sequence 1 satisfies exactly the laws whose coefficients sum to zero. This supplies a small independent verifier for the source.

~~~rust
use riemann_encabulator_accumulation::{convolve, filter, support, Error, Memory};

fn main() -> Result<(), Error> {
    let check = |source: &str, taps: &[i128]| {
        source == "constant" && taps.iter().copied().try_fold(0i128, i128::checked_add) == Some(0)
    };
    let mut laws = Memory::new();
    laws.admit("constant", &[-1, 1], check)?;
    let snapshot = laws.to_bytes();
    let restored = Memory::from_bytes(&snapshot, check)?;
    let p = restored.get("constant").unwrap();

    // The target has a constant component plus powers of two.
    let x = [2, 3, 5, 9, 17];
    let y = filter(&x, p)?;
    assert_eq!(y, [1, 2, 4, 8]);
    let candidate = convolve(p, &[-2, 1])?;
    assert_eq!(candidate, [2, -3, 1]);
    assert_eq!(support(&candidate)?, [0, 1, 2]);
    assert_eq!(filter(&x, &candidate)?, [0, 0, 0]);
    Ok(())
}
~~~

The product of two filters implements their composition. If a second law annihilates the filtered sequence, their product annihilates the original sequence. In the example the final assertion checks three windows. Before admitting the product as a target law, verify it against the underlying model. The `riemann-encabulator-2-theorems` companion provides `verify` for integer linear systems. Its `conjecture_on_support` can refit coefficients on the powers returned by `support`.

## Persistence and bounds

- Choose an immutable source identifier containing 1–128 ASCII letters, digits or `._-/` characters. Resolve it through a trusted catalog. Treat identifiers as opaque data. Reject unknown sources and failed or inconclusive verification.
- Each identifier has one law. A verified duplicate returns `Ok(false)`. A conflicting law leaves the original intact. Different identifiers can share coefficients.
- Each law is monic with order 1–64. A product must also fit that limit. Filters require a full window and at most 4,096 samples. Every intermediate addition and multiplication is checked in signed 128-bit arithmetic.
- Store `to_bytes()` in caller-managed storage. Limit reads to `MAX_SNAPSHOT_BYTES + 1` bytes so oversized data can be rejected. `from_bytes` requires a canonical snapshot and successful replay of every entry. The caller is responsible for preserving the source catalog and checking freshness and completeness.

Version 1 starts with ASCII `REAM`, one version byte `0x01` and a little-endian 16-bit count of up to 1,024 sources. Records follow in strictly increasing byte order of the identifiers. Each record holds the one-byte identifier length, one-byte order, identifier bytes and the signed little-endian 128-bit coefficients below the leading power. The leading 1 is implicit. No trailing data is permitted.

## Replay the regression

Run `cargo +1.85.1 test --locked --offline` in this directory. The tests include the generation-seven filter applied to the generation-eight samples from the accumulation study. This checks the recorded finite transform and resulting degree-14 support. The original study, its intervention history and its comparisons with conventional methods remain separate research evidence.
