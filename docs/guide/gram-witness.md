# Exact signed Gram witnesses

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 11](11-canonical-schur.md)

### Construct and check the transverse Gram direction

For a signed block $c(xx^T-yy^T)$, compute the canonical transverse
direction and verify its coordinates and contractions before using
the reported energy. Here the exact Gram determinant is four and the
isolated directional energy is strictly negative.

<!-- recipe: checked-transverse-gram -->
```rust
use riemann_encabulator::{
    gram_witness::{GramWitnessError as Error, SignedBlock},
    wide::Rational128 as Q,
};

fn main() -> Result<(), Error> {
    let x = [Q::ONE, Q::ZERO];
    let y = [Q::ONE, Q::from_i128(2)];
    let block = SignedBlock::new(&x, &y, Q::ONE)?;
    let mut direction = [Q::ZERO; 2];
    let claim = block.witness_into(&mut direction)?;
    let _checked = block.check_witness(claim, &direction)?;
    assert_eq!(direction, [Q::ZERO, Q::from_i128(2)]);
    assert!(claim.strict_negative);
    println!("Gram determinant = {}", claim.determinant);
    println!("direction = ({}, {}), energy = {}", direction[0], direction[1], claim.energy);
    Ok(())
}
```

Expected output:

```text
Gram determinant = 4
direction = (0, 2), energy = -16
```

Use an output slot for each coordinate. Shape and invariant checks
precede writes. Discard the output following a late coordinate
arithmetic failure. A checked direction concerns the supplied block.
For a different symmetric target, use the corresponding dense
directional check.
