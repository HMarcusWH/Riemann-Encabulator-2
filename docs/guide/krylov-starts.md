# Check the complete Krylov span

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Spectral questions](../README.md#spectral-questions)

Choose the first power explicitly. A singular operator can give a
full span from the initial vector and a smaller span from its image.
The certificate carries the actual basis, exact Gram and closing relation.

### Compare an initial vector and its image

<!-- recipe: krylov-start-ranks -->
```rust
use riemann_encabulator::{
    observations::{
        krylov_span_into, KrylovOutput, KrylovStart, KrylovWorkspace,
        ObservationError as Error,
    },
    wide::{Rational128 as Q, Rational128Matrix as Matrix},
};

fn main() -> Result<(), Error> {
    let data = [Q::ZERO, Q::ONE, Q::ZERO, Q::ZERO];
    let k = Matrix::new(2, 2, &data)?;
    let e = [Q::ZERO, Q::ONE];
    let mut basis = [Q::ZERO; 4];
    let mut gram = [Q::ZERO; 4];
    let mut relation = [Q::ZERO; 2];
    let mut pivots = [0; 2];
    let mut scratch = [Q::ZERO; 10];
    let mut indices = [0; 2];
    for (name, start, rank) in [("vector", KrylovStart::Vector, 2), ("image", KrylovStart::Image, 1)] {
        let span = krylov_span_into(
            k, &e, start,
            KrylovOutput {
                basis_columns: &mut basis,
                gram: &mut gram,
                relation: &mut relation,
                pivot_rows: &mut pivots,
            },
            KrylovWorkspace { rationals: &mut scratch, indices: &mut indices },
        )?;
        assert_eq!(span.rank(), rank);
        println!("{name} rank = {}", span.rank());
    }
    Ok(())
}
```

Expected output:

```text
vector rank = 2
image rank = 1
```
