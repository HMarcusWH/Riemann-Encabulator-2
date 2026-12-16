# Exact ground level brackets

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Spectral questions](../README.md#spectral-questions)

### Bracket a generalized ground level

The scalar form is −6 in a coordinate with squared physical norm 2.
The midpoint of the initial enclosure reaches the exact physical level −3.

<!-- recipe: bracket-physical-ground -->
```rust
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::inertia::{CongruenceOutput, PivotBlock};
use riemann_encabulator::metric::prepare_metric;
use riemann_encabulator::spectral_bounds::{
    bracket_eigenvalue, SpectralBoundError as Error, SpectralPencil, SpectralWorkspace,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix};

fn main() -> Result<(), Error> {
    let metric_entries = [Q::from_i128(2)];
    let form_entries = [Q::from_i128(-6)];
    let mut metric_permutation = [0];
    let mut metric_lower = [Q::ZERO];
    let mut metric_pivots = [PivotBlock::Zero];
    let metric = prepare_metric(
        Matrix::new(1, 1, &metric_entries)?,
        CongruenceOutput {
            permutation: &mut metric_permutation,
            lower: &mut metric_lower,
            pivots: &mut metric_pivots,
        },
        RankWorkspace { integers: &mut [0], indices: &mut [0; 2], rationals: &mut [Q::ZERO] },
    ).expect("the scalar physical metric is positive");
    let pencil = SpectralPencil::new(Matrix::new(1, 1, &form_entries)?, metric)?;
    let mut work = SpectralWorkspace {
        shifted: &mut [Q::ZERO],
        factors: CongruenceOutput {
            permutation: &mut [0],
            lower: &mut [Q::ZERO],
            pivots: &mut [PivotBlock::Zero],
        },
        rank: RankWorkspace { integers: &mut [0; 2], indices: &mut [0; 2], rationals: &mut [Q::ZERO] },
    };
    let bracket = bracket_eigenvalue(pencil, 1, Q::from_i128(-4), Q::from_i128(-2), 8, &mut work)?;
    assert_eq!((bracket.lower, bracket.upper), (Q::from_i128(-3), Q::from_i128(-3)));
    println!("physical ground = {}", bracket.lower);
    Ok(())
}
```

Expected output:

```text
physical ground = -3
```
