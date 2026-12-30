# Mathematical evaluation and performance

[Current checkout](#current-checkout) · [Rust benchmarks](#rust-benchmarks) · [Research benchmarks](#research-benchmarks) · [Solver comparisons](#recurrence-solvers-on-matched-inputs) · [Reproduce](#reproduce) · [Capacity](#p24-capacity-checks)

Read each timing with its **input, claim and clock**. A Rust timer inside a benchmark can measure a library call even when Python prepares the data. A clock around the worker includes communication. CPU seconds, elapsed milliseconds and checker work units answer different questions.

## Current checkout

**Alpha 13 and MCP 0.11.0** · [Measured results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/RESULTS.md) · [Reproduction](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/verification/measurements/alpha13/README.md) · [Peer questions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/alpha13-comparisons/README.md) · [Original comparison records](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/2026-12-30-peers/README.md)

An implementation using SymPy, FLINT/Arb, Z3 and the Python MCP SDK independently reproduces the three selected mathematical tasks. Its 17 questions include two deliberate stops. The [candidate reviewer](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/alpha13-comparisons/candidate.py) checks matching original inputs, open outcomes, interval order and finite scope. B11 gives a tighter bound than the peer's prefix estimate on both matched inputs. In C06 the projected-cell calculation matches the peer sweep from levels 5 through 28. Strict canonical spectral positivity at level 307 remains open.

The compact level-5 common-window request uses 16 nodes and 84,580 combined replay units, against 32 nodes and 280,778 units for its expanded counterpart. The [control](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/solver/tests/calculus_shared_window.py) compares the actual conclusions, positive and negative outcomes, limits and altered inputs. These are proof costs. Wall-clock time includes additional work such as process startup and serialization.

| When choosing a route | What the rerun established |
| --- | --- |
| [Compare a solver to external libraries](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/RESULTS.md#seventeen-matched-questions) | On 17 matched questions the two implementations returned 13 equivalent outcomes, two narrower RE2 enclosures and two open results. Construction and fresh review both took longer for RE2 on the large split-window case. Four RE2 cases needed offline review. |
| [Send separate finite requests](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/RESULTS.md#finite-checker-startup) | Loading just the finite reviewer reduced the median for eight calls from 571 to 335 ms in the same Windows installation. The hosted Linux comparison with Alpha 12 went from 102 to 57 ms. These are warm-handler measurements. |
| [Choose a client policy](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/RESULTS.md#concurrent-clients) | Two waiting slots cut busy replies from 36 to 12 on 24 formal requests at eight clients. Elapsed time rose from 370 to 441 seconds. Queueing remains optional. |
| [Review level 307](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha13/RESULTS.md#canonical-level-307) | Two reviewers reproduced one finite action in 34,423 coordinates. The ordered reader checked 135 blocks. Complete physical positivity is still open. |

### Earlier release measurements

**Alpha.12 and MCP 0.10.0.** [Measurements, samples and reproduction](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/verification/measurements/alpha12/README.md) cover the installed workers, solver and native kernels at `5fc2ce38`. All 12 integrated routes reproduced the earlier expanded witnesses. On the 24-block panel, shared windows returned 293,105 bytes in 635 ms against 402,120 bytes in 3,179 ms for separate calls. See [request stages and batching](#request-stages-and-batching) for checked arithmetic.

On the 72-case solver holdout, adaptive selection decided 45 against 36, with 12 more attempts and 9,308 additional proof bytes. The recurrence benchmark gives a reason to keep the direct route available. On 50 targets the direct median was 703 ms including replay, compared with 714 ms for automatic batching. Compare timings within each experiment on this shared Linux host.

## Earlier measurements

**Alpha.11 source measurements.** The [240-question run](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha11/README.md) produced 144 positive proofs, 48 formal refutations and 48 expected stops. All 768 altered submissions were rejected. On the 48 questions shared with alpha.10, median CLI solve time rose from 2.205 to 2.266 ms and median arithmetic review from 1.928 to 1.952 ms. This includes process startup. The [phase tables](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha11/TIMINGS.md) separate first and repeated Lean review, MCP planning, native calls, resident memory and proof bytes.

**Alpha.10 development measurements.** On a separate 21-case panel, the opt-in planner recovered five affordable decisions. Across the 729 small rational systems both policies agreed with the independent oracle. The [full comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/workflows/README.md) includes rejections, missed decisions, check-only coverage, profile sizes, independent replay and batch timings. Use the revision in each study to replay the experiment. See the [release record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha10-release-evidence) for checks on the final MCP 0.8.0 build. The earlier studies below retain their own inputs and code revisions.

**[28 December 2026 · renewed measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md)** · [Rust calls and controls](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64-rust/RESULTS.md) · [Generated solver questions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs) · [MCP and CLI clocks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#current-solver-and-transport-clocks)

The held-out discovery run verified 28,857/41,472 attempts with 12,615 open at a budget limit. Of 400 fresh recurrence models, screening alone verified 262 and the full fallback recovered 138. Across 48 generated integral requests, 26 positive and 22 negative decisions agreed with the independent calculations. Block selection, reversible shears and one-way projections resolved the eight earlier unknowns on the original inputs. The four original composition examples all gave the expected verdicts under each strategy.

## Published alpha.9 measurements

**Rust 2.0.0-alpha.9 and MCP 0.7.0** · [Results and controls](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md) · [Reproduce the original and current runs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md) · [Machine-readable samples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples)

The release replay uses the same inputs and budgets as the earlier studies. The measured checkout is [`d759423`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d759423e5f203a8b166a502aa424c5d31929ac73). Its package versions, installed tool catalog and integration groups are recorded with the measurements. The paired comparisons use different baselines, identified in each table. Other suites ran on the same host, so compare times within each experiment.

### Recurrence search and replay

| Workload | Alpha.9 result | What to use |
| --- | --- | --- |
| Minimum law for one state | Direct Hankel, Berlekamp–Massey and screening with exact fallback each verified 1,400 of 1,400 models | For coverage, keep fallback enabled. Screening alone missed 229. |
| Tight search budget | `quotient-span` verified 1,770 of 3,456 held-out cases against 1,554 with `quotient-auto` | Choose span explicitly when 216 additional hits justify 301,782 extra units of aggregate work. |
| One initial state, 20 proposals | Median 301.72 → 77.22 ms. A second run gave 213.15 → 89.91 ms | Keep the distinction between proposing a match and verifying it against the model. |
| All initial states, 20 proposals | 358.00 → 138.97 ms and 316.46 → 96.90 ms | Use the observable route for this stronger conclusion. |
| Samples only, 20 proposals | 170.57 → 51.46 ms and 611.64 → 181.49 ms | A matching prefix needs a model argument before reuse as a law. |
| Transfer first, 50 targets | 1,759.65 → 1,358.87 ms for search and check. Including external replay, 2.998 → 2.650 s | Batch requests with a common source. Direct fitting took 2.634 s including replay. |

See the [four rotations](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/recurrence.json), [paired route timings](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/workflow.json) and [batch sizes](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#recurrence-and-request-timing). Each run used the same target checks. Timings for a worker call exclude client transport.

### Sparse and affine replay

Two runs each used 32 alternating pairs against PR 58 for every sparse shape. The median baseline time divided by candidate time was **2.61× and 2.46×** at 16 directions, **10.45× and 11.08×** at 128 and **70.60× and 62.26×** at 512. The 16-direction dense control measured **1.02× and 1.06×**. Short calls were sensitive to scheduling. Both [first run](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/native.json) and [repeat](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/native2.json) include the per-pair times.

On the same rank-six certificate, the independent affine checker sped up **8.78× and 8.66×** in process and **4.17× and 4.51×** with a fresh process. For [full case replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#workflow-comparisons) the 32-goal batch fell from 285.21 to 50.64 ms across eight pairs and from 343.83 to 44.72 ms across sixteen.

### Proof construction and filter bounds

The signed Gram witness closed the collinear case on all four routes. Across 24 attempts, 13 established the goal, eight rejected wrong goals and three exhausted the intended budget. No wrong goal was accepted. With two solves, column reduction certified 96/96 duplicate-rich LPs versus 26/96 in PR 58. The full-column control certified 1/96.

The [filter study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/discovery.json) retained 39 exact optima and one equal-endpoint interval. The remaining 23 intervals narrowed below a relative gap of `1e-13`. The denominator audit excludes equality within the portable format for those 23. The [consumer receipts](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/filter-consumers.json) cover all 63 matrices.

The following sections preserve original experiments, including different inputs and earlier compiler runs. For current speed and coverage, use the [alpha.9 tables](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md).

## Earlier measurements from PR 57

The [27 December 2026 report](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/6f9e2a643fd423461c786e8d039dd166e53f34dd/verification/measurements/2026-12-27/README.md) measures [merged source at a598844](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a598844914bbc272e6ca3da66e9015ff86b64d77). The host ran concurrent studies on separate logical CPUs. Compare within each paired experiment. The [pre-merge audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/6cee0d3800b54c7b2240f2be6916f7259e2d91d9/verification/end-to-end-audit.md#paired-measurements) and release tables keep their original samples.

| Question | Measurement | How to interpret it |
| --- | --- | --- |
| How much did the audit change? | Against `71b0f1b`, packing 32 goals was 6.57× and 5.88× faster. Replay was 8.14× and 8.69× faster. The two exhaustive checks over 4,096 assignments improved by 10.47× and 27.69× in the first run, 14.23× and 32.99× in the repeat. | Medians of eight and sixteen alternating paired ratios, respectively. All 24 pairs favored the new code on each of these four workloads. Transport was outside the clock. |
| Did the search settle more questions? | On 24 inconsistent systems with column reduction, completed cases rose from 16 to 24 under the 256-system limit and from zero to 24 under the two-system limit. | A previously open request can now receive a checked answer. A fast refusal and a proof are different outcomes. |
| Can RE2 find unnecessary work in its own solver? | [One-sided substitution](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/tensor-transfer.md#how-the-encabulator-found-a-shortcut-in-its-own-solver) reduced 806 metered operations to 46 at dimension 16. The median paired speedup over 16 batches was 2.85×. | Against `d5c6fc4`. Each timed batch includes twelve systems and independent checks. Dense input handling remains quadratic. |
| Does recovering only the requested columns help? | On [seven Beilinson–Soulé inputs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/linear-performance-study.md), native wall-time medians improved by factors of 1.23–3.44. The largest split window went from 9.86 s to 3.26 s. | Against `d5c6fc4`. Certificate bytes and logical charges matched. The clock includes native replay and excludes independent Python replay. |
| Does a transferred pattern pay for itself? | The [planner comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/PLANNER.md#paired-check-on-archived-targets) verified all 50 final models in both arms. With case replay, direct fitting took 1.84 s and the planner took 2.20 s. | Screening avoided 22 unsuccessful refits. Two transfers succeeded. Both arms needed 20 recoveries with wider arithmetic. |
| Did both routes together get faster? | Running both on all 50 models was 2.09× and 1.91× faster than on `71b0f1b`. | This compares revisions and excludes case replay. It cannot tell you which route to choose. |

[Paired Rust workloads](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/6f9e2a643fd423461c786e8d039dd166e53f34dd/verification/measurements/2026-12-27/rust/README.md) · [Proof and discovery runs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/6f9e2a643fd423461c786e8d039dd166e53f34dd/verification/measurements/2026-12-27/proof/README.md) · [Recurrence, study and MCP results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/6f9e2a643fd423461c786e8d039dd166e53f34dd/verification/measurements/2026-12-27/research/README.md)

Choose a direct fit first when the model and prefix are sufficient and there is no reason to favor a particular factor. For a short prefix with a plausible factor, [compare both routes](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/PLANNER.md) and check minimality on the target. The original [accumulation study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/accumulation/README.md) measured a different search policy and budget. Its 34/50 result belongs to that experiment.

## Rust benchmarks

The [alpha.12 native measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/verification/measurements/alpha12/README.md#rust-kernels) include rank certification with independent replay, indexed products, repeated complex solves and the solver rank grid. Rank 1,998 for the 2,000 × 2,000 sparse input took 2.103 s including the check. The following studies have separate baselines.

For alpha.9, see the [48 paired calls](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#rust-calls), [24 integer-lattice workloads](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#fixed-integer-lattice-workloads), [capacity and native probes](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#capacity-and-native-api-probes) and [exact solve timings](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#exact-solves). The historical comparisons below retain their original revision pairs.

In the [PR 57 Rust comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/6f9e2a643fd423461c786e8d039dd166e53f34dd/verification/measurements/2026-12-27/rust/README.md), 19 core and 29 profile workloads changed by −0.15% and +0.27% against the pre-audit source. The arithmetic was unchanged, so treat differences this small as noise. The historical tables below keep their own revisions and clocks. The alpha.3 and alpha.4 comparison covers their shared operations. Alpha.6 added nine [factor-free modular contracts](#factor-free-modular-algebra) to the integer-lattice profile. Alpha.7 added the arbitrary-precision `linear` module and proof policy version 2. Alpha.8 extended `linear`. The [sparse product comparison](#sparse-product-checks) measures one of those changes. [Install the alpha.8 crates](GETTING_STARTED.md#install-from-cratesio)

### Published source versus alpha.3

The original alpha.4 paired run used [alpha.3](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/c30854aaafbf9f6f29304fc752734cf9ab77c053) and [PR #32 at `ee5697a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/ee5697a31f7c092d1f74b5f285c9b5ca94e1f4b2). The latter has the same Git tree as the [published alpha.4 commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/b2b979a2404fc66a3c281906887bddf491bec16a). These are local Linux x86-64 source builds using Rust 1.85.1. Timings cover existing workloads shared by both versions.

| Rust suite | Workloads | Pairs per workload | Median change in elapsed time | Raw samples |
| --- | ---: | ---: | ---: | --- |
| Core including one expected capacity refusal | 19 | 16 | +0.12% | [Core report](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha4/release-core.json) |
| Six optional profiles | 29 | 16 | −0.04% | [Profile report](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha4/release-profiles.json) |

Both changes are close to zero. The order alternated within each workload. The median paired ratio gives that workload's change, then each workload has equal weight in the suite median. Negative means faster. [Reproduction and checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha4/README.md#rust-release-comparison) · [Earlier comparison with `f1463d7`](#workloads-available-in-both-versions)

### Choosing a Rust method

| Input and timed operation | What to compare |
| --- | --- |
| [200 matrices and output rows](#a-minimum-law-for-every-starting-state) | Rust timed finding and replaying a law valid for **every** start. Direct elimination took 11.07 ms in total and the revealing-trace Hankel route took 24.43 ms. Both verified 200/200. |
| [250 compatible short prefixes](#short-prefixes-with-additional-structure) | With the same coefficient positions given to both methods, the Rust refit and ordinary solve took 55.66 and 55.43 µs per target. Each verified 250/250. |
| [Core benchmark in a Cargo archive](#run-from-the-unpacked-core-crate-or-a-checkout) | Run ten fixed cases, including a deliberate refusal. This small harness is separate from the 19-workload version comparison. |
| [Composite modulus with no factorization available](#factor-free-modular-algebra) | Twenty-four fixed cases over the factor-free operations, nine of them above the 64-bit boundary and four at digit widths no machine integer reaches. Elimination, extraction, the structured lift and the order certificate run at full `u128` width; rank-one pinning stops below 2^64 because it works modulo the square, and the rank floor works on ranks rather than on a modulus at all. |

The first two studies used [`dc1c653`](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/dc1c65393cf2e6f25d27aaace2162cd1d4782001). Python supplied inputs to the Rust timers. These measurements predate the four new APIs.

### What the four new APIs establish

The [alpha.9 native measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/RESULTS.md#capacity-and-native-api-probes) and [earlier run](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/verification/measurements/2026-12-27-followup/native.json) used Rust 1.100.1 in release mode. Divide the median trial time over six trials by its call count. These are native operations with their inputs prepared outside the timer.

| Operation | Measured input | Alpha.9 per call | Repeat |
| --- | --- | ---: | ---: |
| Signed Möbius fill | Height 4,096, ratio 9/8 | 1,122.42 ms | 1,199.26 ms |
| Filter policy replay | Independent proof and goal at height 4,096 | 297.85 ms | 353.78 ms |
| Polynomial ratio fit | 107 fits | 1,215.92 µs | 1,383.05 µs |
| Predict one further term | 5,136 predictions | 39.12 µs | 46.32 µs |
| Stored-law screening | 729 ternary prefixes | 892 ns screened, 720 ns direct | 901 ns screened, 654 ns direct |

The direct route was faster on the short prefixes in both passes. The earlier run used a separate host session. Use the paired Rust comparison for changes between versions. The [benchmark driver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/verification/run_native_api_benchmarks.py) checks results separately. The table below describes the claims supported by each API.

| [API](API.md#native-research-apis-in-alpha8) | Replayed evidence | Limit |
| --- | --- | --- |
| Signed Möbius sums | [Signed cells and source reconstruction](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md#generate-and-check-a-filter-in-rust) supply nine archived filter cases. | The sums are inputs to optimization. |
| Polynomial ratios | [107 fits and 5,136 correct predictions](#native-ratio-replay) | Finite forecasts on frozen data. |
| Stored-law screening | [729 six-term prefixes](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b2b979a2404fc66a3c281906887bddf491bec16a/companions/theorems/tests/screen.rs) agreed with direct search. | Verify the result against the model separately. |
| Filter policy | [Nine problems on three interfaces](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/qa/integration/README.md) produced 27 successful replays, 54 corruption rejections and 27 changed-goal rejections. | The interfaces share a Rust verifier. A policy selects rules for an existing proof. |

### Factor-free modular algebra

The [merged-source repeat](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/6f9e2a643fd423461c786e8d039dd166e53f34dd/verification/measurements/2026-12-27/rust/README.md#fixed-integer-lattice-examples) checked all 24 fixed examples on Rust 1.85.1 and 1.100.1. All ten measured runs matched the documented acceptance and refusal counts. The table below retains the original timings.

Host timings of the composite-modulus operations in the
[integer-lattice profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/profiles/integer-lattice/README.md#factor-free-modular-algebra).
Each case checks an independently specified answer before any timing is
accepted, and every expected answer comes from the reference-generated fixtures
beside the replay tests rather than from the code being measured. The fixture
header records which fixture each case came from.

```sh
cargo +1.100.1 run --offline --locked --manifest-path profiles/integer-lattice/Cargo.toml --example lattice_benchmark -- --smoke
cargo +1.100.1 run --offline --locked --release --manifest-path profiles/integer-lattice/Cargo.toml --example lattice_benchmark -- --measure
```

| Mode | Batches per case | Calls per batch | Rows | Accepted calls | Expected refusals |
| --- | ---: | ---: | ---: | ---: | ---: |
| `--smoke` | 1 | 1 | 24 | 21 | 3 |
| `--measure` | 3 | 1,000 | 72 | 63,000 | 9,000 |

`pinning_refuse`, `rank_floor_refuse` and `digit_shift_refuse` are refused. A
premise that is not met is a mathematical refusal rather than an error, so it is
counted in the rejection column; the row totals therefore say how many calls
returned a decision of each kind. Each run ends with a `SUMMARY` line carrying
these four figures, computed from the fixture's own answers and asserted against
the counts this table quotes, so the example fails rather than print a total
that has drifted from the page. An earlier revision tested each verdict for the
prefix `PremiseUnmet`, which is how the pinning and rank-floor checks refuse but
not how the centring shift does, and so reported 22 accepted and 2 refused.

The three non-`Uniform` order verdicts are counted as decisions the check
reached rather than as refusals, `uniform_order_split` among them: they answer
what a residue's order is instead of reporting a premise unmet, which is why the
B04 replay counts the four of them separately.

Measured on 17 December 2026 at [`529a4d3`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/529a4d3666f8bfbd2e7678586815b354ca90a392),
release profile, Rust 1.85.1, Linux x86-64 with four logical CPUs. Each case
reports the median of five independent `--measure` runs of three batches of
1,000 calls, with the ratio of the largest to the smallest of those five
per-run medians beside it. These are local observations on a shared host.

| Case | Shape | Median ns per call | Run-to-run spread | Caller bytes |
| --- | --- | ---: | ---: | ---: |
| `elimination_narrow` | 2 columns mod 6 | 111.0 | 1.20× | 96 |
| `elimination_wide` | 2 columns mod 2^64+13 | 203.3 | 1.14× | 96 |
| `unitary_split_narrow` | modulus 6 | 70.2 | 1.40× | 0 |
| `unitary_split_wide` | 92-bit modulus | 2,154.7 | 1.19× | 0 |
| `primitive_extract_wide` | 3 columns, 92-bit modulus | 3,203.4 | 1.39× | 240 |
| `obstruction_divisor` | modulus 6 | 49.3 | 1.10× | 0 |
| `pinning_accept` | 2x1x2 mod 2 | 427.8 | 1.10× | 0 |
| `pinning_refuse` | 2x2x2 mod 2 | 596.9 | 1.35× | 0 |
| `pinning_swap_sweep` | 2x8x16 mod 2 | 231,069.0 | 1.05× | 0 |
| `lift_construct` | 64x64 mod 2^64+13 | 41,477.4 | 1.03× | 4080 |
| `lift_verify` | 64x64 mod 2^64+13 | 239,674.4 | 1.08× | 4080 |
| `lift_entry` | entry 63,63 mod 2^64+13 | 89.4 | 1.28× | 4080 |
| `rank_floor_accept` | rank 8, 4 measurements | 65.3 | 1.02× | 0 |
| `rank_floor_scan` | rank 12, 5 measurements | 71.0 | 1.02× | 0 |
| `rank_floor_refuse` | rank 2, 2 measurements | 36.8 | 1.03× | 0 |
| `uniform_order_wide` | order 6, 92-bit modulus | 1,955.0 | 1.03× | 0 |
| `uniform_order_split` | order 2, 92-bit modulus | 409.1 | 1.03× | 0 |
| `least_exponent_scan` | limit 2730, 12-bit modulus | 21,099.7 | 1.01× | 0 |
| `order_merge_wide` | orders 2 and 3, 92-bit modulus | 388.2 | 1.06× | 0 |
| `modulus_split_wide` | 92-bit modulus | 2,032.6 | 1.07× | 0 |
| `digit_shift_16` | 16 positions, split 512 | 616.6 | 1.06× | 512 |
| `digit_shift_64` | 64 positions, split 2048 | 2,447.0 | 1.03× | 2048 |
| `digit_shift_256` | 256 positions, split 8192 | 9,437.8 | 1.03× | 8192 |
| `digit_shift_refuse` | 64 positions, split 2048 | 300.3 | 1.05× | 0 |

**Read these as orders of magnitude and nothing finer.** Three successive
revisions of this page measured the same unchanged code and disagreed about the
spread itself: `lift_entry` repeated to 1.01×, then 1.60×, then 1.27×, and its
median moved from 110.7 to 87.8 ns with nothing changed in the code it times;
`lift_verify` went 1.01×, 1.37×, 1.09×, its median falling by 6 per cent. A fourth
revision settles the question of whether the spread tracks the case: it does
not. Between the last two runs of the same unchanged code `elimination_wide`
went from 1.22× to 3.45×, `uniform_order_split` from 1.20× to 2.17×, and
`rank_floor_accept` — the widest row last time at 3.48× — came back at 1.39×,
while `rank_floor_scan`, which does strictly more work, has now repeated to
1.37× and 1.23×. The widest row moves between revisions and the medians drift a
few per cent with nothing changed. An earlier revision of this page claiming the
expensive cases "repeat to within 1 to 3 per cent" was generalizing from one
quiet session. Per-call medians here are not reproducible to better than roughly
a factor of two, and no comparison between two rows that differ by less than that
carries information.

A fifth revision made the point harder to dismiss. Between it and the fourth,
**all twenty-three rows fell**, by between 7 and 21 per cent and mostly by about
15, while the code under three of them got measurably *more* work: the centre
shift gained a normalization pass over every position, the folded lift now sums
its stride cost per row instead of charging a constant, and the pinning
preflight gained two multiplications. Those three `digit_shift` rows are the
three that fell *least* — 8 to 9 per cent against the others' 15 — which is what
a uniform host shift plus a small real cost looks like, and is the only signal
in the comparison. Nothing else here moved for a reason that can be read off
this page. The widest row moved again as well: `digit_shift_16`, at 1.07× last
revision, came back at 2.78×.

A sixth revision moved the other way, which is the same point from the other
side: against the fifth, most rows **rose** by 10 to 30 per cent — the narrow
elimination from 90.1 to 115.8 ns, the lift verification from 198,247 to 233,221
— with nothing in those paths changed between them. Two revisions of this page in
one day, on one host, disagreed by about 15 per cent in one direction and then by
about 20 in the other. Treat a single column of this table as a measurement of
the host on the day.

A seventh revision is the quiet one, and says the same thing a third way.
Against the sixth, the medians moved by a median of 1.7 per cent, with the
largest fall 7.3 and the largest rise 3.9 — much the smallest shift between any
two revisions of this page — even though the harness itself changed between
them: the per-iteration test of whether a row was a refusal left the timed
region, which removes one string prefix comparison from every call. If that
comparison were visible it would show as a uniform fall, and it does not: nine
of the twenty-four rows *rose*. One prefix test per call is below what this host
can resolve, so the seventh column is comparable with the sixth.

### Measuring an optimization against that noise

Comparing two revisions of this page cannot show whether a change to the code
helped, because the host moves further between revisions than most changes do.
The deduplication of the pinning swap condition was therefore measured
differently: the **same benchmark example, at two commits, run back to back in
one session**, five `--measure` runs each. The twenty-three rows whose code path
did not change then give the noise floor for that session directly, beside the
one row that did.

| Row | Before, at [`29c94c2`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/29c94c2b1a3346eb65dd820a5af85a643560552e) | After | Ratio |
| --- | ---: | ---: | ---: |
| `pinning_swap_sweep` | 1,002,096 ns | 233,152 ns | **4.30×** |
| The other twenty-three rows | — | — | median 1.035×, from 0.94× to 1.25× |

The effect is an order of magnitude outside the band the unchanged rows occupy,
which is what makes it a reading rather than a hope. `pinning_accept` sits at the
top of that band, at 1.25×, for a reason that is also real: at one column the
ordered sweep compared `entry(i, j, x, y)` against itself at `x = y`, which the
unordered sweep does not visit at all.

To reproduce it, add the `pinning_swap_sweep` case to the example at the earlier
commit — the library there accepts the shape, charging 131,072 multiplications
for the swap against the 26,880 it now charges — and run both.

The degenerate folded lift is a count rather than a reading. `check_folded_lift`
set a stride exponentiation for every row before looking at the columns, so a
shape with no columns was charged `folded_lift_cost(4096, 0) = 65,538`
multiplications and performed them: 370,889 ns measured at that shape against
29 ns now, with the charge now zero. The figure needs no noise floor because the
work removed is all of it.

One relation does survive that caveat, because it is a ratio measured inside a
single run rather than across them. The four `digit_shift` rows are the same
operation at four widths, and the cost per position is 38.5, 38.2 and 36.9 ns at
16, 64 and 256 positions — constant to within five per cent across a sixteenfold
change in width. The ratio has now held across four revisions whose absolute
medians moved by a quarter, which is the clearest statement on this page of what
survives the noise and what does not: the shape of the curve does, the height of
it does not. That is what being
linear in the position count looks like when the measurement can see it, which
is why those rows exist at widths the narrow fixtures do not reach.

The timed region includes building the solution module, because a caller cannot
reuse one across independent systems. Setup a caller really can hoist is in the
separate `setup_ns` column of the raw rows, which is where the cost of building
a lift once appears for the two cases that then read it.

**What the two splits show, and what they do not.** `unitary_split` raises the
entry to the bit length of the order, so its cost should be linear in that
length: 3 squarings at modulus 6 against 92 at the wide modulus, a factor of
30.7. An earlier revision of this page reported a measured factor of 31.0 from a
single run and read it as the cost tracking the squaring count almost exactly.
Repeated runs do not support that: the ratio has come out anywhere from 17.6 to
30.1, and the variation is entirely in the cheap narrow case. **The claim is
withdrawn.** What the measurements do support is the order of magnitude of the
wide operations and the fact that the narrow ones are too cheap to time this
way. Separating the per-multiply cost of the overflow-free double-and-add path
from fixed overhead needs a dedicated probe that this benchmark does not
provide; for the same reason the `elimination_wide` to `elimination_narrow`
ratio should not be read as a per-multiply figure.

**What the lift shows.** At 64 by 64 the three arrays hold 255 residues, 4,080
bytes, against the 4,096 residues and 65,536 bytes of the matrix itself — a
factor of 16.1 that keeps improving with the shape. That ratio is exact and
owes nothing to the timings. Construction costs one modular exponentiation per
stored residue and verification visits every position, which is why the two
differ by roughly the ratio of 4,096 positions to 255 residues; both sit in the
tens to hundreds of microseconds, the only cases here that do.

**What the rank floor shows.** It sits with the cheapest operations on the page,
in the tens of nanoseconds, and that is structural rather than lucky: it never
sees a matrix, so its cost is a handful of integer operations per measurement
and is independent of the size of anything it reasons about. `rank_floor_scan`
walks all five measurements before the last one reaches the floor and
`rank_floor_accept` stops at the first; the difference between them is well
inside the noise described above, so it is reported as no difference.

**What the ratio search shows.** `least_exponent_scan` is the only case on this
page whose cost is stated in advance by a preflight, and the measurement bears
the model out: 21,374 ns for the 2,730 modular multiplications
`ratio_search_cost` charges is 7.8 ns per multiplication at a 12-bit modulus,
the same order as the per-residue cost visible in `lift_construct`. Everything
else in the group is bounded by a constant, and the two order rows show what
that constant is made of: `uniform_order_split` returns at the first prime of
the order while `uniform_order_wide` scans two, which is most of the gap between
401 and 1,939 ns. `modulus_split_wide` sits beside `unitary_split_wide` because
it is one gcd and the same modular exponentiation. None of these factors the
modulus, and none would get cheaper if it did.

**What these timings do not establish.** The wide cases are chosen so the
expected answer can be stated independently, not because they are typical. No
scaling law, speed ranking or hardware guarantee follows from nineteen fixed
shapes on one host whose own repeatability moved by more than a third between
sessions. The one cost model stated here, the multiplication count of the order
computation, counts operations and does not predict time.

## Research benchmarks

The [alpha.9 study index](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/README.md#research-outcomes) records the current replays. The sections below document the original panels and explain their scope.

| Question | Results and reproduction | Timing boundary |
| --- | --- | --- |
| Which recurrence method fits the data? | [Six comparisons](#recurrence-solvers-on-matched-inputs) · [Drivers](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/README.md) | Search, prediction and proof have separate scores. The batch timings include any worker round trip. |
| Did the research optimizations help? | [Filter search, arithmetic replay and a million ordered products](#research-workloads-before-and-after-the-optimization-pass) | Process CPU time within the earlier alpha.4 development series. |
| What does planning cost compared with checking? | [Node measurements](#workloads-available-in-both-versions) · [Proof comparisons](#proof-construction-and-search) | Separate planning and verification for matched goals. |
| Does reuse beat direct calculation? | [Coverage and cost](#search-coverage-and-computational-cost) · [Discovery versus replay](#discovery-versus-replay) | Hold the budget fixed. Report successes and cost per success. |
| How does structure compare with a specialized reference? | [Structural reduction](#structural-reduction-and-avoided-computation) · [Forward arithmetic](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha4/README.md#separate-forward-arithmetic-comparison) | A quotient can beat the engine's direct path while a specialized reference wins all 736 forward examples. |

[Choose a solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RECURRENCE_SOLVERS.md) · [Browse saved reports](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha4/README.md) · [Run research checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md#run-the-build)

## Recurrence solvers on matched inputs

**Start with the question the solver must answer.** Direct Hankel was quickest on the clean 200-case batch. Ratio interpolation won when we knew the sequence family. For a law that must hold across every starting state, direct row elimination beat generating a revealing trace and running scalar Hankel. The Encabulator includes its own Hankel solvers.

These are local results from [the measured alpha.4 source revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/dc1c65393cf2e6f25d27aaace2162cd1d4782001). Each timed driver ran on one logical CPU of a shared Linux AMD EPYC 9V74 host with Python 3.12.16 and Rust 1.85.1 in release mode. Compare rows within a table. Inputs, verification work and timing units differ between experiments.

The [source reproduction guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/README.md) lists inputs, drivers, results, replay commands and dependencies. These research experiments require a checkout. For a benchmark that runs directly from the unpacked core crate, use [the Rust example](#run-from-the-unpacked-core-crate-or-a-checkout).

### Clean constant-coefficient laws

Each solver received 32 exact terms from each of 120 dense laws and 80 binomials of degrees 9–16. The same independent judge verified the proposed law and its minimum degree against the model.

| Method | Verified | Search, batch ms | With proof, batch ms |
|---|---:|---:|---:|
| Direct native Hankel | 200/200 | 48.62 | 583.61 |
| Rational Berlekamp–Massey (BM) | 200/200 | 93.89 | 618.82 |
| Bounded search with trained methods | 140/200 | 738.49 | 1,007.40 |
| Same search with full Hankel fallback | 200/200 | 767.65 | 1,303.79 |

These are medians of eight batch totals with balanced solver order. The clock includes any Python-to-Rust round trip. A miss incurs no certificate cost. Direct native Hankel ran in Rust and BM in Python. On the 120 dense inputs alone, checked batch times were 438.92 ms for direct Hankel, 453.83 ms for BM and 946.06 ms with screening and fallback. The [dense-law audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/dense/README.md) traces all 60 misses to the order limit and incompatible learned patterns.

### Index-dependent coefficients

The fitters saw the first 32 exact terms and predicted the next 48 without feedback. The 100 cases are 25 shifts each of rising factorials, central binomial coefficients, squared Catalan numbers and cubed central binomial coefficients. Shifts within a family overlap.

| Method | Fits all 32 | Predicts all 48 | Median fit per case |
|---|---:|---:|---:|
| Full scalar Hankel | 100/100 | 0/100 | 2.411 ms |
| Rational BM | 100/100 | 0/100 | 2.274 ms |
| Encabulator sequence search | 100/100 | 100/100 | 2.127 ms |
| Direct rational interpolation | 100/100 | 100/100 | 0.634 ms |

The two fixed-coefficient methods missed the first unseen term on every case. The same split held on seven archived cases, excluded from these timings. Both ratio methods also passed the [independent polynomial identity check](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/poly/README.md) against supplied generating rules on all 107 cases. All 214 altered certificates were rejected.

Times are medians across per-case medians of four rotated fits. They exclude forecasting and verification. The Rust fits include communication with a warm worker. Python ran in process. Direct interpolation starts with the ratio family already selected. Sequence search first tries eight fixed orders.

### Native ratio replay

The alpha.4 Rust profile recovered **107/107** sequences from the [frozen inputs](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/4188915f65c5d3ee5d467788b38c58b3c935bca4/research/recurrence-benchmarks/poly). These comprise the 100 shifted examples above and seven earlier cases. Each fit used the first 32 observations. Starting with observation 32, the consumer fed each exact prediction into the next step. It matched **5,136/5,136** withheld integers. No labels or expected coefficients enter the fit.

The [staging runner](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/4188915f65c5d3ee5d467788b38c58b3c935bca4/verification/replay_profile_packages.py) checks the fixture digest, then runs the [Rust consumer](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/4188915f65c5d3ee5d467788b38c58b3c935bca4/verification/profile_package_consumer.rs) against unpacked Cargo packages in debug and release. It allows 16,384 bits and 1,000,000 work units per sequence. This is a finite correctness check. The worker timings above describe a different execution path. No timing threshold or asymptotic conclusion follows from this replay.

### A minimum law for every starting state

For each of [100 system pairs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/universal/README.md), a supplied starting state gives identical observations forever. Scalar Hankel found the correct minimum law for all 200 individual traces. Only 100 of these laws extended to every starting state. For the stronger requirement below, both Rust methods received the same matrix and output row. Both had to pass the same replay.

| Route | Verified | First run | Repeat |
|---|---:|---:|---:|
| Direct row dependence and replay | 200/200 | 11.07 ms | 10.86 ms |
| Generate a revealing trace, fit with Hankel and replay | 200/200 | 24.43 ms | 23.93 ms |

Each total sums 200 per-system medians from 12 rotated warm trials. The ratios of totals were **2.21×** and **2.20×**. The first run’s median paired ratio was 1.91×. These structured signed permutations have dimensions 8–32. A single revealing probe exists by construction in this family.

### Short prefixes with additional structure

Each of the 250 compatible [graph prefixes](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/recurrence-benchmarks/short/README.md) admits two distinct continuations. Transferring the nonzero positions from a related model reduces the fit to three unknowns. Each proposed law goes through the same minimum-degree check against its target model.

| Method and inputs | Outcome | Median per case |
|---|---:|---:|
| Unrestricted Hankel, short prefix only | 250 declined | 1.41 µs |
| Encabulator refit with learned positions | 250/250 verified | 55.66 µs |
| Conventional solve with identical positions | 250/250 verified | 55.43 µs |
| Generate twice the known degree in terms, then fit with Hankel | 250/250 verified | 75.20 µs |

Timings use 16 rotating trials per case. A refusal requires no model check. On the full 500-case set, transferred positions solved 250. Generating observations from the model on a miss raised coverage to 500/500 in 61.58 ms plus 2.68 ms of learning. Generating twice the state dimension in terms for every case and then using Hankel took 73.39 ms. Given those terms up front, Hankel took 46.65 ms. These totals sum per-case medians.

### Reusing verified laws

In an earlier [1,400-case experiment](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b2b979a2404fc66a3c281906887bddf491bec16a/research/recurrence-benchmarks/learning/results/summary.json), the primary set had 20 batches of 50 cases. The researchers froze each batch’s predictions before judging them. Only primary batches updated the trained state. Two further sets of 200 each used the final state. These matched regression inputs were already known before the change.

| Search | Primary 1,000 | All 1,400 | Primary wall time |
|---|---:|---:|---:|
| Original learned methods | 613 | 855 | 5.17 s |
| Screened with original history, before fallback | 812 | 1,152 | 4.97 s |
| Screened with retrained history, before fallback | 909 | 1,286 | 4.89 s |
| Retrained search including native fallback | 1,000 | 1,400 | 6.06 s |
| Direct native Hankel | 1,000 | 1,400 | 4.25 s |
| Rational BM | 1,000 | 1,400 | 3.95 s |

Primary times sum one measured search, proof and replay per attempt where applicable, plus each method’s own state updates. The two screening diagnostics reuse saved states. Retraining reduced the number of cases needing the extra native pass from 248 to 114. The full search spends more work to recover those remaining cases. The 20-batch history is experimental. The source CLI loads generation 10 of the [original study](#discovery-versus-replay) by default.

<a id="alpha3-and-the-alpha4-source-candidate"></a>

## Earlier alpha.4 development measurements

The 15 December 2026 rerun at `f1463d7` found **no clear speed change in the existing Rust arithmetic**. The material gains were in generating and checking new research problems. Those operations first appeared in the alpha.4 source branch, so they have a separate baseline.

### Workloads available in both versions

The comparison used [alpha.3](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/c30854aaafbf9f6f29304fc752734cf9ab77c053) and [the measured alpha.4 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/f1463d7705ccd203c37406f1ebaa0f3daf965646) on one logical CPU of a shared Linux x86-64 AMD EPYC 9V74 host. Rust 1.85.1 used release mode. Node used 24.24.0. Negative changes mean less wall time.

| Suite | Matched workloads | Alternating pairs per workload | Median paired change across workloads |
|---|---:|---:|---:|
| Rust core, including one expected capacity refusal | 19 | 16 | −0.08% |
| Six optional Rust profiles | 29 | 16 | +0.13% |
| Node proof planning and checking | 6 goals × 2 stages | 9 | −2.34% |

Each workload gets equal weight. We took the median candidate-to-baseline ratio within each workload, then the median across workloads. Both builds returned the same expected results and the Node proofs had identical bytes. The arithmetic implementations in the core and six profiles were unchanged. Small shifts on this shared host varied between runs. For example, an apparent 19.8% gain on the sparsest lattice case disappeared when both probes used identical compilation flags and omitted the extra layout trials.

The two strategy policies reproduced the same proof, work and stop records on both builds. At 600 construction units, `qualified` verified 1,233 of 3,456 held-out ordered goals and `quotient-auto` verified 1,554. The 321 extra completions come from choosing the policy and were already available in alpha.3.

### Research workloads before and after the optimization pass

These are median process CPU seconds from three alternating pairs between [the earlier alpha.4 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/187d2065baf07a6898fdcc1854bb1a07a7386473) and `f1463d7` on the same host. Each pair used fresh Python 3.12.16 processes. Reductions compare the two medians. The three filters use height 4,096.

| Workload | Before (s) | After (s) | CPU time saved |
|---|---:|---:|---:|
| Generate 28,672 Möbius cells across seven ratios | 7.064 | 1.701 | 75.9% |
| Replay 63 arithmetic packets independently | 3.781 | 2.907 | 23.1% |
| Search for a filter at 7/6 | 2.887 | 2.550 | 11.7% |
| Search for a filter at 33/32 | 2.669 | 2.188 | 18.0% |
| Search for a filter at 9/8 | 0.579 | 0.427 | 26.2% |
| Sum 1,048,576 ordered products with dense signed weights | 14.704 | 9.321 | 36.6% |

Median peak resident memory through cell generation fell from 145,644 to 79,308 KiB (45.5%). Cell hashes, proof conclusions, replay charges, filter witnesses and the dense result agreed. Three separate scaled ties that previously stayed open now verified exactly. They are excluded from the timing comparisons because their outcomes changed.

### Repeat the measurements

The source checkout includes the reports in `verification/measurements/alpha4/`. Run the following in Bash with Python 3.12, Rust 1.100.1 and Node 22 or later. Use a clean checkout with both measured revisions in its Git history. The probes build in separate temporary directories.

```sh
(
set -eu
out=$(mktemp -d)
echo "Comparison files in $out"
git worktree add --detach "$out/base" c30854aaafbf9f6f29304fc752734cf9ab77c053
git worktree add --detach "$out/candidate" f1463d7705ccd203c37406f1ebaa0f3daf965646
for tree in "$out/base" "$out/candidate"; do
  cargo +1.100.1 fetch --locked --manifest-path "$tree/profiles/arbitrary-precision/Cargo.toml"
done
python3 -B verification/compare_core.py "$out/base" "$out/candidate" --out "$out/core.json"
python3 -B verification/compare_optional_profiles.py "$out/base" "$out/candidate" --common-only --out "$out/profiles.json"
cp verification/compare_node_proofs.mjs "$out/candidate/verification/"
node "$out/candidate/verification/compare_node_proofs.mjs" "$out/base" --include-complement > "$out/node.json"
git -C "$out/candidate" restore verification/compare_node_proofs.mjs
git worktree remove "$out/base"
git worktree remove "$out/candidate"
)
```

Use `--common-only` for like-for-like profiles. The default retains the historical five extra candidate layout trials. Use `--include-complement` when both Node versions can check the spectral complement. The original alpha.1 runner measured that goal on the candidate alone.

Run `python -B verification/replay_integration.py --shard finite --samples paired.json` from a checkout with the alpha.3 history. The [research guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md) lists the dependencies. The output contains two panels.

- `core` compares the pinned alpha.3 commit with the current commit over 19 workloads on the same host. Both copies use the same fixtures, 16 alternating pairs and independent build directories.
- `research` compares direct and automatic routing under equal limits, with fresh worker processes for warm-ups and 16 alternating pairs on each of six inputs. It records work, elapsed time, memory and answer status. A refusal and a solution cannot be compared as equivalent results.

The 24 protected inputs retain their expected answers. Use `python -B verification/compare_research_routes.py --protected` for that check alone. Timing never changes solver policy. The historical measurements below retain their original release identities.

Evaluate the Encabulator as both research-derived mathematical machinery and executable software. First identify what information a problem supplies, what conclusion is required and what proof obligations remain. Then compare methods that answer the same question from the same information. The [contribution catalogue](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) concerns mathematical and architectural contributions; this page separates those claims from measurements of search coverage, capacity and runtime.

## Questions the evidence can answer

| Research question | Relevant evidence | Appropriate comparison |
| --- | --- | --- |
| Can mathematical structure remove the need to materialize an object? | [Hidden-rank derivation and certificate](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md); an attaining construction and exclusion of every smaller rank | Other exact methods using the same trace, norm and positive-index constraints, including optimized spectral bounds |
| Can a smaller representation preserve a requested output? | [Observable-reduction study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/autonomous/README.md); invariance, dimension and adversarial controls | Structure-aware observable or reachable-space reductions; include the cost of obtaining a representation |
| Does a search policy finish more proofs under a fixed allowance? | [Observable campaign and ablation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md); completions, charged work, wall time and verifier cost | Policies in the same engine with the same problems, ordering, arithmetic limits and budget |
| Does accumulated knowledge help discover new laws? | [Ten-generation recurrence study](#discovery-versus-replay); held-out results, conventional baselines and transfer interventions | Fresh search on the same models; supplied-answer replay is a separate task |
| Is a mathematical conclusion established at the claimed scope? | [Theorem registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/THEOREMS.md); written arguments, kernel checks, finite certificates and explicit assumptions | Compare the statements proved, including domains and conditional premises, before comparing counts |
| Is an implementation faster or able to represent a larger exact result? | [Paired version measurements](#alpha1-and-alpha2-on-the-same-inputs) and [capacity checks](#p24-capacity-checks) | Identical inputs, outcomes, representations, hardware and timing boundaries |

## Structural reduction and avoided computation

The hidden-rank example starts with aggregate constraints on unknown Hermitian matrices in dimension $10^9$. The scalar optimizer establishes minimum feasible rank **999,900**. A separate **266-byte certificate** records a diagonal attainment witness and dual slopes excluding every smaller rank. The input goal, checker and mathematical derivation are additional information. The [recorded result](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/7652cb5d94b56928b2fafe29a24642600b0c4274/qa/analysis/samples/31-hidden-rank.result.json) identifies the exact constraints and conclusion.

The hypothetical dense representation would have $10^{18}$ entries, but no such matrix is supplied or reconstructed. Dividing that entry count by certificate bytes measures neither data compression nor a speedup. Computing the rank of a supplied dense matrix is a different input problem. A useful baseline receives the same scalar summaries and may use the same known rank–trace inequalities. Report separately the dimension, scalar bit lengths, rank-search probes, construction time, checker time and proof bytes.

The [observable study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/research/autonomous/README.md) similarly reports a rank-four representation for a synthetic signed-cycle family of dimension 268,435,456. Changing one sign can require full dimension. The dimension ratio describes a family-specific invariant structure, not a measured runtime ratio. Factorized-input experiments also begin with supplied factors. Tests of discovering structure must charge any search or preprocessing needed to obtain those factors.

## Sparse product checks

Issue #52, U5. Each gap and block-quotient replay decides whether JS = 0. Both checkers now form only the products that occur.

- **Python.** [`check_linear.py`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/check_linear.py) accumulates each row of JS in a map from the row index of S. It used to rebuild a dense column of S and apply J to it, once per column.
- **Rust.** The arbitrary-precision profile builds each column of JS from a column index of J. Its logical budget is still J.nonzeros() + 1 per column of S, so refusals do not change. 400 random cases match the old loop's verdict and budget charge exactly.

The product check alone, for J = [I I] and S = [I; −I], with the median of three on one host on 2026-12-26:

| n | Python column loop (ms) | Python indexed (ms) | Rust dense loop (ms) | Rust indexed (ms) | Products formed | Rust logical charge |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 120 | 23.0 | 0.25 | 1.95 | 0.093 | 240 | 28,920 |
| 240 | 90.3 | 0.44 | 7.62 | 0.237 | 480 | 115,440 |
| 480 | 363.9 | 0.85 | 33.36 | 0.374 | 960 | 461,280 |

Parsing, ranks and kernels dominate whole checks. The full Python check on the stored #52 odd-sums workloads, with each product routine in turn:

| Workload | Column loop (ms) | Indexed (ms) |
| --- | ---: | ---: |
| Odd-sums gap | 90.3 | 49.2 |
| Block quotient, full sector | 82.5 | 13.6 |
| Block quotient, odd sector | 51.8 | 11.8 |

```sh
python3 -IB verification/test_zero_product.py --benchmark
python3 -IB verification/test_zero_product.py --end-to-end
cargo test --release --all-features --manifest-path profiles/arbitrary-precision/Cargo.toml \
  --test linear -- --ignored --nocapture zero_product_timing
```

JS = 0 is one necessary condition. A gap or exactness claim still needs both rank certificates and the dimension check.

## Request stages and batching

The [MCP 0.10.0 worker comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/verification/measurements/alpha12/checked_batches.json) timed three alternating sweeps. Each request started one isolated worker and included serialization. The last column divides the median batch duration by item count. It measures throughput when the caller already has a batch ready.

| Tool | Single request | Items per batch | Per item in batch |
| --- | ---: | ---: | ---: |
| Exact arithmetic | 96.52 ms | 128 | 0.81 ms |
| Linear program | 106.79 ms | 8 | 15.96 ms |
| Positive semidefinite budget | 112.93 ms | 128 | 0.88 ms |

Each item matched the corresponding single-call result. The worker reported 35,924 KiB of peak child memory. [Stage measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/verification/measurements/alpha12/stages.json) put cold service startup at 281.879 ms. Keep the [MCP 0.7.0 run](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/mcp.json) with its earlier environment. The [earlier measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/verification/measurements/2026-12-27-followup/checked_batches.json) retain the original timings. See [batch request formats](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#batch-independent-requests) and [recurrence batches](#recurrence-search-and-replay).

### Earlier stage measurements

The [PR 57 measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/6f9e2a643fd423461c786e8d039dd166e53f34dd/verification/measurements/2026-12-27/research/README.md#mcp-and-transfer) measured a median of 1,087.32 ms to start Python, configure backends and build the catalogue. This probe does not launch a server. With the caller warmed up, 40 isolated calls across eight tools had a median of 518.54 ms, including a fresh worker and serialization for each call.

Issue #52, U5. [`stage_benchmark.py`](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/tests/stage_benchmark.py) times each stage of an MCP request separately. One run on 2026-12-26, with Python 3.13.18, NumPy 2.5.5, SciPy 1.18.1 and mcp 2.4.0 on Linux x86-64. Each value is a median. The same host gave about twice these worker times in an earlier run that day, so compare runs only on one host.

| Stage | Median (ms) |
| --- | ---: |
| Start Python, configure backends and build the catalogue (5 runs) | 309 |
| Interpreter start, `python -I -c pass` (9 runs) | 21 |
| Interpreter start with `import scipy.optimize` (5 runs) | 381 |
| `psd_budget`, direct Python call (3 × 1,000 calls) | 0.010 |
| `psd_budget`, one fresh worker per call (12 runs) | 134 |
| `psd_budget_batch`, 128 items in one worker (7 runs) | 137, or 1.07 per item |
| `native_analytic_batch`, the same 128 decisions (7 runs) | 140, or 1.09 per item |

Worker start dominates small calls. One worker call costs about as much as 128 items in one batch. `native_analytic_batch` already gave the decisions. `psd_budget_batch` adds the exact margin and unbounded Fractions, which the 128-bit native batch cannot express. Both keep input order, and an invalid item leaves its siblings unchanged.

`linear_program` on the identity problem, minimize Σx subject to x = 1, in process (5 runs) and through a worker, in milliseconds:

| n | Proposal (HiGHS) | Exact certification | Independent replay | Proof admission | Delivery sizing | In-process total | Worker total |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 64 | 2.6 | 6.7 | 0.9 | 14.7 | 0.08 | 25 | 625 |
| 178 | 2.8 | 87.8 | 2.4 | 119.0 | 0.16 | 210 | 604 |

Stage times are exclusive, so a nested stage is not counted twice. Stage medians need not add up to the median total. The floating proposal is a few milliseconds. Exact certification and proof admission grow with n. A worker re-imports SciPy on every call, which is most of the gap between in-process and worker totals. One disposable worker per request is kept on purpose.

```sh
./.mcp-local/venv/bin/python -IB companions/mcp/tests/stage_benchmark.py
```

## Search coverage and computational cost

At 600 search units, the [alpha.9 span policy](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/alpha9/samples/discovery.json) verified 1,770 of 3,456 held-out goals (51.22%), up from 1,554 (44.97%) for `quotient-auto`. The **216 additional successes** cost 301,782 more units across all attempts including auxiliary work and fresh admission. The total rose from 3,827,439 to 4,129,221. No prior success was lost in this comparison. Both policies verified all 497 cancellation controls and all 4,608 development and held-out goals at 100,000 units. The default remains `qualified`.

The [original span comparison](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/verification/measurements/2026-12-27-followup/span.json) gives the same counts. The [PR 57 rerun](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/6f9e2a643fd423461c786e8d039dd166e53f34dd/verification/measurements/2026-12-27/proof/README.md) reproduced the gain of 321 at the same cap. The 95th percentile rose from 23.35 ms to 32.89 ms. The original measurements follow.

In the [held-out campaign](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#decision), `quotient-auto` completed 1,554 of 3,456 ordered goals at 600 construction units; `qualified` completed 1,233. The 321 extra successes comprise **51** from checking only free residual columns and **270** from quotient routing. The paired coverage gain was **9.29 percentage points**, with a recorded 95% bootstrap interval of **8.07–10.68 points**.

That improvement consumed more CPU time across all attempts: verified goals per CPU hour fell from **265,125 to 236,821**, and p95 wall time rose from **18.31 to 24.51 ms**. At a construction budget of 100,000, every policy completed every case. The default remains `qualified`. These outcomes motivate a choice between coverage under the engine's work accounting and throughput on those synthetic families; they do not establish a general speed advantage.

The [forced-value example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs) answers **5,952** despite incomplete input information. It uses 274 construction work units, 240 separately accounted auxiliary units and 438 units for independent replay. Preserve those boundaries when reporting the 300-unit construction limit. A failed search leaves the question open; it does not establish mathematical infeasibility.

For fixed execution workloads, the [Rust example](../examples/math_benchmark.rs) times ten mathematical operations. The optional P24 probe tests larger exact-capacity boundaries. The protocols below preserve the existing measurements and their source revisions.

## Discovery versus replay

The [ten-generation study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/research/accumulation/README.md) asked how often different search strategies **found** a law on the same 50 unseen systems. The [Rust replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/MATHEMATICAL_COMPANIONS.md#replay-the-research-result) asks whether **supplied** laws hold and have minimum degree.

| Experiment | Result on the 50 systems |
| --- | --- |
| Static search at generation 10 | 29 verified |
| Reuse of stored facts | 27 verified |
| Reuse of executable mathematical methods | 34 verified |
| Conventional reuse | 47 verified |
| Full Hankel solve and rational Berlekamp–Massey | 50 verified by each |
| Rust replay of the archived answers | 50 minimal laws confirmed and 50 altered laws rejected |

The search using learned methods peaked at 35 in generation one. Excluding the five late-feedback controls leaves both the static and methods runs at 29 of 45. The [per-generation results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/research/accumulation/analysis/growth.csv) show why one successful transfer is insufficient evidence of sustained improvement. The paired timings below were recorded before the three Rust recurrence libraries were added.

## Alpha.1 and alpha.2 on the same inputs

The strongest repeatable gains in the core were in **wide exact determinants and Sylvester certificates**. Both versions returned the same exact results. Applications dominated by small fractions should expect much less change. For example, adding two rationals took about 23 ns in both builds.

The comparison used [alpha.1](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/488b503371d1d573824d6c4b9493afd468dec7fa) and [the alpha.2 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/e4eb516643ceeae2cd2cce9cced053bfd22baafe) on 12 December 2026. Each Rust comparison ran on one logical CPU of a shared Linux x86-64 AMD EPYC 7763 host with Rust 1.85.1 in release mode. Other tasks were running on the host. The tables report measured wall time per call.

| Core workload | Alpha.1 median | Alpha.2 median | Paired time change | Alpha.2 faster |
| --- | ---: | ---: | ---: | ---: |
| 32 × 32 Hilbert determinant, 2,048-bit | 178.50 ms | 8.71 ms | −94.73% | 16/16 |
| Construct a dense Sylvester certificate | 146.68 µs | 56.66 µs | −60.41% | 16/16 |
| Check that certificate independently | 114.12 µs | 28.12 µs | −75.25% | 16/16 |
| Signed Cauchy–Binet, 252 subsets | 322.54 µs | 206.52 µs | −30.29% | 11/16 |
| Weighted rational Gram, two equal columns | 230.18 µs | 107.06 µs | −50.58% | 13/16 |
| Weighted rational Gram, distinct columns | 303.77 µs | 210.53 µs | −21.75% | 11/16 |
| Add two rationals | 22.60 ns | 22.54 ns | −0.44% | 9/16 |

After one warm-up per version, the runner alternated which version went first over 16 pairs. A round uses the median of three batch averages for ordinary operations, five individual timings for each P24 operation and one batch average for each 1,024-row Gram input. Integer batches contain 256 calls and rational batches contain eight. The time columns give the median of each version's 16 round values. **Paired change** takes the median of the 16 within-pair ratios, subtracts one and multiplies by 100. Dividing the displayed medians can give a different percentage.

The [19 core cases and raw timings](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/verification/measurements/alpha2/core.json) include the time to refuse Hilbert-32 at native width. Compare that refusal only to another refusal. See [exact outputs and memory requirements](#p24-capacity-checks) for the calculation that completed.

### Where structure makes a difference

The [six optional profiles](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/verification/measurements/alpha2/profiles.json) contributed 29 paired workloads. The diagonal and dense matrix cases below have the same dimensions. Sparsity and the type of the entries change which operations the implementation can skip.

| Optional workload | Alpha.1 median | Alpha.2 median | Paired time change | Alpha.2 faster |
| --- | ---: | ---: | ---: | ---: |
| Validated real, identity preconditioner | 13.54 ms | 69.99 µs | −99.44% | 16/16 |
| Validated real, dense preconditioner | 14.59 ms | 1.48 ms | −89.21% | 16/16 |
| Exact complex matrix-vector product, real diagonal | 685.54 µs | 12.67 µs | −98.47% | 16/16 |
| Same shape, dense real entries | 712.75 µs | 353.57 µs | −47.68% | 16/16 |
| Same shape, dense complex entries | 736.25 µs | 779.58 µs | +3.95% | 5/16 |
| Integer lattice boundary check, 1 nonzero per row | 1.53 ms | 273.15 µs | −83.91% | 16/16 |
| Same check, 48 nonzeros per row | 1.39 ms | 2.01 ms | +0.16% | 8/16 |
| Full sphere count check, dimension 1, alphabet 128 | 2.25 ms | 62.28 µs | −96.93% | 16/16 |
| Modular product, 16 of 256 left coefficients nonzero | 307.18 µs | 19.00 µs | −94.86% | 16/16 |
| Add fractions with the same 4,096-bit denominator | 122.95 µs | 150.31 µs | +2.67% | 7/16 |

Both validated-real trials used the same 32 × 32 identity system and an exact all-ones solution. Only the preconditioner changed, from identity to one with off-diagonal entries of 1/1,000. The complex products were 32 × 32, the boundary checks 64 × 64 and the modular products used modulus 1,000,000,007. The small increases varied across runs. Recheck dense inputs on your own hardware before choosing a path.

Five additional comparisons used only alpha.2, with the original implementation measured first each time. For a 64 × 64 term polynomial product, providing scratch space reduced the median from 4.45 ms to 688.39 µs (−83.45% paired, 16/16). This measures the benefit of a different API and more caller memory on that input. The other four comparisons cover packed and rectangular sphere tables.

### Proof construction and search

For a 24-dimensional positivity problem, replay with a supplied shifted factor took **27.20 ms on alpha.1 and 10.01 ms on alpha.2**. All nine pairs favored alpha.2. Both versions accepted the same 29,629-byte proof. LDL planning favored alpha.2 in only four pairs. See [all six Node examples and samples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/78742b2311392f5046ca0cc94400d14b13d30992/verification/PROOF_CONSTRUCTION_COMPARISON.md#node-proof-runtime).

Search quality has another dimension. For an [observable with missing information](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs), an alternative search policy can finish within a work limit even when it takes more CPU time. The [campaign](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#decision) compares policies within alpha.2. The [analytical examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/INTEGRATED-BUILD.md#what-the-measurements-show) cover rank bounds and proof graphs with no alpha.1 counterpart.

### Reproduce the paired Rust measurements

Run in Bash from a full checkout containing the [comparison scripts](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/78742b2311392f5046ca0cc94400d14b13d30992/verification) and both commits. Use Python 3.12 and Rust 1.85.1. The fetch step prepares the optional arbitrary-precision dependencies. The core comparison works offline without that step. Keep the two source trees clean and write the reports outside them.

```sh
(
set -eu
out=$(mktemp -d)
echo "Comparison files in $out"
git worktree add --detach "$out/base" 488b503371d1d573824d6c4b9493afd468dec7fa
git worktree add --detach "$out/candidate" e4eb516643ceeae2cd2cce9cced053bfd22baafe
python3 -B verification/compare_core.py "$out/base" "$out/candidate" --out "$out/core.json"
for tree in "$out/base" "$out/candidate"; do
  cargo +1.100.1 fetch --locked --manifest-path "$tree/profiles/arbitrary-precision/Cargo.toml"
done
python3 -B verification/compare_optional_profiles.py "$out/base" "$out/candidate" --out "$out/profiles.json"
git worktree remove "$out/base"
git worktree remove "$out/candidate"
)
```

On Linux the recorded runs used `taskset -c 1` for the core and `taskset -c 3` for the optional profiles. Use a CPU available to your process. The JSON reports record both Git revisions, source trees, compiler, probe hashes, call counts, execution order and timing samples. Check those identities before comparing runs.

Run `python3 -B verification/test_alpha2_measurements.py` from the checkout containing these reports to recompute the Rust and Node summaries and verify the [forced-value example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs). The tests check the recorded samples without imposing speed thresholds on your machine.

## Reproduce

### Run from the unpacked core crate or a checkout

Run from the directory containing the root `Cargo.toml` with Rust 1.100.1 and a host linker. The example prints tab-separated `BENCHMARK` rows to standard output.

```sh
cargo +1.100.1 run --offline --locked --example math_benchmark -- --smoke
cargo +1.100.1 run --offline --locked --release --example math_benchmark -- --measure
```

| Mode | Batches per case | Calls per batch | Rows | Accepted calls | Expected rejections |
| --- | ---: | ---: | ---: | ---: | ---: |
| `--smoke` | 1 | 1 | 10 | 9 | 1 |
| `--measure` | 3 | 1,000 | 30 | 27,000 | 3,000 |

Only `rational_reject` should fail. It divides by zero and must return `InvalidDomain`. The totals exclude one untimed check per case. The ordinary test suite skips the long measurement.

### Record a report from a Git checkout

The reporting scripts require the [development repository](https://github.com/HMarcusWH/Riemann-Encabulator-2). Start at its root with Python 3.12 or later and the pinned Rust 1.100.1 toolchain. Both parts of a combined report use the active compiler and the runner checks that their compiler identities agree. The runner checks for a clean tree, including untracked files, before and after measurement. The first command should print nothing.

```sh
git status --porcelain=v1 --untracked-files=all
git rev-parse HEAD 'HEAD^{tree}'
python3 -B verification/benchmark_reference.py
python3 -B verification/test_benchmark_report.py
python3 -B verification/run_benchmarks.py --p24-trials 5
```

Expect ten reference cases, passing parser tests and `BENCHMARK_REPORT: 30 checked batches` followed by the report path. Each successful run replaces `target/benchmarks/math.json` in the checkout, even with an external `CARGO_TARGET_DIR`. Save a copy before repeating a measurement.

The Python runner always builds in release mode. Omit `--p24-trials 5` for the ten ordinary cases alone, or replace it with `--smoke` for ten single-call batches. The combined runner accepts odd P24 counts from 3 through 31 in measured mode only.

## Correctness and measurement scope

The [independent Fraction calculation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b2b979a2404fc66a3c281906887bddf491bec16a/verification/benchmark_reference.py) checks the [fixture table](../tests/fixtures/benchmark.tsv). The ten cases supplement the 279 inherited operation-level references. They cover rational addition and refusal, matrix products and a quadratic form, polynomial evaluation and interpolation, a positivity certificate, block assembly and extraction, and a static tree value. The Rust example matches the complete result to the fixture before timing and compares every timed result to that first result.

| Report field | How to read it |
| --- | --- |
| `commit`, `tree`, `rustc`, `cargo`, `profile`, `host` | Match the revision to the Git output above. Record the compiler and host alongside every timing. |
| `rows` | Each case has a distinct row for each zero-based batch. Check dimensions, exact result, iterations and acceptance counts first. |
| `elapsed_ns` | Monotonic wall time for a batch, including calls, `black_box`, comparisons, counters and loop overhead. Divide by `iterations` for the **batch average** per checked call. Individual call latencies are unavailable. |
| `setup_ns` | Incremental preparation of inputs and caller buffers, measured once per case and repeated on its rows. Count it once. Some cases reuse earlier inputs. |
| `build_ns` | Time for the example's Cargo build, separate from setup and timed calls. |
| `caller_workspace_bytes` | Size of the explicit output and scratch arrays. Excludes immutable inputs, return values, host machinery and other stack use. See the [API inventory](API.md) and [resource guide](guide/08-errors-and-resources.md). |

## P24 capacity checks

The [capacity probe](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/adr/p24-production-capacity.md) reuses preallocated buffers and times five operations individually. Read `p24.exact` before `p24.operations`. Each `samples_ns` array keeps execution order. The minimum, middle (median) and maximum come from sorting those samples.

| Operation | Expected result |
| --- | --- |
| Hilbert-32, native and wide | Native arithmetic stops at `Capacity(EliminationProduct)`. The 2,048-bit path completes with numerator 1 and a 1,966-bit denominator. The caller supplies 1,056 entries in both cases, occupying 16,896 and 287,232 bytes respectively on this host. |
| Dense Sylvester construction and checking | Two order-four pencils give a rank-16 operator with determinant 212,625. Cap 15 refuses before workspace writes. Construction and independent checking have separate clocks. |
| Signed Cauchy–Binet | Both sides equal 81,431,559,705,600. The logical count includes all 252 subsets, including those with zero weight. Cap 251 refuses before workspace writes. |

## Evidence and limits

The manual Linux [Measured mathematical benchmarks workflow](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b2b979a2404fc66a3c281906887bddf491bec16a/.github/workflows/measured-benchmarks.yml) uses five P24 trials. Download `math-benchmark-<run>-<attempt>` and match `run_id`, `run_attempt`, commit and tree in `math.json` to the chosen run. The separate production preview runs one P24 trial as a smoke check.

Compare equivalent inputs, outcomes, profiles and timing boundaries on the same host. Retain the raw samples. Shared runners, scheduling and clock resolution affect the results. A zero tick can reflect clock granularity. These timings establish no general speed ranking, scaling law or hardware guarantee. No timing threshold determines qualification or publication.
