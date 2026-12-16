# Generalized Sylvester certificates

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Spectral questions](../README.md#spectral-questions)

### Check a physical spectral collision

The one-dimensional pencils have forms two and four and metrics one and two.
Their generalized value is two in both coordinate systems. A nonzero scalar
kernel witness verifies the collision using the original forms and metrics.

<!-- recipe: verify-generalized-collision -->
```rust
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::inertia::{CongruenceOutput, PivotBlock};
use riemann_encabulator::pencil::{check_generalized_pair, GeneralizedPair};
use riemann_encabulator::sylvester::{check_sylvester_kernel_witness, KernelVerdict};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError as Error};

fn pair<'a>(h: &'a [Q; 1], g: &'a [Q; 1]) -> Result<GeneralizedPair<'a>, Error> {
    Ok(check_generalized_pair(
        Matrix::new(1, 1, h)?,
        Matrix::new(1, 1, g)?,
        CongruenceOutput {
            permutation: &mut [0],
            lower: &mut [Q::ZERO],
            pivots: &mut [PivotBlock::Zero],
        },
        RankWorkspace {
            integers: &mut [0; 2],
            indices: &mut [0; 2],
            rationals: &mut [Q::ZERO; 2],
        },
    ).expect("the scalar metrics are positive"))
}

fn main() -> Result<(), Error> {
    let one = [Q::ONE];
    let two = [Q::from_i128(2)];
    let four = [Q::from_i128(4)];
    let verdict = check_sylvester_kernel_witness(
        pair(&two, &one)?,
        pair(&four, &two)?,
        Matrix::new(1, 1, &one)?,
    ).expect("the witness has the original coordinate shape");
    assert_eq!(verdict, KernelVerdict::Verified);
    println!("generalized collision verified");
    Ok(())
}
```

Expected output:

```text
generalized collision verified
```
