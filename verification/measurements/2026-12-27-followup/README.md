# Follow-up measurements after PR 58

[Implementation plan and findings](../../benchmark-closure.md) · [Earlier archive](../2026-12-27/README.md) · [Recalculate the comparisons](../../test_checked_performance.py)

The [tested source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/c7d36bf11862ddb80198947442faa2aa29d44df5) contains the implementation and the recorded trials. Measurements used the working tree based on [`244dd76`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/244dd7671c2c7bc583f351e7bd9464511475f0a6) on a shared Linux x86-64 host with CPython 3.12.16. Timers record observations, including contention. Match the method, input and issued evidence before comparing latency. Where tools report the checked-out commit and tree, those identify the starting checkout. Source digests and the code accompanying this report identify the changes under test. Files containing clocks are separate from the historical scores.

## Search and replay

| Evidence | Input and comparison | Result |
| --- | --- | --- |
| [Discovery](span.json) | Same ordered words at 600 search units, `quotient-auto` then `quotient-span` | Development 519 → 591 of 1,152. Held out 1,554 → 1,770 of 3,456. Sentinel 4 → 4 of 12. Additional variable budgets 295 → 384 of 600. No lost successes. |
| [Fresh recurrence study](recurrence.json) | Four rotations of 5,600 arm decisions, including training maintenance and proof checks | Full direct routes and fallback verified 1,400 of 1,400 each time. Screening alone verified 1,171. |
| [Scope-aware route](paired_route.json) · [repeat](routes-repeat.json) · [controls](route_selection20.json) | Six alternating pairs of 20 problems per scope | Median given-state batch 86.38 → 27.96 ms, all-state 70.33 → 24.05 ms. Sample-only 105.38 → 34.66 ms and 103.92 → 37.06 ms on repeat. Both runs required identical sample reports, including evidence and work. |
| [Planner](planner_pairs.json) · [worker requests](workers.json) · [retry budget](planner_limits.json) | 50 fixed targets, four repetitions | Transfer-first search and check 473.63 → 336.16 ms with batching. Including external replay, time fell from 2.055 to 1.872 s. Direct control 1.851 s. Two transfers succeeded. |
| [Small calls](checked_batches.json) | Five alternating sweeps. One request per isolated worker with every reply compared to the single example | Arithmetic 136.62 ms single → 0.94 ms per item at 128. LP 128.98 → 19.94 ms per item at eight. PSD 140.14 → 0.94 ms per item at 128. Largest child RSS 32,220 KiB. These are batch throughput figures. |
| [Analytical replay](analytic_replay.json) · [qualification](qualification.json) | Six cold and warm pairs and six separate paired builds of the same source | Cold replay median 4.789 s, cached 4.72 ms. Rebuild ratio of medians 1.06× with substantial timing variation. Same source certificate. All 36 changed requests rejected. Qualification has 33 established and two conditional samples plus 216 rank cases. |
| [Sparse replay and Rust calls](native.json) | 32 paired measurements per shape, six timer trials per isolated API workload | Median paired ratios 2.52×, 10.54× and 34.15× for 16, 128 and 512 sparse directions. Dense 16 control 1.01×. |
| [Affine replay](affine.json) · [repeat](affine-repeat.json) | Same certificates at ranks three through six. One warm-up, 16 in-process and eight fresh-process pairs | Rank six 356.04 → 40.68 ms in process and 438.90 → 86.51 ms cold. Median paired ratios 8.66× and 4.81×. The repeat measured 8.76× and 4.35×. All 35 altered checks were rejected in each run. |
| [D1 shape dispatch](d1-routed.json) | Twelve rounds with independent residual and coordinate checks, fixed-capacity fallback controls | Packed first below order ten with multiple right sides. Dixon first otherwise. The selected direct method had the lower median on all six probes. Routed Hilbert 32 took 1.180 ms versus 1.092 ms for Dixon alone. The six cases informed the rule, so it remains experimental. |

For the isolated [Rust API probes](../../run_native_api_benchmarks.py), the 4,096-height Möbius fill took 182.67 ms and policy replay took 93.19 ms. Ratio fitting averaged 399.94 µs per call at the median trial, recursive prediction 11.19 µs. Over 729 ternary prefixes the screened route cost 552 ns per prefix versus 465 ns direct. The direct route remains available. A faster scalar value without a certificate cannot replace a requested verified claim.

## Mathematical checks

| Record | Independent control |
| --- | --- |
| [Proof construction](parallel.json) · [Lean receipt](lean.json) | Six inputs times four routes. Eight wrong-goal rejections, three intended native budget stops, no wrong accepts. The conditional scope of the Lean argument is described in the [plan](../../benchmark-closure.md#what-the-proof-checks-establish). |
| [Filter comparison](filter.json) · [exact separation data](separation.json) · [consumer receipts](filter-consumers.json) | 1,000 two-column checks and 63 arithmetic matrices. Native Rust, WASI and the installed SDK agreed on all 63 refined packets. Reconstruct the higher-precision enclosures before using any denominator exclusion. |
| [ODE packets](lie.json) | Two first integrals and four impossibility certificates for the specified classes. Use [the tests](../../../research/theorems/test_lie_v2.py) for fresh resonances, stationary fields, negative controls and changed goals. |
| [Sequence forecasts](sequences.json) | [Post-reveal finite evaluation](../../research/SEQUENCES.md) on 46 prefixes. The arithmetic checker verifies predicted values separately. No universal promotions. |

## Rerun

From the repository root, use a separate trusted checkout of `244dd76` as `$BASELINE`. Use a new output directory `$OUT`, the installed MCP environment and a configured native bridge for worker tests. Supply `ENCABULATOR_LINEAR` for the affine CLI, the locked recurrence worker in `ACC_BIN`, and the repository's Rust toolchains and cached dependencies for the timing binaries.

~~~sh
python -IB verification/test_checked_performance.py
python -B companions/discovery/study_span.py --out "$OUT/span.json"
python -B companions/discovery/analysis/qualify.py "$OUT/qualification"
python -IB verification/research/benchmark_analytical_replay.py --baseline "$BASELINE"
python -IB verification/research/benchmark_paired_replay.py affine --baseline "$BASELINE"
python -IB verification/research/benchmark_paired_replay.py routes --baseline "$BASELINE"
python -IB companions/mcp/tests/benchmark_checked_batches.py
python -IB companions/mcp/tests/benchmark_recurrence_batch.py --repeats 4
python -IB research/theorems/test_lie_v2.py
python -IB research/theorems/lie_v2.py
python -IB verification/research/sequence_followup.py
python -B verification/run_native_api_benchmarks.py --trials 6 --baseline "$BASELINE" --pairs 32 --json "$OUT/native.json"
python -B verification/run_d1_routed.py --json "$OUT/dry.json"
~~~

The [D1 driver](../../run_d1_routed.py) prints two digests. Review them and the controls before passing them with `--measure --protocol-sha256 … --implementation-sha256 … --json "$OUT/d1.json"`. This experiment does not change the pinned four-lane driver. Additional procedures cover [fresh families](../../../research/recurrence-benchmarks/FRESH_ROUTES.md), [LP coverage](../../../companions/proof-runtime/domains/linear-program.md#reproduce-the-comparison), [proof construction](../../PROOF_CONSTRUCTION_COMPARISON.md) and [filter generation](../../../companions/discovery/strategy/RESEARCH-METHODS.md#tighten-a-strict-filter-interval).

To recheck the archived denominator audit against the matching generated packets, use the same solver versions and `--refine`. Set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1`. A different valid numerical proposal may change a source proof digest. Generate a fresh audit in that case.

~~~sh
python -B verification/research/filter_panels.py --refine --out-dir "$OUT/refined" > "$OUT/refined.json"
python -B -S verification/research/filter_resolution.py "$OUT/refined" --verify verification/measurements/2026-12-27-followup/separation.json
~~~
