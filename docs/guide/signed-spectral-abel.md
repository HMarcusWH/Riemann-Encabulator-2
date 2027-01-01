# Evaluate a signed resolvent and an Abel sum

[All guides](../README.md#learn-by-task) · [Cookbook](../COOKBOOK.md) · [API](../API.md) · [Spectral questions](../README.md#spectral-questions)

Pass the supplied rational poles and signed residues directly. A regular
shift differs from every supplied pole. For an Abel sum, supply one more
kernel sample than residue so the terminal contribution is included.

A gap certificate applies to the supplied atoms. At shift zero and floor 2,
the single pair (pole 2, residue 1) gives response 1/2. Adding (1, 2)
violates the floor and returns `InvalidGap`. Adding (3, 3) instead respects
the floor but raises the response to 3/2. A missing atom cannot trigger
a diagnostic. Establish completeness or include a bound for omitted terms
before extending the conclusion to a larger spectrum.

### Check a strict response budget and the Abel endpoint

<!-- recipe: signed-resolvent-and-abel -->
```rust
use riemann_encabulator::{
    abel::prefix_abel,
    signed_spectral::{signed_gap_budget, SpectralAtom, SpectralError as Error},
    wide::Rational128 as Q,
};

fn main() -> Result<(), Error> {
    let two = Q::from_i128(2);
    let three = Q::from_i128(3);
    let atoms = [
        SpectralAtom { pole: two, residue: Q::ONE },
        SpectralAtom { pole: three, residue: Q::from_i128(-3) },
    ];
    let budget = signed_gap_budget(&atoms, Q::ZERO, two)?;
    assert!(budget.certifies_response_below_one);
    println!("scaled response = {}", budget.scaled_response);

    let abel = prefix_abel(&[Q::ONE], &[three, two])?;
    assert!(abel.certifies_nonnegative);
    assert_eq!(abel.reconstructed_sum, three);
    println!("Abel endpoint = {}", abel.terminal_term);
    Ok(())
}
```

Expected output:

```text
scaled response = -1
Abel endpoint = 2
```
