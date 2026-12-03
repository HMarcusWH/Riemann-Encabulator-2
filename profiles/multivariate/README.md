# Multivariate and residue-ring companion

This is the optional S12 finite polynomial profile. It uses the finite core's
bounded exact Rational128 arithmetic and the integer-lattice residue-unit
predicate. It requires no allocation, floating-point arithmetic, or external
dependency.

For the `2.0.0-alpha.1` release, add the following line to your application's `[dependencies]` table once the package is indexed on crates.io. The Rust library name is `riemann_encabulator_multivariate`.

```toml
riemann-encabulator-2-multivariate = "=2.0.0-alpha.1"
```

## Exact sparse rational polynomials

Choose the number and order of variables in `Term<N>`. List nonzero terms by
ascending lexicographic exponent vector. Use the empty slice for zero. Limits
bound total degree, live terms and work independently. All operations are exact.
A product can exceed a limit during construction even when its final answer
would fit after cancellation. None of the operations truncate.

Use `Polynomial::new` to validate an input. `add_into`, `multiply_into`,
`differentiate_into` and `linear_substitute_into` write a canonical prefix of
the caller's buffer and return its length. Discard output and scratch after
errors. `coefficient` and `evaluate_at` query the exact input.

Linear substitution uses the convention `X_i -> sum_j A[i][j] X_j`.
The constructor multiplies one linear factor at a time in two scratch buffers.
The independent verifier compares direct evaluations of the original composed
with the supplied linear map and the proposed image at every point of
`{0,...,d}^N`, with d the larger actual total degree. A multivariate polynomial
over Q of degree at most d in each variable vanishes identically if it vanishes
on this full grid. This follows by successively applying the univariate grid
argument to one variable. Verification stops with capacity failure if the full
grid or checked evaluation is too large.

The normalized pairing checks the two coefficients under A and its transpose
with weights `1/multinomial(d; alpha)`. The rational weight constructs the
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

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/OPTIONAL_PROFILE_PACKAGES.md).

```sh
cargo +1.85.1 test --manifest-path profiles/multivariate/Cargo.toml --offline --locked
cargo +1.85.1 test --manifest-path profiles/multivariate/Cargo.toml --offline --locked --release
```

## Exact reference cases

The reference script expands three-variable substitutions by the multinomial
formula. It constructs exact rational p-local weights and searches each
residue ring for the unique solution. The Rust integration test replays the
resulting fixtures through the public constructor and verifier methods.

```sh
python3 -B verification/s12_reference.py --check
cargo +1.85.1 test --manifest-path profiles/multivariate/Cargo.toml --offline --locked --test s12_reference
```

The proposed S12 scope records the source snapshot and fixture digests.
Production admission requires an approved profile-specific qualification
run.
