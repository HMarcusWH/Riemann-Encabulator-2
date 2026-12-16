# Verified Gram least squares

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 10](10-linear-systems.md)

### Check a bordered target Gram

Use the prepared positive-definite Gram of the old columns and the
target's pairings and squared norm. Solving the old Gram gives the optimum
for this finite bordered Gram, including the remaining squared residual.

<!-- recipe: bordered-target-gram -->
```rust
use riemann_encabulator::{
    elimination::RankWorkspace,
    inertia::{CongruenceOutput, PivotBlock},
    least_squares::{check_gram_least_squares, gram_least_squares_into, GramFitError as Error, GramTarget},
    metric::prepare_metric,
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn main() -> Result<(), Error> {
    let entries = [Q::ONE];
    let mut permutation = [0];
    let mut lower = [Q::ZERO];
    let mut pivots = [PivotBlock::Zero];
    let metric = prepare_metric(
        Matrix::new(1, 1, &entries)?,
        CongruenceOutput { permutation: &mut permutation, lower: &mut lower, pivots: &mut pivots },
        RankWorkspace { integers: &mut [0], indices: &mut [0; 2], rationals: &mut [Q::ZERO] },
    )?;
    let target = GramTarget { pairings: &[Q::from_i128(2)], squared_norm: Q::from_i128(5) };
    let mut response = [Q::ZERO];
    let optimum = gram_least_squares_into(metric, target, &mut response, &mut [Q::ZERO])?;
    assert_eq!(response, [Q::from_i128(2)]);
    assert_eq!(optimum, Q::ONE);
    assert!(check_gram_least_squares(metric, target, &response, optimum)?);
    println!("response = {}; squared residual = {optimum}", response[0]);
    Ok(())
}
```

Expected output:

```text
response = 2; squared residual = 1
```
