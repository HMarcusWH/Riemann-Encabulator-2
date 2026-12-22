# Finite divisor defects and omissions

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 12](12-finite-arithmetic.md)

### Compute the defect energy of an explicitly padded coefficient family

Set the horizon with the array length and store a positive index `k` in
slot `k - 1`. Here the four coefficients from Paper XVI are padded by eight
zeros. The inversion checker confirms the result independently through
its Möbius convolution. The selected indices are all twelve positive
indices in the array.

<!-- recipe: finite-divisor-defects -->
```rust
use riemann_encabulator::{
    divisor_defect::{
        check_divisor_defects, conditional_raw_residual_lower_bound, divisor_defect_energy,
        divisor_defects_into, squarefree_omission_certificate,
    },
    wide::{Rational128 as Q, WideError as Error},
};

fn main() -> Result<(), Error> {
    let mut x = [Q::ZERO; 12];
    x[..4].copy_from_slice(&[Q::ONE, Q::from_i128(-1), Q::from_i128(-1), Q::new(-2, 3)?]);
    let mut defects = [Q::ZERO; 12];
    let mut mu = [0; 12];
    let mut inverse_scratch = [Q::ZERO; 12];
    let mut selected = [false; 12];
    divisor_defects_into(&x, &mut defects)?;
    assert!(check_divisor_defects(&x, &defects, &mut mu, &mut inverse_scratch)?);
    let indices = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
    let energy = divisor_defect_energy(&defects, &indices, &mut selected)?;
    assert_eq!(energy, Q::new(41521, 41580)?);
    let conditional = conditional_raw_residual_lower_bound(energy, Q::from_i128(102877888512))?;
    let omission =
        squarefree_omission_certificate(&x, 5, &[1, 5], &mut defects, &mut mu, &mut selected)?;
    assert_eq!(omission.lower_bound, Q::new(1, 6)?);
    println!("twelve-cell defect energy = {energy}");
    println!("conditional raw squared bound = {conditional}");
    println!("index five omission gives energy >= {}", omission.lower_bound);
    Ok(())
}
```

Expected output:

```text
twelve-cell defect energy = 41521/41580
conditional raw squared bound = 50852295344128/495
index five omission gives energy >= 1/6
```

The divisor transform visits each supported pair in increasing first
factor and then second factor order. The inversion check uses a
genuine Möbius table and compares `mu*d` with `mu - x` on the same
support. Since `mu(1) = 1`, the identity determines one possible defect
array. Both routines take at most O(N log(N + 1)) checked operations.
The energy calculation checks indices with a caller-provided
Boolean mark array. It accepts unique indices in any order, with
O(N) mark initialization and O(M) checked operations for a set of size M.

### Verify a squarefree omission

For an explicitly zero coefficient at a squarefree index `k`,
`mu(k) - x(k)` has magnitude one. Inversion writes that value as
the sum of signed divisor defects. Cauchy–Schwarz with weights `d`
and `1/d` bounds one by
$(\sum_{j\mid k} j)(\sum_{j\mid k} d_j^2/j)$, with $d_j$ the defect
at divisor $j$. The library checks every divisor is in
the selected energy set. Extra selected terms contribute nonnegative
energy. One is squarefree and has just one positive divisor.
[Pinned formalization of inversion and the arithmetic omission bound](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICARound2/TruncationControls.lean#L2316)

For the physical residual, Paper XVI applies the pulse pairing and
orthogonality to its raw residual at indices at most 2047. Apply a
supplied scale through `conditional_raw_residual_lower_bound` only with
independently established pairing and orthogonality for the same
coefficients, index set, and raw norm. Filtered residuals have
their own comparisons.
[Paper XVI, Theorem 6.1 and Remark 6.2](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XVI_Finite_Prefix_Rigidity_Raw_Filtered_Separation_v0_2_PROOFREAD.pdf)

Run the independent exact reference and public Rust controls from the
repository root.

```sh
python3 -B verification/x16_reference.py
python3 -B -O verification/x16_reference.py
cargo +1.100.1 test --offline --locked --test x16_divisor_defect
```
