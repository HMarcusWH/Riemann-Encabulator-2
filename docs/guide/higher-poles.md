# Higher-order pole coefficients and isolation

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 14](14-piecewise-energy-and-laplace.md)

Store real pole terms with a positive order and signed coefficient. To
isolate a point from a supplied coordinate list, provide a vertical
center line, an open interval and an optional positive radius cap.
The disk record carries the squared radius.

### Compute a normalized jet and verify a capped disk

<!-- recipe: higher-pole-jet-and-isolation -->
```rust
use riemann_encabulator::{
    atomic_spectral::{
        group_pole_terms_into, isolated_pole, rational_pole_jets, verify_isolation,
        Isolation, IsolationRequest, PoleError as Error, PolePoint, PoleTerm,
    },
    wide::Rational128 as Q,
};

fn main() -> Result<(), Error> {
    let terms = [PoleTerm {
        pole: Q::from_i128(2),
        order: 2,
        coefficient: Q::from_i128(3),
    }];
    let mut groups = terms;
    let groups = group_pole_terms_into(&terms, &mut groups)?;
    let mut jets = [Q::ZERO; 3];
    rational_pole_jets(groups, Q::ONE, &mut jets)?;
    println!("normalized order two = {}", jets[2]);

    let points = [PolePoint { real: Q::ZERO, imaginary: Q::ZERO }];
    let request = IsolationRequest {
        sigma: Q::ONE,
        lower: Q::from_i128(-10),
        upper: Q::ONE,
        radius_cap: Some(Q::from_i128(2)),
    };
    let outcome = isolated_pole(&points, request)?;
    let Isolation::Isolated(disk) = outcome else {
        panic!("this inventory has a feasible disk");
    };
    assert!(verify_isolation(&points, request, outcome)?);
    println!("squared radius = {}", disk.squared_radius);
    Ok(())
}
```

Expected output:

```text
normalized order two = 9
squared radius = 21/8
```
