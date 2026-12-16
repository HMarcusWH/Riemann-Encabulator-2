# Solve one exact system

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md)

Compute a verified rank certificate once. A prepared factor borrows the
matrix and the certificate and can be used with any number of right-hand
sides of that matrix. A consistent response sets the free coordinates to
zero. An inconsistent response is an independently checkable left-kernel
vector.

### Solve with and without a consistent right-hand side

<!-- recipe: exact-system-with-obstruction -->
```rust
use riemann_encabulator::elimination::{rank_with_certificate, RankWorkspace};
use riemann_encabulator::solve::{
    check_inconsistency_witness, check_solution, prepare_linear_system, solve_into,
    SolveError as Error, SolveOutcome,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix};

fn main() -> Result<(), Error> {
    let a = [Q::ONE, Q::from_i128(2), Q::from_i128(2), Q::from_i128(4)];
    let a = Rational128Matrix::new(2, 2, &a)?;
    let (mut integer, mut indices, mut rational) = ([0; 4], [0; 4], [Q::ZERO; 4]);
    let rank = rank_with_certificate(
        a,
        RankWorkspace { integers: &mut integer, indices: &mut indices, rationals: &mut rational },
    )?;
    let (mut lu, mut permutation) = ([Q::ZERO; 1], [0; 1]);
    let factor = prepare_linear_system(a, rank, &mut lu, &mut permutation)?;
    let (mut x, mut y, mut scratch) = ([Q::ZERO; 2], [Q::ZERO; 2], [Q::ZERO; 1]);

    let good = [Q::from_i128(3), Q::from_i128(6)];
    assert_eq!(solve_into(&factor, &good, &mut x, &mut y, &mut scratch)?, SolveOutcome::Consistent);
    assert!(check_solution(a, &good, &x)?);
    println!("x = ({}, {})", x[0], x[1]);

    let bad = [Q::from_i128(3), Q::from_i128(7)];
    assert_eq!(solve_into(&factor, &bad, &mut x, &mut y, &mut scratch)?, SolveOutcome::Inconsistent);
    assert!(check_inconsistency_witness(a, &bad, &y)?);
    println!("y = ({}, {})", y[0], y[1]);
    Ok(())
}
```

Expected output:

```text
x = (3, 0)
y = (-2, 1)
```

Use `rank_workspace_size` to size the initial buffers for larger matrices.
With rank `r`, the reusable factor needs `r*r` rational entries and `r`
indices, and each right-hand side takes `r` scratch entries. Kernel basis
construction needs a separate row-major `n*(n-r)` output.

[Previous · Centered moments and repeated-node interpolation](09-moments-and-jets.md) · Chapter 10 of 16 · [Next · Verify a canonical response and Schur witness](11-canonical-schur.md)
