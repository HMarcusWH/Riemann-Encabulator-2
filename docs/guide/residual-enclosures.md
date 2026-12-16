# Candidate energy under perturbation

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 15](15-residual-iteration.md)

### Check an exact candidate energy interval

Compare nominal and actual finite rational data against supplied allowances.
The checked interval encloses the same candidate's energy in the actual
problem. Computing an optimum interval also requires verified coercivity.

<!-- recipe: perturbed-candidate-energy -->
```rust
use riemann_encabulator::residual_bounds::{
    checked_perturbed_energy_interval, exact_energy, DataErrorBounds, EnergyProblem,
    ResidualBoundError as Error,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix};

fn main() -> Result<(), Error> {
    let nominal_entries = [2, 0, 0, 3].map(Q::from_i128);
    let actual_entries = [2, 1, 1, 3].map(Q::from_i128);
    let nominal = EnergyProblem {
        matrix: Matrix::new(2, 2, &nominal_entries)?,
        forcing: &[Q::ONE, Q::ONE],
        scalar: Q::from_i128(4),
    };
    let actual = EnergyProblem {
        matrix: Matrix::new(2, 2, &actual_entries)?,
        forcing: &[Q::ONE, Q::from_i128(2)],
        scalar: Q::from_i128(3),
    };
    let candidate = [Q::ONE, Q::ZERO];
    let allowance = DataErrorBounds { scalar: Q::ONE, forcing: Q::ONE, operator: Q::from_i128(2) };
    let value = exact_energy(actual, &candidate)?;
    let bounds = checked_perturbed_energy_interval(actual, nominal, &candidate, allowance, Q::ONE)?;
    assert_eq!(value, Q::from_i128(3));
    assert_eq!((bounds.lower, bounds.upper), (Q::from_i128(-1), Q::from_i128(9)));
    println!("candidate energy = {value}; enclosure = [{}, {}]", bounds.lower, bounds.upper);
    Ok(())
}
```

Expected output:

```text
candidate energy = 3; enclosure = [-1, 9]
```
