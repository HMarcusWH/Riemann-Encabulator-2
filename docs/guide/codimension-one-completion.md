# Exact codimension-one completion

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 11](11-canonical-schur.md)

### Verify the sum-zero restriction and recover the completion vector

Supply a nonempty symmetric matrix and a valid pivot. The constructor
checks the sum-zero restriction and reconstructs every original
entry as the sum of two completion coefficients. A successful
borrowed proof also evaluates the structured quadratic.

<!-- recipe: checked-codimension-one-completion -->
```rust
use riemann_encabulator::{
    completion::{completion_vector_into, Completion, CompletionError as Error, CompletionRankBound},
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn main() -> Result<(), Error> {
    let entries = [1, -1, -1, -3].map(Q::from_i128);
    let matrix = Matrix::new(2, 2, &entries)?;
    let mut result = [Q::ZERO; 2];
    let mut scratch = [Q::ZERO; 2];
    let Completion::Complete(proof) = completion_vector_into(matrix, 1, &mut result, &mut scratch)?
    else { panic!("expected an exact completion"); };
    assert_eq!(proof.rank_bound(), CompletionRankBound::AtMostTwo);
    let energy = proof.quadratic(&[Q::from_i128(2), Q::ONE])?;
    assert_eq!(energy, Q::from_i128(-3));
    println!("coefficients = ({}, {})", proof.vector()[0], proof.vector()[1]);
    println!("rank bound = {:?}, energy = {energy}", proof.rank_bound());
    Ok(())
}
```

Expected output:

```text
coefficients = (1/2, -3/2)
rank bound = AtMostTwo, energy = -3
```

Provide one output and one staging slot per matrix index. The output
is committed only after exact reconstruction succeeds. A nonzero
restriction pairing identifies nonmatching matrix data at the
reported indices. Capacity errors have a separate typed result.
