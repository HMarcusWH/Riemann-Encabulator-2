# 5. Polynomials and coordinates

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Foundations](../MATHEMATICAL_FOUNDATIONS.md)

## Coefficient representation

Use ascending-degree Rational coefficients. For p(x)=1-2x+3x², the input slice is [1,-2,3], not [3,-2,1]. Trailing zeros do not change mathematical degree. An empty or all-zero polynomial has no degree.

### Evaluate, differentiate, add and multiply

Evaluation uses checked Horner arithmetic. Higher derivative evaluation does not need a temporary coefficient array. Operations writing coefficients require exact effective output lengths.

<!-- recipe: polynomial-arithmetic -->
```rust
use riemann_encabulator::{polynomial as p, rational::Rational as Q, Error};

fn main() -> Result<(), Error> {
    let a = [1, -2, 3, 0].map(Q::from_integer);
    assert_eq!(p::degree(&a), Some(2));
    assert_eq!(p::degree(&[Q::ZERO]), None);
    let x = Q::from_integer(2);
    let value = p::evaluate(&a, x)?;
    let slope = p::evaluate_derivative(&a, 1, x)?;
    assert_eq!(value, Q::from_integer(9));
    assert_eq!(slope, Q::from_integer(10));
    assert_eq!(p::evaluate_derivative(&a, 3, x)?, Q::ZERO);
    let mut derivative = [Q::ZERO; 2];
    p::derivative_into(&a, &mut derivative)?;
    assert_eq!(derivative, [-2, 6].map(Q::from_integer));
    let mut sum = [Q::ONE; 3];
    p::add_into(&a, &[-1, 2, -3].map(Q::from_integer), &mut sum)?;
    assert_eq!(sum, [Q::ZERO; 3]);
    let mut product = [Q::ZERO; 3];
    p::multiply_into(&[Q::ONE, Q::ONE], &[Q::ONE, Q::from_integer(-1)], &mut product)?;
    assert_eq!(product, [1, 0, -1].map(Q::from_integer));
    p::multiply_into(&[], &a, &mut [])?;
    println!("p(2) = {value}; p'(2) = {slope}");
    println!("product coefficients: {}, {}, {}", product[0], product[1], product[2]);
    Ok(())
}
```

Expected output:

```text
p(2) = 9/1; p'(2) = 10/1
product coefficients: 1/1, 0/1, -1/1
```

The derivative of the zero polynomial needs an empty output. A product with a zero polynomial requires an empty output; an addition can retain trailing zeros in its required-size output.

## Interpolation and supplied derivative constraints

For n distinct rational nodes and n exact values, interpolation returns the unique polynomial of degree less than n, represented in n output slots. Supply n scratch slots for the divided differences. Repeated nodes are rejected even if their values agree.

### Reconstruct a polynomial and verify its boundary data

This combines interpolation with the basis constraint checker. Order zero means ordinary evaluation, order one means the first formal derivative.

<!-- recipe: interpolate-and-check -->
```rust
use riemann_encabulator::{basis, polynomial, rational::Rational as Q, Error};

fn exact_slots(n: usize) -> Result<Vec<Q>, std::collections::TryReserveError> {
    let mut slots = Vec::new();
    slots.try_reserve_exact(n)?;
    slots.resize(n, Q::ZERO);
    Ok(slots)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let nodes = [-1, 0, 2].map(Q::from_integer);
    let samples = [6, 1, 9].map(Q::from_integer);
    let mut coefficients = [Q::ZERO; 3];
    let mut scratch = [Q::ZERO; 3];
    polynomial::interpolate_into(&nodes, &samples, &mut coefficients, &mut scratch)?;
    assert_eq!(coefficients, [1, -2, 3].map(Q::from_integer));
    for (&node, &sample) in nodes.iter().zip(&samples) {
        assert_eq!(polynomial::evaluate(&coefficients, node)?, sample);
    }
    let points = [Q::ZERO, Q::ZERO];
    let orders = [0, 1];
    let expected = [Q::ONE, Q::from_integer(-2)];
    let ok = basis::check_polynomial_constraints(&coefficients, &points, &orders, &expected)?;
    assert!(ok);
    assert!(!basis::check_polynomial_constraints(&coefficients, &points, &orders, &[Q::ONE, Q::ZERO])?);
    let before = coefficients;
    let scratch_before = scratch;
    assert_eq!(
        polynomial::interpolate_into(&[Q::ZERO; 3], &samples, &mut coefficients, &mut scratch),
        Err(Error::InvalidDomain),
    );
    assert_eq!(coefficients, before);
    assert_eq!(scratch, scratch_before);
    // A hosted consumer sizes storage from the validated workload.
    let mut dynamic_coefficients = exact_slots(nodes.len())?;
    let mut dynamic_scratch = exact_slots(nodes.len())?;
    polynomial::interpolate_into(&nodes, &samples, &mut dynamic_coefficients, &mut dynamic_scratch)?;
    assert_eq!(dynamic_coefficients.as_slice(), &coefficients[..]);
    // Reuse both buffers for another valid problem of the same size.
    polynomial::interpolate_into(&nodes, &[Q::ONE; 3], &mut dynamic_coefficients, &mut dynamic_scratch)?;
    assert_eq!(dynamic_coefficients.as_slice(), &[Q::ONE, Q::ZERO, Q::ZERO]);
    println!("coefficients: {}, {}, {}", coefficients[0], coefficients[1], coefficients[2]);
    println!("constraints satisfied: {ok}");
    Ok(())
}
```

Expected output:

```text
coefficients: 1/1, -2/1, 3/1
constraints satisfied: true
```

Shape and duplicate-node checks precede writes. An arithmetic failure invalidates both interpolation output and scratch. A unique mathematical interpolant may exist while a required intermediate overflows.

For dynamic input, validate matching node/value lengths and bound the count and quadratic interpolation work before reserving storage. The hosted example sizes both vectors to the node count and reuses them after a successful operation. For addition, multiplication and derivative output use the effective coefficient length (degree plus one, or zero for the zero polynomial); compute lengths with checked arithmetic before allocating. Interpolation always needs the full node count even if the answer has trailing zeros. See [the exact buffer-size table](08-errors-and-resources.md#allocate-exactly-what-the-operation-needs). After an arithmetic error discard the old output and scratch as results; storage can be reused only for a newly initialized computation satisfying the input and buffer contract.

## Induced coordinate metric

A basis matrix B has one row for each monomial coefficient and one column for each coordinate. Given c, the represented monomial coefficient vector is Bc. The metric is the squared Euclidean norm of that image, not the squared coordinate norm or a continuous function norm.

### Measure a non-orthonormal coordinate representation

With B=[[1,1],[0,1]] and c=[1,1], the coefficient image is [2,1], whose squared norm is 5, not 2.

<!-- recipe: coordinate-metric -->
```rust
use riemann_encabulator::{basis, matrix::RationalMatrix, rational::Rational as Q, Error};

fn main() -> Result<(), Error> {
    let entries = [1, 1, 0, 1].map(Q::from_integer);
    let b = RationalMatrix::new(2, 2, &entries)?;
    let norm = basis::coordinate_norm_squared(b, &[Q::ONE, Q::ONE])?;
    assert_eq!(norm, Q::from_integer(5));
    let dependent = [Q::ONE, Q::ONE];
    let b2 = RationalMatrix::new(1, 2, &dependent)?;
    let zero_image = basis::coordinate_norm_squared(b2, &[Q::ONE, Q::from_integer(-1)])?;
    assert_eq!(zero_image, Q::ZERO);
    println!("coefficient-image norm squared: {norm}");
    println!("dependent basis, nonzero coordinates: {zero_image}");
    Ok(())
}
```

Expected output:

```text
coefficient-image norm squared: 5/1
dependent basis, nonzero coordinates: 0/1
```

Rank-deficient B is permitted. The induced form may be a seminorm. The routine neither orthogonalizes B nor solves for c.

## Cost and scope

Horner evaluation is linear in effective length after the coefficient scan. Convolution multiplication is quadratic for similarly sized polynomials; interpolation uses O(n²) checked operations and explicit n+n caller slots. Constraint checking evaluates every supplied constraint even after a false one. These are exact finite polynomial operations, not a general fit, analytic approximation theorem, or constraint optimizer.

[Previous · Mathematical certificates](04-certificates.md) · Chapter 5 of 16 · [Next · Blocks and Schur complements](06-blocks-and-schur.md)
