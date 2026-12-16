# Centered moments and repeated-node interpolation

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md)

These exercises use the bounded exact `Rational128` type. Finite coefficient
vectors use ascending powers and projections use ascending centered indices.
The functions borrow the caller's storage and report a checked arithmetic
failure if an intermediate exceeds the rational representation.

### Project a centered window

A five-entry window has indices −2, −1, 0, 1, 2. Keeping its exterior fixed
leaves exactly three slots to set so that the first three moments vanish.
Use the verifier when the candidate vector came from another computation.

<!-- recipe: boundary-flat-moments -->
```rust
use riemann_encabulator::moments::{
    boundary_flat_project_into, check_projection_result, moments_into,
};
use riemann_encabulator::wide::{Rational128 as Q, WideError as Error};

fn main() -> Result<(), Error> {
    let source = [Q::ONE, Q::ZERO, Q::ZERO, Q::ZERO, Q::ZERO];
    let mut projected = [Q::ZERO; 5];
    boundary_flat_project_into(&source, &mut projected)?;
    assert!(check_projection_result(&source, &projected)?);
    let mut moments = [Q::ONE; 3];
    moments_into(&projected, &mut moments)?;
    assert_eq!(moments, [Q::ZERO; 3]);
    println!("window = [{}, {}, {}, {}, {}]", projected[0], projected[1],
        projected[2], projected[3], projected[4]);
    Ok(())
}
```

Expected output:

```text
window = [1, -3, 3, -1, 0]
```

### Recover a polynomial from jets

For `p(x) = 1 + 2x + 3x²` the jet at zero starts with `[1, 2]`, and the
value at one is `6`. The higher-order jet convention is the coefficient of
`t^k` in `p(x+t)`. Convert ordinary derivatives by dividing by `k!`.
A problem with total multiplicity `M` needs `M` output entries and `2M`
scratch entries for interpolation.

<!-- recipe: repeated-node-hermite -->
```rust
use riemann_encabulator::hermite::{
    check_hermite_interpolation, hermite_interpolate_into, normalized_confluent_det,
};
use riemann_encabulator::wide::{Rational128 as Q, WideError as Error};

fn main() -> Result<(), Error> {
    let nodes = [Q::ZERO, Q::ONE];
    let multiplicities = [2, 1];
    let values = [Q::ONE, Q::from_i128(2), Q::from_i128(6)];
    let mut polynomial = [Q::ZERO; 3];
    let mut scratch = [Q::ZERO; 6];
    hermite_interpolate_into(&nodes, &multiplicities, &values, &mut polynomial, &mut scratch)?;
    assert!(check_hermite_interpolation(
        &nodes, &multiplicities, &values, &polynomial, &mut scratch,
    )?);
    assert_eq!(normalized_confluent_det(&nodes, &multiplicities)?, Q::ONE);
    println!("p = {} + {}x + {}x^2", polynomial[0], polynomial[1], polynomial[2]);
    Ok(())
}
```

Expected output:

```text
p = 1 + 2x + 3x^2
```

Use a single group per distinct node, with positive multiplicity and values
in ascending jet order within each group. The checker verifies the degree
bound and all supplied jets. If interpolation reports a late arithmetic
failure, discard the output buffer.

[Previous · Errors, resources and integration](08-errors-and-resources.md) · Chapter 9 of 16 · [Next · Solve one exact system](10-linear-systems.md)
