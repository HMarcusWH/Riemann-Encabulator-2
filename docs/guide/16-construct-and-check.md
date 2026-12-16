# Construct and verify exact witnesses

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md)

### Construct a signed Gram witness

The supplied vectors define the signed block with coefficient one.
The constructor chooses an exact direction and verifies its Gram
identities. The checked direction applies to that supplied block.

<!-- recipe: construct-gram-witness -->
```rust
use riemann_encabulator::gram_witness::{GramWitnessError as Error, SignedBlock};
use riemann_encabulator::wide::Rational128 as Q;

fn main() -> Result<(), Error> {
    let x = [Q::ONE, Q::ZERO];
    let y = [Q::ONE, Q::from_i128(2)];
    let block = SignedBlock::new(&x, &y, Q::ONE)?;
    let mut direction = [Q::ZERO; 2];
    let witness = block.witness_into(&mut direction)?;
    assert!(witness.strict_negative);
    assert_eq!(block.energy(&direction)?, Q::from_i128(-16));
    println!("w = ({}, {}), energy = {}", direction[0], direction[1], witness.energy);
    Ok(())
}
```

Expected output:

```text
w = (0, 2), energy = -16
```

When the block is part of a larger form, verify the supplied full target
before interpreting the witness as a certificate for that target.

### Recover a codimension-one completion

The completion checks whether a symmetric form vanishes on the zero-sum
space by exact bilinear evaluation. If it does, the returned coefficients
reconstruct every original entry.

<!-- recipe: construct-completion -->
```rust
use riemann_encabulator::completion::{completion_vector_into, Completion, CompletionError as Error};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix};

fn main() -> Result<(), Error> {
    let entries = [Q::ZERO, Q::from_i128(2), Q::from_i128(2), Q::from_i128(4)];
    let matrix = Rational128Matrix::new(2, 2, &entries)?;
    let mut coefficients = [Q::ZERO; 2];
    let mut scratch = [Q::ZERO; 2];
    let Completion::Complete(result) = completion_vector_into(matrix, 1, &mut coefficients, &mut scratch)?
    else { panic!("expected an exact completion"); };
    let values = result.vector();
    assert_eq!(values, &[Q::ZERO, Q::from_i128(2)]);
    println!("completion = ({}, {})", values[0], values[1]);
    Ok(())
}
```

Expected output:

```text
completion = (0, 2)
```

### Verify the ordinary cubic Schur coefficient

The series has (H(t)=2+t), (b(t)=t) and (a(t)=0).
The ordinary third derivative at zero is six times the degree-three
Taylor coefficient. The routine checks the original response equation
using the supplied constant matrix.

<!-- recipe: ordinary-schur-cubic -->
```rust
use riemann_encabulator::schur_jets::{cubic_schur_response, SchurSeriesError as Error, SchurSeriesWorkspace};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix};

fn main() -> Result<(), Error> {
    let constant = [Q::from_i128(2)];
    let derivative = [Q::ONE];
    let h0 = Rational128Matrix::new(1, 1, &constant)?;
    let h1 = Rational128Matrix::new(1, 1, &derivative)?;
    let result = cubic_schur_response(
        h0, h1, &[Q::ZERO], &[Q::ONE], &[Q::ZERO], Q::ZERO,
        SchurSeriesWorkspace {
            factor: &mut [Q::ZERO], permutation: &mut [0], vector: &mut [Q::ZERO],
        },
    )?;
    assert_eq!(result, Q::new(3, 2)?);
    println!("ordinary third derivative = {result}");
    Ok(())
}
```

Expected output:

```text
ordinary third derivative = 3/2
```

[Previous · Verify a metric residual step](15-residual-iteration.md) · Chapter 16 of 16 · [Continue to the cookbook](../COOKBOOK.md)
