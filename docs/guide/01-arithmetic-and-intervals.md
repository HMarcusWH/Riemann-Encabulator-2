# 1. Arithmetic and intervals

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Foundations](../MATHEMATICAL_FOUNDATIONS.md)

Use `numeric` for checked i128 arithmetic and finite dot products over i64 inputs. Use `rational::Rational` when the data are exact fractions. Use `interval::Interval` when the input is a closed range with exact rational endpoints.

## Represent numbers

A rational is normalized to lowest terms with a positive i64 denominator. Its numerator is an i64, zero is 0/1, and order is exact. `Rational::new` rejects a nonpositive denominator; it does not normalize a caller-supplied negative denominator. `from_integer` is infallible. The ZERO and ONE constants are convenient initial values. There is no implicit float conversion or arbitrary-precision fallback.

### Checked integer and rational dot products

Scalar integer operations take i128. Integer dot products take matching slices of i64 and accumulate in i128.

<!-- recipe: checked-integers -->
```rust
use riemann_encabulator::{numeric, rational::Rational, Error};

fn main() -> Result<(), Error> {
    assert_eq!(numeric::add(2, 3)?, 5);
    assert_eq!(numeric::sub(2, 3)?, -1);
    assert_eq!(numeric::mul(-2, 3)?, -6);
    assert_eq!(numeric::square(-3)?, 9);
    let dot = numeric::dot(&[1, 2], &[3, 4])?;
    assert_eq!(dot, 11);
    assert_eq!(numeric::dot(&[], &[])?, 0);
    assert_eq!(numeric::dot(&[1], &[]), Err(Error::DimensionMismatch));
    assert_eq!(numeric::add(i128::MAX, 1), Err(Error::Overflow));

    let a = [Rational::new(1, 2)?, Rational::new(1, 3)?];
    let b = [Rational::from_integer(2), Rational::from_integer(3)];
    let exact = numeric::rational_dot(&a, &b)?;
    assert_eq!(exact, Rational::from_integer(2));
    println!("integer dot: {dot}");
    println!("rational dot: {exact}");
    Ok(())
}
```

Expected output:

```text
integer dot: 11
rational dot: 2/1
```

Empty matching slices have zero dot product. Intermediate overflow can occur even if a different evaluation order would fit.

### Fractions and checked arithmetic

Normalization, accessors, ordering and the checked operations preserve the exact stored mathematical value.

<!-- recipe: rational-representation -->
```rust
use riemann_encabulator::{rational::Rational, Error};

fn main() -> Result<(), Error> {
    let a = Rational::new(2, 4)?;
    let b = Rational::new(1, 3)?;
    assert_eq!((a.numerator(), a.denominator()), (1, 2));
    assert!(a > b);
    assert_eq!(a.checked_sub(b)?, Rational::new(1, 6)?);
    assert_eq!(a.checked_mul(b)?, Rational::new(1, 6)?);
    assert_eq!(a.checked_div(b)?, Rational::new(3, 2)?);
    assert_eq!(a.checked_neg()?, Rational::new(-1, 2)?);
    assert_eq!(Rational::new(0, 3)?, Rational::ZERO);
    assert_eq!(Rational::new(1, -2), Err(Error::InvalidDomain));
    assert_eq!(a.checked_div(Rational::ZERO), Err(Error::InvalidDomain));
    assert_eq!(Rational::from_integer(i64::MIN).checked_neg(), Err(Error::Overflow));
    let sum = a.checked_add(b)?;
    assert_eq!(sum, Rational::new(5, 6)?);
    println!("{a} + {b} = {sum}");
    Ok(())
}
```

Expected output:

```text
1/2 + 1/3 = 5/6
```

Use checked methods and propagate or handle errors rather than assuming every expression can be represented.

## Closed intervals

An interval [a,b] contains every real number between its exact endpoints, including both endpoints. Endpoint arithmetic encloses results over the two input ranges. It is not a correlation-aware uncertainty model.

### Multiply and divide closed ranges

The product takes the minimum and maximum of four endpoint products. Division rejects a range containing zero, including zero at an endpoint.

<!-- recipe: closed-intervals -->
```rust
use riemann_encabulator::{interval::Interval, rational::Rational as Q, Error};

fn main() -> Result<(), Error> {
    let a = Interval::new(Q::from_integer(-1), Q::from_integer(2))?;
    let b = Interval::new(Q::from_integer(3), Q::from_integer(4))?;
    let product = a.checked_mul(b)?;
    assert_eq!(product.lower(), Q::from_integer(-4));
    assert_eq!(product.upper(), Q::from_integer(8));
    assert!(product.contains(Q::ZERO));
    assert_eq!(a.checked_add(b)?, Interval::new(Q::from_integer(2), Q::from_integer(6))?);
    assert_eq!(a.checked_sub(b)?, Interval::new(Q::from_integer(-5), Q::from_integer(-1))?);
    let quotient = Interval::point(Q::ONE).checked_div(b)?;
    assert_eq!(quotient, Interval::new(Q::new(1, 4)?, Q::new(1, 3)?)?);
    assert_eq!(b.checked_div(a), Err(Error::InvalidDomain));
    assert_eq!(Interval::new(Q::ONE, Q::ZERO), Err(Error::InvalidDomain));
    println!("product: [{}, {}]", product.lower(), product.upper());
    println!("reciprocal: [{}, {}]", quotient.lower(), quotient.upper());
    Ok(())
}
```

Expected output:

```text
product: [-4/1, 8/1]
reciprocal: [1/4, 1/3]
```

These are scalar exact interval operations. They do not verify an interval-valued matrix, infer measurement uncertainty, or provide arbitrary-precision interval rounding.

## Practical capacity

A fraction's stored numerator is in the signed i64 range and its positive denominator is at most 9,223,372,036,854,775,807. Checked integer scalar operations instead use signed i128. For example, 1/1,000,000,000 squared has denominator 10^18 and fits; 1/10,000,000,000 squared has denominator 10^20 and does not. Even a small matrix or short expression can exceed the representation when products or sums grow; no dimension alone guarantees success. See the executable [fractional certificate example](04-certificates.md#verify-a-fractional-matrix) for the small-shift rejection and [error and workspace guidance](08-errors-and-resources.md) for what to do with a failure. Never reinterpret Overflow as a rounded answer.

## Cost and limits

Scalar checked integer work is fixed-width. Rational normalization uses Euclidean steps depending on the component magnitudes. Dot products are linear in length and use constant auxiliary storage. An interval uses a fixed number of checked rational operations; it can reject an unrepresentable endpoint rather than round outward.

See [numerical contracts](../NUMERICS.md) and [errors and resources](08-errors-and-resources.md).

Chapter 1 of 16 · [Next · Matrices](02-matrices.md)
