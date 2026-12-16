# Finite product kernels and corner compensation

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 12](12-finite-arithmetic.md)

### Verify the signed alias and preserve the corner compensation

Supply a complete grid `K`, signed weights `v`, a rank-one vector `u`
and nonnegative coefficient `c`, together with a candidate alias `R`.
The checker verifies every entry of `K = c*u*u^T + R`. The rank-one
quadratic factors as `c*(u^T*v)^2`. The alias contributes separately on
the diagonal and on all ordered off-diagonal pairs. The exact product
cutoffs give a second partition into low, balanced, and corner
regions. This example has full corner entry zero, alias corner −1,
and matching positive rank-one corner one.

<!-- recipe: compensated-product-kernel -->
```rust
use riemann_encabulator::{
    hankel::{check_hankel_decomposition, ProductCutoffs},
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError as Error},
};

fn main() -> Result<(), Error> {
    let labels = [1, 2];
    let weights = [Q::ONE, Q::from_i128(-1)];
    let rank = [Q::ONE, Q::new(1, 2)?];
    let alias = [Q::new(-1, 4)?, Q::new(-1, 2)?, Q::new(-1, 2)?, Q::from_i128(-1)];
    let full = [Q::new(15, 4)?, Q::new(3, 2)?, Q::new(3, 2)?, Q::ZERO];
    let checked = check_hankel_decomposition(
        &labels,
        &weights,
        &rank,
        Q::from_i128(4),
        Matrix::new(2, 2, &full)?,
        Matrix::new(2, 2, &alias)?,
        ProductCutoffs::new(1, 4)?,
    )?.unwrap();
    let ledger = checked.ledger();
    assert_eq!(ledger.corner.alias, ledger.corner.full.checked_add(ledger.corner_compensation)?);

    let nodes = [Q::ONE, Q::from_i128(2)];
    let coefficients = [Q::ZERO, Q::new(-1, 4)?];
    let mut moments = [Q::ZERO; 2];
    let exact = checked.check_alias_polynomial(&nodes, &coefficients, Q::ZERO, &mut moments)?.unwrap();
    assert_eq!(exact.approximate_full, ledger.full_energy);
    assert!(checked.check_alias_polynomial(&nodes, &[], Q::new(1, 2)?, &mut [])?.is_none());
    println!("full energy = {}", ledger.full_energy);
    println!("corner full = {}, alias = {}, compensation = {}", ledger.corner.full, ledger.corner.alias, ledger.corner_compensation);
    println!("compensated polynomial energy = {}, error budget = {}", exact.approximate_full, exact.error_bound);
    Ok(())
}
```

Expected output:

```text
full energy = 3/4
corner full = 0, alias = -1, compensation = -1
compensated polynomial energy = 3/4, error budget = 0
```

### Choose exact product cutoffs and verify the full alias polynomial

Provide strictly increasing positive integer labels. Products at most
the lower cutoff belong to the low region and products at least the
upper cutoff belong to the corner. All remaining products are balanced.
Choose a lower cutoff strictly below the upper cutoff. The decomposition
reports the ordered-pair count and rank-one, alias, and full contributions
within each region. In particular, adding the negative of the corner
rank-one contribution to the full corner recovers the alias corner.
The checker validates the maximum label product in `u128` before any
matrix arithmetic and then uses O(N² + N) exact operations with constant
auxiliary space.

To approximate the alias, give ascending-degree coefficients and one
moment scratch slot per coefficient. The returned verified handle
borrows the exact alias and weights used by decomposition. It checks
the approximation on every entry of that alias, adds the exact
rank-one term, and returns the signed total with its absolute error
budget. A zero polynomial with radius 1/2 would cover the low and
balanced alias entries in the example, but the verified check also
requires the corner entry.

The finite identity follows by distributivity and separate summation on
the verified index partition. The bounded polynomial check uses the
pointwise triangle inequality after preserving all alias entries.
The exact sample data, integer cutoffs, and approximation polynomial are
caller inputs. Paper XXIV supplies the rank-one and signed alias
decomposition for its analytic samples. Paper XXV analyzes their
source-specific corner compensation and the existence and degree of
its selected approximants.
[Paper XXIV, Theorem 6.1 and §10](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-26/Paper_XXIV_Exact_Native_Mobius_Hyperbola_Discrete_Hankel_Criteria_v0_2_PROOFREAD.pdf) · [Paper XXV, §§6–7](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XXV_Signed_Mobius_Mellin_Moment_Compression_FINAL_v1_0.pdf)

```sh
python3 -B verification/x18_reference.py
python3 -B -O verification/x18_reference.py
cargo +1.85.1 test --offline --locked --test x18_hankel
```
