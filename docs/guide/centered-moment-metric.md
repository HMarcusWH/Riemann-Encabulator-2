# Centered moment carriers and their full physical Gram

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 9](09-moments-and-jets.md)

### Compute a centered physical moment Gram

The cutoff-four even carrier has one free coordinate at the center.
With a chart parameter of one, its lifted Gram records the whole column,
including the four mirrored anchor pairs.

<!-- recipe: centered-physical-moment-gram -->
```rust
use riemann_encabulator::metric::physical_gram_into;
use riemann_encabulator::moment_space::{build_moment_basis_into, Parity};
use riemann_encabulator::wide::{Rational128 as Q, WideError as Error};

fn main() -> Result<(), Error> {
    let mut anchors = [[Q::ZERO; 4]];
    let basis = build_moment_basis_into(4, Parity::Even, &mut anchors)?;
    let mut gram = [Q::ZERO];
    physical_gram_into(basis, Q::ONE, &mut gram)?;
    assert_eq!(basis.dimension(), 1);
    assert!(gram[0] > Q::ONE);
    println!("physical Gram exceeds the free diagonal");
    Ok(())
}
```

Expected output:

```text
physical Gram exceeds the free diagonal
```
