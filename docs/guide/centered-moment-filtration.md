# Centered moment filtration and cubic shells

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 9](09-moments-and-jets.md)

### Construct a centered moment kernel

Use the workspace extent to construct all kernel columns in centered order.
Here the full grid is `−1, 0, 1` and the constraints are moments of orders
zero and one. The basis column is `(1, −2, 1)`.

<!-- recipe: centered-moment-kernel -->
```rust
use riemann_encabulator::elimination::RankWorkspace;
use riemann_encabulator::moment_filtration::{
    filtration_workspace_size, moment_filtration_into, FiltrationError as Error,
    FiltrationWorkspace, MomentRows,
};
use riemann_encabulator::wide::Rational128 as Q;

fn main() -> Result<(), Error> {
    let rows = MomentRows::Consecutive(2);
    let size = filtration_workspace_size(1, None, rows)?;
    let mut basis = vec![Q::ZERO; size.basis_capacity];
    let mut constraints = vec![Q::ZERO; size.constraints];
    let mut integers = vec![0; size.rank.integers];
    let mut indices = vec![0; size.rank.indices];
    let mut rationals = vec![Q::ZERO; size.rank.rationals];
    let result = moment_filtration_into(1, None, rows, &mut basis, FiltrationWorkspace {
        constraints: &mut constraints,
        rank: RankWorkspace { integers: &mut integers, indices: &mut indices, rationals: &mut rationals },
    })?;
    for (row, expected) in [1, -2, 1].into_iter().enumerate() {
        assert_eq!(result.basis.get(row, 0), Some(Q::from_i128(expected)));
    }
    println!("rank = {}; kernel dimension = {}", result.rank, result.basis.cols());
    Ok(())
}
```

Expected output:

```text
rank = 2; kernel dimension = 1
```

Use `centered_zero_extend` to preserve the centered indices on a larger
grid. The energy embedding check compares the actual central form and
metric blocks. Use `cubic_chart_into` for the Euclidean centered cubic
and `cubic_shell_corrections_into` for the normalized one-step corrections.
