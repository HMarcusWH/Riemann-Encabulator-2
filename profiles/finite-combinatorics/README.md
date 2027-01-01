# Finite determinants, sphere counts and signed Möbius sums

**Rust 2.0.0-alpha.14** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.14) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/PERFORMANCE.md#rust-benchmarks)

After publication, use the [crates.io package for 2.0.0-alpha.14](https://crates.io/crates/riemann-encabulator-2-finite-combinatorics/2.0.0-alpha.14) and its [API reference](https://docs.rs/riemann-encabulator-2-finite-combinatorics/2.0.0-alpha.14/riemann_encabulator_finite_combinatorics/).

Evaluate a threshold determinant from two sorted lists, or count and enumerate integer points on a sphere inside a bounded box. This `no_std` library uses the core's exact rational ordering and caller-owned buffers. The operations avoid heap allocation and floating-point arithmetic. The library also computes signed Möbius sums.

## Test an interlacing boundary

For a sibling application, put `riemann-encabulator-2-finite-combinatorics = { path = "../Riemann-Encabulator-2/profiles/finite-combinatorics" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `riemann_encabulator_finite_combinatorics`.

```toml
riemann-encabulator-2-finite-combinatorics = "=2.0.0-alpha.14"
```

Save this example in `src/main.rs` and run `cargo run`.

```rust
use riemann_encabulator_finite_combinatorics::{threshold_determinant, Rational128 as Q};

fn main() {
    let x = [Q::from_i128(3), Q::ONE];
    assert_eq!(threshold_determinant(&x, &[Q::ONE, Q::ZERO]), Ok(1));
    assert_eq!(threshold_determinant(&x, &x), Ok(0));
}
```

The first pair gives the upper triangular matrix `[[1, 1], [0, 1]]`. In the second pair the diagonal entries vanish because the threshold uses a strict inequality.

## Determinants and enumeration

`threshold_determinant` returns the determinant of `[1_(y_j < x_i)]` for equal-length, nonincreasing lists by checking the strict/weak interlacing inequalities. It uses a linear number of comparisons and returns one for empty lists. Independent tests compare it with explicit determinants, including equal coordinates.

`SpherePlan` uses an integer box `[0,M-1]^n` and cyclic group `Z/D` with `D >= (LM)^n`. It checks positive parameters and bounds the count width, table size and transition work before writing. `construct` counts all norm buckets by the recurrence `N_(k+1)(s) = sum_(j=0)^(M-1) N_k(s-j²)`. `verify_counts` checks every submitted cell with the backward recurrence. Both select the largest bucket, taking the smallest norm on ties. The table uses `(n+1)(S+1)` entries for `S = n(M-1)²` and at most `n M (S+1)` transition checks. All counts are bounded by `M^n` and must fit `u128` and the caller's bit budget.

Each rank in the selected bucket can be enumerated independently in at most `n M` transition checks. For each prefix, the exact suffix counts partition all remaining ranks by the next digit. The returned digits have the selected squared norm and produce a distinct base-`LM` encoding below `D`. For `0 < i < j <= L`, a relation `j(v-u) = i(w-u)` among the encodings modulo `D` implies the corresponding relation digit by digit. Both nonnegative sides of the rearranged relation lie below `(LM)^n` and no digit carries. The three vectors lie on the same sphere, so strict convexity then forces equality. The number of ranks can be exponential, with caller control over how many to enumerate.

This package covers the finite S13 threshold and sphere foundations in build specification v1.8 §13.6. Publication on crates.io is separate from the source admission and production qualification required by that specification. The continuous cyclic-volume and finite-group positive-type results remain deferred under that scope.

## Independent S13 replay

The independent Python reference evaluates every submitted threshold
example by the Leibniz determinant formula at 1,476 sorted rational pairs,
including the empty pair and equality boundaries. For the 32 sphere
instances it enumerates every prefix box to compute the full table and
enumerates the chosen bucket in lexicographic order. The fixtures bind
both the complete count table and every selected member's encoding. The
Rust integration tests compare both public constructors and the count
table verifier with those fixture bytes.

```bash
python3 -B verification/s13_reference.py --check
python3 -B -O verification/s13_reference.py --check
cargo +1.100.1 test --manifest-path profiles/finite-combinatorics/Cargo.toml --offline --locked --test s13_reference
cargo +1.100.1 test --manifest-path profiles/finite-combinatorics/Cargo.toml --offline --locked --release --test s13_reference
```

The existing profile tests separately cover ordering and dimensions,
mutation-free short scratch, exact budget limits, rejected forged table
cells, and rejected out-of-range ranks. The fixture corpus supplies
finite technical replay for the bounded companion. Profile selection and
independent qualification are recorded separately.

<a id="generate-signed-cells-in-alpha4"></a>

## Generate signed cells in alpha.8

Create `mobius::SignedPrefixPlan::new(height, p, q)`. For each `k` from zero through `height - 1`, `fill` sums μ over the strict interval `k² < n < p·k²/q`. At `k = 3` and `p/q = 9/8` the only term is μ(10), so the answer is 1. Cell zero is empty.

Choose a power of two from 4 through 4,096 and `1 < p/q ≤ 5/4`. Inspect `work_bound()` and `payload_bytes()` before reserving storage. Pass `fill` an `i8` slice of length `sieve_len()` and an `i64` slice of length `height`. A dimension error leaves both unchanged. The `no_std` implementation uses one sieve and a running sum for both endpoints. The discovery command uses this same plan at `9/8`.

## Verify from a checkout

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/OPTIONAL_PROFILE_PACKAGES.md).

```bash
cargo +1.100.1 test --manifest-path profiles/finite-combinatorics/Cargo.toml --offline --locked
cargo +1.100.1 test --manifest-path profiles/finite-combinatorics/Cargo.toml --offline --locked --release
```
