# Verify a canonical response and Schur witness

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md)

For symmetric A, a canonical response solves the actual equations and
is orthogonal to the kernel. A prepared linear system describes the
row space in verified original coordinates. The canonical response
constructs an explicit representation in that row space and checks
the equations. A consistent singular system may have other solutions.

### Construct a negative Schur witness

<!-- recipe: canonical-schur-witness -->
```rust
use riemann_encabulator::canonical_response::{canonical_response_into, CanonicalWorkspace};
use riemann_encabulator::elimination::RankCertificate;
use riemann_encabulator::schur_construct::{check_negative_witness, regular_witness_into};
use riemann_encabulator::solve::{prepare_linear_system, SolveError as Error, SolveOutcome};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix};

fn main() -> Result<(), Error> {
    let z = Q::ZERO;
    let (a00, b0) = (Q::from_i128(2), Q::from_i128(4));
    let entries = [a00, z, z, z];
    let a = Rational128Matrix::new(2, 2, &entries)?;
    let rank = RankCertificate { row_indices: &[0], column_indices: &[0], coefficients: &[z] };
    let (mut lu, mut pivots) = ([z; 1], [0; 1]);
    let system = prepare_linear_system(a, rank, &mut lu, &mut pivots)?;
    let (mut x, mut alpha, mut obstruction) = ([z; 2], [z; 1], [z; 2]);
    let b = [b0, z];
    let workspace = CanonicalWorkspace { rationals: &mut [z; 2], indices: &mut [0; 1] };
    assert_eq!(
        canonical_response_into(&system, &b, &mut x, &mut alpha, &mut obstruction, workspace)?,
        SolveOutcome::Consistent,
    );
    let entries = [a00, z, b0, z, z, z, b0, z, z];
    let full = Rational128Matrix::new(3, 3, &entries)?;
    let mut witness = [z; 3];
    let energy = regular_witness_into(&system, full, &b, &x, &alpha, &mut witness)?;
    assert_eq!(energy, Some(Q::from_i128(-8)));
    assert!(check_negative_witness(full, &witness)?);
    println!("x = ({}, {}), witness energy = {}", x[0], x[1], full.quadratic(&witness)?);
    Ok(())
}
```

Expected output:

```text
x = (2, 0), witness energy = -8
```

For incompatible coupling, use the checked obstruction with
`resonant_witness_into`. Both witness builders require the actual
full block so they can check its quadratic energy in the original coordinates.

[Previous · Solve one exact system](10-linear-systems.md) · Chapter 11 of 16 · [Next · Finite arithmetic and polynomial kernels](12-finite-arithmetic.md)
