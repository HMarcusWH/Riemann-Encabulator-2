# Sparse rational and residue-ring polynomials

**Rust 2.0.0-alpha.13** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/PERFORMANCE.md#rust-benchmarks)

After publication, use the [crates.io package for 2.0.0-alpha.13](https://crates.io/crates/riemann-encabulator-2-multivariate/2.0.0-alpha.13) and its [API reference](https://docs.rs/riemann-encabulator-2-multivariate/2.0.0-alpha.13/riemann_encabulator_multivariate/).

Use `sparse` for exact polynomials in a fixed list of variables and `residue` for ordinary polynomials modulo an integer. This `no_std` profile uses the core's `Rational128` and the integer-lattice unit test. The operations check finite polynomial identities. General discovery of recurrences indexed by several variables is outside this profile.

## Multiply modulo eight

For a sibling application, put `riemann-encabulator-2-multivariate = { path = "../Riemann-Encabulator-2/profiles/multivariate" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `riemann_encabulator_multivariate`.

```toml
riemann-encabulator-2-multivariate = "=2.0.0-alpha.13"
```

Save this example in `src/main.rs` and run `cargo run`.

```rust
use riemann_encabulator_multivariate::residue::multiply_into;

fn main() {
    let mut out = [0; 3];
    let len = multiply_into(&[1, 2], &[1, 4], 8, &mut out, 2, 32).unwrap();
    assert_eq!(&out[..len], &[1, 6]);
}
```

The coefficient of x² in (1 + 2x)(1 + 4x) is 8, which vanishes modulo 8. Reserve space for degree two before cancellation and read only the returned prefix. The final argument limits work to 32 units.

## Exact sparse rational polynomials

For rational coefficients, also add the matching `riemann-encabulator-2` core package to your application and import `riemann_encabulator::wide::Rational128`. The residue example above needs only the profile dependency.

Choose the number and order of variables in `Term<N>`. List nonzero terms by
ascending lexicographic exponent vector. Use the empty slice for zero. Limits
bound total degree, live terms and work independently. All operations are exact.
A product can exceed a limit during construction even when its final answer
would fit after cancellation. None of the operations truncate.

Use `Polynomial::new` to validate an input. `add_into`, `multiply_into`,
`differentiate_into` and `linear_substitute_into` write a canonical prefix of
the caller's buffer and return its length. Discard output and scratch after
errors. `coefficient` and `evaluate_at` query the exact input.

`multiply_with_scratch_into` merges overlapping product rows through caller
storage. The merge retains contribution order and the original checks on live
terms, work and arithmetic. Rows use ordered insertion when the supplied
scratch is too short, so an empty scratch slice also works.

Linear substitution uses the convention `X_i -> sum_j A[i][j] X_j`.
The constructor multiplies one linear factor at a time in two scratch buffers
and reuses available workspace to merge large ordered expansions. It inserts
smaller expansions directly. To query one
coefficient, use `linear_substitution_coefficient`. Partial terms above the
requested exponent in any coordinate cannot contribute.
The independent verifier compares direct evaluations of the original composed
with the supplied linear map and the proposed image at all nonnegative integer
vectors with coordinate sum at most `d`, the larger actual total degree. On
this simplex the product binomial basis has a unit triangular evaluation
matrix in total-degree order, so agreement proves polynomial equality.
Verification stops with capacity failure if the simplex or checked evaluation
is too large.

The normalized pairing checks the two coefficients under A and its transpose
with weights `1/multinomial(d; alpha)`. Both directions retain only terms
that can reach the requested exponent. The limits apply separately to
each coefficient query and each weight. The rational weight constructs the
inverse through a product of short binomial ratios. Each coefficient of a
linear substitution is a sum over exponent tables whose row sums are the
input exponents and column sums are the output exponents. Transposing a table
swaps them, and weighting both expansions makes their factorial factors agree.
Distinct homogeneous degrees pair to zero.

## Residue rings and p-local normalization

Dense coefficient slices use ascending powers and canonical residues in
`0..modulus`. The degree is determined after ignoring trailing zeros. Addition
and multiplication return the effective result length, including for
cancellations and zero divisors. A verified `PrimePower` checks primality,
its positive exponent, and modulus capacity. Legendre's repeated-division
formula gives the factorial valuation without constructing a factorial.

The p-local weight `p^(s*f)/multinomial(d; alpha)` checks `d < p^f` and strips
the p-power from each factorial before computing its unit part. It verifies
that the remaining denominator is invertible before reducing. Deterministic
trial division and degree-sized factorial loops have explicit work budgets.

The multiplicity constructor checks a nonzero polynomial and pairwise unit
differences of the supplied roots. It then divides every proposed monic power
by exact synthetic division. The independently supplied quotient can also
be verified by forward multiplication and an all-coefficient comparison.
A product of monic factors has additive degree over a commutative residue ring,
even in the presence of zero divisors. The bound applies to the submitted
unit-separated roots. For example, 0 and 4 may both be roots modulo 8, and
their difference is a nonunit.

These are finite classical specializations of the S12 H.75 factorial,
H.81 multiplicity and H.83 pairing motifs. Source admission and release
qualification use the exact candidate's profile and contract review.

## Verify from a checkout

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/OPTIONAL_PROFILE_PACKAGES.md).

```sh
cargo +1.100.1 test --manifest-path profiles/multivariate/Cargo.toml --offline --locked
cargo +1.100.1 test --manifest-path profiles/multivariate/Cargo.toml --offline --locked --release
```

## Exact reference cases

The reference script expands three-variable substitutions by the multinomial
formula. It constructs exact rational p-local weights and searches each
residue ring for the unique solution. The Rust integration test replays the
resulting fixtures through the public constructor and verifier methods.

```sh
python3 -B verification/s12_reference.py --check
cargo +1.100.1 test --manifest-path profiles/multivariate/Cargo.toml --offline --locked --test s12_reference
```

The reference command checks fixture digests and verifies the source objects at
the proposed S12 snapshot's recorded Git commit. The Cargo test replays those
fixtures against the current implementation. Production admission requires an
approved profile-specific qualification run.
