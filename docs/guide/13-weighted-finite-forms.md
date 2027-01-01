# Weighted finite forms and signed masses

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md)

The examples use the checked rational profile. Every result applies to the
supplied finite data and the stated weight or sampling convention.

### Construct a monic Laguerre polynomial

For the factorial moment functional, the degree-two monic polynomial is
`x² − 4x + 2`. Its constant and linear moments vanish. Its squared factorial
norm is 4. The scaled norm function evaluates the rational factor in the
shifted monic convention for positive rational `delta`.

<!-- recipe: monic-laguerre -->
```rust
use riemann_encabulator::orthogonal_poly::{
    check_monic_laguerre, factorial_inner_product, monic_laguerre_into,
    scaled_monic_norm_squared,
};
use riemann_encabulator::wide::{Rational128 as Q, WideError as Error};

fn main() -> Result<(), Error> {
    let mut polynomial = [Q::ZERO; 3];
    monic_laguerre_into(&mut polynomial, &mut [Q::ZERO; 3])?;
    assert!(check_monic_laguerre(&polynomial)?);
    assert_eq!(factorial_inner_product(&polynomial, &[Q::ONE])?, Q::ZERO);
    let factor = scaled_monic_norm_squared(2, Q::ONE)?;
    assert_eq!(factor, Q::new(1, 8)?);
    println!("polynomial = [{}, {}, {}], scaled factor = {}",
        polynomial[0], polynomial[1], polynomial[2], factor);
    Ok(())
}
```

Expected output:

```text
polynomial = [2, -4, 1], scaled factor = 1/8
```

### Coalesce finite signed atoms

Coincident coordinates cancel before splitting the positive and negative
masses. A canceled atom leaves the finite support, so a closed gap can
contain its coordinate. If an intermediate sum overflows during independent
replay, the checker selects opposite signed extremes by scanning the same
coordinate. Original positions distinguish equal masses. Replay needs
constant additional space and at most quadratic work.

<!-- recipe: finite-jordan-mass -->
```rust
use riemann_encabulator::signed_atoms::{
    canonical_atoms_into, check_canonical_atoms, jordan_mass, support_gap_empty,
    Atom, Endpoint,
};
use riemann_encabulator::wide::{Rational128 as Q, WideError as Error};

fn main() -> Result<(), Error> {
    let x = Q::ZERO;
    let supplied = [
        Atom { coordinate: x, mass: Q::ONE },
        Atom { coordinate: Q::ONE, mass: Q::from_i128(3) },
        Atom { coordinate: x, mass: Q::from_i128(-1) },
        Atom { coordinate: Q::from_i128(2), mass: Q::from_i128(-4) },
    ];
    let mut output = supplied;
    let support = canonical_atoms_into(&supplied, &mut output)?;
    assert!(check_canonical_atoms(&supplied, support.entries())?.is_some());
    assert!(support_gap_empty(&support, x, Endpoint::Closed, x, Endpoint::Closed)?);
    let total = jordan_mass(&support)?;
    assert_eq!(total.variation, Q::from_i128(7));
    println!("positive = {}, negative = {}, variation = {}",
        total.positive, total.negative, total.variation);
    Ok(())
}
```

Expected output:

```text
positive = 3, negative = 4, variation = 7
```

### Build a signed Pick form

Group repeated poles first with `signed_spectral::group_residues_into`.
Retain a pole whose grouped residue is zero when applying the strict
sampling contract. Repeated sample points are allowed. The independent
checker identifies their diagonal entries with the exact derivative.
For distinct samples it starts with the divided difference of the responses.
If an intermediate overflows, it cancels the sample spacing and sums
`residue / (pole - left) / (pole - right)` directly. Both checks retain
zero-residue pole exclusions. Unrepresentable results can still return a
capacity error.

<!-- recipe: real-signed-pick -->
```rust
use riemann_encabulator::atomic_spectral::{
    check_signed_pick_gram, signed_pick_gram_into, AtomicError as Error, RealPoleTable,
};
use riemann_encabulator::signed_spectral::SpectralAtom;
use riemann_encabulator::wide::{Rational128 as Q, Rational128Matrix};

fn main() -> Result<(), Error> {
    let atoms = [
        SpectralAtom { pole: Q::from_i128(2), residue: Q::from_i128(3) },
        SpectralAtom { pole: Q::from_i128(4), residue: Q::from_i128(-2) },
    ];
    let table = RealPoleTable::new(&atoms)?;
    let samples = [Q::ZERO, Q::ONE];
    let mut values = [Q::ZERO; 4];
    signed_pick_gram_into(&table, &samples, &mut values, &mut [Q::ZERO; 4])?;
    let matrix = Rational128Matrix::new(2, 2, &values)?;
    assert!(check_signed_pick_gram(&table, &samples, matrix)?);
    assert_eq!(values[1], Q::new(4, 3)?);
    println!("cross entry = {}", values[1]);
    Ok(())
}
```

Expected output:

```text
cross entry = 4/3
```

[Previous · Finite arithmetic and polynomial kernels](12-finite-arithmetic.md) · Chapter 13 of 16 · [Next · Exact cells, Laplace jets and weighted energy](14-piecewise-energy-and-laplace.md)
