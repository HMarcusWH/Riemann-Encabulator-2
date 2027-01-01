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

### Bound a local coefficient from circle data

For `cauchy_coefficient_bound`, both functions must be meromorphic at the
same center $c$ and holomorphic on a neighborhood of the entire region
$0<|z-c|\le r$. The caller establishes the domain and uniform bounds over
the whole circle. The routine checks the scalar budgets and computes
$E r^{-j}$ for the sum $E$ of raw, correction and recovery bounds.
For `coefficient_survives`, use a lower modulus bound at the same center,
index and normalization. It must strictly exceed the estimated error.

A circle estimate alone can give the wrong conclusion. Take $f=1$ and
$g=1-1/(1-3z)$. On the unit circle the difference has modulus at most
$1/2$, yet the constant coefficients at zero are 1 and 0. The pole at
$1/3$ violates the domain assumption. The scalar comparison cannot detect it.

For a valid example take $f=1/z$ and $g=3/(2z)$. On the circle of radius
2 the error is $1/4$. At index $-1$ the residue error is bounded by
$2/4=1/2$, smaller than the reference modulus 1. The central pole is allowed.
