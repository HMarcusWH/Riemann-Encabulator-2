# Finite arithmetic and polynomial kernels

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md)

### Convolve finite divisor weights and split a Möbius sum

Store the coefficient at positive integer `n` in slot `n - 1`. Here the
left coefficient at four is −1 and all right coefficients are one. The
coefficient of the convolution at four is 2 from the pairs (1, 4), (2, 2),
and (4, 1). The weighted evaluator visits only pairs with product at most
four. A second calculation applies the genuine Möbius sieve to the same
weights and gives the direct, short, and triple-sum terms.

<!-- recipe: finite-divisor-arithmetic -->
```rust
use riemann_encabulator::{
    dirichlet::{convolve_into, weighted_convolution},
    mobius::hyperbola_terms,
    wide::{Rational128 as Q, WideError as Error},
};

fn main() -> Result<(), Error> {
    let left = [1, 2, 0, -1].map(Q::from_i128);
    let right = [Q::ONE; 4];
    let weights = [Q::ONE, Q::from_i128(-1), Q::from_i128(2), Q::new(1, 2)?];
    let mut convolution = [Q::ZERO; 4];
    convolve_into(&left, &right, &mut convolution)?;
    let total = weighted_convolution(&left, &right, &weights)?;

    let mut mu = [0; 4];
    let terms = hyperbola_terms(&weights, &mut mu)?;
    assert_eq!(terms.e.checked_mul(Q::from_i128(2))?.checked_sub(terms.t)?, terms.u);
    assert_eq!(mu, [1, -1, -1, 0]);
    println!("convolution at four = {}", convolution[3]);
    println!("weighted convolution = {total}");
    println!("cutoff = {}, U = {}, E = {}, T = {}", terms.cutoff, terms.u, terms.e, terms.t);
    Ok(())
}
```

Expected output:

```text
convolution at four = 2
weighted convolution = 1
cutoff = 2, U = 0, E = 2, T = 4
```

Use slices of the same length for convolution and a signed-byte worktable
with one slot per weight for the hyperbola. Both accept empty support.
An arithmetic error invalidates the convolution output; after a hyperbola
arithmetic error the worktable still contains the genuine Möbius values.
These calculations use exact supplied weights with finite support.

### Compress a polynomial kernel and verify the finite-grid budget

Use ascending-degree coefficients for the polynomial. With nodes −1 and
1 and weights 1 and −1, the constant moment vanishes and the linear
moment is −2. The signed polynomial `2 - 3t` thus gives energy −12.
The dense grid below adds a supplied rank-one term and a correction at
the bottom right. The checker compares the complete grid with the
polynomial and returns an energy error bound of one.

<!-- recipe: supplied-polynomial-kernel -->
```rust
use riemann_encabulator::{
    moment_kernel::{check_kernel_error, polynomial_kernel_energy},
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError as Error},
};

fn main() -> Result<(), Error> {
    let nodes = [-1, 1].map(Q::from_i128);
    let weights = [1, -1].map(Q::from_i128);
    let polynomial = [2, -3].map(Q::from_i128);
    let mut moments = [Q::ZERO; 2];
    let energy = polynomial_kernel_energy(&nodes, &weights, &polynomial, &mut moments)?;

    let rank_one = [Q::new(1, 2)?, Q::new(-1, 2)?];
    let corner = Q::new(-1, 4)?;
    let mut dense = [-1, 5, 5, -1].map(Q::from_i128);
    for (i, &left) in rank_one.iter().enumerate() {
        for (j, &right) in rank_one.iter().enumerate() {
            dense[2 * i + j] = dense[2 * i + j].checked_add(left.checked_mul(right)?)?;
        }
    }
    dense[3] = dense[3].checked_add(corner)?;
    let kernel = Matrix::new(2, 2, &dense)?;
    let budget = check_kernel_error(&nodes, &weights, &polynomial, kernel, Q::new(1, 4)?)?;
    assert_eq!(budget, Some(Q::ONE));
    println!("polynomial energy = {energy}");
    println!("verified energy error budget = {}", budget.unwrap());
    Ok(())
}
```

Expected output:

```text
polynomial energy = -12
verified energy error budget = 1
```

The compression needs one scratch slot per supplied coefficient. Its
arithmetic cost is linear in the node count and degree plus one. The
dense budget checker visits every grid entry, uses constant auxiliary
space, and returns `Ok(None)` on a violating entry. The bound concerns
the supplied grid and polynomial, including the signed corrections
present in that grid.

## Exact identities and reference replay

For finite Dirichlet convolution, collecting the terms with `ab = n`
gives the divisor sum at `n`. The tail of the Möbius function above
$Y=\lfloor\sqrt N\rfloor$ has vanishing convolution square at all
indices at most `N` because both factors exceed `Y`. Write `s` for the
Möbius function truncated at `Y` and `1` for the constant-one arithmetic
function. Expanding `(mu - s)*(mu - s)*1` and using
`mu*1 = delta_1` gives `mu = 2s - s*s*1` on the finite support. Multiplying
by the supplied weights and summing gives `U = 2E - T`.
[Pinned finite convolution and hyperbola source](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound4/MobiusHyperbola.lean)

The source file at that pin has Git blob
`43fc937c8448779fdd4e16532f57795e4c2463df`. Lean 4.33.0-rc2 with mathlib
`51e6992efd06126df61a496bebf8f49482a4e129` replays it with `--trust=0`.
The weighted convolution, tail-square, coefficient, and weighted
hyperbola declarations report the axioms `propext`, `Classical.choice`,
and `Quot.sound`.

For polynomial compression, expand `p(z_i*z_j)` and factor the two
independent sums for each monomial. Each pair of sums equals the square
of the corresponding signed moment. The absolute error budget follows
by applying the triangle inequality to all weighted pointwise errors.
[Paper XXV context](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XXV_Signed_Mobius_Mellin_Moment_Compression_FINAL_v1_0.pdf)

Run the independently generated exact fixtures and public Rust controls
from the repository root.

```sh
python3 -B verification/p23c_reference.py
python3 -B -O verification/p23c_reference.py
cargo +1.100.1 test --offline --locked --test p23c_arithmetic
```

[Previous · Verify a canonical response and Schur witness](11-canonical-schur.md) · Chapter 12 of 16 · [Next · Weighted finite forms and signed masses](13-weighted-finite-forms.md)
