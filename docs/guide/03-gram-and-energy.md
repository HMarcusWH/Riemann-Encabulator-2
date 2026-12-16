# 3. Gram algebra and finite energies

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Foundations](../MATHEMATICAL_FOUNDATIONS.md)

## Weighted Gram forms

For matching finite arrays w, a and b, define G(a,b) = sum_i w_i a_i b_i. The two-vector Gram form stores three entries:

```text
AA = G(a,a)      AB = G(a,b)      BB = G(b,b)

       [ AA AB ]
   G = [ AB BB ]       det(G) = AA*BB - AB²
```

Integer functions return i128 entries or a Gram2. Rational functions return exact Rational values or a RationalGram2. Ordinary sums allow signed weights; only the separately checked nonnegative-weight determinant entry point guarantees the premise for the nonnegative determinant theorem. A caller-constructed Gram2 or RationalGram2 does not establish mathematical provenance.

### Check a Gram determinant and its ordered minors

With unit weights, the two coordinate vectors give the identity Gram matrix. The ordered pair sum includes both (i,j) and (j,i), so it is twice the determinant, not the determinant itself.

<!-- recipe: weighted-gram -->
```rust
use riemann_encabulator::{gram, rational::Rational as Q, Error};

fn main() -> Result<(), Error> {
    let w = [1, 1];
    let a = [1, 0];
    let b = [0, 1];
    assert_eq!(gram::weighted_inner_product(&w, &a, &b)?, 0);
    let g = gram::weighted_gram(&w, &a, &b)?;
    assert_eq!((g.aa, g.ab, g.bb), (1, 0, 1));
    assert_eq!(g.determinant()?, 1);
    let a = a.map(Q::from_integer);
    let b = b.map(Q::from_integer);
    let w = w.map(Q::from_integer);
    let g = gram::rational_weighted_gram(&w, &a, &b)?;
    assert_eq!(gram::rational_weighted_inner_product(&w, &a, &b)?, Q::ZERO);
    let det = g.determinant()?;
    let minors = gram::rational_ordered_minors(&w, &a, &b)?;
    assert_eq!(det, Q::ONE);
    assert_eq!(minors, Q::from_integer(2));
    assert_eq!(gram::rational_nonnegative_gram_determinant(&w, &a, &b)?, det);
    let signed = [Q::ONE, Q::from_integer(-1)];
    let negative = gram::rational_weighted_gram(&signed, &a, &b)?.determinant()?;
    assert_eq!(negative, Q::from_integer(-1));
    assert_eq!(gram::rational_nonnegative_gram_determinant(&signed, &a, &b),
               Err(Error::InvalidDomain));
    println!("determinant: {det}; ordered minors: {minors}");
    println!("signed determinant: {negative}");
    Ok(())
}
```

Expected output:

```text
determinant: 1/1; ordered minors: 2/1
signed determinant: -1/1
```

The identity relates exact mathematical quantities. Two different evaluation orders may have different intermediate-overflow behavior.

## Finite energies

For E(x) = sum_i w_i x_i², positive-part energy replaces x_i with max(x_i,0). The weights themselves are unchanged. The rational signed expansion computes E(a+c*b) from E(a), E(b), and G(a,b) without allocating the shifted vector.

### Evaluate squares, positive parts and an energy expansion

These functions are finite algebra, not numerical integration over an underlying continuous function.

<!-- recipe: finite-energy -->
```rust
use riemann_encabulator::{energy, rational::Rational as Q, Error};

fn main() -> Result<(), Error> {
    let w = [2, 3];
    let x = [-2, 1];
    let e = energy::weighted_square_sum(&w, &x)?;
    let positive = energy::weighted_positive_square_sum(&w, &x)?;
    assert_eq!((e, positive), (11, 3));
    let wq = w.map(Q::from_integer);
    let xq = x.map(Q::from_integer);
    assert_eq!(energy::rational_weighted_square_sum(&wq, &xq)?, Q::from_integer(11));
    assert_eq!(energy::rational_weighted_positive_square_sum(&wq, &xq)?, Q::from_integer(3));
    let shifted = energy::rational_signed_energy(
        &[Q::ONE, Q::ONE], &[Q::ONE, Q::ZERO], &[Q::ZERO, Q::ONE],
        Q::from_integer(2),
    )?;
    assert_eq!(shifted, Q::from_integer(5));
    assert_eq!(energy::weighted_positive_square_sum(&[-1], &[2])?, -4);
    assert_eq!(energy::weighted_square_sum(&[1], &[]), Err(Error::DimensionMismatch));
    println!("square sum: {e}; positive part: {positive}");
    println!("expanded energy: {shifted}");
    Ok(())
}
```

Expected output:

```text
square sum: 11; positive part: 3
expanded energy: 5/1
```

Signed weights can yield negative square and positive-part sums. Nonnegative inputs to the square alone do not make a signed weighted sum nonnegative.

## Cost and scope

Weighted inner products and energy sums take linear work and constant auxiliary storage. Ordered minors take quadratic work. All require matching slices; empty sums are zero. No continuous-integral estimate, implicit positivity, application-specific operator or automatic certification is implied.

[Previous · Matrices](02-matrices.md) · Chapter 3 of 16 · [Next · Mathematical certificates](04-certificates.md)
