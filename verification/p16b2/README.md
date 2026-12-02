# P16b.2 checked i128 scalar candidate

The D1 host fixtures, standalone `no_std` build and production Rust library
use the same checked i128 kernel. The scalar replay covers canonical
construction, signed comparison, checked addition, subtraction,
multiplication, division and negation.
[Arithmetic contract](../../docs/adr/p16b2-arithmetic-contract.md)

## Domain and widths

The numerator is a signed i128. The denominator is a strictly positive i128.
A successful result is in lowest terms, with zero stored as `0/1`. The
constructor takes the GCD of the unsigned numerator magnitude and the
positive denominator. The physical rational representation has two i128
components.

| Operation | Checked stage | Capacity or domain behavior |
| --- | --- | --- |
| Construct | Divide both input components by the positive GCD | Reject a zero or negative denominator. The numerator may be `i128::MIN`. |
| Add and subtract | Use the denominator GCD, check both scaled numerators and the signed update, then reduce | A product or signed update can exceed capacity even when the final reduced result would fit. |
| Multiply | Cancel numerator factors against the opposite denominators before checked products | Reject an unrepresentable numerator or positive denominator. |
| Divide | Cancel numerator magnitudes and denominator factors before multiplying, then apply the sign | Reject a zero divisor. An unsigned GCD may be $2^{127}$, and a signed result of $-2^{127}$ fits. A positive denominator of $2^{127}$ exceeds capacity. |
| Compare | Compare signs and exactly representable cross products. Compare Euclidean quotients and invert fractional tails when both cross products exceed capacity | The quotient comparison stays within the input magnitudes. It reverses order on each inversion and for two negatives. |
| Negate | Check the signed negation | Negating `i128::MIN` exceeds capacity. |

`Widths` records the largest retained rational component and selected
successful intermediates in magnitude bits. It includes checked products
and updates, GCDs, division magnitudes and admitted comparison cross
products. Quotient fallback stays within the input extents. These
observations describe logical widths. The scalar kernel uses constant local
storage and accepts its observations by mutable reference. A failed
operation can record completed intermediates before returning its typed
error. It returns no partial rational value.

The existing H13 native residual fixtures at shifts $1$, $1/2$ and $1/13$
observe 69, 67 and 70 magnitude bits of retained result and scratch
respectively. Their checked scaled-certificate replay can use the verified
scaling identity when materializing the scaled squared norm exceeds i128
capacity. These observations cover the selected fixtures.

## Replay

```sh
python3 -B verification/p16b2/replay.py
python3 -B -O verification/p16b2/replay.py
rustc +1.85.0 --edition=2021 --target thumbv7em-none-eabi \
  --crate-type rlib -D warnings verification/p16b2/embedded.rs -o /tmp/libp16b2.rlib
python3 -B verification/run_d1.py
python3 -B verification/run_d1_scalar_timing.py
python3 -B verification/run_d1_timing.py
cargo +1.85.0 test --offline --locked --test wide_arithmetic
cargo +1.85.0 check --offline --locked --target thumbv7em-none-eabi --lib
```

The independent Python `Fraction` replay checks 671 exact results and typed
boundaries against the Rust kernel in debug and release. Fixture SHA-256 is
`8aaf86ff6e2a59a086add2f9b53ee5ff1ed27f54e889eafd4dc7db69a6f43916`.
Result SHA-256 is
`4e23547b16a3fb4cf84988ca1fbb79d2467b013328c30b6202cdbc32508ae015`.
The timing commands above perform only dry checks. Both timing inventories
bind the extracted module bytes. Earlier measured receipts stay bound to
their original implementation digests.

The Rust integration tests exercise the public wide arithmetic, accumulator,
matrix, and certificate APIs, including the three H13 shifts, the strict
certificate boundary and incorrect scaling.
