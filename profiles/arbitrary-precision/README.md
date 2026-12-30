# Arbitrary-precision integers and rationals

**Rust 2.0.0-alpha.13** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Registry README](CRATE.md) · [Rust packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/API.md#rust-packages-and-entry-points) · [Rust benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/PERFORMANCE.md#rust-benchmarks)

After publication, use the [crates.io package for 2.0.0-alpha.13](https://crates.io/crates/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.13) and its [API reference](https://docs.rs/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.13/riemann_encabulator_arbitrary_precision/).

Use this profile when an exact calculation exceeds the finite core's integer range. You choose the magnitude budget. Operands and intermediate results must fit it. The library stores integers and reduced rationals on the heap using Rust's Num crates. Switching to this profile is explicit. The [`linear` module](#certify-linear-algebra) certifies rank, kernels, solutions, relative kernel gaps, batch reductions, block quotients, Smith normal forms and LLL bases of large sparse rational matrices.

In this checkout the [divided-power module](src/divided_power.rs) solves and replays $P'-kP=F$ over rational coefficients for nonzero $k$. The [transfer study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78cf05fa6844d5350324fe3dfbb47ea617769d7b/docs/tensor-transfer.md) covers this alpha.9 API and the linear solver changes.

The [alpha.9 comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#sparse-replay-against-pr-58) records two runs of 32 pairs per shape. The speedup for 512 sparse directions ranged from 62.26× to 70.60× against PR 58. The dense control measured 1.02–1.06×.

## Try a 129-bit integer

For a sibling application, put `riemann-encabulator-2-arbitrary-precision = { path = "../Riemann-Encabulator-2/profiles/arbitrary-precision" }` under `[dependencies]` in `Cargo.toml`. For a registry build, use the crates.io dependency below. Import the library as `riemann_encabulator_arbitrary_precision`.

```toml
riemann-encabulator-2-arbitrary-precision = "=2.0.0-alpha.13"
```

Save this example in `src/main.rs` and run `cargo run`.

```rust
use riemann_encabulator_arbitrary_precision::{Arithmetic, ArithmeticError};

fn main() {
    let n = "340282366920938463463374607431768211456";
    let narrow = Arithmetic::new(128).unwrap();
    assert_eq!(narrow.parse_integer(n), Err(ArithmeticError::Capacity));

    let wide = Arithmetic::new(192).unwrap();
    let x = wide.parse_integer(n).unwrap();
    let next = wide.add_integer(&x, &1.into()).unwrap();
    assert_eq!(next.to_string(), "340282366920938463463374607431768211457");
}
```

The value is 2¹²⁸, the first power of two that needs 129 magnitude bits. Either sign uses the same budget.

## Choose a budget

Use `Arithmetic::new` for the bit bound. Comparison and arithmetic can return `ArithmeticError::Capacity` if a cross product or least common denominator is too wide, even when the final answer is small.

Multiplication cancels common factors before forming rational products, and addition scales through the denominator gcd. Euclidean division returns a nonnegative remainder for either nonzero divisor sign. For a bounded deployment, set an allocation limit independently of the bit budget.

Use `Arithmetic::with_work_limit` for a session that also meters operations. Every arithmetic call costs one unit and integer parsing costs the number of input bytes, with a minimum of one. A call with insufficient units returns `MeteredArithmeticError::WorkLimitExceeded` and preserves the remaining budget. A call that reaches the arithmetic consumes its charge even on arithmetic failure, which the wrapper returns as `MeteredArithmeticError::Arithmetic`. The bit budget still covers operands and required intermediates. The meter counts mathematical work. A separate timeout can bound elapsed time.

<a id="find-a-changing-ratio-in-alpha4"></a>

## Find a changing ratio in alpha.8

Pass a slice of `BigInt` observations and a mutable work meter to `ratio::discover_ratio`. For `[1, 1, 2, 6, 24, 120]` the fit gives `P(n) = n + 1` and `Q(n) = 1`. Use `law.next(5, &terms[5], &mut meter)` to obtain 720. The module’s Rustdoc example runs with `cargo test --doc`.

The search tries degrees 0 through 3 in order. Degree `d` needs at least `2d + 2` observations. A unique normalized solution must fit every transition and have nonnegative denominator coefficients with `Q(0) = 1`. Access the ascending coefficients through `numerator()` and `denominator()`. A fit applies to the supplied data. Check any claim about unseen indices separately.

`Ok(None)` covers insufficient, ambiguous or incompatible input. Work exhaustion and capacity errors propagate. The meter charges for conversions and arithmetic operations. Heap use also depends on integer size. Forecasts are exact rationals, so check integrality before conversion.

## Certify linear algebra

The `linear` module answers linear algebra questions about large sparse rational matrices. Each answer comes with a certificate, and a separate check replays it against the original matrix. A certificate that fails the replay is rejected instead of returned.

| Question | Certify | Check |
| --- | --- | --- |
| Rank over ℚ, with an optional kernel basis | `certify_rank`, `certify_kernel` | `check_rank` |
| Solve Ax = b, or show that no solution exists | `solve` | `check_solve` |
| Relative kernel gap of J and S with JS = 0, optionally split into inherited and new directions | `certify_gap` | `check_gap` |
| Which combinations of target columns T follow from relation columns S: g = rank [S T] − rank S, coefficients and separating dual rows | `certify_reduction_shared`, `certify_reduction` | `check_reduction` |
| Block totals of cycles of J modulo moves S for a weighted block partition: gap = blocks − rank W, and the minimum slot support of one class or, at gap 1, of every nonzero class | `certify_block_quotient` | `check_block_quotient` |
| Rank over 𝔽ₚ for a prime p below 2⁶³ | `rank_mod_prime` | `check_rank_mod_prime` |
| Smith normal form over ℤ, with unimodular transforms and their inverses | `smith_form` | `check_smith` |
| LLL-reduced lattice basis, with a unimodular transform | `lll_reduce` | `check_lll` |
| Whether JS = 0, with the work done: index entries read, products formed, the largest live accumulator and the widest value | — | `product_work` |

Batch reductions, block quotients and `product_work` first shipped in alpha.8. That release also added affine minimum support, compact exactness and growing windows. The [API reference](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/API.md#added-in-alpha8) lists their entry points.

Build a `SparseMatrix` from `(row, column, value)` triples sorted by row and then column, or with `from_dense`. `parse_rational` reads exact entries such as `-3/5`, so a caller needs no other crate. The module's Rustdoc example certifies a rank and a gap and then replays both. It runs with `cargo test --doc`.

A rank certificate pairs a minor that is nonzero modulo a prime, which proves rank ≥ r, with a kernel basis that has an identity block on its free columns, which proves rank ≤ r. Elimination runs modulo 31-bit primes and is lifted by Chinese remaindering and rational reconstruction. The checks recompute over ℚ, so they do not rely on the modular stage.

`check_gap` and `check_block_quotient` decide JS = 0 one column of S at a time from a column index of J, so they form only the products that occur. The budget charge is still `J.nonzeros() + 1` per column, in column order, so every refusal is as before.

Every call takes a `Budget` of elementary operations. A call refuses with `LinearError::WorkLimit` before it starts when the estimated elimination work cannot fit. `Capacity` and `WorkLimit` leave the question unresolved. `Rejected` means that a certificate failed its replay.

The MCP server's `encabulator-linear` command and `linear_*` tools use this module on `encabulator/sparse-matrix-v1` files. [Certified linear and polynomial algebra](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/LINEAR.md) describes the file format, the certificates and the independent Python checker.

## Evaluate a structured matrix

`secant::action(d, psi, v, bits, max_bits, work)` computes the action of an integer diagonal and a divided-difference matrix. For i ≠ j, the entry is `(psi[i]−psi[j])/(i−j)`. Two linearly padded products replace a dense matrix. The result gives one center and radius per coordinate in units of `2^(−bits)`. `secant::review` replays the calculation with the original vectors and limits. A successful action does not establish a lower bound for all vectors.

`prime_modes::sum(events, k, work)` streams the zero mode and k positive modes on a grid with 116 fractional bits. Each event supplies cosine, sine and two weights. The caller must bound the initial errors by one grid unit and establish the source of each event. The kernel checks the admitted mass and pair count and propagates the rotation and multiplication errors. `prime_modes::review` checks every sum, radius and work count. Keep normalization by π in the source adapter.

For a reproducible example, run the following from the checked-out package directory after fetching the locked dependencies. The [large-window review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13.md#what-level-307-establishes) regenerates the source through a different arithmetic implementation.

```sh
cargo +1.100.1 run --offline --locked --release --example secant_benchmark -- --rows
```

## Verify from a checkout

Run these checks from the repository root. To use the profile in a separate application or replay its extracted Cargo package, follow the [profile consumer guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/OPTIONAL_PROFILE_PACKAGES.md).

```sh
cargo +1.100.1 fetch --manifest-path profiles/arbitrary-precision/Cargo.toml --locked
cargo +1.100.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked
cargo +1.100.1 test --manifest-path profiles/arbitrary-precision/Cargo.toml --offline --locked --release
python3 -I verification/md01_reference.py
python3 -I -O verification/md01_reference.py
```

The dependency lock pins Num BigInt, Integer, Rational and Traits and the Autocfg build dependency. See the upstream [Num project](https://github.com/rust-num) for licenses and source.
