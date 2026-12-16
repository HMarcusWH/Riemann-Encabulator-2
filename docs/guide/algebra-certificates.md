# Verify exact selector and matrix certificates

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 15](15-residual-iteration.md)

These standalone examples use the checked wide rational profile. They
cover a signed selector, exact inertia of a supplied form, and a physical
metric computed from a centered seed basis.

### Compare selected energy and transfer

The signed selector uses one fixed polarity for both families. The budget
uses absolute weights. The survivor transfer uses a nonnegative weight
and a count partition, with the same verified height applied to the raw
and survivor charges.

<!-- recipe: signed-selector-and-transfer -->
```rust
use riemann_encabulator::selector::{
    opposed_product, signed_selector_comparison, Failure as Error, Polarity,
};
use riemann_encabulator::survivor::{
    conservation_terms, finite_transfer_budget, PopulationCounts, TransferCell,
};
use riemann_encabulator::wide::Rational128 as Q;

fn main() -> Result<(), Error> {
    let (weights, left, right, heights) = ([-2, 3], [-2, 1], [0, -1], [2, 1]);
    let comparison = signed_selector_comparison(
        &weights.map(Q::from_i128), &left.map(Q::from_i128),
        &right.map(Q::from_i128), &heights.map(Q::from_i128), Polarity::Negative,
    )?;
    assert!(comparison.within_budget);
    assert_eq!(comparison.change, Q::from_i128(-11));
    println!("signed change = {}, budget = {}", comparison.change, comparison.budget);

    let opposed = opposed_product(Q::ONE, Q::from_i128(-1), Polarity::Positive)?;
    assert_eq!(opposed.cost, Q::from_i128(4));
    assert_eq!(opposed.remainder.value, Q::ZERO);

    let counts = PopulationCounts { original: 8, removed: 6, positive: 2, negative: 0 };
    let mass = Q::from_i128(3);
    let terms = conservation_terms(counts, mass)?;
    let cell = TransferCell {
        counts, reference_mass: mass, raw_charge: 2, removed_charge: 0,
        height: Q::from_i128(2), weight: Q::ONE,
    };
    let transfer = finite_transfer_budget(&[cell], Polarity::Positive)?;
    assert_eq!(terms.center, Q::new(-3, 2)?);
    assert!(transfer.raw_energy.within_budget);
    println!("center = {}, raw energy = {}, budget = {}",
        terms.center, transfer.raw_energy.value, transfer.raw_energy.budget);
    Ok(())
}
```

Expected output:

```text
signed change = -11, budget = 28
center = -3/2, raw energy = 4, budget = 25
```

### Verify inertia with an exact factor

Zero diagonal entries can occur in an indefinite form. The off-diagonal
block in this example contributes one positive and one negative direction.
The remaining direction is in the kernel. Use the same supplied matrix
when checking the returned congruence certificate.

<!-- recipe: exact-inertia-with-zero-block -->
```rust
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::inertia::{
    check_congruence, symmetric_congruence_into, CongruenceOutput, CongruenceVerdict,
    Inertia, InertiaError as Error, PivotBlock,
};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix};

fn main() -> Result<(), Error> {
    let entries = [0, 2, 0, 2, 0, 0, 0, 0, 0].map(Q::from_i128);
    let form = Rational128Matrix::new(3, 3, &entries)?;
    let (mut order, mut lower, mut pivots) = ([0; 3], [Q::ZERO; 9], [PivotBlock::Zero; 3]);
    let (mut integers, mut indices, mut rationals) = ([0; 9], [0; 6], [Q::ZERO; 9]);
    let factor = symmetric_congruence_into(
        form,
        CongruenceOutput { permutation: &mut order, lower: &mut lower, pivots: &mut pivots },
        RankWorkspace { integers: &mut integers, indices: &mut indices, rationals: &mut rationals },
    )?;
    let inertia = factor.inertia();
    assert_eq!(inertia, Inertia { positive: 1, negative: 1, zero: 1 });
    assert_eq!(factor.certificate().pivots[0], PivotBlock::ZeroDiagonalPair(Q::from_i128(2)));
    assert_eq!(
        check_congruence(form, factor.certificate(),
            RankWorkspace { integers: &mut integers, indices: &mut indices, rationals: &mut rationals })?,
        CongruenceVerdict::Verified(inertia),
    );
    println!("inertia = ({}, {}, {})", inertia.positive, inertia.negative, inertia.zero);
    Ok(())
}
```

Expected output:

```text
inertia = (1, 1, 1)
```

For larger matrices, allocate the factor and rank buffers with
`inertia::congruence_workspace_size`.

### Build physical metrics and an adjoint

At cutoff five the canonical even and odd bases have dimensions two and
one. Index multiplication maps the odd unit free coefficient at node five
to the even free coefficient five in the noncentral column. The physical
chart commutes with index multiplication. Its Gram still includes the
anchor correction, so the adjoint solves `G_odd T_adj = Tᵀ G_even`.

<!-- recipe: physical-metric-adjoint -->
```rust
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::inertia::{CongruenceOutput, PivotBlock};
use riemann_encabulator::metric::{
    check_metric_adjoint, metric_adjoint_into, physical_gram_into, prepare_metric,
    MetricError as Error,
};
use riemann_encabulator::moment_space::{build_moment_basis_into, check_parity_sequence, Parity};
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix as Matrix};

fn main() -> Result<(), Error> {
    let (mut odd_entries, mut even_entries) = ([[Q::ZERO; 4]; 1], [[Q::ZERO; 4]; 2]);
    let odd = build_moment_basis_into(5, Parity::Odd, &mut odd_entries)?;
    let even = build_moment_basis_into(5, Parity::Even, &mut even_entries)?;
    assert!(check_parity_sequence(even, odd)?);

    let (mut odd_gram, mut even_gram) = ([Q::ZERO; 1], [Q::ZERO; 4]);
    physical_gram_into(odd, Q::ONE, &mut odd_gram)?;
    physical_gram_into(even, Q::ONE, &mut even_gram)?;
    assert_eq!(odd_gram[0], Q::from_i128(313456));
    assert_eq!(even_gram[1], Q::new(-150656, 175)?);
    println!("odd Gram = {}, even cross entry = {}", odd_gram[0], even_gram[1]);

    let (mut odd_order, mut odd_lower, mut odd_pivots) = ([0; 1], [Q::ZERO; 1], [PivotBlock::Zero; 1]);
    let odd_metric = prepare_metric(
        Matrix::new(1, 1, &odd_gram)?,
        CongruenceOutput { permutation: &mut odd_order, lower: &mut odd_lower, pivots: &mut odd_pivots },
        RankWorkspace { integers: &mut [0; 1], indices: &mut [0; 2], rationals: &mut [Q::ZERO; 1] },
    )?;
    let (mut even_order, mut even_lower, mut even_pivots) = ([0; 2], [Q::ZERO; 4], [PivotBlock::Zero; 2]);
    let even_metric = prepare_metric(
        Matrix::new(2, 2, &even_gram)?,
        CongruenceOutput { permutation: &mut even_order, lower: &mut even_lower, pivots: &mut even_pivots },
        RankWorkspace { integers: &mut [0; 4], indices: &mut [0; 4], rationals: &mut [Q::ZERO; 4] },
    )?;
    let entries = [Q::ZERO, Q::from_i128(5)];
    let transform = Matrix::new(2, 1, &entries)?;
    let mut adjoint = [Q::ZERO; 2];
    metric_adjoint_into(transform, odd_metric, even_metric, &mut adjoint, &mut [Q::ZERO; 1])?;
    assert!(check_metric_adjoint(transform, odd_metric, even_metric, Matrix::new(1, 2, &adjoint)?)?);
    assert_eq!(adjoint, [Q::new(-856, 62335)?, Q::new(13709, 8905)?]);
    println!("adjoint = ({}, {})", adjoint[0], adjoint[1]);
    Ok(())
}
```

Expected output:

```text
odd Gram = 313456, even cross entry = -150656/175
adjoint = (-856/62335, 13709/8905)
```
