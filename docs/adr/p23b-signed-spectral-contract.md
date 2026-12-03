# Finite signed spectral response and Abel summation

`Rational128` is the exact scalar type for all operations. Each response or
Abel evaluation streams borrowed slices and uses constant additional storage.
Grouping uses an in-place sort of a caller buffer followed by a linear pass.
Capacity errors can arise from bounded exact intermediates.

| Operation | Domain and result |
| --- | --- |
| `signed_spectral::group_residues_into` | Takes one output slot per input atom and returns the number of pole groups. The written prefix orders reduced poles by increasing value, sums signed residues, and retains exact zero groups. Shape errors preserve the buffer. Discard its contents if checked arithmetic fails. |
| `signed_spectral::response` | Evaluates `F(λ) = Σ rᵢ/(μᵢ − λ)` for a shift distinct from every supplied pole. |
| `signed_spectral::response_derivative` | Evaluates `F′(λ) = Σ rᵢ/(μᵢ − λ)²` on the same domain. Signed residues allow either derivative sign. |
| `signed_spectral::signed_gap_budget` | Requires `λ < b ≤ μᵢ` for every atom. Computes `(b − λ)F(λ)` with signs retained and compares it with `Σ max(rᵢ, 0)`. A positive mass strictly smaller than the gap certifies `F(λ) < 1`. |
| `abel::prefix_abel` | Computes the direct signed sum and its Abel reconstruction using `n` residues and `n + 1` kernel samples. Returns the endpoint and difference terms separately, and checks every prefix, adjacent decrease, and the terminal value. |

A supplied zero residue and a zero group both retain the strict input pole
restriction. A grouped zero proves exact cancellation at its pole in the
supplied algebra. Claims about total eigenspace visibility, separate channel
visibility, the discovery of eigenvalues, and complex or zeta source behavior
require separate data and theorems.

In Abel summation `P_j = Σ_{i<j} r_i` and `P_0 = 0`. Under nonnegative
prefixes, a nonincreasing kernel, and `k_n ≥ 0`, the exact endpoint term
`P_n k_n` and every `P_{i+1}(k_i − k_{i+1})` are nonnegative. Empty
residues still require one terminal kernel sample, and give exact zero for
both sums. A positive computed sum can occur when a premise fails, so the
result reports the premises and the certificate separately.

## Example

The response of the two supplied atoms is `−1/2` at shift zero. Its scaled
value is `−1` at gap two, and positive mass one yields a strict certificate.

```rust
use riemann_encabulator::signed_spectral::{signed_gap_budget, SpectralAtom};
use riemann_encabulator::wide::Rational128 as Q;

let atoms = [
    SpectralAtom { pole: Q::from_i128(2), residue: Q::ONE },
    SpectralAtom { pole: Q::from_i128(3), residue: Q::from_i128(-3) },
];
let bound = signed_gap_budget(&atoms, Q::ZERO, Q::from_i128(2)).unwrap();
assert_eq!(bound.scaled_response, Q::from_i128(-1));
assert!(bound.certifies_response_below_one);
```

The [source and oracle replay](../../verification/p23b/README.md) records the
pinned Lean declarations, local proofs, and independent production controls.
The [independent Fraction oracle](../../verification/p23b_reference.py) uses
a common denominator and quotient derivative for the response, an exhaustive
unit-box vertex maximum for the positive residue budget, and a direct dot
product for the Abel terms. The proposed finite scope includes these exact
fixture and runtime ownership records.
