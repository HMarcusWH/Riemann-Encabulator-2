# Verify a metric residual step

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md)

The residual map borrows an actual matrix and two verified positive
metrics. Each step computes the adjoint action using the domain metric.
Adaptive descent uses the exact direction-specific minimizer. An accepted
finite trace gives a loss budget for those stated steps.

### Take an exact adaptive residual step

<!-- recipe: metric-residual-step -->
```rust
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::inertia::{CongruenceOutput, PivotBlock};
use riemann_encabulator::metric::prepare_metric;
use riemann_encabulator::residual_iteration::{
    prepare_metric_adjoint, residual_step, ResidualError as Error, ResidualWorkspace, StepSize,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix};

fn main() -> Result<(), Error> {
    let identity = Rational128Matrix::new(1, 1, &[Q::ONE])?;
    let (mut l, mut p, mut d) = ([Q::ZERO], [0], [PivotBlock::Zero]);
    let metric = prepare_metric(
        identity, CongruenceOutput { permutation: &mut p, lower: &mut l, pivots: &mut d },
        RankWorkspace { integers: &mut [0], indices: &mut [0; 2], rationals: &mut [Q::ZERO] },
    )?;
    let entries = [Q::from_i128(2)];
    let a = Rational128Matrix::new(1, 1, &entries)?;
    let map = prepare_metric_adjoint(a, metric, metric)?;
    let mut next = [Q::ONE];
    let step = residual_step(&map, &[Q::ONE], StepSize::Adaptive, &mut next, ResidualWorkspace {
        weighted_residual: &mut [Q::ZERO], transpose_rhs: &mut [Q::ZERO],
        direction: &mut [Q::ZERO], image: &mut [Q::ZERO], solve: &mut [Q::ZERO],
    })?.expect("valid adaptive step");
    assert_eq!(next, [Q::ZERO]);
    assert_eq!(step.step, Q::new(1, 4)?);
    println!("step = {}, residual = {}", step.step, next[0]);
    Ok(())
}
```

Expected output:

```text
step = 1/4, residual = 0
```

At a stationary residual the adjoint residual is zero. This condition
can hold with nonzero residual. For an iterate and a right-hand side,
verify the original equation and the iterate update separately. Use the
linear-system or least-squares modules for a direct exact solution.

[Previous · Exact cells, Laplace jets and weighted energy](14-piecewise-energy-and-laplace.md) · Chapter 15 of 16 · [Next · Construct and verify exact witnesses](16-construct-and-check.md)
