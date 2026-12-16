# Exact elimination

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 10](10-linear-systems.md)

## Choosing workspace

Native `i128` is the ordinary determinant path. `determinant_workspace_size`
counts entries before any computation. `rank_workspace_size` counts caller-
owned integer, index and rational workspaces separately. Square
nonsingularity needs only the square native work area and does not form the
reduced determinant.

Use the explicit `Integer2048` determinant call when the native path reports
capacity and the larger bounded profile covers the problem. An order-32
Hilbert matrix needs 1,056 of those entries and its reduced denominator has
1,966 bits. Both paths return a typed error when their own bounded arithmetic
cannot finish.

### Checked determinants and rank

<!-- recipe: checked-determinants-and-rank -->
```rust
use riemann_encabulator::{
    elimination::{
        check_rank_certificate, determinant_with_workspace, determinant_workspace_size,
        rank_with_certificate, rank_workspace_size, EliminationError as Error, RankVerdict,
        RankWorkspace,
    },
    wide::{Rational128, Rational128Matrix},
};

fn main() -> Result<(), Error> {
    let entries = [0, 2, 3, 5].map(Rational128::from_i128);
    let matrix = Rational128Matrix::new(2, 2, &entries).unwrap();
    assert_eq!(determinant_workspace_size(2)?, 6);
    let determinant = determinant_with_workspace(matrix, &mut [0; 6])?;
    assert_eq!(determinant, Rational128::from_i128(-6));

    let need = rank_workspace_size(2, 2)?;
    assert_eq!((need.integers, need.indices, need.rationals), (4, 4, 4));
    let mut integers = [0; 4];
    let mut indices = [0; 4];
    let mut rationals = [Rational128::ZERO; 4];
    let certificate = rank_with_certificate(matrix, RankWorkspace {
        integers: &mut integers, indices: &mut indices, rationals: &mut rationals,
    })?;
    assert_eq!(certificate.rank(), 2);
    assert_eq!(check_rank_certificate(matrix, certificate, &mut [Rational128::ZERO; 4])?, RankVerdict::Verified);
    println!("determinant = {determinant}; verified rank = {}", certificate.rank());
    Ok(())
}
```

Expected output:

```text
determinant = -6; verified rank = 2
```
