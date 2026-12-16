# Exact cells, Laplace jets and weighted energy

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md)

### Integrate two polynomials on rational cells

Coefficients are ascending powers of the cell's local coordinate. The
integrator uses the union of input knots. An optional weight is a third
polynomial field with the same domain. Point queries and one-sided jets
use the explicit endpoint convention.

<!-- recipe: rational-cell-product -->
```rust
use riemann_encabulator::piecewise::{integrate_product, IntegralWorkspace, PolynomialCells};
use riemann_encabulator::wide::{Rational128 as Q, WideError as Error};

fn main() -> Result<(), Error> {
    let knots = [Q::ZERO, Q::ONE];
    let left = [&[Q::ZERO, Q::ONE][..]];
    let right = [&[Q::ONE, Q::from_i128(-1)][..]];
    let left = PolynomialCells::new(&knots, &left)?;
    let right = PolynomialCells::new(&knots, &right)?;
    let work = IntegralWorkspace {
        left: &mut [Q::ZERO; 2], right: &mut [Q::ZERO; 2],
        product: &mut [Q::ZERO; 3], weight: &mut [],
    };
    let value = integrate_product(&left, &right, None, work)?;
    assert_eq!(value, Q::new(1, 6)?);
    println!("product integral = {value}");
    Ok(())
}
```

Expected output:

```text
product integral = 1/6
```

A successful Bernstein bound certifies the whole cell. If that check
returns false, it provides no positivity verdict. The polynomial
`(x−1/3)²` has a negative middle Bernstein coefficient on any interval
strictly containing its root.

### Build a confluent Laplace Gram

Positive distinct nodes may have positive multiplicities. With one node
of multiplicity two, the power basis consists of the exponential and
its product with the time coordinate. For ordinary derivative coordinates
the odd jet changes sign.

<!-- recipe: grouped-laplace-gram -->
```rust
use riemann_encabulator::laplace_gram::{
    check_laplace_gram, confluent_laplace_determinant, laplace_gram_into, Convention, LaplaceNodes,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix, WideError as Error};

fn main() -> Result<(), Error> {
    let family = LaplaceNodes::new(&[Q::ONE], &[2])?;
    let mut gram = [Q::ZERO; 4];
    laplace_gram_into(&family, Convention::PowerBasis, &mut gram)?;
    let matrix = Rational128Matrix::new(2, 2, &gram)?;
    assert!(check_laplace_gram(&family, Convention::PowerBasis, matrix)?);
    let determinant = confluent_laplace_determinant(&family)?;
    assert_eq!(determinant, Q::new(1, 16)?);
    println!("determinant = {determinant}");
    Ok(())
}
```

Expected output:

```text
determinant = 1/16
```

### Compare an exact weighted power moment

The same nonnegative weights define the total mass, the first moment
and the chosen higher moment. The result states the cross-powered
inequality without evaluating fractional roots.

<!-- recipe: weighted-jensen -->
```rust
use riemann_encabulator::energy_bounds::{weighted_jensen, SampleMode};
use riemann_encabulator::wide::{Rational128 as Q, WideError as Error};

fn main() -> Result<(), Error> {
    let weights = [Q::ONE, Q::ONE];
    let samples = [Q::ONE, Q::from_i128(3)];
    let result = weighted_jensen(&weights, &samples, SampleMode::Nonnegative, 2)?;
    assert!(result.inequality.within_budget);
    println!("Jensen: {} <= {}", result.inequality.value, result.inequality.budget);
    Ok(())
}
```

Expected output:

```text
Jensen: 16 <= 20
```

[Previous · Weighted finite forms and signed masses](13-weighted-finite-forms.md) · Chapter 14 of 16 · [Next · Verify a metric residual step](15-residual-iteration.md)
