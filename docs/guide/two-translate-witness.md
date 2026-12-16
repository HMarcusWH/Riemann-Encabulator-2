# Real two-translate blocks

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 11](11-canonical-schur.md)

### Check a real equal-diagonal negative direction

Check the full two-by-two matrix for equal diagonal and matching
off-diagonal entries before using the equal-diagonal formulas.
This fractional example has one positive and one negative direction.
The verifier evaluates the supplied direction in the actual block.

<!-- recipe: real-two-translate-witness -->
```rust
use riemann_encabulator::{
    translate2::EqualDiagonalBlock,
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError as Error},
};

fn main() -> Result<(), Error> {
    let d = Q::new(1, 2)?;
    let c = Q::new(3, 4)?;
    let entries = [d, c, c, d];
    let block = EqualDiagonalBlock::from_matrix(Matrix::new(2, 2, &entries)?)?;
    let report = block.classify()?;
    let witness = block.negative_witness()?.expect("negative direction");
    assert!(block.check_negative_witness(witness)?);
    assert_eq!(report.inertia.negative, 1);
    println!("determinant = {}, negative count = {}", report.determinant, report.inertia.negative);
    println!("direction = ({}, {}), energy = {}", witness.direction[0], witness.direction[1], witness.energy);
    Ok(())
}
```

Expected output:

```text
determinant = -5/16, negative count = 1
direction = (-3/4, 1/2), energy = -5/32
```

The signs of $d+c$ and $d-c$ give inertia by exact comparison.
Materializing a determinant, quadratic or witness can require wider
arithmetic than these signs. Compare a Gram background separately
with its validated margin or evaluate the complete symmetric target
on the checked direction.
