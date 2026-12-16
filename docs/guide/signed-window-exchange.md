# Compute exact energy in two window channels

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Spectral questions](../README.md#spectral-questions)

The two supplied window maps use one checked positive-definite codomain
metric. The sum and difference channels contribute their squared
metric energies divided by two. Their sum is the combined
concentration. Their difference gives the signed exchange energy.

### Verify both channel energies

<!-- recipe: signed-window-exchange -->
```rust
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::energy_exchange::{exchange_components, ExchangeError as Error, ExchangeWindows};
use riemann_encabulator::inertia::{CongruenceOutput, PivotBlock};
use riemann_encabulator::metric::prepare_metric;
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix};

fn main() -> Result<(), Error> {
    let metric_entries = [Q::ONE];
    let (mut order, mut lower, mut pivots) = ([0; 1], [Q::ZERO; 1], [PivotBlock::Zero; 1]);
    let metric = prepare_metric(
        Matrix::new(1, 1, &metric_entries)?,
        CongruenceOutput { permutation: &mut order, lower: &mut lower, pivots: &mut pivots },
        RankWorkspace { integers: &mut [0; 1], indices: &mut [0; 2], rationals: &mut [Q::ZERO; 1] },
    )?;
    let first = [Q::ONE];
    let second = [Q::from_i128(2)];
    let windows = ExchangeWindows::new(Matrix::new(1, 1, &first)?, Matrix::new(1, 1, &second)?, metric)?;
    let energies = exchange_components(windows, &[Q::ONE], &mut [Q::ZERO; 2])?;
    assert_eq!(energies.plus, Q::new(9, 2)?);
    assert_eq!(energies.minus, Q::new(1, 2)?);
    assert_eq!(energies.concentration, Q::from_i128(5));
    assert_eq!(energies.signed, Q::from_i128(4));
    println!("plus = {}, minus = {}, signed = {}", energies.plus, energies.minus, energies.signed);
    Ok(())
}
```

Expected output:

```text
plus = 9/2, minus = 1/2, signed = 4
```
