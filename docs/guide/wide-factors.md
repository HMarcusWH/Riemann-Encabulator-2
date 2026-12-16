# Checked wide fractions and scaled factor certificates

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Chapter 16](16-construct-and-check.md)

### Accumulate fractions and verify a denominator-cleared factor

Use the checked wide rational profile when the signed numerator or
positive denominator needs more than 64 bits. An accumulator retains a
common denominator across the input terms. A scaled factor check uses a
positive integer scale $d$ and the exact relationships
$A'=d^2A$, $R'=dR$, and $\tau'=d^2\tau$.

<!-- recipe: checked-wide-factors -->
```rust
use riemann_encabulator::{
    accumulate::Rational128Accumulator,
    certificate::Verdict,
    scaled_certificate::verify_scaled_wide_positive_factor,
    wide::{Rational128 as Q, Rational128Matrix as Matrix, WideError as Error},
};

fn main() -> Result<(), Error> {
    let mut sum = Rational128Accumulator::new();
    sum.add(Q::new(1, 6)?)?;
    sum.sub(Q::new(1, 10)?)?;
    sum.add(Q::new(1, 15)?)?;
    assert_eq!(sum.denominator(), 30);
    println!("exact value = {}, common denominator = {}", sum.finish()?, sum.denominator());

    let original = [Q::new(5, 4)?];
    let factor = [Q::new(1, 2)?];
    let cleared = [Q::from_i128(5)];
    let cleared_factor = [Q::ONE];
    let verdict = verify_scaled_wide_positive_factor(
        Matrix::new(1, 1, &original)?,
        Matrix::new(1, 1, &factor)?,
        Q::ONE,
        2,
        Matrix::new(1, 1, &cleared)?,
        Matrix::new(1, 1, &cleared_factor)?,
        4,
    )?;
    assert_eq!(verdict, Verdict::Certified);
    println!("factor verdict = {verdict:?}");
    Ok(())
}
```

Expected output:

```text
exact value = 2/15, common denominator = 30
factor verdict = Certified
```

The wide fraction stores two bounded 128-bit components and canonical
zero has denominator one. Every arithmetic stage is checked. Comparison
uses continued-fraction quotients when a cross product exceeds capacity.
The accumulator is unchanged after a failed update and reduces its
value on finish. Narrowing to a legacy fraction checks both components.

The certificate checks a nonempty symmetric matrix, compatible factor,
and positive shift. A zero-column factor contributes zero. The
scaled entry point checks every clearing claim before evaluating the
complete residual in the original coordinates. The strict comparison
returns `Certified`; equality and greater residuals give
`Inconclusive`. Arithmetic capacity and invalid premises return
typed errors. A positive scale multiplies both squared quantities by
the same positive $d^4$.

See the [capacity and resource guidance](../NUMERICS.md#resource-interpretation).
