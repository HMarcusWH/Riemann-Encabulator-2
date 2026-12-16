# Physical core and complement bounds

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Spectral questions](../README.md#spectral-questions)

### Verify a whole-complement shift

The first coordinate is the core. The diagonal entry in the discarded
coordinate is fully included in the squared leakage bound.

<!-- recipe: verify-whole-complement-shift -->
```rust
use riemann_encabulator::core_certificate::{
    core_shift_certificate, CoreShiftError as Error, CoreShiftInput, CoreShiftVerdict,
    CoreShiftWorkspace,
};
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::inertia::{CongruenceOutput, PivotBlock};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix};

fn main() -> Result<(), Error> {
    let form = [Q::ZERO, Q::ZERO, Q::ZERO, Q::new(-1, 8)?];
    let axis = [Q::ONE, Q::ZERO];
    let verdict = core_shift_certificate(
        CoreShiftInput {
            form: Matrix::new(2, 2, &form)?,
            basis: Matrix::new(2, 1, &axis)?,
            coordinates: Matrix::new(1, 2, &axis)?,
            leakage_bound: Q::new(1, 4)?,
            shift: Q::ONE,
        },
        CoreShiftWorkspace {
            core: &mut [Q::ZERO],
            products: &mut [Q::ZERO; 2],
            factors: CongruenceOutput {
                permutation: &mut [0],
                lower: &mut [Q::ZERO],
                pivots: &mut [PivotBlock::Zero],
            },
            rank: RankWorkspace {
                integers: &mut [0; 2],
                indices: &mut [0; 2],
                rationals: &mut [Q::ZERO; 2],
            },
        },
    )?;
    let CoreShiftVerdict::Verified(evidence) = verdict else {
        panic!("this supplied physical certificate is valid");
    };
    assert_eq!(evidence.leakage_squared(), Q::new(1, 64)?);
    println!("squared leakage = {}", evidence.leakage_squared());
    Ok(())
}
```

Expected output:

```text
squared leakage = 1/64
```
