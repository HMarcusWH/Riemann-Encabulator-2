# Riemann Encabulator 2.0 · Discovery

Find the smallest linear state summary over the rationals that preserves one
observable of an integer matrix for **every** initial state and every time step.
The crate uses Rust 1.85 or later and the standard library, with no external
dependencies.

## Example

A three-dimensional state has a Fibonacci subsystem and an unobserved third
coordinate. The same two-dimensional summary works for any initial state.

```rust
use riemann_encabulator_discovery::{discover, replay, samples, Error};

fn main() -> Result<(), Error> {
    let a = vec![vec![0, 1, 0], vec![1, 1, 0], vec![0, 0, 3]];
    let c = [1, 0, 0];
    let x = [0, 1, 7];
    let model = discover(&a, &c)?;
    assert_eq!(model.rank(), 2);
    assert_eq!(model.taps(), &[-1, -1, 1]);
    model.verify(&a, &c)?;

    let restored = replay(&a, &c, model.taps())?;
    let values = restored.samples(&x, 7)?;
    assert_eq!(values, [0, 1, 1, 2, 3, 5, 8]);
    assert_eq!(values, samples(&a, &c, &x, 7)?);
    assert!(replay(&a, &c, &[-1, 1, 1]).is_err());
    Ok(())
}
```

## Mathematical contract

Use row-major matrices, column states and an output row. At time `t` the
sample is `c A^t x`, starting at time zero. Discovery applies the exact
Krylov row closure from the autonomous discovery study to a single operator
and a single output. It stores successive rows `c, c A, ..., c A^(r-1)`
until the next row is dependent. Those rows give the projection of a
state onto its first `r` observations.

The returned taps are in ascending powers with final coefficient 1.
For every `t`, the sum of `taps[i] * y[t+i]` is zero. This polynomial is
integral because the monic minimal relation divides the matrix's monic
integer characteristic polynomial over the rationals. A zero output has
rank zero and taps `[1]`.

To check taps from another process, call `replay` with the original input.
It checks the row identity directly and checks independence by elimination
on the transposed history. Closure proves sufficiency by induction.
Independence gives a lower bound because any linear summary must recover
all the history rows. A single initial state may have a shorter recurrence.

## Limits

Matrices are square with dimensions 1 through 128. A request can return
up to 4,096 observations. All products, sums and elimination steps use
checked `i128`. Overflow leaves the question unresolved, even if a wider
calculation would produce a representable answer. The direct and reduced
paths can encounter different intermediate values. The arbitrary-precision
portfolio and multi-operator experiments remain in the research project.
