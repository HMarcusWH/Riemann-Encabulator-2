# Check the centered-index norm bound

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Spectral questions](../README.md#spectral-questions)

Supply a nonempty odd-length vector whose coefficients sum to zero.
The bound uses the squared norm after multiplying each coefficient
by its centered index. It is strict when the supplied vector is nonzero.

### Verify exact norm and index norm

<!-- recipe: centered-index-poincare -->
```rust
use riemann_encabulator::filtered_half::centered_index_poincare;
use riemann_encabulator::wide::{Rational128 as Q, WideError as Error};

fn main() -> Result<(), Error> {
    let values = [-1, 2, -1].map(Q::from_i128);
    let result = centered_index_poincare(&values)?;
    assert_eq!(result.norm_squared, Q::from_i128(6));
    assert_eq!(result.index_norm_squared, Q::from_i128(2));
    assert_eq!(result.upper_bound, Q::from_i128(8));
    assert!(result.within_bound && result.strict);
    println!("norm squared = {}, bound = {}", result.norm_squared, result.upper_bound);
    Ok(())
}
```

Expected output:

```text
norm squared = 6, bound = 8
```
