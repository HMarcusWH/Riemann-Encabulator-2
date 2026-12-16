# Check the determinant and inertia of regular prefixes

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 10](10-linear-systems.md)

When each leading principal prefix is invertible, the fixed coordinate
order gives a nonzero Schur pivot at every step. The ledger records the
signed pivots, cumulative determinants and inertia. A singular prefix
requires the general pivoted congruence procedure.

### Verify a two-prefix ledger

<!-- recipe: regular-shell-ledger -->
```rust
use riemann_encabulator::inertia::Inertia;
use riemann_encabulator::schur_classify::{
    check_regular_shell_ledger, regular_shell_ledger, RegularShellEntry, ShellError as Error,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix};

fn main() -> Result<(), Error> {
    let entries = [2, 4, 4, 5].map(Q::from_i128);
    let matrix = Rational128Matrix::new(2, 2, &entries)?;
    let mut ledger = [RegularShellEntry {
        scalar: Q::ZERO,
        determinant: Q::ONE,
        inertia: Inertia { positive: 0, negative: 0, zero: 0 },
    }; 2];
    let mut scratch = [Q::ZERO; 6];
    regular_shell_ledger(matrix, &mut ledger, &mut scratch)?;
    assert!(check_regular_shell_ledger(matrix, &ledger, &mut scratch)?);
    let last = ledger[1];
    println!(
        "pivot = {}, determinant = {}, inertia = ({}, {}, {})",
        last.scalar, last.determinant, last.inertia.positive,
        last.inertia.negative, last.inertia.zero,
    );
    Ok(())
}
```

Expected output:

```text
pivot = -3, determinant = -6, inertia = (1, 1, 0)
```
