# Truncated Laurent coefficients

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 13](13-weighted-finite-forms.md)

Use signed exponents when multiplying or inverting a prefix. A truncated
series records the first exponent at which its coefficients are unknown.
Shifting by a negative power can move that cutoff to zero or below.

### Multiply a prefix by a negative power

<!-- recipe: truncated-laurent-product -->
```rust
use riemann_encabulator::{
    laurent::{multiply_into, Laurent, LaurentError as Error},
    wide::Rational128 as Q,
};

fn main() -> Result<(), Error> {
    let prefix = Laurent::truncated(0, &[Q::ONE, Q::ZERO])?;
    let shift = Laurent::exact(-2, &[Q::ONE])?;
    let mut buffer = [Q::ZERO; 2];
    let product = multiply_into(prefix, shift, 0, &mut buffer)?;
    assert_eq!(product.known_below(), Some(0));
    assert_eq!(product.coefficient(0), Err(Error::InsufficientPrecision));
    println!("coefficient at -2 is {}", product.coefficient(-2)?);
    Ok(())
}
```

Expected output:

```text
coefficient at -2 is 1
```

Use `Laurent::exact` for a polynomial whose remaining coefficients are zero.
With a truncated input, keep the cutoff when passing the result to another
operation. The caller-owned buffer only needs to cover the output orders
from the certified lower bound through the requested exclusive cutoff.
