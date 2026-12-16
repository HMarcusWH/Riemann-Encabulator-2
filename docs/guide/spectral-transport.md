# Finite rank-one transport

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Spectral questions](../README.md#spectral-questions)

### Check a bordered determinant at a spectral tie

A verified scalar transport sends the identity operator to twice the
identity by a rank-one defect. At the codomain eigenvalue the bordered
determinant still determines the domain determinant.

<!-- recipe: spectral-transport-at-tie -->
```rust
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::inertia::{CongruenceOutput, PivotBlock};
use riemann_encabulator::metric::prepare_metric;
use riemann_encabulator::spectral_transport::{
    check_rank_one_transport, check_self_adjoint_operator, check_transport_determinants,
    RankOneTransportInput, TransportError as Error,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix};

fn main() -> Result<(), Error> {
    let one = [Q::ONE];
    let two = [Q::from_i128(2)];
    let map = Matrix::new(1, 1, &one)?;
    let mut metric_permutation = [0];
    let mut metric_lower = [Q::ZERO];
    let mut metric_pivots = [PivotBlock::Zero];
    let metric = prepare_metric(
        map,
        CongruenceOutput {
            permutation: &mut metric_permutation,
            lower: &mut metric_lower,
            pivots: &mut metric_pivots,
        },
        RankWorkspace { integers: &mut [0], indices: &mut [0; 2], rationals: &mut [Q::ZERO] },
    ).expect("the unit metric is positive");
    let domain = check_self_adjoint_operator(map, metric)?;
    let codomain = check_self_adjoint_operator(Matrix::new(1, 1, &two)?, metric)?;
    let transport = check_rank_one_transport(
        RankOneTransportInput {
            domain, codomain, map, adjoint: map,
            generator: &one, source: &one, transported_source: &one,
        },
        &mut [0],
    )?;
    let result = check_transport_determinants(transport, two[0], &mut [Q::ZERO; 4], &mut [0; 6])?;
    assert_eq!((result.domain, result.codomain), (Q::from_i128(-1), Q::ZERO));
    println!("codomain determinant = {}, adjugate contraction = {}", result.codomain, result.adjugate_contraction);
    Ok(())
}
```

Expected output:

```text
codomain determinant = 0, adjugate contraction = 1
```
