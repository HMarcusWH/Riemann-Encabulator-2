# Exact complex arithmetic and Hermitian forms

**Rust 2.0.0-alpha.13** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/PERFORMANCE.md#rust-benchmarks)

After publication, use the [crates.io package for 2.0.0-alpha.13](https://crates.io/crates/riemann-encabulator-2-exact-complex/2.0.0-alpha.13) and its [API reference](https://docs.rs/riemann-encabulator-2-exact-complex/2.0.0-alpha.13/riemann_encabulator_exact_complex/).

Work with Gaussian rationals, solve finite linear systems and check Hermitian matrix certificates. Each real and imaginary component uses the core's bounded `Rational128`. This `no_std` library uses caller-owned storage for variable-size output and workspace. It needs no heap or floating-point arithmetic.

## Check the squared modulus

For a sibling application, put `riemann-encabulator-2-exact-complex = { path = "../Riemann-Encabulator-2/profiles/exact-complex" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `riemann_encabulator_exact_complex`.

```toml
riemann-encabulator-2-exact-complex = "=2.0.0-alpha.13"
```

Save this example in `src/main.rs` and run `cargo run`.

```rust
use riemann_encabulator_exact_complex::{GaussianRational, Rational128 as Q};

fn main() {
    let z = GaussianRational::new(Q::new(3, 5).unwrap(), Q::new(4, 5).unwrap());
    assert_eq!(z.checked_norm_squared(), Ok(Q::ONE));
    assert_eq!(z.checked_mul(z.checked_conj().unwrap()), Ok(GaussianRational::ONE));
}
```

The point (3/5, 4/5) lies exactly on the unit circle. Both computations use reduced rationals. A capacity error leaves the requested identity undecided.

## Choose a matrix operation

| Use case | Main entry points |
| --- | --- |
| Check a complex system or a witness of inconsistency | `linear::solve_into`, `check_solution`, `check_inconsistency` |
| Construct and verify the Gram of complex columns | `matrix::ComplexMatrix::gram_into`, `check_gram` |
| Transform symmetric or Hermitian forms | `matrix::SymmetricMatrix::pullback_into`, `HermitianMatrix::pullback_into` |
| Work in conjugate-pair coordinates | `matrix::conjugate_pair_map_into`, `check_conjugate_pair_coordinates` |
| Verify a metric fit, energy perturbation, signed Gram witness, or ground level | `certificates` |
| Check complex samples of a finite signed Stieltjes transform | `signed_pick` |
| Verify inertia of a Hermitian form | `inertia::check_hermitian_inertia` |
| Check cyclicity or the complete generated span | `linear::is_cyclic_with_workspace`, `check_krylov_span` |
| Evaluate confluent Laplace Grams and determinants | `laplace::LaplaceNodes` |
| Group poles and verify finite Taylor jets | `poles::group_complex_poles_into`, `complex_pole_jets_into`, `check_complex_pole_jets` |
| Verify finite pole isolation against all supplied points | `poles::isolated_pole`, `verify_isolation` |

## Mathematical contracts

For a complex matrix `A+iB`, realification is `[[A,-B],[B,A]]` in the
coordinate order `[Re(x), Im(x)]`. The real solver handles that block system
using the existing rank and solve contracts. If a real row obstruction is
`(uᵀ,vᵀ)`, its complex counterpart is the column `y=u+i v`. The two real
blocks of the annihilator are the real and negative imaginary parts of
`y* (A+iB)`. The nonzero real pairing with the encoded right-hand side is
the real part of `y* b`. The separate complex checkers test the equations
against the original matrix directly. Rank and solution are computed in
bounded arithmetic, and a capacity error leaves the mathematical question
undecided.

Conjugation occurs in a Hermitian adjoint and in a Gram. A symmetric
bilinear pullback is `Cᵀ A C`, and a Hermitian pullback is `C* A C`.
The conjugate-pair map sends `(z,conj(z))` to `(Re(z), Im(z))` using
`[[1/2,1/2],[-i/2,i/2]]`. The map has inverse `[[1,i],[1,-i]]`, and
any leading real slots use the identity. Hermitian realification represents
the same operator over the reals, and each complex eigenspace has twice
its complex dimension over the reals. The inertia checker binds the supplied
congruence to the full realification and halves its three even counts.

For an operator of order `n`, the cyclicity check uses `n` consecutive
powers starting at the declared vector or its image. A complete-span
certificate verifies the actual consecutive prefix, its independent columns
using the realified rank certificate, and a closing relation proving
invariance. For a zero starting image, the complete basis is empty.

For nodes of positive real part, the inner-product integral between
`t^k exp(-z_i t)` and `t^l exp(-z_j t)` gives
`(k+l)!/(conj(z_i)+z_j)^(k+l+1)` by integration by parts.
The factorial-normalized convention divides by `k! l!`. The grouped
confluent determinant uses paired real squared distances and a strictly
positive real diagonal denominator. The determinant and entries describe
the supplied finite node data.

Pole jets use the convention `sum w/(z-p)^m`. Grouping precedes evaluation
so that a canceled term can be evaluated at its former pole. The isolation
constructors are shared with the finite core and take the complete supplied
finite list of distinct rational-coordinate points.

The metric least-squares check requires positive definiteness verified from
the metric's own realification and congruence. It then verifies the weighted
normal residual and its exact energy. The spectral inventory checker
requires a full orthogonal complex eigenbasis of the actual Hermitian form.
It accepts real rational eigenvalues and verifies the complete basis and
its multiplicities from the original entries.

The signed Pick constructor forms `C* diag(weights) C` for the supplied
real pole table and complex samples. Its checker independently uses the
signed divided-difference identity, including the derivative when a sample
equals the conjugate of another sample. The inertia checker reconciles the
verified positive and negative counts against the actual signed residue
inventory.

## Resource limits

An exact complex solve uses the real elimination workspace on a `2m × 2n`
matrix, plus its own realification, factor, and vector storage. Query
`solve_workspace_size(m,n)` before allocating through your own storage
strategy. Gram output is square in the number of input columns. A form
pullback needs one scratch vector of the form's order in addition to its
output. Exact capacity failures remain distinct from invalid evidence.
The C22a profile and its sources still require separate admission under build specification v1.8.

## Verify from a checkout

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/OPTIONAL_PROFILE_PACKAGES.md).

```bash
cargo +1.100.1 test --manifest-path profiles/exact-complex/Cargo.toml --offline --locked
cargo +1.100.1 test --manifest-path profiles/exact-complex/Cargo.toml --offline --locked --release
```
