# Public API reference and resource contracts

> Use the [Alpha 14 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ALPHA14.md#select-the-source) to test locally. For versioned downloads and registry installs, check [publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha14-release-evidence) first. [Alpha 13 downloads](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha13-release-evidence) remain available.

**Rust 2.0.0-alpha.14** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.14) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

[Core operations](#core-operations) · [Recurrences](#working-with-recurrences) · [Proof verification](#checking-a-portable-proof-in-rust) · [Generate Rustdoc](#generate-rustdoc) · [Inherited contracts](#inherited-1x-contracts)

## Graded complexes in the current checkout

These [four bounded modules](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/adr/solver-bounded-core.md) were introduced in alpha.10 and remain in the alpha.14 core. They take caller-owned data and require no solver runtime. In each matrix the rows index the target and the columns index the source.

| Module | Operations | What to check |
| --- | --- | --- |
| [`graded`](../src/graded.rs) | `degree`, `tensor_index`, `homogeneous` | For chains compute `shift - degree` directly. The final value must fit in `i32`, even when negation alone would overflow. Keep the basis order even for repeated degrees. |
| [`signed_action`](../src/signed_action.rs) | `koszul`, `permutation_sign`, `face_into`, `complement_into` | A permutation lists the original positions in output order. Swapping two odd degrees contributes a minus sign. |
| [`chain_map`](../src/chain_map.rs) | `zero_composite`, `commutes`, `homotopy` | The identities use exact `Rational128` arithmetic. Supply the degree and square-zero checks needed for a cochain interpretation. |
| [`filtered_map`](../src/filtered_map.rs) | `preserves`, `neighbors` | A generator of weight $p$ belongs to $F^s$ for $s\le p$. The two page coordinates locate the incoming source and outgoing target. Their values require additional data. |

Use the [Rust solver and native CLI](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER.md) for search or the [composition coordinator](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/SOLVER_COMPOSITION.md) for linked premises. The host solver performs [integer compression](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md) with arbitrary-precision arithmetic under explicit limits. The [integral providers](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/CAUSAL-COMPRESSION.md) also handle interacting periods, maps modulo relations and cyclic inverse towers. The solver and coordinator are separate checkout tools. The twelve Rust packages are listed below.

### When a finite observation kernel persists

For fixed transition $T$ and sensors $O$, let $K_h$ be the simultaneous kernel
of $O,OT,\ldots,OT^{h-1}$. In [the observation API](../src/observations.rs),
`covers_all_powers()` means that $h$ reaches the state dimension. A true
result certifies persistence by Cayley–Hamilton. A false result leaves it open.

For an exact earlier decision, construct the Gram matrices at $h$ and $h+1$
using the same inputs and compare the column counts of their verified kernel
bases. The kernels are nested, so equal dimensions imply equality. For $h>0$
this makes $K_h$ invariant under $T$, and all later observations vanish on it.
At $h=0$ equality means that $O=0$. For example, with $O=(1,0)$ and $T=I_2$
the kernel already stabilizes at the first observation. Replacing the first
row of $T$ by $(0,1)$ makes the second observation informative.

## Rust packages and entry points

**Added in alpha.9.** The [arbitrary-precision profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/v2.0.0-alpha.9/profiles/arbitrary-precision/src/divided_power.rs) includes `divided_power::primitive` and `check_primitive` for $P'-kP=F$ over rational coefficients in ascending divided powers. An empty input or zero rate gives `Ok(None)` from the solver. Replay rejects those inputs. Arithmetic limits return an error. See the [transfer study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/tensor-transfer.md) for the derivation and tests.

Use the [alpha.14 source checkout](GETTING_STARTED.md#install-from-a-local-checkout) or follow the [registry instructions](GETTING_STARTED.md#install-from-cratesio). Put the **Cargo package** name in `[dependencies]` and the **Rust library** name in `use`. A dependency alias changes the import. Each manifest builds independently.

The core and five profiles support `no_std`. Arbitrary precision and all five companions use the host standard library. Each example links to the corresponding package guide.

[Release manifest](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/verification/release-packages-alpha14.json) · [Native research APIs](#native-research-apis-in-alpha8) · [Rust benchmarks](PERFORMANCE.md#rust-benchmarks) · [Upgrade guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#upgrading-a-rust-application)

| Cargo package | Rust library | Runtime | Where to start | Reference |
| --- | --- | --- | --- | --- |
| `riemann-encabulator-2` | `riemann_encabulator` | `no_std` | Use `rational::Rational` or `wide::Rational128` for bounded exact arithmetic. See the [core operations](#core-operations) below. | [crates.io](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2/2.0.0-alpha.14/riemann_encabulator/) · [Example](../README.md#quick-start) |
| `riemann-encabulator-2-integer-lattice` | `riemann_encabulator_integer_lattice` | `no_std` | Construct and replay Smith transformations with `construct_smith_log` and `verify_smith_log`. Work over a composite modulus with no factorization using [the factor-free operations](#factor-free-modular-algebra-in-alpha8). | [crates.io](https://crates.io/crates/riemann-encabulator-2-integer-lattice/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-integer-lattice/2.0.0-alpha.14/riemann_encabulator_integer_lattice/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/integer-lattice/README.md) |
| `riemann-encabulator-2-arbitrary-precision` | `riemann_encabulator_arbitrary_precision` | Host | Set a magnitude limit with `Arithmetic::new` and an optional work limit with `Arithmetic::with_work_limit`. Certify the rank, kernel and solutions of sparse rational matrices with [the `linear` module](#certified-linear-algebra-in-alpha8). | [crates.io](https://crates.io/crates/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.14/riemann_encabulator_arbitrary_precision/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/arbitrary-precision/README.md) |
| `riemann-encabulator-2-exact-complex` | `riemann_encabulator_exact_complex` | `no_std` | Represent exact complex entries and forms with `GaussianRational` and `HermitianMatrix`. | [crates.io](https://crates.io/crates/riemann-encabulator-2-exact-complex/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-exact-complex/2.0.0-alpha.14/riemann_encabulator_exact_complex/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/exact-complex/README.md) |
| `riemann-encabulator-2-finite-combinatorics` | `riemann_encabulator_finite_combinatorics` | `no_std` | Check interlacing with `threshold_determinant` or budget sphere enumeration with `sphere::SpherePlan`. | [crates.io](https://crates.io/crates/riemann-encabulator-2-finite-combinatorics/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-finite-combinatorics/2.0.0-alpha.14/riemann_encabulator_finite_combinatorics/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/finite-combinatorics/README.md) |
| `riemann-encabulator-2-multivariate` | `riemann_encabulator_multivariate` | `no_std` | Evaluate sparse polynomials with `sparse::evaluate_at` or work modulo a prime power with `residue::PrimePower`. | [crates.io](https://crates.io/crates/riemann-encabulator-2-multivariate/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-multivariate/2.0.0-alpha.14/riemann_encabulator_multivariate/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/multivariate/README.md) |
| `riemann-encabulator-2-validated-real` | `riemann_encabulator_validated_real` | `no_std` | Enclose real values with `Interval` and check source records with `replay_literal_ramp` and `replay_euler_maclaurin`. | [crates.io](https://crates.io/crates/riemann-encabulator-2-validated-real/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-validated-real/2.0.0-alpha.14/riemann_encabulator_validated_real/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/validated-real/README.md) |
| `riemann-encabulator-2-proof-verifier` | `encabulator_proof_verifier` | Host | Call `verify` for a closed proof or `verify_conditional` for a sequent with explicit hypotheses. Select `linear_policy()` for [linear certificates with up to 1,024 variables](#linear-certificates-in-alpha8). | [crates.io](https://crates.io/crates/riemann-encabulator-2-proof-verifier/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-proof-verifier/2.0.0-alpha.14/encabulator_proof_verifier/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/companions/proof-verifier/README.md) |
| `riemann-encabulator-2-analytic-core` | `analytic_core` | Host | Decide finite Fourier gaps and minimum rank with `signed_comb_feasible` and `minimum_rank`. Check conditional bounds with `trace_rank` and `psd_budget`. | [crates.io](https://crates.io/crates/riemann-encabulator-2-analytic-core/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-analytic-core/2.0.0-alpha.14/analytic_core/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/companions/analytic-core/README.md) |
| `riemann-encabulator-2-discovery` | `riemann_encabulator_discovery` | Host | Use `discover` to find a linear observable reduction and `samples` to compute exact outputs. | [crates.io](https://crates.io/crates/riemann-encabulator-2-discovery/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-discovery/2.0.0-alpha.14/riemann_encabulator_discovery/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/companions/discovery/rust/README.md) |
| `riemann-encabulator-2-theorems` | `riemann_encabulator_theorems` | Host | Use `conjecture` to fit a recurrence to samples and `verify` to check it against the state model. | [crates.io](https://crates.io/crates/riemann-encabulator-2-theorems/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-theorems/2.0.0-alpha.14/riemann_encabulator_theorems/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/companions/theorems/README.md) |
| `riemann-encabulator-2-accumulation` | `riemann_encabulator_accumulation` | Host | Admit a law with `Memory::admit`, serialize it with `to_bytes` and recheck it with `Memory::from_bytes`. | [crates.io](https://crates.io/crates/riemann-encabulator-2-accumulation/2.0.0-alpha.14) · [API](https://docs.rs/riemann-encabulator-2-accumulation/2.0.0-alpha.14/riemann_encabulator_accumulation/) · [Example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/companions/accumulation/README.md) |

The [three mathematical companions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/MATHEMATICAL_COMPANIONS.md) share integer coefficient slices. Their checked `i128` operations can return an overflow error even when the final answer would fit. A fit checks the supplied samples. Verify the law against its intended model before reuse.

The proof verifier and analytical checker provide the [`encabulator-proof-verifier`](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-verifier) and [`analytic-core`](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/analytic-core) executables. The [architecture guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ARCHITECTURE.md) explains which checker accepts each kind of evidence.

<a id="native-additions-in-alpha4"></a>

## Finite windows and structured actions in alpha.13

| Mathematical task | Rust entry points | Evidence boundary |
| --- | --- | --- |
| Certify a cubic scale or a real rational power | `validated_real::scale::{window, review_window, power, review_power}` | Fixed-width outward bounds and explicit domain, capacity, undecided and mismatch errors. |
| Replay an Euler–Maclaurin right endpoint | `validated_real::replay_euler_maclaurin` | A final out-of-range rational returns `EndpointOutOfRange`. Check this variant when upgrading an exhaustive error match. |
| Accumulate dyadic Fourier modes | `arbitrary_precision::prime_modes::{sum, review}` | The caller supplies correctly enclosed rotors and weights. The routine bounds all later arithmetic. |
| Apply a divided-difference operator | `arbitrary_precision::secant::{action, review}` | Coordinate enclosures for one vector, with explicit work and capacity limits. |

The table uses short names for the [validated-real](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/validated-real/README.md#certify-a-cubic-window-or-a-rational-power) and [arbitrary-precision](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/arbitrary-precision/README.md#evaluate-a-structured-matrix) packages. The [calculus catalogue](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/SOLVER_CALCULUS.md) includes operations implemented by the private solver and independent Python reviewer. Its method count differs from the public Rust API inventory.

## Native research APIs in alpha.8

[Isolated Rust timings](PERFORMANCE.md#what-the-four-new-apis-establish) cover all four APIs in two alpha.9 passes. At height 4,096, signed-cell fill took 1,122.42 and 1,199.26 ms. Replay of an independently supplied filter packet took 297.85 and 353.78 ms. The benchmark times these operations separately.

Use the [local source](GETTING_STARTED.md#install-from-a-local-checkout) or install the relevant package at `=2.0.0-alpha.14`. Each operation runs directly in Rust without Python or Node. The core stays allocation-free and dependency-free.

| Given | Rust entry point | Result and limit |
| --- | --- | --- |
| A height `H` and rational scale `p/q` | Finite combinatorics · `mobius::SignedPrefixPlan::new(H, p, q)`, then `fill` | One signed sum of μ over `k² < n < p·k²/q` for every `0 ≤ k < H`. Supply exactly `sieve_len()` bytes of `i8` scratch and `H` output cells of `i64`. Heights are powers of two from 4 to 4,096 and `1 < p/q ≤ 5/4`. |
| Integer samples with an index-dependent ratio | Arbitrary precision · `ratio::discover_ratio(&samples, &mut meter)` | A finite fit `Q(n) a[n+1] = P(n) a[n]` through degree three. Coefficients ascend from degree zero. `Q(0) = 1` and its coefficients are nonnegative. `RatioLaw::next` returns a rational under the caller’s bit and work limits. |
| Samples and possible saved laws | Theorems · `screened_conjecture(&samples, saved, bounded_order, max_order)` | Returns taps with `Route::Stored(i)`, `Bounded` or `Fallback`. Pass `memory.iter().map(\|(_, taps)\| taps)`. The limits are 4,096 observations, order 64 and 1,024 stored laws. Set equal order bounds to disable fallback. |
| An optimum proof and a separate goal | Proof verifier · `optimum_policy()` | Opt into just the problem and exact optimum rules. Use `bounds_policy()` for an interval. Preserve independent pins for the verifier and the goal. |

A fit returns `Ok(None)` when the data and search limits do not identify a supported candidate. A resource error leaves the question open. A forecast may be fractional. Check `is_integer()` before converting to an integer. The [ratio replay](PERFORMANCE.md#native-ratio-replay) measures held-out prediction only.

<a id="factor-free-modular-algebra-in-alpha6"></a>

<a id="factor-free-modular-algebra-in-alpha7"></a>

## Factor-free modular algebra in alpha.8

These operations answer three questions about a composite modulus `L` without
computing a normal form, factoring `L` or testing any number for primality.
Every modulus they return is read off a greatest common divisor. All are in
`riemann-encabulator-2-integer-lattice` and need no allocation: the caller owns
every buffer.

| Given | Rust entry point | Result and limit |
| --- | --- | --- |
| Two residues and a modulus | `multiply_residues(left, right, L)` | Their product in `Z/LZ`, each operand reduced on entry. Correct at every modulus width: a product that would overflow a `u128` falls back to double-and-add, so nothing narrows, wraps or saturates. `InvalidModulus` below two. |
| Linear conditions over `Z/LZ` | `SolutionModule::new(scratch, cols, L)`, then `push_row` | A basis of the solutions of the rows pushed so far. `push_row` returns the order by which that row divided the index, so the product of the returned orders is the index of the final module; a row already satisfied returns one. Supply `module_elimination_workspace_size(cols)` cells of `u128`, which is `cols² + cols`, with `cols` at most `MAX_ELIMINATION_COLUMNS` (4,096). Full `u128` modulus range. |
| A stored module and a candidate row | `check_row_soundness(row)` | Whether the row vanishes on the stored module. **Soundness only.** It does not establish that the module is the complete solution set of the rows seen, and needs no workspace. |
| A modulus `m`, an entry `b` and an order `L ≥ m` | `unitary_split(m, b, L)` | `(retained, split)` with `retained · split = m` and the two coprime, where `split` is the product of the full prime powers of `m` at primes not dividing `b`. So `b` is a unit modulo `split`. `InvalidModulus` below two or when `m > L`. No factor of `m` is named. |
| A module and chosen coordinates | `extract_primitive_into(projection, out)` | `Ok(true)` with a combination of the stored columns whose projection generates the unit ideal of `Z/LZ`, or `Ok(false)` with `out` zeroed when none exists — a mathematical answer, not a failure. `out` has one cell per column. An empty projection is never primitive. The particular generator depends on the scan order and is not pinned. |
| Any vector and chosen coordinates | `check_primitive_certificate(entries, projection, L)` | Whether those entries generate the unit ideal on those coordinates, independently of how they were produced. |
| A nonvanishing pairing and `L` | `obstruction_divisor(pairing, L)` | A divisor of `L` at or above two on which the pairing stays nonzero, for `verify_modular_obstruction`; `Ok(None)` when the pairing vanishes. It **sharpens** an obstruction rather than enabling one — `L` itself is always legal — and is **not minimal**: with `L = p³` and pairing `p` it returns `p³` although `p²` would serve. |
| Incidence arrays, a weight, a distinguished vector, two scalar assignments and two vectors | `RankOnePinning::new(L, shape, weight, distinguished, incidence, negate)`, then `check(first, second, left, right)` | `Pinned` when five data conditions hold and every two-by-two minor of the scalar pair vanishes modulo `L`; `PremiseUnmet(p)` naming the condition that failed; `Inconsistent` when the conditions held and a minor did not vanish. Array conditions are read modulo `L²` and scalars modulo `L`, so **this path requires `L < 2⁶⁴`**. Dimensions at most `MAX_PINNING_DIMENSION` (128) with total work at most `MAX_PINNING_WORK`. |
| A pinning shape | `rank_one_pinning_cost(shape)` | An upper bound on the residue operations a complete check performs, before any work is done: `2·rows` for the norm, `2·indices·rows·(cols+1)` for the two row actions, `2·indices·cols·rows` for the orthogonality, `rows·indices·(indices−1)·cols·(cols−1)` for the swap and `2·indices²` for the minors of the conclusion. Four terms are exact; the swap charges every unordered index pair although equal and negated pairs are skipped, which the negation map decides and the shape does not carry. The swap term dominates, so the work ceiling binds well before the dimension ceiling. |
| A shape, a modulus `D` and a `θ` | `construct_folded_lift(rows, cols, D, θ, row_scale, col_scale, band)` | `Ok(true)` with the matrix `V[i][j] = θ^(i·j)` factored as a row scaling, a Hankel band indexed by the index sum, and a column scaling, from the integer identity `i·j = C(i+j,2) − C(i,2) − C(j,2)`. `Ok(false)` with the arrays untouched when `θ` is not a unit modulo `D` **and the shape needs its inverse** — the two minus signs do — which is a mathematical answer, not a failure. Within two rows and two columns every negated binomial exponent is zero, and an empty shape writes nothing, so the lift exists for any base and is built; `check_folded_lift` has always accepted those. Dimensions at most `MAX_LIFT_DIMENSION` (4,096) with work at most `MAX_LIFT_WORK`. Full `u128` modulus range: nothing here squares the modulus. |
| A shape | `folded_lift_workspace_size(rows, cols)` | The `rows + cols + (rows + cols − 1)` cells of `u128` the three arrays need, against the `rows · cols` of the matrix itself; zero when either dimension is zero. |
| A shape | `folded_lift_cost(rows, cols)` | The exact multiplication count a complete `check_folded_lift` will perform, before any work is done: `3·rows·cols` for the positions, plus the exact per-row stride exponentiation, which is `r.count_ones() + r.ilog2()` for row `r` because the stride of row `r` is `θ^r`. A shape with no rows or no columns is charged nothing, because there is no position to verify and the checker agrees the shape and returns. A check that refuses stops at the first position that disagrees and performs fewer. Refused above `MAX_LIFT_WORK`. Construction is charged separately and costs one modular exponentiation per stored residue, so a lift can be built and read back at shapes whose full verification is refused. |
| A lift and a position | `folded_lift_entry(D, row_scale, col_scale, band, row, column)` | That entry of the folded matrix, from two multiplications, without consulting the matrix it reproduces. |
| A supplied lift | `check_folded_lift(rows, cols, D, θ, row_scale, col_scale, band)` | Whether every entry agrees with `θ^(i·j)` reached by repeated multiplication rather than through the identity, so the check does not assume what it tests. `Ok(false)` on any disagreement. |
| `rank(T)` and the two one-sided ranks `rank(V T)`, `rank(V Tᵀ)` | `frobenius_floor(rank, left, right)` | `Ok(Some(max(0, left + right − rank)))`, the lower bound on `rank(V T Vᵀ)` that Frobenius' inequality gives over any field. `Ok(None)` when a one-sided rank exceeds `rank(T)`, which no genuine measurement can do. |
| Those three and a claimed `rank(V T Vᵀ)` | `check_two_sided(rank, left, right, two_sided)` | Whether the four are consistent: at least the Frobenius floor and at most either one-sided rank, since a product cannot out-rank either factor. A `false` **refutes** the supplied numbers — no matrices over a field have those ranks — and does not confirm that any do. |
| `rank(T)`, its order `c`, a window `k`, and one one-sided rank per measurement on each side | `check_rank_floor(rank, shape, left, right)` | `Guaranteed { measurement, floor }` when five conditions hold and that measurement's Frobenius floor reaches at least half of `rank(T)`; `PremiseUnmet(p)` naming the condition that failed; `Inconsistent` when the conditions held and no measurement reached the floor. Takes **integers, never matrices**, so it cannot confirm that they are the ranks they claim to be. At most `MAX_MEASUREMENTS` (4,096) measurements with every value at most `MAX_FLOOR_RANK` (2³²). |
| A measurement count | `rank_floor_cost(measurements)` | An **upper bound** on the integer operations before any work is done, `5` per measurement plus `4`, refused above `MAX_MEASUREMENTS`. Not an exact count: every premise is a separate early exit, and even a check that reaches the conclusion stops at the first measurement whose floor reaches half the rank. |
| A residue, a claimed order and a modulus | `check_uniform_order(base, order, D)` | `Uniform` when the residue has that order in **every** residue field of `D`, by testing `gcd(base^(order/p) − 1, D) = 1` at each prime `p` of the order; `NotAnExponent`; `Smaller { prime }` when that cofactor already reaches one modulo the whole modulus; `Split { prime, divisor }` when it is a nonzero nonunit, the divisor being the split trigger of section 8.4. The primes are scanned in increasing order and the first non-unit gcd decides. **Does not factor `D`.** |
| A residue, a limit and a modulus | `least_unit_exponent(base, limit, D)` | The least exponent in `1..=limit` at which the residue becomes one, by successive powers, or `Ok(None)`. This is the order *modulo `D`*, which does not imply a uniform order. Refused above `MAX_RATIO_WORK` (2²⁴). |
| A scan limit | `ratio_search_cost(limit)` | An **upper bound** on the modular multiplications of that computation, one fewer than the limit: the power tested at the limit is never advanced, because the next exponent is outside the range. Not an exact count — a search that finds the exponent `e` performs `e − 1` and stops, so only an exhausted search reaches the figure. The ceiling is compared against the limit itself. Nothing else in this group needs a preflight: trial division performs at most 65,535 steps and the order test adds at most nine modular exponentiations. |
| An order and a slice of at least `MAX_ORDER_PRIMES` (9) cells | `order_prime_divisors(order, into)` | How many distinct primes of the order were written, ascending. Nine is tight for a `u32`: `2·3·…·23 < 2³² < 2·3·…·23·29`. |
| Two orders | `coprime_assignment(left, right)` | `(multiple, left_keep, right_keep)` with each keep dividing its order, the keeps coprime and their product the least common multiple. Each prime power goes to whichever side carries it higher. `Capacity` when the multiple exceeds `MAX_RATIO_ORDER`, since it could not then be used as an exponent. |
| Two residues with claimed orders | `combine_orders(left, lo, right, ro, D)` | The residue those coprime divisors give, and the multiple. Its order is that multiple in every residue field in which both inputs have theirs. The input orders are **assumed, not checked** — certifying the result is a separate `check_uniform_order` call. |
| An order and a candidate order | `order_growth(maintained, candidate)` | `Ok(None)` when the candidate divides the maintained order, so the multiple equals it; otherwise the multiple, which is then at least twice the maintained order. |
| A modulus and a witness | `split_moduli(D, z)` | `gcd(D, z)` and the unitary complement, the two moduli the rule of section 8.4 retains. A second part of `1` is the rule's discard case. `Ok(None)` when the witness is zero or a unit, so no split exists. |
| A digit shape | `check_digit_shape(shape)` | Whether the shape is admissible: at least two positions and at most `MAX_DIGIT_POSITIONS` (4,096), a split of at least `32` per position and at most `MAX_DIGIT_SPLIT` (2³¹), and that split a power of two. `DimensionMismatch` on the position count, `InvalidModulus` on the split. |
| A position count | `multiplicity_margin(d)` | The `4d + 4` both windows allow, which is the margin the source's `Approximate` and `Central` are stated with. |
| A position count | `digit_shift_cost(d)` | An **upper bound** on the integer operations a shift performs, `18d + 4`, not an exact count: the end-around ripple stops as soon as no carry propagates. |
| A digit shape | `digit_box(shape)` | The modulus `q^d − 1` for `q = s²`, by Horner. `Capacity` for any shape whose modulus exceeds a `u128`, which is most of them — the shift never needs it. |
| Two multiplicity vectors | `centre_shift(shape, ν, μ, high, low)` | Writes the movement of section 2.3: `high[i] = (s/2 + s − ν[i] mod s) mod s` and `low[i] = (s/2 + μ[i] + 1) mod s`. The reduction of `ν` is there to keep a `u64` subtraction from underflowing, not to change the value. |
| Digits and multiplicities | `check_approximate(shape, high, low, ν, μ)` | `Ok(None)` when the pair approximates the digits at every position, `Ok(Some(i))` at the first that refutes it. This is the premise of the shift, **checked and never derived**. |
| Digits | `check_central(shape, high, low)` | `Ok(None)` when every digit lies in the central window, `Ok(Some(i))` at the first that does not. |
| Digits and an addend | `add_end_around(shape, high, low, add_high, add_low)` | Adds modulo `q^d − 1` by digit ripple, returning whether the ripple reduced, which is exactly when the two operands sum to at least the modulus — so the normalizing path returns `true` having fired no carry. An all-maximal result is sent to zero, which is the same residue, on both branches. Validates every position before writing, so a refusal is retryable. |
| Digits and a subtrahend | `subtract_end_around(shape, high, low, sub_high, sub_low)` | Its inverse, by adding the digit-wise complement. Same normalization and the same retryable refusal. |
| Digits, multiplicities and scratch | `apply_centre_shift(shape, high, low, ν, μ, scratch_high, scratch_low)` | `Centred` when the premise holds, the shift is applied and every digit lands in the window; `NotApproximate { position }` when the premise fails, in which case the digits are **left untouched**; `Escaped { position }` when the premise held and a digit left the window, which is unreachable unless the theorem or this transcription is wrong. |
| Exact multiplicities | `recover_digits(shape, ν, μ, high, low)` | The exact second pass, `a[i] = ν[i] − 1` and `b[i] = s − μ[i]`. `Ok(false)` when a multiplicity is outside `1..=s`, so the digits would leave their range — an answer about the input, not a failure. |
| Digits, or an integer | `pack_digits` / `unpack_digits` | Conversion between the digit route and a single `u128`, for the shapes narrow enough to have one. `Capacity` otherwise. Each refuses a value the shape cannot hold as `DimensionMismatch`: a digit at or above the split one way, an integer above `digit_box` the other. `unpack_digits` tests the range before writing, so a refusal leaves the caller's arrays untouched. |

The incidence array is dense and row-major within each index: the entry for
index `i`, row `t` and column `x` is at `(i · rows + t) · cols + x`.

Two boundaries apply to the pinning check in particular. Its five conditions are
**checked, never derived** — whether the arrays really are the incidence data of
a circle system is the caller's premise, the same pattern as
`check_inherited_first_jet`. And the implication from those conditions to the
vanishing minors is a theorem about the conditions, not something this library
proves; it verifies the conclusion independently after the conditions pass and
reports `Inconsistent` rather than hiding a disagreement.

Two conditions of the rank floor are **not** part of the criterion it ports,
and are enforced here because bare integers arrive where matrices used to: a
one-sided rank cannot exceed `rank(T)`, and `rank(T)` cannot exceed the order.
Without the first a caller could pass one-sided ranks above `rank(T)`, reaching
the floor trivially while the loss bounds still pass on truncated subtraction.
The conclusion verified is the Frobenius floor rather than the true two-sided
rank, which the supplied data does not determine; since the floor never exceeds
the true rank, establishing it establishes the criterion's conclusion too.

The ratio-search group supplies the steps of the source's deterministic `θ`
scan and **not the scan**: the loop over candidates, its split tree, and the
guarantee that some candidate below `12c` works are the caller's, as is any
claim that `12c` is the right bound. Within that, the division of labour is
strict. `least_unit_exponent` computes an order modulo the modulus;
`check_uniform_order` decides whether that order holds in every residue field,
which is the stronger statement the scan maintains and which the modulus-wide
order does not imply; `combine_orders` builds the replacement and certifies
nothing. The order is trial-divided, the modulus never is.

The digit skeleton of section 2 is the shift and nothing around it. The two
interpolations that produce the multiplicity vectors need a field and a
polynomial ring and are **not** extracted; the vectors are a premise here,
exactly as the source's `Approximate` makes them, so nothing in this group can
confirm that a supplied multiplicity is the multiplicity of anything. The
exponent is carried as two digits per position rather than as one integer
because it does not fit otherwise — at 256 positions and split 8,192 the modulus
has over six thousand bits — and `pack_digits` exists only for the narrow
shapes. Both halves centre on `s/2` and both digits run over `[0, s)`: there is
one centre, not one per half.

The structured lift delivers the factorization and the exact recovery of any
entry. It does **not** deliver the quasi-linear multiplication that is the
reason to want a Hankel middle factor at all, and makes no claim about the cost
of applying `V`.

Elimination, extraction and the structured lift run at the full `u128` modulus
range; only the pinning check is capped, because it works modulo the square.
Products that fit use a checked multiplication and the rest use double-and-add,
which cannot overflow. [Timings, including the cost above the 64-bit
boundary](PERFORMANCE.md#factor-free-modular-algebra) · [Guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/integer-lattice/README.md#factor-free-modular-algebra)

<a id="certified-linear-algebra-in-alpha7"></a>

## Certified linear algebra in alpha.8

The `linear` module of `riemann-encabulator-2-arbitrary-precision` works on
large sparse rational matrices. Each operation returns a certificate, and a
separate check replays it against the original matrix over ℚ. Elimination runs
modulo 31-bit primes and is lifted by Chinese remaindering and rational
reconstruction; the checks do not rely on that stage. The module needs no
dependency beyond the profile's Num crates and leaves the core untouched.

| Given | Rust entry point in `linear` | Result and limit |
| --- | --- | --- |
| Entries as `(row, column, value)` triples | `SparseMatrix::new(rows, columns, entries)` or `from_dense` | A validated matrix. Triples must be sorted by row and then column, nonzero and unrepeated. `parse_rational(text, max_bits)` reads entries such as `-3/5` under a bit bound. `canonical()` writes the `encabulator/sparse-matrix-v1` text. |
| A matrix | `certify_rank(a, with_kernel, budget)`, `certify_kernel(a, budget)`, then `check_rank(a, certificate, budget)` | The rank over ℚ. A minor that is nonzero modulo a prime proves rank ≥ r. A kernel basis with an identity block on its free columns proves rank ≤ r and is required unless r equals the smaller dimension. |
| A matrix and a right-hand side | `solve(a, b, budget)`, then `check_solve(a, b, certificate, budget)` | `SolveCertificate::Solution(x)` with Ax = b, or `Inconsistent(y)` with yᵀA = 0 and yᵀb = 1. |
| J and S with JS = 0, and optional old columns | `certify_gap(j, s, old_columns, budget)`, then `check_gap(j, s, old_columns, certificate, budget)` | The relative kernel gap (columns of J − rank J) − rank S, with representatives and obstruction functionals. With old columns, the gap is split into directions inherited from the kernel of J on those columns and new ones, and `check_gap` returns both counts. |
| A matrix and a prime p | `rank_mod_prime(a, p, budget)`, then `check_rank_mod_prime(a, certificate, budget)` | The rank and a kernel over 𝔽ₚ for any prime below 2⁶³. `NotPrime` otherwise. |
| An integer matrix | `smith_form(a, budget)`, then `check_smith(a, certificate, budget)` | U·A·V = D with d₁ \| d₂ \| … \| dᵣ positive. The check proves U and V unimodular from the supplied inverses and returns the rank. |
| Integer basis rows and δ in (1/4, 1) | `lll_reduce(basis, delta, budget)`, then `check_lll(basis, certificate, budget)` | B′ = U·B with \|det U\| = 1, size reduced and satisfying the Lovász condition for the stated δ. |

Every call takes a `Budget` of elementary operations: one modular
multiply-add or one machine word of a big-integer operation. A call refuses
with `LinearError::WorkLimit` before it starts when the estimated work cannot
fit. `Capacity` and `WorkLimit` leave the question unresolved. `Rejected`
means that a certificate failed its replay. The
[profile guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/profiles/arbitrary-precision/README.md#certify-linear-algebra)
has a summary, and the module's Rustdoc example certifies and replays a rank
and a gap. The MCP server exposes the same operations as `linear_*` tools and
the `encabulator-linear` command; its
[linear algebra guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/LINEAR.md)
describes the file format and the independent Python checker.

## Added in alpha.8

Three packages gain library code. Every alpha.7 call keeps its signature, and
the additions are opt-in. One result changes: `theorems::verify_minimal` now
returns `Ok(true)` for some inputs where alpha.7 returned `Err(Overflow)`,
because it tries a second prime.

### Linear algebra

These are in the `linear` module of the arbitrary-precision profile.

| Given | Rust entry point in `linear` | Result and limit |
| --- | --- | --- |
| Relations S and targets T with the same rows | `certify_reduction_shared(s, t, budget)` or the reference `certify_reduction(s, t, budget)`, then `check_reduction(s, t, certificate, budget)` | g = rank [S T] − rank S. The `ReductionCertificate` selects g target columns U, coefficients X, coordinates C and dual rows Y with Y S = 0, Y U = I and T = S X + U C on every row. `combination(a)` returns X a exactly when C a = 0. `join_lower_terms` and `split_coefficients` join and split declared lower terms. The shared route eliminates [S T] once and solves all dual rows together; the reference solves once per target. |
| J, moves S and a weighted partition of the columns of J into blocks | `BlockPartition::new(count, block_of, weights)`, `certify_block_quotient(j, s, partition, representative, charged, budget)`, then `check_block_quotient(j, s, partition, representative, charged, certificate, budget)` | `Certified` or `NotApplicable(reason)`. When J = WB on every column for W = JE (first slot of each block), BS = 0, JS = 0 and rank S = slots − blocks (a rank proof or explicit differences, `SpanProof`), ker J / im S ≅ ker W and gap = blocks − rank W. `FixedClass` gives the minimum (charged) slot support of the class of a representative v with an attaining x and Sz = v − x; `NonzeroClass` is `NoNonzeroClass` at gap 0, `Optimal` at gap 1 and `Open` above. `compressed_boundary` rebuilds W. |
| J and S | `product_work(j, s, budget)` | Whether JS = 0, with a `ProductWork` count of the entries read, products formed, largest accumulator and widest value. |
| A, b and the charged columns | `certify_affine_support(a, b, charged, budget)`, then `check_affine_support` | The fewest nonzero charged entries among solutions of Ax = b. When the charged dimension exceeds two, it returns a feasible point with no minimality claim. |
| M and S with MS = 0 | `exactness::certify_exactness(m, s, budget)`, then `exactness::check_exactness` | Whether im S = ker M over ℚ, from two minors whose ranks sum to the middle dimension. `Ok(None)` is inconclusive and never evidence of a gap. |
| A sequence of growing windows | `support_trace::reduce_windows(stages, stop, budget)` | One reduction certificate per window. If the budget runs out, `Sequence` keeps the completed prefix and reports the error for the next window. |

### Recurrence laws and sparse proofs

| Package | Rust entry point | Result and limit |
| --- | --- | --- |
| Theorems | `classify(matrix, output, initial, taps)` | A `Classified` value that decides `valid` and `minimal` separately. Each is a `Decision`: `Holds`, `Fails`, `Open` or `NotRun`. |
| Proof verifier | `sparse_policy()` and `verify_sparse(proof, goal, policy)` | An [opt-in pilot](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/SPARSE.md) for sparse linear statements with its own policy. The default policy is unchanged. |

The [issue 52 record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ISSUE-52.md) explains the research behind them.

## Working with recurrences

**Which Hankel operation?** The core's [`hankel::check_hankel_decomposition`](../src/hankel.rs) checks a supplied [product kernel](guide/product-kernel.md). For a recurrence from scalar observations, start with the theorem companion's `conjecture`. For a recurrence valid across every starting state, pass the matrix and output row to `discover`. [Compare methods on matched inputs](PERFORMANCE.md#recurrence-solvers-on-matched-inputs)

Use a square integer matrix `A`, an output row `c` and a column state `x`. The first observation is `c x` and the next is `c A x`. The three libraries exchange integer slices in ascending powers of the shift. For example, `[-1, -1, 1]` encodes the Fibonacci recurrence. Each call returns a Rust `Result`.

| Task | Entry point | How to read the result |
| --- | --- | --- |
| Generate observations | `discovery::samples` | Requested prefix starting at time zero. |
| Preserve the output for any starting state | `discovery::discover`, `discovery::replay` | A `Reduction` with `rank()`, `basis()`, `taps()` and `samples()`. Replay checks supplied coefficients against the matrix and output. |
| Fit a law from a prefix | `theorems::conjecture` | A monic integer relation or `Ok(None)` if the search finds no admissible fit. |
| Refit only selected terms | `accumulation::support`, `theorems::conjecture_on_support` | Reuse the nonzero powers and solve for coefficients on the new samples. |
| Prove the law for a fixed starting state | `theorems::verify`, `theorems::verify_minimal` | The first accepts valid multiples. The second also rules out shorter laws. |
| Reuse a filter | `accumulation::filter`, `accumulation::convolve` | Apply a known law to a new sequence, fit the residual, then multiply the polynomials. Verify the product on the new model. |
| Retain a law | `Memory::admit`, `to_bytes`, `Memory::from_bytes` | A verifier supplied by the caller checks admission and reload. The application stores the bytes and source models. |

The table abbreviates the three library names to their final component. Use the full Rust names in the [package table](#rust-packages-and-entry-points) or import them with `as`. The [worked example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/MATHEMATICAL_COMPANIONS.md) includes complete imports.

Discovery accepts dimensions 1–128. Model verification accepts dimensions 1–64. Both sample generation and fitting allow up to 4,096 observations. Fitting and proof allow degree zero through 64. Filters and stored laws require positive degree through 64. Memory holds at most 1,024 sources with identifiers of 1–128 ASCII bytes. Bound reads with `MAX_SNAPSHOT_BYTES` and check for excess input. See [integer recurrence arithmetic](NUMERICS.md#integer-recurrences) and [the scope of a verified law](LIMITATIONS.md#recurrence-proofs-and-memory).

### Source-only recurrence experiments

The [screened worker](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RESEARCH_METHODS.md#screened-recurrence-search) tries a bounded search with learned methods and can fall back to a full scalar Hankel solve. The [factorial example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RESEARCH_METHODS.md#try-a-factorial-prefix) uses a separate search for first-order ratios that depend on the index. Those worker examples use the checkout. For native applications, the [alpha.8 APIs](#native-research-apis-in-alpha8) expose direct screening and ratio fitting. Adding the Rust accumulation crate to an application gives it storage, filters and coefficient positions. The application supplies the verifier and decides when to search.

## Checking a portable proof in Rust

The [proof verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b2b979a2404fc66a3c281906887bddf491bec16a/companions/proof-verifier/src/lib.rs) takes canonical JSON byte slices. Supply the expected goal and policy independently of the proof. Save the original bytes with the receipt so a reviewer can reproduce the input hashes.

| Call in `encabulator_proof_verifier` | How to interpret success |
| --- | --- |
| `inspect(proof, policy)` | `inspected` describes the dependency graph and declared target. Witnesses remain unchecked. |
| `verify(proof, goal, policy)` | `established` means replay derived the specified closed statement. |
| [`verify_conditional(proof, goal, policy)`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/CONDITIONAL.md) | The goal includes the allowed premises and conclusion. If `usedAssumptions` is nonempty, the receipt is `conditional`. Use `usedAntecedentIndices` to locate the premises in the goal. Otherwise the result is `established`. |

On failure, read `VerificationError.status`, `phase` and `message`. The [worked example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof) keeps the proof fixed and changes only the requested minimum. The verifier rejects this mismatch, leaving the original receipt valid for its original goal.

<a id="positive-real-filters-in-the-alpha4-checkout"></a>

<a id="positive-real-filters-in-alpha4"></a>

### Positive-real filters in alpha.8

For a closed finite filter problem, choose the policy that authorizes the target. The default policy excludes these rules.

| Target | Policy and result |
| --- | --- |
| [An exact optimum](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/RULES.md#positive-real-filter-optimum) | `optimum_policy()` or the `optimum-policy` command enables `positiveRealFilterProblem` and `positiveRealFilterOptimum`. The checker verifies a feasible witness and a matching lower bound for each permitted sign. |
| [A rational interval](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/RULES.md#positive-real-filter-bounds) | `bounds_policy()` or the `bounds-policy` command enables the problem and `positiveRealFilterBoundsV1`. Equal endpoints establish the exact value and preserve the interval statement type. |

Bind the expected goal to the canonical problem bytes, including the final newline. The result covers the supplied finite matrix. See the [worked certificate](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/RESEARCH_METHODS.md#recreate-an-optimum) for the separate source construction and replay steps.

### Linear certificates in alpha.8

The default policy caps every rule at 24 variables. For a closed linear
certificate above that size, select
[policy version 2](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/RULES.md#linear-policy-version-2)
with `linear_policy()` or the `linear-policy` command. It enables only
`rationalLinearSystem`, `linearInconsistency`, `linearProgramProblem` and
`linearProgramCertificate`, and adds `maxLinearDimension`, up to 1,024
variables and constraints. Every other limit is unchanged. Pass the version 2
policy to `verify` as usual. Version 1 policies verify exactly as before, and a
conditional policy cannot embed a version 2 closed policy.

## Generate Rustdoc

Run this command from the repository root or the extracted core package. With Cargo's default settings, open `target/doc/riemann_encabulator/index.html`.

```sh
cargo +1.100.1 doc --lib --locked --offline --no-deps
```

The other eleven packages have separate manifests. From a full checkout, use `profiles/<profile>/Cargo.toml` for the six profiles, `companions/discovery/rust/Cargo.toml` for discovery and `companions/<suffix>/Cargo.toml` for the remaining four packages. The suffix follows `riemann-encabulator-2-` in the package name. These examples put the generated pages under `target/doc/<Rust library>/index.html` at the repository root.

```sh
cargo +1.100.1 doc --lib --locked --offline --no-deps --target-dir target --manifest-path profiles/finite-combinatorics/Cargo.toml
cargo +1.100.1 doc --lib --locked --offline --no-deps --target-dir target --manifest-path companions/analytic-core/Cargo.toml
cargo +1.100.1 doc --lib --locked --offline --no-deps --target-dir target --manifest-path companions/discovery/rust/Cargo.toml
```

For `arbitrary-precision` or `proof-verifier`, first fetch any uncached dependencies online with `cargo +1.100.1 fetch --locked --manifest-path` followed by the chosen manifest path. The core archive includes the [core source](../src/lib.rs) and [worked recipes](COOKBOOK.md). The [optional profile guides](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/OPTIONAL_PROFILE_PACKAGES.md) and tool sources are separate.

## Core operations

Paths here are relative to `riemann_encabulator`. For complete signatures, errors and buffer requirements, generate Rustdoc for the version you use. The [inherited index](#inherited-1x-contracts) below covers the original 1.x selection only.

| Task | Entry points | Example or contract |
| --- | --- | --- |
| Prepare a linear system | `elimination::rank_workspace_size`, `elimination::rank_with_certificate`, `solve::prepare_linear_system`, `solve::solve_into` | [Rank, solutions and obstructions](guide/10-linear-systems.md) |
| Construct and check Gram or Schur witnesses | `gram_witness::SignedBlock::witness_into`, `gram_witness::SignedBlock::check_witness`, `schur_construct::resonant_witness_into`, `schur_construct::check_negative_witness` | [Constructive certificates](guide/16-construct-and-check.md) · [Schur operations](guide/11-canonical-schur.md) |
| Compute moments and integrate polynomial cells | `moments::centered_moment`, `moment_jets::scaled_ordinary_moment_jet`, `piecewise::integrate_product` | [Moments and jets](guide/09-moments-and-jets.md) · [Piecewise energy](guide/14-piecewise-energy-and-laplace.md) |
| Check spectral bounds | `spectral_bounds::bracket_eigenvalue`, `core_certificate::core_shift_certificate` | [Spectral pencils](../src/spectral_bounds.rs) · [Core shifts](../src/core_certificate.rs) |
| Evaluate finite arithmetic identities | `dirichlet::convolve_into`, `dirichlet::verify_inverse`, `mobius::hyperbola_terms` | [Finite arithmetic](guide/12-finite-arithmetic.md) |
| Construct and check stopping witnesses | `tree_construct::stopping_cover_into`, `tree_construct::check_stopping_cover`, `tree_construct::high_path_into`, `tree_construct::check_high_path` | [Finite trees](guide/07-finite-trees.md) · [Witnesses](../src/tree_construct.rs) |

For a matrix with `m` rows, `n` columns and rank `r`, `prepare_linear_system` borrows scratch for `r*r` wide rationals and `r` indices. Reuse that factor for each right-hand side of the same matrix. Each `solve_into` call needs another `r` wide rationals of scratch and two output buffers.

- On `Ok(SolveOutcome::Consistent)`, read the `n` solution coordinates.
- On `Ok(SolveOutcome::Inconsistent)`, read the `m` coordinates of the left-kernel obstruction.

The unused output stays untouched on success. Discard both outputs after a late error. [Solver source](../src/solve.rs) · [Workspace and errors](guide/08-errors-and-resources.md) · [Selected 2.0 contracts](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b2b979a2404fc66a3c281906887bddf491bec16a/verification/epochs/production-selection.json)

## Current Gram evaluation

In alpha.8, [`gram::weighted_gram` and `gram::rational_weighted_gram`](../src/gram.rs) compute the three sums in one traversal. Each product of two `i64` inputs fits in signed 128-bit storage. For nonzero integer weights, computing $w a$ once and using it for both $w a^2$ and $w a b$ takes five multiplications per row across all three entries. A zero integer weight contributes zero. The order of partial sums within each entry stays fixed, including overflow before cancellation. For a malformed integer input the first self-sum retains precedence over a length error in the second vector.

The rational path still multiplies the coordinates before weighting, including when the weight is zero. It reuses the same product for all entries when the two coordinates coincide. The inherited three-pass description below records the earlier schedule. Both implementations require constant auxiliary storage.

## Inherited 1.x contracts

The remaining tables record the 14 tracked core files, 12 public modules and 63 selected contracts of `1.0.0-rc.1`. Its [machine-readable API inventory](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/api_inventory.json) pins the reviewed source bytes and lists 161 authored items. The [census checker](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/check_api.py) reconciles declarations and ownership with that operation registry. Compiler-derived Rustdoc inspection and external typed probes are separate checks.

### Grouped type contracts

The original representation contracts already explicitly cover constructors, accessors, fields and relevant traits. No extra mathematical contract is introduced solely to split those members into individual census rows. Independent review must check their complete coverage.

| Contract | Mapped type and grouped declarations |
| --- | --- |
| `ctr:ERROR-TYPE` | `(type)`, `[Clone]`, `[Copy]`, `[core::error::Error]`, `[core::fmt::Display]`, `[Debug]`, `[Eq]`, `[PartialEq]`, `DimensionMismatch`, `InvalidDomain`, `Overflow` |
| `ctr:VERDICT-TYPE` | `(type)`, `[Clone]`, `[Copy]`, `[Debug]`, `[Eq]`, `[PartialEq]`, `Certified`, `Inconclusive`, `Refuted` |
| `ctr:MATRIX-VIEW` | `cols`, `get`, `new`, `row`, `rows`, `(type)`, `[Clone]`, `[Copy]`, `[Debug]` |
| `ctr:GRAM-TYPE` | `aa`, `ab`, `bb`, `(type)`, `[Clone]`, `[Copy]`, `[Debug]`, `[Eq]`, `[PartialEq]` |
| `ctr:RATIONAL-TYPE` | `ONE`, `ZERO`, `denominator`, `from_integer`, `new`, `numerator`, `(type)`, `[Clone]`, `[Copy]`, `[core::fmt::Display]`, `[Debug]`, `[Eq]`, `[Hash]`, `[Ord]`, `[PartialEq]`, `[PartialOrd]` |
| `ctr:INTERVAL-TYPE` | `contains`, `lower`, `new`, `point`, `upper`, `(type)`, `[Clone]`, `[Copy]`, `[Debug]`, `[Eq]`, `[PartialEq]` |
| `ctr:RAT-MATRIX-VIEW` | `cols`, `get`, `new`, `rows`, `transpose`, `(type)`, `[Clone]`, `[Copy]`, `[Debug]` |
| `ctr:RAT-GRAM-TYPE` | `aa`, `ab`, `bb`, `(type)`, `[Clone]`, `[Copy]`, `[Debug]`, `[Eq]`, `[PartialEq]` |
| `ctr:TREE-NODE` | `(type)`, `Fork::cost`, `Fork::left`, `Fork::right`, `[Clone]`, `[Copy]`, `[Debug]`, `[Eq]`, `[PartialEq]`, `Fork`, `Leaf` |

### Resource and error review

The operation-level resource statements below are retained from the existing audited contract registry; they are the intended bounds to review, not newly measured stack high-water marks or independent certification. Fixed-width integer work and bounded rational normalization have their distinct costs. No source algorithm is changed. In particular output and scratch belong to the caller, and O(1) additional storage does not mean O(1) total storage. Rust safe borrowing prevents caller aliasing through these APIs. Debug formatting and host example allocations are not core workspace guarantees.

| Module | Resource and mutation summary |
| --- | --- |
| `lib`, `error` | Facade, fixed-size error labels; formatting writes to the supplied formatter. |
| `numeric` | Checked scalar operations; linear dot products with constant extra storage. |
| `rational` | Fixed-width reduced representation; Euclidean normalization steps depend on component magnitudes. |
| `interval` | Fixed number of checked rational endpoint operations; no output buffer. |
| `matrix` | Borrowed views; exact shape validation; matrix product uses caller output, which is invalidated by arithmetic failure. |
| `gram`, `energy` | Finite checked sums; ordered minors quadratic in length, other sums linear; immutable inputs. |
| `certificate` | Supplied exact inputs; quadratic or factor-size-dependent checks; no factor generation. |
| `polynomial` | Scans, finite coefficient operations and interpolation; caller output and explicit scratch; check each intermediate. |
| `basis` | Exact supplied constraints and coefficient-image norm; immutable inputs, no solver. |
| `block` | Linear in copied output size; validate before copying. |
| `schur` | Full supplied finite equalities; no materialized inverse or product, and false does not hide a later error. |
| `tree` | Linear in validated node count; explicit depth/value arrays and constant additional stack depth; no delay-sized workspace. |

### Operation contracts

The table is a review index for the existing mathematical claims. Read the complete linked contract for domain, error precedence, exact order of arithmetic and source correspondence. The machine-readable registries retain the full text and fixtures; no table cell replaces an operation contract.

| Contract / public symbol | Resource contract | Errors |
| --- | --- | --- |
| [ctr:ERROR-TYPE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`Error` | O(1) fixed-width operations and storage; no allocation. | No error from enum construction or equality; formatting may return fmt::Error. |
| [ctr:VERDICT-TYPE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`certificate::Verdict` | O(1) fixed-width operations and storage; no allocation. | No failure from construction or equality. |
| [ctr:NUM-ADD](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`numeric::add` | O(1) fixed-width operations and storage; no allocation. | Overflow if operation cannot be represented. |
| [ctr:NUM-SUB](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`numeric::sub` | O(1) fixed-width operations and storage; no allocation. | Overflow if operation cannot be represented. |
| [ctr:NUM-MUL](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`numeric::mul` | O(1) fixed-width operations and storage; no allocation. | Overflow if operation cannot be represented. |
| [ctr:NUM-SQUARE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`numeric::square` | O(1) fixed-width operations and storage; no allocation. | Overflow if operation cannot be represented. |
| [ctr:NUM-DOT](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`numeric::dot` | O(n) checked operations, O(1) auxiliary storage, no allocation. | DimensionMismatch or Overflow. |
| [ctr:MATRIX-VIEW](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`matrix::Matrix` | O(1) fixed-width operations and storage; no allocation. | DimensionMismatch, Overflow; accessors return Option. |
| [ctr:MATRIX-SYMMETRY](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`matrix::Matrix::is_symmetric` | O(n^2) comparisons for n-by-n square, O(1) storage. | No error; false for nonsquare. |
| [ctr:MATRIX-QUAD](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`matrix::Matrix::quadratic` | O(n^2) arithmetic, O(1) auxiliary storage. | DimensionMismatch or Overflow. |
| [ctr:GRAM-TYPE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`gram::Gram2` | O(1) fixed-width operations and storage; no allocation. | No error for construction/access. |
| [ctr:GRAM-DET](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`gram::Gram2::determinant` | O(1) fixed-width operations and storage; no allocation. | Overflow may occur before cancellation. |
| [ctr:GRAM-CROSS](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`gram::weighted_inner_product` | O(n) checked operations, O(1) auxiliary storage, no allocation. | DimensionMismatch or Overflow. |
| [ctr:GRAM-WEIGHTED](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`gram::weighted_gram` | O(n) checked operations, O(1) auxiliary storage, no allocation. | DimensionMismatch or Overflow. |
| [ctr:ENERGY-SQUARE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`energy::weighted_square_sum` | O(n) checked operations, O(1) auxiliary storage, no allocation. | DimensionMismatch or Overflow. |
| [ctr:ENERGY-POSITIVE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`energy::weighted_positive_square_sum` | O(n) checked operations, O(1) auxiliary storage, no allocation. | DimensionMismatch or Overflow. |
| [ctr:CERT-INT-PD-001](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`certificate::verify_positive_factor` | O(n^2(m+1)) arithmetic and O(1) auxiliary storage for n-by-m factor. | DimensionMismatch, InvalidDomain, Overflow. |
| [ctr:CERT-INT-WITNESS](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`certificate::verify_nonpositive_witness` | O(n^2) arithmetic, O(1) auxiliary storage. | DimensionMismatch, InvalidDomain, Overflow. |
| [ctr:RATIONAL-TYPE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`rational::Rational` | O(log B) Euclidean normalization steps for component magnitude B, fixed-width storage; no allocation. | InvalidDomain for nonpositive denominator; no invalid stored state; formatting may return fmt::Error. |
| [ctr:RATIONAL-ADD](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`rational::Rational::checked_add` | O(log B) Euclidean normalization steps for component magnitude B, fixed-width storage; no allocation. | Overflow on unrepresentable result. |
| [ctr:RATIONAL-SUB](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`rational::Rational::checked_sub` | O(log B) Euclidean normalization steps for component magnitude B, fixed-width storage; no allocation. | Overflow on unrepresentable result. |
| [ctr:RATIONAL-MUL](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`rational::Rational::checked_mul` | O(log B) Euclidean normalization steps for component magnitude B, fixed-width storage; no allocation. | Overflow on unrepresentable result. |
| [ctr:RATIONAL-DIV](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`rational::Rational::checked_div` | O(log B) Euclidean normalization steps for component magnitude B, fixed-width storage; no allocation. | Overflow on unrepresentable result; InvalidDomain for zero divisor. |
| [ctr:RATIONAL-NEG](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`rational::Rational::checked_neg` | O(log B) Euclidean normalization steps for component magnitude B, fixed-width storage; no allocation. | Overflow on unrepresentable result. |
| [ctr:INTERVAL-TYPE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`interval::Interval` | Constant number of bounded rational operations; fixed-width storage; no allocation. | InvalidDomain for reversed endpoints. |
| [ctr:INTERVAL-ADD](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`interval::Interval::checked_add` | Constant number of bounded rational operations; fixed-width storage; no allocation. | Overflow on unrepresentable endpoint or intermediate. |
| [ctr:INTERVAL-SUB](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`interval::Interval::checked_sub` | Constant number of bounded rational operations; fixed-width storage; no allocation. | Overflow on unrepresentable endpoint or intermediate. |
| [ctr:INTERVAL-MUL](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`interval::Interval::checked_mul` | Constant number of bounded rational operations; fixed-width storage; no allocation. | Overflow on unrepresentable endpoint or intermediate. |
| [ctr:INTERVAL-DIV](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/core.md)<br>`interval::Interval::checked_div` | Constant number of bounded rational operations; fixed-width storage; no allocation. | Overflow on unrepresentable endpoint or intermediate; InvalidDomain if divisor contains zero. |
| [ctr:PLANNED-POLYNOMIAL](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md)<br>`polynomial::evaluate` | O(input length) checked operations; O(1) auxiliary storage. | Overflow. |
| [ctr:PLANNED-BASIS](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md)<br>`basis::check_polynomial_constraints` | Sum of derivative evaluation costs plus linear constraint overhead; O(1) auxiliary storage. | DimensionMismatch or Overflow; false is not an arithmetic error. |
| [ctr:PLANNED-BLOCK](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/block_schur.md)<br>`block::assemble` | O(1+output size) operations; O(1) auxiliary storage. | DimensionMismatch or Overflow. All shape checks precede writes. |
| [ctr:PLANNED-SCHUR](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/block_schur.md)<br>`schur::check_response` | O(1+m*p*(n+1)) checked operations; O(1) storage; empty result constant. | DimensionMismatch or Overflow; no early false masking later arithmetic failure. |
| [ctr:PLANNED-TREE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/tree.md)<br>`tree::value` | O(n) work, n usize plus n Rational workspace entries, O(1) additional storage; constant stack, independent of delay. | DimensionMismatch, InvalidDomain or checked depth Overflow; no cost arithmetic overflow. |
| [ctr:RAT-DOT](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`numeric::rational_dot` | O(n) checked operations, O(1) auxiliary storage. No heap allocation. | DimensionMismatch, Overflow. |
| [ctr:RAT-MATRIX-VIEW](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`matrix::RationalMatrix` | O(1) fixed-width operations and auxiliary storage. No heap allocation. | DimensionMismatch, Overflow for constructor; out-of-bounds get returns None. |
| [ctr:RAT-MATRIX-SYM](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`matrix::RationalMatrix::is_symmetric` | O(n^2) comparisons for square, O(1) otherwise; O(1) auxiliary storage. No heap allocation. | Infallible boolean on validated view. |
| [ctr:RAT-MATRIX-QUAD](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`matrix::RationalMatrix::quadratic` | O(n^2) checked operations and O(1) auxiliary storage. No heap allocation. | DimensionMismatch, Overflow. |
| [ctr:RAT-MATRIX-MUL](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`matrix::RationalMatrix::mul_into` | O(m*n*k + m*n) checked operations, O(1) auxiliary storage; empty output O(1). No heap allocation. | DimensionMismatch, Overflow; validation before writes. |
| [ctr:RAT-GRAM-TYPE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`gram::RationalGram2` | O(1) storage and access. No heap allocation. | No arithmetic errors for storing represented fields. |
| [ctr:RAT-GRAM-DET](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`gram::RationalGram2::determinant` | O(1) checked operations and auxiliary storage. No heap allocation. | Overflow. |
| [ctr:RAT-GRAM-CROSS](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`gram::rational_weighted_inner_product` | O(n) checked operations, O(1) auxiliary storage. No heap allocation. | DimensionMismatch, Overflow. |
| [ctr:RAT-GRAM-WEIGHTED](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`gram::rational_weighted_gram` | O(n) checked operations, three passes, O(1) auxiliary storage. No heap allocation. | DimensionMismatch, Overflow. |
| [ctr:RAT-GRAM-MINORS](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`gram::rational_ordered_minors` | O(n^2) checked operations, O(1) auxiliary storage. No heap allocation. | DimensionMismatch, Overflow. |
| [ctr:RAT-GRAM-NONNEG](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`gram::rational_nonnegative_gram_determinant` | O(n) checked operations and O(1) auxiliary storage. No heap allocation. | DimensionMismatch before InvalidDomain for a negative weight; Overflow after validation. |
| [ctr:RAT-ENERGY-SQUARE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`energy::rational_weighted_square_sum` | O(n) checked operations and O(1) auxiliary storage. No heap allocation. | DimensionMismatch, Overflow. |
| [ctr:RAT-ENERGY-POSITIVE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`energy::rational_weighted_positive_square_sum` | O(n) checked operations and O(1) auxiliary storage. No heap allocation. | DimensionMismatch, Overflow. |
| [ctr:RAT-ENERGY-SIGNED](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/extended_algebra.md)<br>`energy::rational_signed_energy` | O(n) checked operations, O(1) auxiliary storage; no materialized vector. No heap allocation. | DimensionMismatch, Overflow. |
| [ctr:CERT-RAT-PD-001](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/rational_certificates.md)<br>`certificate::verify_rational_positive_factor` | O(n^2(m+1)) checked rational operations including validation for n-by-n A and n-by-m R; O(1) auxiliary storage, no materialized residual or Gram matrix and no allocation. | DimensionMismatch for incompatible shapes/length; InvalidDomain for failed mathematical premise; Overflow for unrepresentable intermediate. Errors never produce a verdict. |
| [ctr:CERT-RAT-WITNESS](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/rational_certificates.md)<br>`certificate::verify_rational_nonpositive_witness` | O(n^2) checked rational operations including symmetry and nonzero-vector validation; O(1) auxiliary storage, no allocation. | DimensionMismatch for incompatible shapes/length; InvalidDomain for failed mathematical premise; Overflow for unrepresentable intermediate. Errors never produce a verdict. |
| [ctr:POLY-DEGREE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md)<br>`polynomial::degree` | O(input length) comparisons; O(1) auxiliary storage. | No arithmetic error; returns Option<usize>. |
| [ctr:POLY-DERIV-AT](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md)<br>`polynomial::evaluate_derivative` | O(input length + (L-k)*(k+1)) for order k<L, O(input length) otherwise; O(1) auxiliary storage. | Overflow including coefficient multiplication or checked factor conversion. |
| [ctr:POLY-DERIV](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md)<br>`polynomial::derivative_into` | O(input length) operations; O(1) auxiliary storage excluding output. | DimensionMismatch or Overflow. |
| [ctr:POLY-ADD](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md)<br>`polynomial::add_into` | O(sum of input lengths) operations; O(1) auxiliary storage excluding output. | DimensionMismatch or Overflow. |
| [ctr:POLY-MUL](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md)<br>`polynomial::multiply_into` | O(sum of input lengths + product of effective lengths + output length) operations; O(1) auxiliary storage excluding output. | DimensionMismatch or Overflow including output size. |
| [ctr:POLY-INTERPOLATE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md)<br>`polynomial::interpolate_into` | O(n^2) operations; n caller scratch entries and n output entries; O(1) additional storage. | DimensionMismatch, InvalidDomain for duplicate nodes, Overflow for unrepresentable intermediate. |
| [ctr:POLY-COORD-NORM](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/polynomial.md)<br>`basis::coordinate_norm_squared` | O(r*c+r) operations for nonempty shape; constant after validation for empty shape; O(1) auxiliary storage. | DimensionMismatch or Overflow. |
| [ctr:BLOCK-EXTRACT](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/block_schur.md)<br>`block::extract_into` | O(1+output size) operations; O(1) auxiliary storage. | DimensionMismatch or Overflow. All validation precedes writes. |
| [ctr:SCHUR-CHECK](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/block_schur.md)<br>`schur::check_schur_complement` | O(1+n^2+p^2+n^2*p+n*p^2) checked operations; O(1) storage. | DimensionMismatch, InvalidDomain, Overflow; both equalities evaluated on valid domains. |
| [ctr:TREE-NODE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/tree.md)<br>`tree::Node` | O(1) work and storage. | Infallible representation of supplied fields. |
| [ctr:TREE-VALIDATE](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/tree.md)<br>`tree::validate` | O(n) work, n caller-owned usize entries, O(1) additional storage; constant stack. | DimensionMismatch, InvalidDomain or checked depth Overflow. |
| [ctr:TREE-COVER](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/tree.md)<br>`tree::can_cover` | O(n) work and same two n-element workspaces; O(1) additional storage. | Same errors as value; invalid data never false. |
| [ctr:TREE-HIGH-PATH](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/verification/soundness/tree.md)<br>`tree::has_high_path` | O(n) work and same two n-element workspaces; O(1) additional storage. | Same errors as value; invalid data never false. |

All selected contracts and type members remain pre-release; the index is not an independent API-stability decision. See [release qualification](https://github.com/HMarcusWH/Riemann-Encabulator/blob/5715232642c58e092aec90460bb92dbabf36b60d/docs/RELEASE_QUALIFICATION.md).


### Complete public declaration index

The 1.x inventory includes 73 functions and methods. Trait rows identify implementations. The source links open the corresponding files in this package. Contract IDs refer to the operation contracts above and the [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md). The inherited `PLANNED-*` IDs identify implemented contracts. For the full current API, [generate Rustdoc](#generate-rustdoc).

<!-- api-index: begin -->
| Kind | Public symbol | Contract | Source |
| --- | --- | --- | --- |
| `function` | `riemann_encabulator::basis::check_polynomial_constraints` | `ctr:PLANNED-BASIS` | [src/basis.rs](../src/basis.rs) |
| `function` | `riemann_encabulator::basis::coordinate_norm_squared` | `ctr:POLY-COORD-NORM` | [src/basis.rs](../src/basis.rs) |
| `function` | `riemann_encabulator::block::assemble` | `ctr:PLANNED-BLOCK` | [src/block.rs](../src/block.rs) |
| `function` | `riemann_encabulator::block::extract_into` | `ctr:BLOCK-EXTRACT` | [src/block.rs](../src/block.rs) |
| `enum` | `riemann_encabulator::certificate::Verdict` | `ctr:VERDICT-TYPE` | [src/certificate.rs](../src/certificate.rs) |
| `function` | `riemann_encabulator::certificate::verify_nonpositive_witness` | `ctr:CERT-INT-WITNESS` | [src/certificate.rs](../src/certificate.rs) |
| `function` | `riemann_encabulator::certificate::verify_positive_factor` | `ctr:CERT-INT-PD-001` | [src/certificate.rs](../src/certificate.rs) |
| `function` | `riemann_encabulator::certificate::verify_rational_nonpositive_witness` | `ctr:CERT-RAT-WITNESS` | [src/certificate.rs](../src/certificate.rs) |
| `function` | `riemann_encabulator::certificate::verify_rational_positive_factor` | `ctr:CERT-RAT-PD-001` | [src/certificate.rs](../src/certificate.rs) |
| `trait` | `riemann_encabulator::certificate::Verdict [Clone]` | `ctr:VERDICT-TYPE` | [src/certificate.rs](../src/certificate.rs) |
| `trait` | `riemann_encabulator::certificate::Verdict [Copy]` | `ctr:VERDICT-TYPE` | [src/certificate.rs](../src/certificate.rs) |
| `trait` | `riemann_encabulator::certificate::Verdict [Debug]` | `ctr:VERDICT-TYPE` | [src/certificate.rs](../src/certificate.rs) |
| `trait` | `riemann_encabulator::certificate::Verdict [Eq]` | `ctr:VERDICT-TYPE` | [src/certificate.rs](../src/certificate.rs) |
| `trait` | `riemann_encabulator::certificate::Verdict [PartialEq]` | `ctr:VERDICT-TYPE` | [src/certificate.rs](../src/certificate.rs) |
| `variant` | `riemann_encabulator::certificate::Verdict::Certified` | `ctr:VERDICT-TYPE` | [src/certificate.rs](../src/certificate.rs) |
| `variant` | `riemann_encabulator::certificate::Verdict::Inconclusive` | `ctr:VERDICT-TYPE` | [src/certificate.rs](../src/certificate.rs) |
| `variant` | `riemann_encabulator::certificate::Verdict::Refuted` | `ctr:VERDICT-TYPE` | [src/certificate.rs](../src/certificate.rs) |
| `function` | `riemann_encabulator::energy::rational_signed_energy` | `ctr:RAT-ENERGY-SIGNED` | [src/energy.rs](../src/energy.rs) |
| `function` | `riemann_encabulator::energy::rational_weighted_positive_square_sum` | `ctr:RAT-ENERGY-POSITIVE` | [src/energy.rs](../src/energy.rs) |
| `function` | `riemann_encabulator::energy::rational_weighted_square_sum` | `ctr:RAT-ENERGY-SQUARE` | [src/energy.rs](../src/energy.rs) |
| `function` | `riemann_encabulator::energy::weighted_positive_square_sum` | `ctr:ENERGY-POSITIVE` | [src/energy.rs](../src/energy.rs) |
| `function` | `riemann_encabulator::energy::weighted_square_sum` | `ctr:ENERGY-SQUARE` | [src/energy.rs](../src/energy.rs) |
| `enum` | `riemann_encabulator::Error` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `trait` | `riemann_encabulator::Error [Clone]` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `trait` | `riemann_encabulator::Error [Copy]` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `trait` | `riemann_encabulator::Error [core::error::Error]` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `trait` | `riemann_encabulator::Error [core::fmt::Display]` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `trait` | `riemann_encabulator::Error [Debug]` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `trait` | `riemann_encabulator::Error [Eq]` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `trait` | `riemann_encabulator::Error [PartialEq]` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `variant` | `riemann_encabulator::Error::DimensionMismatch` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `variant` | `riemann_encabulator::Error::InvalidDomain` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `variant` | `riemann_encabulator::Error::Overflow` | `ctr:ERROR-TYPE` | [src/error.rs](../src/error.rs) |
| `field` | `riemann_encabulator::gram::Gram2::aa` | `ctr:GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `field` | `riemann_encabulator::gram::Gram2::ab` | `ctr:GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `field` | `riemann_encabulator::gram::Gram2::bb` | `ctr:GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `field` | `riemann_encabulator::gram::RationalGram2::aa` | `ctr:RAT-GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `field` | `riemann_encabulator::gram::RationalGram2::ab` | `ctr:RAT-GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `field` | `riemann_encabulator::gram::RationalGram2::bb` | `ctr:RAT-GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `function` | `riemann_encabulator::gram::rational_nonnegative_gram_determinant` | `ctr:RAT-GRAM-NONNEG` | [src/gram.rs](../src/gram.rs) |
| `function` | `riemann_encabulator::gram::rational_ordered_minors` | `ctr:RAT-GRAM-MINORS` | [src/gram.rs](../src/gram.rs) |
| `function` | `riemann_encabulator::gram::rational_weighted_gram` | `ctr:RAT-GRAM-WEIGHTED` | [src/gram.rs](../src/gram.rs) |
| `function` | `riemann_encabulator::gram::rational_weighted_inner_product` | `ctr:RAT-GRAM-CROSS` | [src/gram.rs](../src/gram.rs) |
| `function` | `riemann_encabulator::gram::weighted_gram` | `ctr:GRAM-WEIGHTED` | [src/gram.rs](../src/gram.rs) |
| `function` | `riemann_encabulator::gram::weighted_inner_product` | `ctr:GRAM-CROSS` | [src/gram.rs](../src/gram.rs) |
| `method` | `riemann_encabulator::gram::Gram2::determinant` | `ctr:GRAM-DET` | [src/gram.rs](../src/gram.rs) |
| `method` | `riemann_encabulator::gram::RationalGram2::determinant` | `ctr:RAT-GRAM-DET` | [src/gram.rs](../src/gram.rs) |
| `struct` | `riemann_encabulator::gram::Gram2` | `ctr:GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `struct` | `riemann_encabulator::gram::RationalGram2` | `ctr:RAT-GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::Gram2 [Clone]` | `ctr:GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::Gram2 [Copy]` | `ctr:GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::Gram2 [Debug]` | `ctr:GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::Gram2 [Eq]` | `ctr:GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::Gram2 [PartialEq]` | `ctr:GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::RationalGram2 [Clone]` | `ctr:RAT-GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::RationalGram2 [Copy]` | `ctr:RAT-GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::RationalGram2 [Debug]` | `ctr:RAT-GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::RationalGram2 [Eq]` | `ctr:RAT-GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `trait` | `riemann_encabulator::gram::RationalGram2 [PartialEq]` | `ctr:RAT-GRAM-TYPE` | [src/gram.rs](../src/gram.rs) |
| `method` | `riemann_encabulator::interval::Interval::checked_add` | `ctr:INTERVAL-ADD` | [src/interval.rs](../src/interval.rs) |
| `method` | `riemann_encabulator::interval::Interval::checked_div` | `ctr:INTERVAL-DIV` | [src/interval.rs](../src/interval.rs) |
| `method` | `riemann_encabulator::interval::Interval::checked_mul` | `ctr:INTERVAL-MUL` | [src/interval.rs](../src/interval.rs) |
| `method` | `riemann_encabulator::interval::Interval::checked_sub` | `ctr:INTERVAL-SUB` | [src/interval.rs](../src/interval.rs) |
| `method` | `riemann_encabulator::interval::Interval::contains` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `method` | `riemann_encabulator::interval::Interval::lower` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `method` | `riemann_encabulator::interval::Interval::new` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `method` | `riemann_encabulator::interval::Interval::point` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `method` | `riemann_encabulator::interval::Interval::upper` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `struct` | `riemann_encabulator::interval::Interval` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `trait` | `riemann_encabulator::interval::Interval [Clone]` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `trait` | `riemann_encabulator::interval::Interval [Copy]` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `trait` | `riemann_encabulator::interval::Interval [Debug]` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `trait` | `riemann_encabulator::interval::Interval [Eq]` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `trait` | `riemann_encabulator::interval::Interval [PartialEq]` | `ctr:INTERVAL-TYPE` | [src/interval.rs](../src/interval.rs) |
| `module` | `riemann_encabulator::basis` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::block` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::certificate` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::energy` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::gram` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::interval` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::matrix` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::numeric` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::polynomial` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::rational` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::schur` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `module` | `riemann_encabulator::tree` | `module-export` | [src/lib.rs](../src/lib.rs) |
| `reexport` | `riemann_encabulator::Error` | `ctr:ERROR-TYPE` | [src/lib.rs](../src/lib.rs) |
| `method` | `riemann_encabulator::matrix::Matrix::cols` | `ctr:MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::Matrix::get` | `ctr:MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::Matrix::is_symmetric` | `ctr:MATRIX-SYMMETRY` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::Matrix::new` | `ctr:MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::Matrix::quadratic` | `ctr:MATRIX-QUAD` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::Matrix::row` | `ctr:MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::Matrix::rows` | `ctr:MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::RationalMatrix::cols` | `ctr:RAT-MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::RationalMatrix::get` | `ctr:RAT-MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::RationalMatrix::is_symmetric` | `ctr:RAT-MATRIX-SYM` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::RationalMatrix::mul_into` | `ctr:RAT-MATRIX-MUL` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::RationalMatrix::new` | `ctr:RAT-MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::RationalMatrix::quadratic` | `ctr:RAT-MATRIX-QUAD` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::RationalMatrix::rows` | `ctr:RAT-MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `method` | `riemann_encabulator::matrix::RationalMatrix::transpose` | `ctr:RAT-MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `struct` | `riemann_encabulator::matrix::Matrix` | `ctr:MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `struct` | `riemann_encabulator::matrix::RationalMatrix` | `ctr:RAT-MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `trait` | `riemann_encabulator::matrix::Matrix [Clone]` | `ctr:MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `trait` | `riemann_encabulator::matrix::Matrix [Copy]` | `ctr:MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `trait` | `riemann_encabulator::matrix::Matrix [Debug]` | `ctr:MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `trait` | `riemann_encabulator::matrix::RationalMatrix [Clone]` | `ctr:RAT-MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `trait` | `riemann_encabulator::matrix::RationalMatrix [Copy]` | `ctr:RAT-MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `trait` | `riemann_encabulator::matrix::RationalMatrix [Debug]` | `ctr:RAT-MATRIX-VIEW` | [src/matrix.rs](../src/matrix.rs) |
| `function` | `riemann_encabulator::numeric::add` | `ctr:NUM-ADD` | [src/numeric.rs](../src/numeric.rs) |
| `function` | `riemann_encabulator::numeric::dot` | `ctr:NUM-DOT` | [src/numeric.rs](../src/numeric.rs) |
| `function` | `riemann_encabulator::numeric::mul` | `ctr:NUM-MUL` | [src/numeric.rs](../src/numeric.rs) |
| `function` | `riemann_encabulator::numeric::rational_dot` | `ctr:RAT-DOT` | [src/numeric.rs](../src/numeric.rs) |
| `function` | `riemann_encabulator::numeric::square` | `ctr:NUM-SQUARE` | [src/numeric.rs](../src/numeric.rs) |
| `function` | `riemann_encabulator::numeric::sub` | `ctr:NUM-SUB` | [src/numeric.rs](../src/numeric.rs) |
| `function` | `riemann_encabulator::polynomial::add_into` | `ctr:POLY-ADD` | [src/polynomial.rs](../src/polynomial.rs) |
| `function` | `riemann_encabulator::polynomial::degree` | `ctr:POLY-DEGREE` | [src/polynomial.rs](../src/polynomial.rs) |
| `function` | `riemann_encabulator::polynomial::derivative_into` | `ctr:POLY-DERIV` | [src/polynomial.rs](../src/polynomial.rs) |
| `function` | `riemann_encabulator::polynomial::evaluate` | `ctr:PLANNED-POLYNOMIAL` | [src/polynomial.rs](../src/polynomial.rs) |
| `function` | `riemann_encabulator::polynomial::evaluate_derivative` | `ctr:POLY-DERIV-AT` | [src/polynomial.rs](../src/polynomial.rs) |
| `function` | `riemann_encabulator::polynomial::interpolate_into` | `ctr:POLY-INTERPOLATE` | [src/polynomial.rs](../src/polynomial.rs) |
| `function` | `riemann_encabulator::polynomial::multiply_into` | `ctr:POLY-MUL` | [src/polynomial.rs](../src/polynomial.rs) |
| `constant` | `riemann_encabulator::rational::Rational::ONE` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `constant` | `riemann_encabulator::rational::Rational::ZERO` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `method` | `riemann_encabulator::rational::Rational::checked_add` | `ctr:RATIONAL-ADD` | [src/rational.rs](../src/rational.rs) |
| `method` | `riemann_encabulator::rational::Rational::checked_div` | `ctr:RATIONAL-DIV` | [src/rational.rs](../src/rational.rs) |
| `method` | `riemann_encabulator::rational::Rational::checked_mul` | `ctr:RATIONAL-MUL` | [src/rational.rs](../src/rational.rs) |
| `method` | `riemann_encabulator::rational::Rational::checked_neg` | `ctr:RATIONAL-NEG` | [src/rational.rs](../src/rational.rs) |
| `method` | `riemann_encabulator::rational::Rational::checked_sub` | `ctr:RATIONAL-SUB` | [src/rational.rs](../src/rational.rs) |
| `method` | `riemann_encabulator::rational::Rational::denominator` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `method` | `riemann_encabulator::rational::Rational::from_integer` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `method` | `riemann_encabulator::rational::Rational::new` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `method` | `riemann_encabulator::rational::Rational::numerator` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `struct` | `riemann_encabulator::rational::Rational` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `trait` | `riemann_encabulator::rational::Rational [Clone]` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `trait` | `riemann_encabulator::rational::Rational [Copy]` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `trait` | `riemann_encabulator::rational::Rational [core::fmt::Display]` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `trait` | `riemann_encabulator::rational::Rational [Debug]` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `trait` | `riemann_encabulator::rational::Rational [Eq]` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `trait` | `riemann_encabulator::rational::Rational [Hash]` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `trait` | `riemann_encabulator::rational::Rational [Ord]` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `trait` | `riemann_encabulator::rational::Rational [PartialEq]` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `trait` | `riemann_encabulator::rational::Rational [PartialOrd]` | `ctr:RATIONAL-TYPE` | [src/rational.rs](../src/rational.rs) |
| `function` | `riemann_encabulator::schur::check_response` | `ctr:PLANNED-SCHUR` | [src/schur.rs](../src/schur.rs) |
| `function` | `riemann_encabulator::schur::check_schur_complement` | `ctr:SCHUR-CHECK` | [src/schur.rs](../src/schur.rs) |
| `enum` | `riemann_encabulator::tree::Node` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `field` | `riemann_encabulator::tree::Node::Fork::cost` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `field` | `riemann_encabulator::tree::Node::Fork::left` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `field` | `riemann_encabulator::tree::Node::Fork::right` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `function` | `riemann_encabulator::tree::can_cover` | `ctr:TREE-COVER` | [src/tree.rs](../src/tree.rs) |
| `function` | `riemann_encabulator::tree::has_high_path` | `ctr:TREE-HIGH-PATH` | [src/tree.rs](../src/tree.rs) |
| `function` | `riemann_encabulator::tree::validate` | `ctr:TREE-VALIDATE` | [src/tree.rs](../src/tree.rs) |
| `function` | `riemann_encabulator::tree::value` | `ctr:PLANNED-TREE` | [src/tree.rs](../src/tree.rs) |
| `trait` | `riemann_encabulator::tree::Node [Clone]` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `trait` | `riemann_encabulator::tree::Node [Copy]` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `trait` | `riemann_encabulator::tree::Node [Debug]` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `trait` | `riemann_encabulator::tree::Node [Eq]` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `trait` | `riemann_encabulator::tree::Node [PartialEq]` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `variant` | `riemann_encabulator::tree::Node::Fork` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
| `variant` | `riemann_encabulator::tree::Node::Leaf` | `ctr:TREE-NODE` | [src/tree.rs](../src/tree.rs) |
<!-- api-index: end -->

Use the [cookbook](COOKBOOK.md) for executable examples and the [workspace guide](guide/08-errors-and-resources.md) before allocating buffers. No ABI, layout, debug text, hash digest or stable admission is promised by this prerelease.
