# Validated real intervals and enclosures

**Rust 2.0.0-alpha.14** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.14) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/PERFORMANCE.md#rust-benchmarks)

After publication, use the [crates.io package for 2.0.0-alpha.14](https://crates.io/crates/riemann-encabulator-2-validated-real/2.0.0-alpha.14) and its [API reference](https://docs.rs/riemann-encabulator-2-validated-real/2.0.0-alpha.14/riemann_encabulator_validated_real/).

Use exact rational intervals to bound elementary functions, solve interval systems and check selected integrals. This `no_std` library uses caller-owned storage and the core's `Rational128`. An unrepresentable result or intermediate yields `WideError::Overflow`.

## Enclose a product across zero

For a sibling application, put `riemann-encabulator-2-validated-real = { path = "../Riemann-Encabulator-2/profiles/validated-real" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `riemann_encabulator_validated_real`.

```toml
riemann-encabulator-2-validated-real = "=2.0.0-alpha.14"
```

Save this example in `src/main.rs` and run `cargo run`.

```rust
use riemann_encabulator_validated_real::{Interval, Rational128 as Q};

fn main() {
    let x = Interval::new(Q::from_i128(-2), Q::ONE).unwrap();
    let y = Interval::new(Q::from_i128(-4), Q::from_i128(-2)).unwrap();
    let product = x.checked_mul(y).unwrap();
    assert_eq!(product.endpoints(), (Q::from_i128(-4), Q::from_i128(8)));
    assert_eq!(x.checked_reciprocal(), Ok(None));
}
```

The product spans [−4, 8]. The first interval contains zero, so its reciprocal has no finite interval enclosure. That outcome is distinct from arithmetic overflow.

Continue with [elementary functions](#elementary-enclosures), [interval systems](#uniform-interval-systems), [integrals](#integrals-and-source-evidence) or [polynomial dynamics](#finite-polynomial-dynamics).

## Native compact exponential literal ramp

`replay_literal_ramp(x, y, frequency, trusted_record, evidence)` checks the
finite arithmetic channels of the literal compact ramp at integer
`2 ≤ x ≤ 64`, real rational frequency `|r| ≤ 32`, and logarithmic shift
`u = ±log(y)` with rational `y ≥ 1`. Its source is the
[test and transforms](https://github.com/HMarcusWH/zeta-23-lean/blob/a8f2c5930e79a26657fffeabb6833f68ba0d917b/Zeta23/OPICATerminal/Analytic/LiteralRampBound/ExponentialTest.lean),
the [half-autocorrelation theorem](https://github.com/HMarcusWH/zeta-23-lean/blob/a8f2c5930e79a26657fffeabb6833f68ba0d917b/Zeta23/OPICATerminal/Analytic/LiteralRampBound/ExponentialAutocorrelation.lean)
and the [literal normalization](https://github.com/HMarcusWH/zeta-23-lean/blob/a8f2c5930e79a26657fffeabb6833f68ba0d917b/Zeta23/OPICATerminal/Analytic/LiteralRampBound/ExplicitFormula.lean).

| Output | Real quantity enclosed |
| --- | --- |
| `half_autocorrelation` | `max(1 − y/x, 0)/(2 sqrt(y))`. The two translated exponential windows have zero overlap integral at and beyond `y = x`. |
| `zero_frequency` | `2(1 − 1/sqrt(x))²`. |
| `real_frequency` | `(1 + 1/x − 2 cos(r log(x))/sqrt(x))/(2(r² + 1/4))` in the paper's Fourier convention. |
| `pole_sum` | `(1 − 1/x) log(x)`, the sum of the two transform values at the removable poles `±i/2`. |
| `prime_sum` | `P = Σ log(p)(1/n − 1/x)` over **every** prime power `n = pᵏ ≤ x`, `k ≥ 1`. This is the unsigned arithmetic channel. |
| `normalized_literal` | `G(x)/x = P − log(x) + 1 + γ`, with the complete linear centering in the arithmetic representation. |

Supply the trusted record from an independent source. For this bounded wire
format the pin is the exact bytes, compared directly. A record begins with
`LITERAL_RAMP_PREFIX`, which fixes the source revision, three Git blob IDs and
the dictionary version. The next byte is the integer window. All following
bytes form unsigned byte pairs `(n, p)` in strictly increasing order of `n`.
For example, the suffix for `x = 4` is `04 02 02 03 03 04 02` in hexadecimal.
The result borrows the matched record. The largest allowed buffer is the
prefix length plus 127 bytes. Replay independently enumerates the support
and checks each prime base, including an endpoint prime power whose weight
is zero. Supplying the same incomplete record twice still fails.

The compact test and its prime terms have exact zero tails beyond their
support. The elementary functions use rational enclosures. Four atanh terms
bound each natural logarithm, and square roots use at most 24 bisections.
The real transform reduces its angle by powers of two to the unit interval,
checks the cosine Taylor enclosure there and applies the doubling identity
with directed intervals. Outward dyadic rounding bounds denominator growth.
For Euler's constant the decreasing-function integral comparison gives
`H₃₂ − log(33) ≤ γ ≤ H₃₂ − log(32)`. That bracket contributes about 0.031
to the width of the centered result. Checked representability errors propagate.
The zero and archimedean spectral channels require their own integral and
summability evidence.

## Right-endpoint Euler–Maclaurin power sum

`replay_euler_maclaurin(s, x, trusted_record, evidence)` implements the real
integer-exponent specialization of the A22 expansion. It accepts `2 ≤ s ≤ 6`
and rational `1 ≤ x ≤ 16` with reduced denominator at most 256. It recomputes
the exact sum `S = Σ n⁻ˢ` over `1 ≤ n ≤ floor(x)`, including the right integer
endpoint. It returns that sum, the three Bernoulli values, an enclosure of
the signed remainder and an enclosure of the real value ζ(s).
[Pinned expansion and remainder](https://github.com/HMarcusWH/zeta-23-lean/blob/a8f2c5930e79a26657fffeabb6833f68ba0d917b/Zeta23/OPICAFollowup/ProfileEulerMaclaurin.lean).

Write `t = x − floor(x)`. The source uses `B₁ = t − 1/2`,
`B₂ = t(t−1) + 1/6` and `B₃ = t(t−1)(t−1/2)`. The enclosure center for the
remainder is `−s(s+1) B₃ x⁻ˢ⁻²/6`. Because `|B₃| ≤ 1/8` on every cell,
integrating the remaining positive power weight over the whole half-line gives
radius `s(s+1) x⁻ˢ⁻²/48`. Subtracting that signed remainder from
`S + x¹⁻ˢ/(s−1) + B₁ x⁻ˢ + (s/2) B₂ x⁻ˢ⁻¹` gives the ζ enclosure.
Positive rational powers with integer exponents and all interval endpoints
in this adapter use exact checked rational arithmetic.

The evidence bytes are `EULER_MACLAURIN_PREFIX`, one unsigned byte for `s`,
then four signed 128-bit big-endian integers giving the reduced numerator and
positive denominator of `x` followed by those of `S`. This fixed-length
record pins the source dictionary and its right-endpoint convention. Replay
compares it with the independently supplied byte pin and recomputes all four
numeric fields from the caller's target. A matching pin for an incomplete sum
fails. Complex exponents and the pole at one fall outside this adapter.

The last rational addition cancels common factors before forming the final numerator. This recovers the six endpoints at `s = 6`, `x = 2835/256`. A reduced endpoint outside the fixed return type yields `EndpointOutOfRange`. Preserve that result as a refusal. [Independent cutoff comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/native_analytic_reference/README.md).

## Certify a cubic window or a rational power

`scale::window(level, n)` accepts levels 2 through 2,000,000 and thresholds 1 through 1,000,000. It encloses the natural logarithm of Y = level² and the lower endpoint X/log²(X) for X = level³. The integer cutoff is the ceiling of log⁴(Y). The result carries separate checks for containment, the aperture threshold and the Green conditions. A rounded decision must agree at both endpoints. `Undecided` leaves an ambiguous threshold open.

```rust
use riemann_encabulator_validated_real::scale;

fn main() {
    let w = scale::window(307, 8).unwrap();
    assert_eq!((w.y, w.x, w.cutoff, w.dimension), (94249, 28934443, 17211, 34423));
    assert!(w.contained && w.aperture_ok && w.green_ok);
    scale::review_window(307, 8, &w).unwrap();
}
```

`scale::power(base, exponent, bits)` encloses a rational power on a dyadic grid. A reduced exponent p/q must satisfy |p| ≤ 1,024 and 1 ≤ q ≤ 128. Use 1 through 126 fractional bits. A negative base needs an odd root. Zero needs a positive exponent. An exact tie gives a point interval. `review_power` recomputes the enclosure for the original arguments. `Capacity` signals a fixed-width limit. Increase the arithmetic capacity in the caller before trying again.

## Elementary enclosures

| Operation | Enclosure and domain |
|---|---|
| `Interval::sqrt` | On a nonnegative interval, bracket the principal square root of each endpoint by exact bisection. Exact rational squares return point enclosures. |
| `Interval::exp` | For a nonnegative endpoint magnitude `y`, sum through degree `n` and bound the omitted tail by `(y^(n+1)/(n+1)!)/(1-y/(n+2))` when `y < n+2`. A negative input uses the reciprocal. Inputs at most −127 also have a coarse fixed enclosure from `e > 2`. |
| `Interval::ln` | For each strictly positive endpoint, reduce by powers of two to `1 <= x < 2` and use the series `2 sum(t^(2j+1)/(2j+1))` with `t=(x-1)/(x+1)`. The first omitted term divided by `1-t²` bounds the full omitted tail. The same rule encloses `ln(2)`. |
| `Interval::sin_small`, `Interval::cos_small` | On `[-1,1]` radians, consecutive alternating Taylor sums bracket each required point value. Sine is increasing on this domain. Cosine is decreasing with absolute argument, with maximum one if the input crosses zero. |

Both positive and negative endpoints use exact rational directions. The user supplies the Taylor term count or bisection budget. Wide inputs preserve their actual uncertainty even with more series terms. A reciprocal whose interval contains zero returns `Ok(None)`.

`ComplexRectangle` composes real and imaginary enclosures for addition, multiplication, squared modulus and reciprocal. It encloses the complex exponential for imaginary coordinates in `[-1,1]`. `realify_rectangle_matrix` produces the corresponding real block interval matrix. A uniform certificate on that block box applies to the complex family represented inside it.

`ComplexRectangle::sqrt_principal` encloses the principal square root on a
closed rectangle disjoint from the nonpositive real axis. It evaluates
provable coordinate extrema using directed real square-root brackets.
Any contact with the branch cut or zero returns `Ok(None)`.

## Uniform interval systems

### Linear solve

Supply a square interval matrix `A`, an interval right-hand side `b`, a fixed exact preconditioner `R`, an exact trial `x0`, and one scratch interval per row. An optional positive vector `u` selects the weighted infinity norm `max_i |x_i| / u_i`. The default is `u_i = 1`.

Exact interval products enclose each entry of `F = I - R A` and of `d = R (b - A x0)`. With an entrywise enclosure `E` of `|F|`, the maximum of `(E u)_i / u_i` bounds the induced norm by `q`. Dividing each absolute enclosure of `d_i` by `u_i` bounds its weighted norm by `r`. When `q < 1`, the geometric inverse series gives `||(I - F)^-1|| <= 1 / (1 - q)`. Because `R A = I - F` is square and invertible, `A` is invertible. Every solution in the input box satisfies `|x_i - x0_i| <= u_i r / (1 - q)`.

### Positive definiteness

`certify_positive_definite` bounds the squared Frobenius norm of the residual against `F^T F + shift I` for a supplied exact factor `F` and strictly positive shift. The input lower triangle shares each off-diagonal interval with its transpose. A strict bound below the squared shift implies the residual's spectral norm is less than the shift. Adding it to the shifted Gram matrix preserves positive definiteness throughout the family. Failure of the strict test yields an inconclusive result.

## Integrals and source evidence

`integrate_range` multiplies each whole-cell range enclosure by the exact cell width and sums. A valid callback covers every point in its cell and the integrand is assumed integrable. The knots must be strictly increasing, or a singleton for a point interval.

For the generic S10 factorial kernel `u^k exp(-a u) / k!` with `a>0`, `factorial_kernel_mass` computes the exact mass `a^(-k-1)`. Integration by parts gives the tail `a^(-k-1) exp(-a T) sum((aT)^j/j!, j=0..k)` for `T>=0`. The tail and finite-window helpers retain the exact polynomial factor and enclose the exponential. The window uses the difference of the two tail enclosures and the known nonnegativity of the integrand.

`bind_integral` matches pinned source, convention, and evidence identifiers. It checks full finite-window coverage and includes the supplied endpoint corrections and both tails. Its result is conditional on independently authenticating the evidence and justifying its complete range, correction, and tail bounds. Admitting a particular named analytic source requires the corresponding domain, support, permission, and independent source review records. The project runs an independent [256-bit Arb comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/native_analytic_reference/README.md) for the two native adapters and a [pinned Lean source audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/source_audits/native_analytic/README.md). The external production review decides admission of these source specializations.

## Finite polynomial dynamics

A `PolynomialMap` borrows a complete list of output components with a
declared variable order and input width. Each component is a sum of signed
rational monomials. The map may be rectangular when enclosing its image.
Trajectory, invariant, and contraction checks use square maps and exact
closed rational boxes.

`enclose_polynomial_map` bounds all outputs on the whole input box. Powers
of a coordinate use their endpoint extrema and include the interior zero
for even powers of intervals crossing zero. Products across variables and
sums across terms preserve containment. Dependency between terms can widen
the result.

`check_polynomial_trajectory` checks the image of every supplied box against
the next one. A zero-step trajectory supplies one box. Closed endpoints may
match exactly. The boxes describe a finite time horizon. To certify
invariance for all times, use `check_polynomial_invariant` on a single box.

`certify_polynomial_contraction` checks inclusive self-mapping before
enclosing the complete Jacobian on that same box. The sum of the suprema
of the absolute partial derivatives bounds each row. When their maximum is
strictly below one, the box is a complete metric space in the infinity
norm and the result certifies a unique fixed point there and convergence
for every starting point in the box. A sufficiently wide intermediate
interval can make either inclusion or contraction inconclusive.

A caller-supplied work budget is shared across the full operation. It
charges each component, visited term and coordinate, endpoint or interval
arithmetic step, and trajectory box or transition check. Inputs are
borrowed and the verifier uses constant auxiliary space. The enclosure
writes only to caller output, which the caller must discard on a late
capacity or work error. The companion retains its existing rational and
interval representation and has no new dependencies.

## Verify from a checkout

From the repository root, run `cargo +1.100.1 test --manifest-path profiles/validated-real/Cargo.toml --offline --locked`. For path dependencies and offline package replay, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/OPTIONAL_PROFILE_PACKAGES.md).
