# 4. Mathematical certificates

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Foundations](../MATHEMATICAL_FOUNDATIONS.md)

The certificate API verifies supplied exact data, not a factorization algorithm. The proposition is **strict positive definiteness** of a nonempty square, exactly symmetric matrix A. Integer checkers take Matrix views, rational checkers take RationalMatrix views.

## Sufficient positivity test

Given a supplied factor R with matching row count and a strictly positive shift tau, form the residual D = A - tau*I - R*transpose(R). The checker accepts only if the squared Frobenius norm (the sum of all squared residual entries) is strictly less than tau². In that case the positive shift dominates the residual, and the Gram term is nonnegative. The mathematical argument is linked in the [foundations index](../MATHEMATICAL_FOUNDATIONS.md).

```text
A  = [5 2]    R = [1 1]    tau = 3
     [2 5]        [1 1]

R Rᵀ = [2 2]    A - 3I - R Rᵀ = zero
        [2 2]

0 < 9, so the supplied certificate succeeds.
```

### Verify an integer factor and the strict boundary

The factor is supplied by the caller. A zero-column factor is the zero Gram term.

<!-- recipe: integer-certificate -->
```rust
use riemann_encabulator::{
    certificate::{verify_positive_factor, Verdict},
    matrix::Matrix,
    Error,
};

fn main() -> Result<(), Error> {
    let a = Matrix::new(2, 2, &[5, 2, 2, 5])?;
    let r = Matrix::new(2, 2, &[1, 1, 1, 1])?;
    let result = verify_positive_factor(a, r, 3)?;
    assert_eq!(result, Verdict::Certified);
    let boundary = Matrix::new(1, 1, &[2])?;
    let empty_factor = Matrix::new(1, 0, &[])?;
    assert_eq!(verify_positive_factor(boundary, empty_factor, 1)?, Verdict::Inconclusive);
    assert_eq!(verify_positive_factor(a, r, 0), Err(Error::InvalidDomain));
    println!("positive factor: Certified");
    println!("equality boundary: Inconclusive");
    Ok(())
}
```

Expected output:

```text
positive factor: Certified
equality boundary: Inconclusive
```

At equality the sufficient inequality fails, even though the scalar A=2 is positive. Inconclusive is intentionally not Refuted.

### Verify a fractional matrix

The rational checker accepts bounded exact rational matrices, not interval enclosures.

<!-- recipe: rational-certificate -->
```rust
use riemann_encabulator::{
    certificate::{verify_rational_positive_factor, Verdict},
    matrix::RationalMatrix,
    rational::Rational as Q,
    Error,
};

fn main() -> Result<(), Error> {
    let half = Q::new(1, 2)?;
    let data = [half];
    let a = RationalMatrix::new(1, 1, &data)?;
    let r = RationalMatrix::new(1, 0, &[])?;
    assert_eq!(verify_rational_positive_factor(a, r, half)?, Verdict::Certified);
    assert_eq!(verify_rational_positive_factor(a, r, Q::ZERO), Err(Error::InvalidDomain));
    // The target and factor are valid, but the squared shift does not fit.
    let small = Q::new(1, 10_000_000_000)?;
    let small_data = [small];
    let small_a = RationalMatrix::new(1, 1, &small_data)?;
    assert_eq!(small.checked_mul(small), Err(Error::Overflow));
    assert_eq!(verify_rational_positive_factor(small_a, r, small), Err(Error::Overflow));
    println!("fractional certificate: Certified");
    Ok(())
}
```

Expected output:

```text
fractional certificate: Certified
```

All required intermediate values, including the squared residual and squared shift, must fit the Rational representation. The small-shift case has exactly zero residual, yet the reduced denominator of the shift square is 10^20. The checker returns an arithmetic error rather than a verdict. This is a capacity example, not a size threshold or a mathematical refutation.

## Supplied nonpositive witnesses

A nonzero vector x with x-transpose A x <= 0 refutes strict positive definiteness. A value of exactly zero at a nonzero vector does not refute positive semidefiniteness.

### Distinguish a refutation from an inconclusive witness

Check both integer and rational witness entry points. Invalid data produce an error, not a mathematical verdict.

<!-- recipe: nonpositive-witnesses -->
```rust
use riemann_encabulator::{
    certificate::{verify_nonpositive_witness, verify_rational_nonpositive_witness, Verdict},
    matrix::{Matrix, RationalMatrix},
    rational::Rational as Q,
    Error,
};

fn main() -> Result<(), Error> {
    let a = Matrix::new(2, 2, &[1, 0, 0, 0])?;
    assert_eq!(verify_nonpositive_witness(a, &[0, 1])?, Verdict::Refuted);
    assert_eq!(verify_nonpositive_witness(a, &[1, 0])?, Verdict::Inconclusive);
    assert_eq!(verify_nonpositive_witness(a, &[0, 0]), Err(Error::InvalidDomain));
    let data = [Q::new(-1, 2)?];
    let b = RationalMatrix::new(1, 1, &data)?;
    assert_eq!(verify_rational_nonpositive_witness(b, &[Q::ONE])?, Verdict::Refuted);
    assert_eq!(verify_rational_nonpositive_witness(b, &[Q::ZERO]), Err(Error::InvalidDomain));
    println!("zero-energy nonzero witness: Refuted");
    println!("positive-energy witness: Inconclusive");
    println!("negative rational witness: Refuted");
    Ok(())
}
```

Expected output:

```text
zero-energy nonzero witness: Refuted
positive-energy witness: Inconclusive
negative rational witness: Refuted
```

A factor verifier returns Certified or Inconclusive on success. A witness verifier returns Refuted or Inconclusive on success. The common enum also permits caller construction, so a standalone verdict is not an authenticated receipt.

## Obtain and check a candidate certificate

An external solver, mathematical construction or independent program may propose a factor and positive shift, or a nonzero witness. Supply exact rational or integer candidate values and the exact represented target matrix to this library. A candidate obtained from an approximate solver can be converted into a specified rational candidate; the checker independently evaluates that candidate's sufficient condition on the represented matrix. Converting an approximate *target matrix* does not establish that it equals or encloses the intended target; an independent error/correspondence argument is required for such a claim. This library supplies neither a factor generator nor an interval-matrix verifier. On an inconclusive result, consider other evidence or leave the proposition unresolved. On error, no verdict is available. Preserve the proposition, exact inputs and evidence for independent replay; a standalone enum value is not an authenticated proof receipt.

## Result semantics and resources

| Result | Interpretation |
| --- | --- |
| Certified | Supplied sufficient condition proves strict PD of the represented matrix |
| Refuted | Supplied nonzero witness refutes strict PD |
| Inconclusive | Supplied data did not establish the target conclusion |
| Err | Invalid shape/domain or a nonrepresentable intermediate; no verdict |

The factor check takes O(n²*(m+1)) arithmetic for an n-by-m factor; witness checks take O(n²). No additional matrix allocation, search, tolerance, solver or measurement certificate is supplied. See [numerical contracts](../NUMERICS.md) and [limitations](../LIMITATIONS.md).

[Previous · Gram algebra and finite energies](03-gram-and-energy.md) · Chapter 4 of 16 · [Next · Polynomials and coordinates](05-polynomials-and-basis.md)
