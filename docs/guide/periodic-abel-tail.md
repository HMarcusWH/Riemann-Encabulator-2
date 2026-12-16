# Periodic floor cells and an Abel-tail upper bound

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 13](13-weighted-finite-forms.md)

### Compute the rational four-column upper bound

Supply a positive integer modulus and a signed exact coefficient for
each floor term. The period is the least common multiple of the
moduli after checking exact cancellation of the pole
$\sum_j a_j/j = 0$. Here the four terms give twelve signed cells.
The energy squares each cell and weights it by `1/[n(n+1)]`,
starting at index one. Summing through cell 47 and bounding the
tail from 48 gives the four-column arithmetic upper bound in
Paper XV.

<!-- recipe: periodic-abel-tail -->
```rust
use riemann_encabulator::{
    periodic::{
        certify_abel_tail, periodic_cell_period, periodic_cells_into,
        PeriodicCoefficient, PeriodicError as Error,
    },
    wide::Rational128 as Q,
};

fn main() -> Result<(), Error> {
    let values = [Q::ONE, Q::from_i128(-1), Q::from_i128(-1), Q::new(-2, 3)?];
    let coefficients = [0, 1, 2, 3].map(|i| PeriodicCoefficient {
        modulus: i + 1,
        coefficient: values[i],
    });
    assert_eq!(periodic_cell_period(&coefficients, 12)?, 12);
    let mut cells = [Q::ZERO; 12];
    let checked = periodic_cells_into(&coefficients, 12, &mut cells)?;
    let result = certify_abel_tail(checked, 48, 47)?;
    assert_eq!(result.total_upper, Q::new(315384568453197375401, 4648566756368995059600)?);
    assert!(result.total_upper < Q::new(17, 250)?);
    println!("period = {}, tail phase = {}", result.period, result.phase);
    println!("mean square = {}, centered prefix upper = {}", result.mean_square, result.centered_prefix_upper);
    println!("tail upper = {}", result.tail_upper);
    println!("total upper = {}", result.total_upper);
    Ok(())
}
```

Expected output:

```text
period = 12, tail phase = 0
mean square = 13/54, centered prefix upper = 41/54
tail upper = 113/21168
total upper = 315384568453197375401/4648566756368995059600
```

The allocation-free builder needs one output slot per period cell. Its
arithmetic takes O(L(M + 1)) operations for L cells and M supplied
coefficients. The exact period and caller cap are checked before
writing. The tail checker takes O(L + N) operations with constant
extra space for a start index N, and it checks the prefix cap before
this work. Use zero prefix budget for a tail starting at one.

### Check the infinite series from one complete period

For integer `n` and modulus `j` dividing the period `L`, shifting
`n` by `L` adds `L/j` to the floor `floor(n/j)`. Their weighted sum
changes by zero because the pole cancels. The floor expression
is constant on each half-open unit cell, including its left
endpoint. Residue zero represents the cells at positive multiples
of the period.

Let $\mu$ be the period mean of the squared cells. Starting at the
tail phase $N\bmod L$, every centered prefix of the squared cells
equals a prefix within that rotated period because the full centered
sum is zero. Let $B\ge 0$ be the maximum of those prefixes including
the empty one. For weights $w_n=1/[n(n+1)]$, finite summation by parts
expresses each weighted centered sum using nonnegative adjacent
weight differences and a nonnegative terminal weight. The sum of
these weights is $w_N$, so each centered tail is at most $B w_N$.
The squared cells are bounded and the weights telescope to $1/N$.
This yields the infinite-tail bound $\mu/N+B/[N(N+1)]$.
[Finite Abel summation](https://dlmf.nist.gov/2.10)

The result bounds the arithmetic cell series. The application to
the filtered norm in Paper XV uses its separately proved comparison
with that series. The twelve-cell raw defect calculation in Paper
XVI is a separate arithmetic identity.
[Paper XV, Theorem 3.2 and §4](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XV_Fixed_Causal_Filter_Four_Column_Certificate_v0_2_PROOFREAD.pdf) · [Pinned finite Abel-tail formalization](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound2/FiniteFilteredBaseline.lean#L256)

```sh
python3 -B verification/x17_reference.py
python3 -B -O verification/x17_reference.py
cargo +1.85.1 test --offline --locked --test x17_periodic
```
