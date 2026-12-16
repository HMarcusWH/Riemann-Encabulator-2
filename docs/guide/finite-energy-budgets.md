# Check a finite residual budget

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 14](14-piecewise-energy-and-laplace.md)

### Verify a fractional balance at one exact point

The constructor needs the actual additive premise. Here `h = 1/4` and
`sqrt(h) = 1/2` is supplied as an exact rational. The exponents are `1/2`
and `3/2`. The checked balance gives a residual lower bound of `1/2`.

<!-- recipe: fractional-residual-balance -->
```rust
use riemann_encabulator::energy_bounds::{balanced_tradeoff, Tradeoff};
use riemann_encabulator::wide::{Rational128 as Q, WideError as Error};

fn main() -> Result<(), Error> {
    let half = Q::new(1, 2)?;
    let tradeoff = Tradeoff {
        point: Q::new(1, 4)?,
        radius: Q::ONE,
        amplitude: Q::from_i128(2),
        coefficient: Q::ONE,
        force: Q::from_i128(4),
        residual: half,
        orders: [1, 3],
        denominator: 2,
    };
    let lower = balanced_tradeoff(tradeoff, half, 3)?;
    assert_eq!(lower, Some(half));
    let missing_premise = Tradeoff { residual: Q::ZERO, ..tradeoff };
    assert_eq!(balanced_tradeoff(missing_premise, half, 3)?, None);
    println!("certified lower bound = {}", lower.unwrap());
    Ok(())
}
```

Expected output:

```text
certified lower bound = 1/2
```
