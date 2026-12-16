# Check a sharp shifted Gram radius

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Spectral questions](../README.md#spectral-questions)

Supply a positive metric, a predecessor form, the exact response to a
negative shift, and the full Gram including the shell and its coupling.
The verifier checks the shifted equation and the full Gram before returning
the sharp and loose squared radii.

### Verify the full Gram and retain the shift

<!-- recipe: sharp-shifted-gram-radius -->
```rust
use riemann_encabulator::{
    elimination::RankWorkspace,
    inertia::{CongruenceOutput, PivotBlock},
    metric::prepare_metric,
    spectral_bounds::{SpectralBoundError as Error, SpectralPencil, SpectralWorkspace},
    spectral_source::{shifted_gram_radius, ShiftedGramClaim},
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn main() -> Result<(), Error> {
    let metric_entries = [Q::ONE];
    let predecessor = [Q::from_i128(2)];
    let full = [Q::from_i128(2); 4];
    let mut metric_lower = [Q::ZERO; 1];
    let mut metric_permutation = [0; 1];
    let mut metric_pivots = [PivotBlock::Zero; 1];
    let mut lower = [Q::ZERO; 4];
    let mut permutation = [0; 2];
    let mut pivots = [PivotBlock::Zero; 2];
    let mut integers = [0; 6];
    let mut indices = [0; 4];
    let mut rationals = [Q::ZERO; 4];
    let mut shifted = [Q::ZERO; 4];
    let metric = prepare_metric(
        Matrix::new(1, 1, &metric_entries)?,
        CongruenceOutput {
            permutation: &mut metric_permutation,
            lower: &mut metric_lower,
            pivots: &mut metric_pivots,
        },
        RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    )
    .expect("the supplied unit metric is positive");
    let mut work = SpectralWorkspace {
        shifted: &mut shifted,
        factors: CongruenceOutput {
            permutation: &mut permutation,
            lower: &mut lower,
            pivots: &mut pivots,
        },
        rank: RankWorkspace {
            integers: &mut integers,
            indices: &mut indices,
            rationals: &mut rationals,
        },
    };
    let pencil = SpectralPencil::new(Matrix::new(1, 1, &predecessor)?, metric)?;
    let claim = ShiftedGramClaim {
        predecessor: pencil,
        shift: Q::from_i128(-1),
        force: &[Q::from_i128(3)],
        response: &[Q::ONE],
        full: Matrix::new(2, 2, &full)?,
        center: Q::from_i128(3),
        point: Q::ONE,
        claimed_squared_radius: Some(Q::from_i128(4)),
    };
    let radius = shifted_gram_radius(claim, &mut work)?.expect("valid shifted Gram");
    assert_eq!(radius.sharp_squared, Q::from_i128(4));
    assert_eq!(radius.loose_squared, Q::from_i128(6));
    println!("sharp squared radius = {}", radius.sharp_squared);
    println!("loose squared radius = {}", radius.loose_squared);
    Ok(())
}
```

Expected output:

```text
sharp squared radius = 4
loose squared radius = 6
```
